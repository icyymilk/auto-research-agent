from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import random
import time
from typing import Any

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError
import yaml

from .model import Decision, NormalizedRecord
from .obsidian.exporter import (
    DEFAULT_KEYWORD_LEXICON,
    DEFAULT_KEYWORD_PARAMS,
    preview_keyword_clusters,
)
from .paper_analysis import (
    DEFAULT_OPENAI_BASE_URL,
    DEFAULT_OPENAI_MODEL,
    OpenAICompatibleClient,
)

AI_ENHANCE_VERSION = 2
AI_SOURCE = "ai_source"
AI_MANAGEMENT_SOURCE = "ai"


class AiEnhanceError(RuntimeError):
    """A safe, user-facing failure in the AI field enhancement boundary."""


# --------------------------------------------------------------------------- #
# Pydantic schema（模型输出契约；extra=forbid，confidence ∈ [0, 1]）
# --------------------------------------------------------------------------- #


class MetadataCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    value: str
    confidence: float = Field(ge=0, le=1)
    reason: str


class RecordEnhancement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confidence: float = Field(ge=0, le=1)
    reason: str
    parent_topic: str | None = None
    topics: list[dict[str, Any]] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    ai_keywords: list[str] = Field(default_factory=list)
    abstract: str | None = None
    year: int | None = Field(default=None, ge=1500, le=2100)
    metadata_candidates: list[MetadataCandidate] = Field(default_factory=list)
    importance: int | None = Field(default=None, ge=1, le=5)
    importance_reason: str | None = None


class EnhancementBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    records: list[RecordEnhancement]


class ClusterDescription(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    label: str
    description: str


class ClusterDescriptionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    descriptions: list[ClusterDescription]


# --------------------------------------------------------------------------- #
# 配置（patch 语义：文件存在逐键覆盖默认，未知键忽略）
# --------------------------------------------------------------------------- #

DEFAULT_AI_ENHANCE_CONFIG: dict[str, Any] = {
    "model": None,
    "base_url": None,
    "batch_size": 10,
    "max_records": None,
    "thresholds": {
        "topics": 0.8,
        "tags": 0.8,
        "keywords": 0.7,
        "abstract": 0.6,
        "year": 0.9,
        "importance": 0.7,
        "metadata": 0.6,
    },
    "cluster_descriptions": {
        "enabled": True,
        "batch_size": 10,
    },
    "apply_topics_to_management": True,
    # DeepSeek 推理模型默认开 thinking：会烧光 max_tokens 在 reasoning 上、
    # 返回空 JSON。默认 disabled + low 保证结构化 JSON 快速返回。
    "thinking": {
        "mode": "disabled",
        "effort": "low",
    },
    # 失败批重试：限流(429)/连接/超时/解析失败会按指数退避重试整个批
    "retry": {
        "max_attempts": 3,          # 每批最多尝试次数（含首次）
        "backoff_seconds": 2.0,     # 退避基数（指数 2^n 倍）
        "max_backoff_seconds": 30.0,  # 退避上限
    },
}

_THRESHOLD_KEYS = {
    "topics",
    "tags",
    "keywords",
    "abstract",
    "year",
    "importance",
    "metadata",
}


def load_ai_enhance_config(path: str | Path = "config/ai_enhance.yaml") -> dict[str, Any]:
    """读取 config/ai_enhance.yaml，patch 语义覆盖默认；文件缺失 → 默认。"""
    config = deepcopy(DEFAULT_AI_ENHANCE_CONFIG)
    source = Path(path)
    if not source.exists():
        return config
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return config
    for key in ("model", "base_url"):
        if isinstance(data.get(key), str) and data[key]:
            config[key] = data[key]
    if isinstance(data.get("batch_size"), int):
        config["batch_size"] = max(1, data["batch_size"])
    if isinstance(data.get("max_records"), int):
        config["max_records"] = max(0, data["max_records"])
    if isinstance(data.get("thresholds"), dict):
        merged = dict(config["thresholds"])
        for name, value in data["thresholds"].items():
            if name in _THRESHOLD_KEYS and isinstance(value, (int, float)) and not isinstance(value, bool):
                merged[name] = float(value)
        config["thresholds"] = merged
    cd = data.get("cluster_descriptions")
    if isinstance(cd, dict):
        merged_cd = dict(config["cluster_descriptions"])
        if isinstance(cd.get("enabled"), bool):
            merged_cd["enabled"] = cd["enabled"]
        if isinstance(cd.get("batch_size"), int):
            merged_cd["batch_size"] = max(1, cd["batch_size"])
        config["cluster_descriptions"] = merged_cd
    if isinstance(data.get("apply_topics_to_management"), bool):
        config["apply_topics_to_management"] = data["apply_topics_to_management"]
    thinking = data.get("thinking")
    if isinstance(thinking, dict):
        merged_thinking = dict(config["thinking"])
        if thinking.get("mode") in ("disabled", "enabled"):
            merged_thinking["mode"] = thinking["mode"]
        if thinking.get("effort") in ("low", "high", "max"):
            merged_thinking["effort"] = thinking["effort"]
        config["thinking"] = merged_thinking
    retry = data.get("retry")
    if isinstance(retry, dict):
        merged_retry = dict(config["retry"])
        if isinstance(retry.get("max_attempts"), int) and not isinstance(retry.get("max_attempts"), bool):
            merged_retry["max_attempts"] = max(1, retry["max_attempts"])
        for key in ("backoff_seconds", "max_backoff_seconds"):
            value = retry.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                merged_retry[key] = max(0.0, float(value))
        config["retry"] = merged_retry
    return config


# --------------------------------------------------------------------------- #
# 结果容器（可落盘缓存，reuse 零 API）
# --------------------------------------------------------------------------- #


@dataclass
class AiEnhancementResult:
    items: dict[str, RecordEnhancement]
    order: list[str]
    cluster_descriptions: dict[tuple[str, str], str] = field(default_factory=dict)
    usage: list[dict[str, Any]] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": AI_ENHANCE_VERSION,
            "items": {
                record_id: item.model_dump()
                for record_id, item in self.items.items()
            },
            "order": list(self.order),
            "cluster_descriptions": [
                {"topic": topic, "label": label, "description": description}
                for (topic, label), description in self.cluster_descriptions.items()
            ],
            "usage": self.usage,
            "errors": self.errors,
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "AiEnhancementResult":
        if not isinstance(data, dict):
            raise AiEnhanceError("AI 增强缓存不是合法 JSON 对象。")
        if data.get("version") != AI_ENHANCE_VERSION:
            raise AiEnhanceError(
                f"AI 增强缓存版本不匹配（{data.get('version')} != {AI_ENHANCE_VERSION}）。"
            )
        items: dict[str, RecordEnhancement] = {}
        for record_id, raw in (data.get("items") or {}).items():
            items[str(record_id)] = RecordEnhancement.model_validate(raw)
        cluster_descriptions: dict[tuple[str, str], str] = {}
        for entry in data.get("cluster_descriptions") or []:
            if isinstance(entry, dict) and entry.get("topic") and entry.get("label"):
                cluster_descriptions[
                    (str(entry["topic"]), str(entry["label"]))
                ] = str(entry.get("description") or "")
        return cls(
            items=items,
            order=[str(record_id) for record_id in data.get("order", [])],
            cluster_descriptions=cluster_descriptions,
            usage=list(data.get("usage", [])),
            errors=list(data.get("errors", [])),
            meta=dict(data.get("meta", {})),
        )

    def summary_counts(self, records: list[NormalizedRecord]) -> dict[str, Any]:
        ids = {record.id for record in records}
        applied = [item for record_id, item in self.items.items() if record_id in ids]
        return {
            "records": len(applied),
            "with_abstract": sum(1 for item in applied if item.abstract),
            "with_year": sum(1 for item in applied if item.year is not None),
            "with_importance": sum(
                1 for item in applied if item.importance is not None
            ),
            "topics_total": sum(len(item.topics) for item in applied),
            "tags_total": sum(len(item.tags) for item in applied),
            "keywords_total": sum(len(item.ai_keywords) for item in applied),
            "metadata_candidates": sum(
                len(item.metadata_candidates) for item in applied
            ),
            "cluster_descriptions": len(self.cluster_descriptions),
            "usage_calls": len(self.usage),
            "errors": len(self.errors),
        }


# --------------------------------------------------------------------------- #
# 运行（分批调用 + 聚类描述 pass）
# --------------------------------------------------------------------------- #


def _build_client() -> Any:
    load_dotenv(Path.cwd() / ".env", override=False)
    api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise AiEnhanceError(
            "缺少 DEEPSEEK_API_KEY / OPENAI_API_KEY。请复制 .env.example 为 .env 并填入密钥。"
        )
    from openai import OpenAI

    # trust_env=False：忽略 macOS 系统代理（httpx 默认 trust_env=True 会读 scutil
    # 系统代理 127.0.0.1:7892，对 python TLS 握手失败）；DeepSeek 直连即可。
    import httpx

    return OpenAI(
        api_key=api_key,
        base_url=os.environ.get("OPENAI_BASE_URL") or DEFAULT_OPENAI_BASE_URL,
        http_client=httpx.Client(trust_env=False),
    )


def _resolve_model(config: dict[str, Any]) -> str:
    model = config.get("model")
    if isinstance(model, str) and model:
        return model
    return os.environ.get("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL


def _resolve_base_url(config: dict[str, Any]) -> str:
    base_url = config.get("base_url")
    if isinstance(base_url, str) and base_url:
        return base_url
    return os.environ.get("OPENAI_BASE_URL") or DEFAULT_OPENAI_BASE_URL


def run_ai_enhance(
    records: list[NormalizedRecord],
    config: dict[str, Any] | None = None,
    *,
    client: OpenAICompatibleClient | None = None,
    keywords_config: dict[str, Any] | None = None,
) -> AiEnhancementResult:
    cfg = deepcopy(DEFAULT_AI_ENHANCE_CONFIG) if config is None else config
    if client is None:
        client = _build_client()
    model = _resolve_model(cfg)

    batch_size = int(cfg.get("batch_size") or 10)
    max_records = cfg.get("max_records")
    selected = records if max_records is None else records[: int(max_records)]

    items: dict[str, RecordEnhancement] = {}
    order: list[str] = []
    usage: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for start in range(0, len(selected), batch_size):
        batch = selected[start : start + batch_size]
        batch_items, batch_usage, batch_errors = _call_batch_with_retry(
            client, batch, cfg, model
        )
        for record, item in zip(batch, batch_items):
            if item is not None:
                items[record.id] = item
                order.append(record.id)
        usage.extend(batch_usage)
        errors.extend(batch_errors)

    cluster_descriptions: dict[tuple[str, str], str] = {}
    cd_config = cfg.get("cluster_descriptions") or {}
    if cd_config.get("enabled", True):
        descriptions, cd_usage, cd_errors = _call_cluster_descriptions(
            client, records, cfg, keywords_config, model
        )
        cluster_descriptions = descriptions
        usage.extend(cd_usage)
        errors.extend(cd_errors)

    return AiEnhancementResult(
        items=items,
        order=order,
        cluster_descriptions=cluster_descriptions,
        usage=usage,
        errors=errors,
        meta={
            "model": model,
            "base_url": _resolve_base_url(cfg),
            "mode": "run",
            "version": AI_ENHANCE_VERSION,
        },
    )


def _thinking_params(config: dict[str, Any]) -> dict[str, Any]:
    """DeepSeek 推理模型默认开 thinking，会把 max_tokens 全烧在 reasoning 上、
    返回空 JSON。默认禁用 thinking + low effort，让结构化 JSON 直接返回。"""
    thinking = config.get("thinking") or {}
    if thinking.get("mode") == "enabled":
        return {"reasoning_effort": thinking.get("effort") or "high"}
    return {
        "reasoning_effort": "low",
        "extra_body": {"thinking": {"type": "disabled"}},
    }


def _call_batch(
    client: OpenAICompatibleClient,
    batch: list[NormalizedRecord],
    config: dict[str, Any],
    model: str,
) -> tuple[list[RecordEnhancement | None], list[dict[str, Any]], list[dict[str, Any]]]:
    # DeepSeek 推理模型会先消耗 reasoning tokens；给足余量避免 JSON 答案被 max_tokens 截断
    max_tokens = min(8000, 4000 + len(batch) * 1500)
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _batch_system_prompt()},
                {"role": "user", "content": _batch_user_prompt(batch)},
            ],
            response_format={"type": "json_object"},
            max_tokens=max_tokens,
            **_thinking_params(config),
        )
    except Exception as exc:  # noqa: BLE001 - API 层异常（限流/连接/超时）转为可重试批级错误
        return (
            [None] * len(batch),
            [],
            [{"record_ids": [r.id for r in batch], "error": _api_error_label(exc)}],
        )
    usage_log = _usage_log(response, model)
    choices = getattr(response, "choices", None)
    content = choices[0].message.content if choices else None
    if not content:
        return (
            [None] * len(batch),
            [usage_log],
            [{"record_ids": [r.id for r in batch], "error": "empty_response"}],
        )
    try:
        payload = json.loads(content)
    except ValueError as exc:
        return _salvage_batch(batch, content, usage_log, f"invalid_json:{type(exc).__name__}")
    try:
        parsed = EnhancementBatch.model_validate(payload)
    except ValidationError as exc:
        return _salvage_batch(batch, content, usage_log, f"schema_error:{type(exc).__name__}")
    entries = list(parsed.records)
    if len(entries) != len(batch):
        return _salvage_batch(batch, content, usage_log, "batch_length_mismatch")
    return entries, [usage_log], []


def _api_error_label(exc: BaseException) -> str:
    name = type(exc).__name__
    status = getattr(exc, "status_code", None)
    suffix = f":{status}" if status is not None else ""
    return f"api_error:{name}{suffix}"


def _call_batch_with_retry(
    client: OpenAICompatibleClient,
    batch: list[NormalizedRecord],
    config: dict[str, Any],
    model: str,
) -> tuple[list[RecordEnhancement | None], list[dict[str, Any]], list[dict[str, Any]]]:
    """对单个批按 retry 配置指数退避重试；usage 累计所有尝试的消耗，只记最终错误。"""
    retry_cfg = config.get("retry") or {}
    max_attempts = max(1, int(retry_cfg.get("max_attempts") or 1))
    base = float(retry_cfg.get("backoff_seconds") or 0.0)
    cap = float(retry_cfg.get("max_backoff_seconds") or 30.0)

    usage_log: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    items: list[RecordEnhancement | None] = [None] * len(batch)
    for attempt in range(max_attempts):
        items, attempt_usage, attempt_errors = _call_batch(client, batch, config, model)
        usage_log.extend(attempt_usage)
        if not attempt_errors:
            return items, usage_log, []
        errors = attempt_errors
        if attempt < max_attempts - 1:
            delay = min(cap, base * (2 ** attempt))
            if delay > 0:
                # 加抖动（0.5–1.5×），避免多个失败批同时重试互相触发限流
                time.sleep(delay * (0.5 + random.random()))
    return items, usage_log, errors


def _salvage_batch(
    batch: list[NormalizedRecord],
    content: str,
    usage_log: dict[str, Any],
    reason: str,
) -> tuple[list[RecordEnhancement | None], list[dict[str, Any]], list[dict[str, Any]]]:
    """整批校验失败时按记录回退：坏记录进 errors，不丢整批。"""
    try:
        payload = json.loads(content)
        entries = payload.get("records") if isinstance(payload, dict) else payload
        if not isinstance(entries, list) or len(entries) != len(batch):
            raise ValueError("cannot salvage")
        items: list[RecordEnhancement | None] = []
        errors: list[dict[str, Any]] = []
        for record, entry in zip(batch, entries):
            try:
                items.append(RecordEnhancement.model_validate(entry))
            except ValidationError as exc:
                items.append(None)
                first_line = str(exc).splitlines()[0] if str(exc) else "schema_error"
                errors.append({"record_id": record.id, "error": first_line})
        if any(items):
            return items, [usage_log], errors
    except (ValueError, TypeError, json.JSONDecodeError):
        pass
    return (
        [None] * len(batch),
        [],
        [{"record_ids": [r.id for r in batch], "error": reason}],
    )


def _call_cluster_descriptions(
    client: OpenAICompatibleClient,
    records: list[NormalizedRecord],
    config: dict[str, Any],
    keywords_config: dict[str, Any] | None,
    model: str,
) -> tuple[dict[tuple[str, str], str], list[dict[str, Any]], list[dict[str, Any]]]:
    kw_config = keywords_config or {
        "lexicon": dict(DEFAULT_KEYWORD_LEXICON),
        **DEFAULT_KEYWORD_PARAMS,
    }
    clusters = preview_keyword_clusters(records, kw_config)
    entries = [
        (topic, label)
        for topic, labels in clusters.items()
        for label in labels
    ]
    if not entries:
        return {}, [], []
    cd_config = config.get("cluster_descriptions") or {}
    batch_size = int(cd_config.get("batch_size") or 10)
    retry_cfg = config.get("retry") or {}
    max_attempts = max(1, int(retry_cfg.get("max_attempts") or 1))
    base = float(retry_cfg.get("backoff_seconds") or 0.0)
    cap = float(retry_cfg.get("max_backoff_seconds") or 30.0)
    descriptions: dict[tuple[str, str], str] = {}
    usage: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for start in range(0, len(entries), batch_size):
        chunk = entries[start : start + batch_size]
        last_error: dict[str, Any] | None = None
        for attempt in range(max_attempts):
            chunk_desc, chunk_usage, chunk_error = _call_cluster_chunk(client, chunk, config, model)
            usage.extend(chunk_usage)
            if chunk_error is None:
                descriptions.update(chunk_desc)
                last_error = None
                break
            last_error = chunk_error
            if attempt < max_attempts - 1:
                delay = min(cap, base * (2 ** attempt))
                if delay > 0:
                    time.sleep(delay * (0.5 + random.random()))
        if last_error is not None:
            errors.append(last_error)
    return descriptions, usage, errors


def _call_cluster_chunk(
    client: OpenAICompatibleClient,
    chunk: list[tuple[str, str]],
    config: dict[str, Any],
    model: str,
) -> tuple[dict[tuple[str, str], str], list[dict[str, Any]], dict[str, Any] | None]:
    """调用单块聚类描述；成功 error=None，失败返回错误 dict。"""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _cluster_system_prompt()},
                {"role": "user", "content": _cluster_user_prompt(chunk)},
            ],
            response_format={"type": "json_object"},
            max_tokens=2000,
            **_thinking_params(config),
        )
    except Exception as exc:  # noqa: BLE001 - 限流/连接/超时转错误，由上层重试
        return {}, [], {
            "phase": "cluster_descriptions",
            "cluster_keys": [f"{topic}|{label}" for topic, label in chunk],
            "error": _api_error_label(exc),
        }
    usage_log = _usage_log(response, model)
    choices = getattr(response, "choices", None)
    content = choices[0].message.content if choices else None
    if not content:
        return {}, [usage_log], {
            "phase": "cluster_descriptions",
            "cluster_keys": [f"{topic}|{label}" for topic, label in chunk],
            "error": "empty_response",
        }
    try:
        payload = json.loads(content)
        parsed = ClusterDescriptionBatch.model_validate(payload)
        return (
            {(item.topic, item.label): item.description for item in parsed.descriptions},
            [usage_log],
            None,
        )
    except (ValueError, ValidationError, json.JSONDecodeError) as exc:
        return {}, [usage_log], {
            "phase": "cluster_descriptions",
            "cluster_keys": [f"{topic}|{label}" for topic, label in chunk],
            "error": f"schema_error:{type(exc).__name__}",
        }


def _usage_log(response: Any, model: str) -> dict[str, Any]:
    data: dict[str, Any] = {"model": model}
    response_id = getattr(response, "id", None)
    if response_id:
        data["response_id"] = str(response_id)
    usage = getattr(response, "usage", None)
    if usage is not None:
        if hasattr(usage, "model_dump"):
            data.update(usage.model_dump(exclude_none=True))
        elif isinstance(usage, dict):
            data.update(usage)
    return data


# --------------------------------------------------------------------------- #
# Prompt 构造
# --------------------------------------------------------------------------- #

_BATCH_SCHEMA = json.dumps(
    EnhancementBatch.model_json_schema(),
    ensure_ascii=False,
)


def _batch_system_prompt() -> str:
    return (
        "你是严谨的科研文献元数据助手。输入是一批 Zotero 条目（含标题、作者、年份与摘要等元数据）。"
        "为每条输出一个符合用户给定结构的 JSON 对象。"
        "规则：只补缺、不覆盖已有事实；无法从标题/摘要/元数据确认的内容不要编造；"
        "每条还需输出 parent_topic：一个粗粒度主主题，能跨多篇论文、稳定的大类"
        "（如 LLM、Reinforcement Learning、Robotics、Mathematics、Statistics、"
        "Optimization、Vision、Systems、Drug Discovery 等）；尽量从少量稳定选项中选择，"
        "避免每篇造新词，无法确认则留 null。topics 给细粒度细分主题（如 LLM reasoning、RLHF、KV cache）。"
        "年份 year 必须是真实可推断的出版年份，无法确认则留 null；"
        "importance 取 1–5（1 最不重要，5 最重要），reason 说明依据；"
        "metadata_candidates 只给缺失且可从现有元数据可靠推导的字段（如缺失 DOI、作者、期刊）。"
    )


def _batch_user_prompt(batch: list[NormalizedRecord]) -> str:
    parts: list[str] = []
    for index, record in enumerate(batch):
        fact = record.fact
        creators = fact.get("creators", [])
        authors = "; ".join(
            " ".join(
                part
                for part in (
                    str(creator.get("given") or ""),
                    str(creator.get("family") or ""),
                )
                if part
            )
            for creator in creators
            if isinstance(creator, dict)
        )
        parts.append(
            "\n".join(
                [
                    f"## record[{index}]",
                    f"title: {fact.get('title') or 'missing'}",
                    f"year: {fact.get('year') or 'missing'}",
                    f"authors: {authors or 'missing'}",
                    f"publication_title: {fact.get('publication_title') or 'missing'}",
                    f"doi: {fact.get('doi') or 'missing'}",
                    f"abstract_note: {fact.get('abstract_note') or 'missing'}",
                ]
            )
        )
    return (
        "请严格按下面的 JSON schema 输出 {\"records\": [...]}，数组顺序必须与 record[N] 一一对应：\n"
        + _BATCH_SCHEMA
        + "\n\n输入记录：\n\n"
        + "\n\n".join(parts)
    )


def _cluster_system_prompt() -> str:
    return (
        "你是科研文献整理助手。给定一组关键词子核（每个子核属于某个主题，下挂若干篇论文标题），"
        "为每个子核写一句 20–40 字的中文描述，说明该子核的研究焦点。"
        "只依据给出的标题概括，不要编造。输出符合用户给定结构的 JSON 对象。"
    )


def _cluster_user_prompt(entries: list[tuple[str, str]]) -> str:
    parts = [
        f"{index}. topic={topic} | label={label}"
        for index, (topic, label) in enumerate(entries)
    ]
    schema = json.dumps(ClusterDescriptionBatch.model_json_schema(), ensure_ascii=False)
    return (
        "请为每个子核输出描述。JSON schema：\n"
        + schema
        + "\n\n子核列表：\n"
        + "\n".join(parts)
    )


# --------------------------------------------------------------------------- #
# 应用（置信度门禁写 management / ai_suggestions / fact.year，不覆盖已有事实）
# --------------------------------------------------------------------------- #


def apply_ai_enhance(
    records: list[NormalizedRecord],
    result: AiEnhancementResult,
    config: dict[str, Any] | None = None,
) -> None:
    cfg = deepcopy(DEFAULT_AI_ENHANCE_CONFIG) if config is None else config
    thresholds = cfg.get("thresholds") or {}
    apply_topics = bool(cfg.get("apply_topics_to_management", True))
    model = result.meta.get("model") if isinstance(result.meta, dict) else None
    for record in records:
        item = result.items.get(record.id)
        if item is None:
            continue
        _apply_parent_topic(record, item, thresholds, apply_topics)
        _apply_topics(record, item, thresholds, apply_topics)
        _apply_tags(record, item, thresholds)
        _apply_ai_keywords(record, item, thresholds)
        _apply_abstract(record, item, thresholds, model)
        _apply_year(record, item, thresholds)
        _apply_metadata(record, item, thresholds)
        _apply_importance(record, item, thresholds)


def _suggest(
    record: NormalizedRecord,
    kind: str,
    value: Any,
    confidence: float,
    reason: str | None,
) -> None:
    record.ai_suggestions.append(
        {
            "kind": kind,
            "source": AI_SOURCE,
            "value": value,
            "confidence": round(float(confidence), 3),
            "reason": reason or "",
        }
    )


def _append_sourced(record: NormalizedRecord, key: str, name: str) -> bool:
    entries = record.management.setdefault(key, [])
    for entry in entries:
        existing = str(entry.get("name") or "") if isinstance(entry, dict) else str(entry or "")
        if existing.casefold() == name.casefold():
            return False
    entries.append({"name": name, "source": AI_MANAGEMENT_SOURCE})
    return True


def _apply_topics(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
    apply_topics: bool,
) -> None:
    threshold = float(thresholds.get("topics", 0.8))
    for topic in item.topics:
        if not isinstance(topic, dict):
            continue
        # 模型可能输出 name / label / topic 键；全部兼容（实际缓存三种键都出现过）
        name = str(topic.get("name") or topic.get("label") or topic.get("topic") or "").strip()
        if not name:
            continue
        confidence = float(topic.get("confidence", item.confidence))
        reason = str(topic.get("reason") or item.reason or "")
        if not apply_topics:
            _suggest(record, "topic_suggestion", name, confidence, reason)
        elif confidence >= threshold:
            _append_sourced(record, "topics", name)
        else:
            _suggest(record, "topic_suggestion", name, confidence, reason)


def _apply_parent_topic(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
    apply_topics: bool,
) -> None:
    name = str(item.parent_topic or "").strip()
    if not name:
        return
    threshold = float(thresholds.get("topics", 0.8))
    confidence = item.confidence
    reason = str(item.reason or "")
    if not apply_topics:
        _suggest(record, "parent_topic_suggestion", name, confidence, reason)
    elif confidence >= threshold:
        _append_sourced(record, "parent_topics", name)
    else:
        _suggest(record, "parent_topic_suggestion", name, confidence, reason)


def _apply_tags(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
) -> None:
    threshold = float(thresholds.get("tags", 0.8))
    for raw in item.tags:
        name = str(raw).strip()
        if not name:
            continue
        if item.confidence >= threshold:
            _append_sourced(record, "tags", name)
        else:
            _suggest(record, "tag_suggestion", name, item.confidence, item.reason)


def _apply_ai_keywords(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
) -> None:
    threshold = float(thresholds.get("keywords", 0.7))
    existing = [str(keyword) for keyword in record.management.get("ai_keywords", [])]
    for raw in item.ai_keywords:
        name = str(raw).strip()
        if not name or name in existing:
            continue
        if item.confidence >= threshold:
            existing.append(name)
        else:
            _suggest(record, "keyword_suggestion", name, item.confidence, item.reason)
    record.management["ai_keywords"] = existing


def _apply_abstract(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
    model: str | None,
) -> None:
    if not item.abstract or not item.abstract.strip():
        return
    if record.fact.get("abstract_note"):
        return
    threshold = float(thresholds.get("abstract", 0.6))
    if item.confidence >= threshold:
        record.management["ai_abstract"] = {
            "text": item.abstract.strip(),
            "confidence": round(float(item.confidence), 3),
            "model": model or "",
        }
    else:
        _suggest(record, "abstract_suggestion", item.abstract, item.confidence, item.reason)


def _apply_year(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
) -> None:
    if item.year is None:
        return
    if record.fact.get("year") is not None:
        return
    threshold = float(thresholds.get("year", 0.9))
    if item.confidence < threshold:
        _suggest(record, "year_suggestion", item.year, item.confidence, item.reason)
        return
    record.fact["year"] = item.year
    record.field_sources["year"] = AI_SOURCE
    record.decisions.append(
        Decision(
            kind="fact_enhancement",
            value={"field": "year", "value": item.year},
            source=AI_SOURCE,
            reason=item.reason or "",
        )
    )


def _apply_metadata(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
) -> None:
    # 元数据候选永远不写 fact，一律进 ai_suggestions。
    threshold = float(thresholds.get("metadata", 0.6))
    for candidate in item.metadata_candidates:
        _suggest(
            record,
            "metadata_suggestion",
            {
                "field": candidate.field,
                "value": candidate.value,
                "meets_threshold": candidate.confidence >= threshold,
            },
            candidate.confidence,
            candidate.reason,
        )


def _apply_importance(
    record: NormalizedRecord,
    item: RecordEnhancement,
    thresholds: dict[str, Any],
) -> None:
    if item.importance is None:
        return
    threshold = float(thresholds.get("importance", 0.7))
    if item.confidence >= threshold:
        record.management["importance"] = item.importance
        if item.importance_reason:
            record.management["importance_reason"] = item.importance_reason
    else:
        _suggest(
            record,
            "importance_suggestion",
            item.importance,
            item.confidence,
            item.reason,
        )
