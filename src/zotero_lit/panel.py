from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any

import yaml
from flask import Flask, jsonify, request

from .ai_enhance import (
    AiEnhanceError,
    AiEnhancementResult,
    _THRESHOLD_KEYS,
    apply_ai_enhance,
    load_ai_enhance_config,
    run_ai_enhance,
)
from .build import build
from .classifier import load_topic_map
from .enhancer import DEFAULT_ENHANCE_CONFIG, load_enhance_config
from .obsidian.exporter import (
    DEFAULT_KEYWORD_LEXICON,
    KEYWORD_CONFIG_KEYS,
    load_keywords_config,
    parse_keywords_lexicon,
    preview_keyword_clusters,
)
from .obsidian.sync import sync_obsidian_vault
from .obsidian_sync import load_normalized_records
from .panel_html import render_panel_html


CONFIG_FILENAMES = {
    "keywords": "keywords.yaml",
    "enhance": "enhance.yaml",
    "topic_map": "topic_map.yaml",
    "ai_enhance": "ai_enhance.yaml",
}

RULE_LABELS: dict[str, str] = {
    "derive_doi_from_url": "从 DOI URL 派生 DOI",
    "suggest_url_from_doi": "从 DOI 建议 URL",
    "check_doi_url_consistency": "检查 DOI 与 URL 一致性",
    "normalize_issn_field": "规范化 ISSN 字段",
    "check_issn": "校验 ISSN",
    "check_date_year_consistency": "检查 date 与 year 一致性",
    "record_string_preservation": "保留卷/期/页字符串",
    "extract_arxiv_from_url": "从 URL/DOI 提取 arXiv 号",
    "check_duplicate_dois": "检查重复 DOI",
}


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def _dump_topic_map(data: dict[str, Any]) -> str:
    """按 loader._parse_simple_yaml 的迷你格式写出(列表项缩进两格)。

    PyYAML 默认块式会把列表 dash 放在列 0,而 topic_map 由迷你解析器读取,
    必须写成 `key:` 下 `  - "item"` 的格式(与现有 config/topic_map.yaml 一致)。
    """
    lines: list[str] = []
    for topic in sorted(data, key=str.casefold):
        lines.append(f"{topic}:")
        collections = data[topic]
        if not isinstance(collections, list) or not collections:
            continue
        for collection in collections:
            value = str(collection).replace('"', '\\"')
            lines.append(f'  - "{value}"')
    return "\n".join(lines) + "\n"


def _lexicon_to_file_format(
    lexicon: dict[str, list[tuple[str, list[str]]]],
) -> dict[str, list[dict[str, Any]]]:
    return {
        topic: [{"label": label, "phrases": phrases} for label, phrases in entries]
        for topic, entries in lexicon.items()
    }


class PanelApp:
    def __init__(
        self,
        *,
        config_dir: str | Path = "config",
        records: str | Path = "dist_vault_demo/records.normalized.json",
        csv: str | Path = "",
        vault: str | Path = "",
        out_dir: str | Path = "dist_real",
        ai_client: Any | None = None,
        library_id: str | int = "0",
        library_type: str = "user",
        collection: str | None = None,
        limit: int | None = None,
    ) -> None:
        self.config_dir = Path(config_dir)
        self.records_path = Path(records)
        self.csv_path = Path(csv) if str(csv) else None
        self.vault_path = Path(vault) if str(vault) else None
        self.out_dir = Path(out_dir)
        self.ai_client = ai_client
        self.local_params = {
            "library_id": library_id,
            "library_type": library_type,
            "collection": collection,
            "limit": limit,
        }
        self.app = Flask(__name__)
        self._register_routes()

    # ---- helpers -----------------------------------------------------

    def _config_path(self, kind: str) -> Path:
        return self.config_dir / CONFIG_FILENAMES[kind]

    def _effective_config(self, kind: str) -> dict[str, Any]:
        path = self._config_path(kind)
        if kind == "keywords":
            effective = load_keywords_config(path)
            effective["lexicon"] = _lexicon_to_file_format(effective["lexicon"])
            return effective
        if kind == "enhance":
            return load_enhance_config(path)
        if kind == "ai_enhance":
            return load_ai_enhance_config(path)
        return load_topic_map(path)

    def _write_config(self, kind: str, payload: Any) -> None:
        if kind == "keywords":
            self._validate_keywords(payload)
        elif kind == "enhance":
            payload = self._validate_enhance(payload)
        elif kind == "ai_enhance":
            payload = self._validate_ai_enhance(payload)
        elif kind == "topic_map":
            self._validate_topic_map(payload)
        else:
            raise ValueError(f"unknown config kind: {kind}")
        content = _dump_topic_map(payload) if kind == "topic_map" else _dump_yaml(payload)
        _atomic_write(self._config_path(kind), content)

    @staticmethod
    def _validate_keywords(payload: Any) -> None:
        if not isinstance(payload, dict) or not isinstance(payload.get("lexicon"), dict):
            raise ValueError("keywords config must be {'lexicon': {...}}")
        if parse_keywords_lexicon(payload["lexicon"]) is None:
            raise ValueError("lexicon 结构不合法：每个主题需为 [{label, phrases}] 列表")
        for key in KEYWORD_CONFIG_KEYS:
            value = payload.get(key)
            if value is not None and not isinstance(value, int):
                raise ValueError(f"{key} 必须是整数")

    @staticmethod
    def _validate_enhance(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict) or not isinstance(payload.get("rules"), dict):
            raise ValueError("enhance config must be {'rules': {...}}")
        rules: dict[str, Any] = {}
        for name, rule in payload["rules"].items():
            if name not in DEFAULT_ENHANCE_CONFIG["rules"]:
                continue
            if not isinstance(rule, dict) or not isinstance(rule.get("enabled"), bool):
                raise ValueError(f"规则 {name} 需为 {{enabled: bool}}")
            normalized: dict[str, Any] = {"enabled": rule["enabled"]}
            if name == "check_duplicate_dois" and isinstance(rule.get("min_group"), int):
                normalized["min_group"] = max(2, rule["min_group"])
            if name == "record_string_preservation" and isinstance(rule.get("fields"), list):
                normalized["fields"] = [
                    str(field) for field in rule["fields"] if isinstance(field, str)
                ]
            rules[name] = normalized
        if not rules:
            raise ValueError("enhance rules 为空")
        return {"rules": rules}

    @staticmethod
    def _validate_topic_map(payload: Any) -> None:
        if not isinstance(payload, dict):
            raise ValueError("topic_map 必须是一个映射 topic -> [collection]")
        for topic, collections in payload.items():
            if not isinstance(collections, list) or not all(
                isinstance(item, str) for item in collections
            ):
                raise ValueError(f"主题 {topic} 的集合列表不合法")

    @staticmethod
    def _validate_ai_enhance(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("ai_enhance config 必须是一个对象")
        normalized: dict[str, Any] = {}
        for key in ("model", "base_url"):
            if key in payload:
                if not isinstance(payload[key], str) or not payload[key]:
                    raise ValueError(f"{key} 必须是非空字符串")
                normalized[key] = payload[key]
        if "batch_size" in payload:
            if not isinstance(payload["batch_size"], int) or payload["batch_size"] < 1:
                raise ValueError("batch_size 必须是不小于 1 的整数")
            normalized["batch_size"] = payload["batch_size"]
        if "max_records" in payload:
            if not isinstance(payload["max_records"], int) or payload["max_records"] < 0:
                raise ValueError("max_records 必须是非负整数")
            normalized["max_records"] = payload["max_records"]
        if "thresholds" in payload:
            if not isinstance(payload["thresholds"], dict):
                raise ValueError("thresholds 必须是一个对象")
            thresholds: dict[str, Any] = {}
            for name, value in payload["thresholds"].items():
                if name not in _THRESHOLD_KEYS:
                    continue
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(f"thresholds.{name} 必须是 0–1 的数值")
                value = float(value)
                if not (0 <= value <= 1):
                    raise ValueError(f"thresholds.{name} 必须在 0–1 之间")
                thresholds[name] = value
            normalized["thresholds"] = thresholds
        if "cluster_descriptions" in payload:
            cd = payload["cluster_descriptions"]
            if not isinstance(cd, dict):
                raise ValueError("cluster_descriptions 必须是一个对象")
            cd_normalized: dict[str, Any] = {}
            if "enabled" in cd:
                if not isinstance(cd["enabled"], bool):
                    raise ValueError("cluster_descriptions.enabled 必须是布尔值")
                cd_normalized["enabled"] = cd["enabled"]
            if "batch_size" in cd:
                if not isinstance(cd["batch_size"], int) or cd["batch_size"] < 1:
                    raise ValueError("cluster_descriptions.batch_size 必须是不小于 1 的整数")
                cd_normalized["batch_size"] = cd["batch_size"]
            normalized["cluster_descriptions"] = cd_normalized
        if "apply_topics_to_management" in payload:
            if not isinstance(payload["apply_topics_to_management"], bool):
                raise ValueError("apply_topics_to_management 必须是布尔值")
            normalized["apply_topics_to_management"] = payload["apply_topics_to_management"]
        if "thinking" in payload:
            thinking = payload["thinking"]
            if not isinstance(thinking, dict):
                raise ValueError("thinking 必须是一个对象")
            thinking_normalized: dict[str, Any] = {}
            if "mode" in thinking:
                if thinking["mode"] not in ("disabled", "enabled"):
                    raise ValueError("thinking.mode 必须是 disabled 或 enabled")
                thinking_normalized["mode"] = thinking["mode"]
            if "effort" in thinking:
                if thinking["effort"] not in ("low", "high", "max"):
                    raise ValueError("thinking.effort 必须是 low/high/max")
                thinking_normalized["effort"] = thinking["effort"]
            normalized["thinking"] = thinking_normalized
        if "retry" in payload:
            retry = payload["retry"]
            if not isinstance(retry, dict):
                raise ValueError("retry 必须是一个对象")
            retry_normalized: dict[str, Any] = {}
            if "max_attempts" in retry:
                if (
                    not isinstance(retry["max_attempts"], int)
                    or isinstance(retry["max_attempts"], bool)
                    or retry["max_attempts"] < 1
                ):
                    raise ValueError("retry.max_attempts 必须是不小于 1 的整数")
                retry_normalized["max_attempts"] = retry["max_attempts"]
            for key in ("backoff_seconds", "max_backoff_seconds"):
                value = retry.get(key)
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(f"retry.{key} 必须是非负数值")
                if value < 0:
                    raise ValueError(f"retry.{key} 必须是非负数值")
                retry_normalized[key] = float(value)
            normalized["retry"] = retry_normalized
        return normalized

    def _load_preview_records(self) -> list[Any]:
        if not self.records_path.exists():
            raise ValueError(f"records 文件不存在: {self.records_path}")
        return load_normalized_records(self.records_path)

    # ---- routes ------------------------------------------------------

    def _register_routes(self) -> None:
        app = self.app

        @app.get("/")
        def index() -> str:
            return render_panel_html()

        @app.get("/api/config")
        def get_config():
            return jsonify(
                {
                    "keywords": self._effective_config("keywords"),
                    "enhance": self._effective_config("enhance"),
                    "topic_map": self._effective_config("topic_map"),
                    "ai_enhance": self._effective_config("ai_enhance"),
                }
            )

        @app.put("/api/config/<kind>")
        def put_config(kind: str):
            if kind not in CONFIG_FILENAMES:
                return jsonify({"ok": False, "error": f"unknown config kind: {kind}"}), 400
            try:
                self._write_config(kind, request.get_json(force=True))
            except ValueError as exc:
                return jsonify({"ok": False, "error": str(exc)}), 400
            return jsonify({"ok": True, "kind": kind})

        @app.post("/api/preview/keywords")
        def preview_keywords():
            try:
                config = request.get_json(force=True)
                if not isinstance(config, dict) or not isinstance(config.get("lexicon"), dict):
                    raise ValueError("keywords config must be {'lexicon': {...}}")
                lexicon = parse_keywords_lexicon(config["lexicon"])
                if lexicon is None:
                    raise ValueError("lexicon 结构不合法")
                normalized = {"lexicon": lexicon}
                for key in KEYWORD_CONFIG_KEYS:
                    if isinstance(config.get(key), int):
                        normalized[key] = config[key]
                records = self._load_preview_records()
                clusters = preview_keyword_clusters(records, normalized)
                return jsonify({"ok": True, "clusters": clusters})
            except ValueError as exc:
                return jsonify({"ok": False, "error": str(exc)}), 400

        @app.post("/api/ai-enhance")
        def run_ai_enhance_route():
            try:
                payload = request.get_json(force=True) or {}
                records_path = payload.get("records") or self.records_path
                out_dir = Path(payload.get("out") or self.out_dir)
                mode = payload.get("mode") or "run"
                if mode not in ("run", "reuse"):
                    raise ValueError("mode 必须是 run 或 reuse")
                records = load_normalized_records(records_path)
                ai_config = load_ai_enhance_config(self.config_dir / "ai_enhance.yaml")
                keywords_config = load_keywords_config(self.config_dir / "keywords.yaml")
                if mode == "run":
                    result = run_ai_enhance(
                        records,
                        ai_config,
                        client=self.ai_client,
                        keywords_config=keywords_config,
                    )
                    _atomic_write(
                        out_dir / "ai_enhancement.json",
                        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n",
                    )
                else:
                    cache_path = out_dir / "ai_enhancement.json"
                    if not cache_path.exists():
                        raise ValueError(f"AI 增强缓存不存在: {cache_path}")
                    result = AiEnhancementResult.from_dict(
                        json.loads(cache_path.read_text(encoding="utf-8"))
                    )
                apply_ai_enhance(records, result, ai_config)
                _atomic_write(
                    out_dir / "records.normalized.json",
                    json.dumps(
                        [record.to_dict() for record in records],
                        ensure_ascii=False,
                        indent=2,
                    )
                    + "\n",
                )
                return jsonify(
                    {
                        "ok": True,
                        "mode": mode,
                        "counts": result.summary_counts(records),
                        "usage": result.usage,
                        "errors": result.errors,
                    }
                )
            except (AiEnhanceError, ValueError, FileNotFoundError) as exc:
                return jsonify({"ok": False, "error": str(exc)}), 400

        @app.post("/api/build")
        def run_build():
            try:
                payload = request.get_json(force=True) or {}
                source = payload.get("source") or "local"
                out_dir = payload.get("out") or self.out_dir
                config_dir = payload.get("config_dir") or self.config_dir
                if source == "local":
                    summary = build(None, out_dir, config_dir=config_dir, zotero_local=self.local_params)
                elif source == "csv":
                    csv_path = payload.get("csv") or self.csv_path
                    if not csv_path:
                        raise ValueError("缺少 CSV 输入路径")
                    summary = build(csv_path, out_dir, config_dir=config_dir)
                else:
                    raise ValueError("source 必须是 local 或 csv")
                self.out_dir = Path(out_dir)
                return jsonify({"ok": True, "summary": summary})
            except Exception as exc:  # noqa: BLE001 - surface any pipeline error to the panel
                return jsonify({"ok": False, "error": str(exc)}), 500

        @app.post("/api/sync")
        def run_sync():
            try:
                payload = request.get_json(force=True) or {}
                records_path = payload.get("records") or self.records_path
                vault = payload.get("vault") or self.vault_path
                if not vault:
                    raise ValueError("缺少 vault 路径")
                apply = bool(payload.get("apply"))
                records = load_normalized_records(records_path)
                plan = sync_obsidian_vault(records, vault, apply=apply)
                return jsonify(
                    {
                        "ok": True,
                        "plan": plan.to_dict(mode="apply" if apply else "dry-run"),
                    }
                )
            except ValueError as exc:
                return jsonify({"ok": False, "error": str(exc)}), 400

        @app.get("/api/summary")
        def get_summary():
            path = self.out_dir / "summary.json"
            if not path.exists():
                return jsonify(
                    {"ok": False, "error": f"summary 不存在: {path}"}
                ), 404
            return jsonify(
                {"ok": True, "out": str(self.out_dir), "summary": json.loads(path.read_text(encoding="utf-8"))}
            )

        @app.get("/api/defaults")
        def get_defaults():
            return jsonify(
                {
                    "rule_labels": RULE_LABELS,
                    "keyword_params": KEYWORD_CONFIG_KEYS,
                    "default_lexicon": _lexicon_to_file_format(DEFAULT_KEYWORD_LEXICON),
                }
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="zotero-lit 交互面板 (Flask)")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", default=8787, type=int, help="监听端口，默认 8787")
    parser.add_argument("--config-dir", default="config", help="配置文件目录，默认 config")
    parser.add_argument(
        "--records",
        default="dist_vault_demo/records.normalized.json",
        help="预览聚类所用的 records.normalized.json",
    )
    parser.add_argument("--csv", default="", help="build 默认输入 CSV（已封存到 archives/，仅 legacy CSV 构建用）")
    parser.add_argument("--vault", default="", help="sync 默认 Vault 目录")
    parser.add_argument("--out-dir", default="dist_real", help="build 默认输出目录")
    parser.add_argument("--library-id", default="0", help="Zotero Local API 默认 library id（默认 0）")
    parser.add_argument(
        "--library-type",
        choices=("user", "group"),
        default="user",
        help="Zotero Local API 默认 library type",
    )
    parser.add_argument("--collection", default=None, help="可选 Zotero collection key")
    parser.add_argument("--limit", type=int, default=None, help="可选 top-level items 上限")
    args = parser.parse_args(argv)

    panel = PanelApp(
        config_dir=args.config_dir,
        records=args.records,
        csv=args.csv,
        vault=args.vault,
        out_dir=args.out_dir,
        library_id=args.library_id,
        library_type=args.library_type,
        collection=args.collection,
        limit=args.limit,
    )
    print(f"zotero-lit panel: http://{args.host}:{args.port}  (config_dir={args.config_dir})")
    panel.app.run(host=args.host, port=args.port, debug=False, threaded=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
