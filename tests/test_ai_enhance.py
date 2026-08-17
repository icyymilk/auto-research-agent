from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from zotero_lit.ai_enhance import (
    DEFAULT_AI_ENHANCE_CONFIG,
    AI_ENHANCE_VERSION,
    AiEnhanceError,
    AiEnhancementResult,
    ClusterDescriptionBatch,
    EnhancementBatch,
    MetadataCandidate,
    RecordEnhancement,
    _build_client,
    _thinking_params,
    apply_ai_enhance,
    load_ai_enhance_config,
    run_ai_enhance,
)
from zotero_lit.model import NormalizedRecord


def _record(
    *,
    record_id: str,
    title: str,
    year: int | None = 2026,
    abstract: str | None = None,
    topics: tuple[str, ...] = ("llm",),
    existing_keywords: list[str] | None = None,
) -> NormalizedRecord:
    management: dict = {
        "topics": [{"name": topic, "source": "user"} for topic in topics],
        "collections": [],
        "tags": [],
        "attachments": [],
        "notes": None,
    }
    if existing_keywords:
        management["ai_keywords"] = list(existing_keywords)
    return NormalizedRecord(
        id=record_id,
        fact={
            "zotero_key": None,
            "title": title,
            "creators": [],
            "year": year,
            "abstract_note": abstract,
        },
        management=management,
        warnings=[],
        field_sources={},
        decisions=[],
        ai_suggestions=[],
        external_candidates=[],
    )


def _fake_usage():
    return SimpleNamespace(
        model_dump=lambda **_: {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
        }
    )


def _fake_response(payload: dict) -> SimpleNamespace:
    return SimpleNamespace(
        id="response-1",
        usage=_fake_usage(),
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(payload, ensure_ascii=False)
                )
            )
        ],
    )


class _FakeCompletions:
    def __init__(self, payloads: list[dict]):
        self.payloads = list(payloads)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _fake_response(self.payloads.pop(0))


def _fake_client(payloads: list[dict]):
    completions = _FakeCompletions(payloads)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def _batch_payload(entries: list[dict]) -> dict:
    return {"records": entries}


def _base_item(*, confidence: float = 0.9, reason: str = "r") -> dict:
    return {
        "confidence": confidence,
        "reason": reason,
        "topics": [],
        "tags": [],
        "ai_keywords": [],
        "abstract": None,
        "year": None,
        "metadata_candidates": [],
        "importance": None,
        "importance_reason": None,
    }


def _no_cluster_config() -> dict:
    cfg = {
        **DEFAULT_AI_ENHANCE_CONFIG,
        "cluster_descriptions": {"enabled": False, "batch_size": 10},
        "retry": {"max_attempts": 1, "backoff_seconds": 0, "max_backoff_seconds": 0},
    }
    return cfg


def _retry_config(max_attempts: int, backoff: float = 0.0) -> dict:
    return {**_no_cluster_config(), "retry": {"max_attempts": max_attempts, "backoff_seconds": backoff, "max_backoff_seconds": 0.0}}


# --------------------------------------------------------------------------- #
# Schema：越界 / extra 拒绝
# --------------------------------------------------------------------------- #


def test_schema_rejects_confidence_out_of_range():
    with pytest.raises(ValidationError):
        RecordEnhancement(**_base_item(confidence=1.5))


def test_schema_rejects_year_out_of_range():
    with pytest.raises(ValidationError):
        RecordEnhancement.model_validate({**_base_item(), "year": 1400})


def test_schema_rejects_importance_out_of_range():
    with pytest.raises(ValidationError):
        RecordEnhancement.model_validate({**_base_item(), "importance": 9})


def test_schema_rejects_extra_keys():
    payload = {**_base_item(), "bogus": 1}
    with pytest.raises(ValidationError):
        RecordEnhancement.model_validate(payload)


def test_schema_rejects_metadata_candidate_confidence_out_of_range():
    with pytest.raises(ValidationError):
        MetadataCandidate(field="doi", value="10.x", confidence=1.2, reason="r")


def test_cluster_description_batch_schema():
    payload = {"descriptions": [{"topic": "llm", "label": "language model", "description": "研究语言模型。"}]}
    parsed = ClusterDescriptionBatch.model_validate(payload)
    assert parsed.descriptions[0].label == "language model"


# --------------------------------------------------------------------------- #
# 运行：分批 + 顺序对齐 + usage 汇总
# --------------------------------------------------------------------------- #


def test_batch_size_splits_and_orders_records():
    records = [
        _record(record_id="a", title="A Language Model Survey"),
        _record(record_id="b", title="B Language Model Survey"),
        _record(record_id="c", title="C Language Model Survey"),
    ]
    cfg = {**_no_cluster_config(), "batch_size": 2}
    client, completions = _fake_client(
        [
            _batch_payload([_base_item(), _base_item()]),
            _batch_payload([_base_item()]),
        ]
    )

    result = run_ai_enhance(records, cfg, client=client)

    assert result.order == ["a", "b", "c"]
    assert set(result.items) == {"a", "b", "c"}
    assert len(completions.calls) == 2
    assert completions.calls[0]["response_format"] == {"type": "json_object"}
    assert completions.calls[0]["model"] == "deepseek-v4-flash"


def test_usage_aggregated_across_calls():
    records = [_record(record_id="a", title="A"), _record(record_id="b", title="B")]
    cfg = {**_no_cluster_config(), "batch_size": 1}
    client, _completions = _fake_client(
        [_batch_payload([_base_item()]), _batch_payload([_base_item()])]
    )

    result = run_ai_enhance(records, cfg, client=client)

    assert len(result.usage) == 2
    assert result.usage[0]["total_tokens"] == 150
    assert result.summary_counts(records)["usage_calls"] == 2


def test_salvage_invalid_record_without_losing_batch():
    records = [
        _record(record_id="a", title="A"),
        _record(record_id="b", title="B"),
    ]
    cfg = _no_cluster_config()
    valid = _base_item()
    invalid = {**_base_item(), "bogus": 1}
    client, _completions = _fake_client([_batch_payload([valid, invalid])])

    result = run_ai_enhance(records, cfg, client=client)

    assert set(result.items) == {"a"}
    assert len(result.errors) == 1
    assert result.errors[0]["record_id"] == "b"


def test_empty_response_records_error():
    records = [_record(record_id="a", title="A")]
    cfg = _no_cluster_config()
    completions = _FakeCompletions([])
    completions.create = lambda **_: SimpleNamespace(
        id="response-1", usage=_fake_usage(), choices=[]
    )
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    result = run_ai_enhance(records, cfg, client=client)

    assert result.items == {}
    assert result.errors[0]["error"] == "empty_response"


# --------------------------------------------------------------------------- #
# 失败批重试：API 限流/连接异常 + 内容失败，按 retry 配置指数退避
# --------------------------------------------------------------------------- #


class _RateLimit(Exception):
    status_code = 429


class _ScriptedCompletions:
    """按脚本顺序执行动作：抛异常 或 返回 payload。"""

    def __init__(self, actions: list):
        self.actions = list(actions)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        action = self.actions.pop(0)
        if isinstance(action, type) and issubclass(action, Exception):
            raise action
        if callable(action):
            return action()
        return _fake_response(action)


def _scripted_client(actions: list):
    completions = _ScriptedCompletions(actions)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def _empty_response_action():
    return lambda: SimpleNamespace(id="response-1", usage=_fake_usage(), choices=[])


def test_retry_succeeds_after_api_error():
    records = [_record(record_id="a", title="A")]
    cfg = _retry_config(max_attempts=3)
    client, completions = _scripted_client(
        [
            _RateLimit,  # 首次限流抛异常
            _batch_payload([_base_item()]),  # 重试成功
        ]
    )

    result = run_ai_enhance(records, cfg, client=client)

    assert len(completions.calls) == 2  # 确实重试了一次
    assert result.items["a"].confidence == 0.9
    assert result.errors == []
    # 成功重试只累计成功那次的使用量
    assert len(result.usage) == 1


def test_retry_succeeds_after_empty_response():
    records = [_record(record_id="a", title="A")]
    cfg = _retry_config(max_attempts=3)
    client, completions = _scripted_client(
        [
            _empty_response_action(),
            _batch_payload([_base_item()]),
        ]
    )

    result = run_ai_enhance(records, cfg, client=client)

    assert len(completions.calls) == 2
    assert result.items["a"].confidence == 0.9
    assert result.errors == []
    assert len(result.usage) == 2  # 空响应那次也有 usage，累计两段


def test_retry_exhausts_and_records_api_error():
    records = [_record(record_id="a", title="A")]
    cfg = _retry_config(max_attempts=3)
    client, completions = _scripted_client([_RateLimit, _RateLimit, _RateLimit])

    result = run_ai_enhance(records, cfg, client=client)

    assert len(completions.calls) == 3  # 耗尽重试次数
    assert result.items == {}
    assert result.errors[0]["error"] == "api_error:_RateLimit:429"
    assert result.usage == []  # 异常没有响应体，无 usage


def test_retry_exhausts_and_records_content_error():
    records = [_record(record_id="a", title="A")]
    cfg = _retry_config(max_attempts=2)
    client, completions = _scripted_client(
        [_empty_response_action(), _empty_response_action()]
    )

    result = run_ai_enhance(records, cfg, client=client)

    assert len(completions.calls) == 2
    assert result.items == {}
    assert result.errors[0]["error"] == "empty_response"
    assert len(result.errors) == 1  # 只记最后一次错误，不重复
    assert len(result.usage) == 2  # 每次空响应都有 usage


def test_retry_max_attempts_one_does_not_sleep_or_retry():
    records = [_record(record_id="a", title="A")]
    cfg = _retry_config(max_attempts=1)
    client, completions = _scripted_client([_RateLimit])

    result = run_ai_enhance(records, cfg, client=client)

    assert len(completions.calls) == 1
    assert result.errors[0]["error"] == "api_error:_RateLimit:429"


def test_missing_key_raises_error(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)  # 无 .env，避免加载仓库根目录的真实密钥
    records = [_record(record_id="a", title="A")]

    with pytest.raises(AiEnhanceError, match="DEEPSEEK_API_KEY"):
        run_ai_enhance(records, _no_cluster_config())


def test_build_client_loads_key_from_dotenv(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    (tmp_path / ".env").write_text("DEEPSEEK_API_KEY=sk-dotenv-test\n")
    monkeypatch.chdir(tmp_path)

    client = _build_client()

    assert client.api_key == "sk-dotenv-test"


# --------------------------------------------------------------------------- #
# 聚类描述 pass
# --------------------------------------------------------------------------- #


def test_cluster_descriptions_pass():
    records = [
        _record(record_id="a", title="Language Model Pretraining Survey"),
        _record(record_id="b", title="Language Model Evaluation Benchmarks"),
    ]
    cfg = {
        **DEFAULT_AI_ENHANCE_CONFIG,
        "cluster_descriptions": {"enabled": True, "batch_size": 10},
    }
    keywords_config = {
        "lexicon": {"llm": [{"label": "language model", "phrases": ["language model"]}]},
        "min_cluster_size": 1,
        "max_per_topic": 6,
        "max_per_paper": 3,
    }
    client, completions = _fake_client(
        [
            _batch_payload([_base_item(), _base_item()]),
            {"descriptions": [{"topic": "llm", "label": "language model", "description": "研究语言模型训练与评测。"}]},
        ]
    )

    result = run_ai_enhance(
        records, cfg, client=client, keywords_config=keywords_config
    )

    assert result.cluster_descriptions[("llm", "language model")] == "研究语言模型训练与评测。"
    assert len(completions.calls) == 2


def test_cluster_descriptions_disabled_skips_call():
    records = [_record(record_id="a", title="A Language Model Paper")]
    cfg = _no_cluster_config()
    client, completions = _fake_client([_batch_payload([_base_item()])])

    result = run_ai_enhance(records, cfg, client=client)

    assert result.cluster_descriptions == {}
    assert len(completions.calls) == 1


# --------------------------------------------------------------------------- #
# 应用：置信度门禁
# --------------------------------------------------------------------------- #


def _enhancement(**overrides) -> RecordEnhancement:
    payload = _base_item(**overrides.pop("base", {}))
    return RecordEnhancement.model_validate({**payload, **overrides})


def _apply(
    record: NormalizedRecord,
    item: RecordEnhancement,
    config: dict | None = None,
) -> None:
    result = AiEnhancementResult(items={record.id: item}, order=[record.id], meta={"model": "deepseek-test"})
    apply_ai_enhance([record], result, config)


def test_topic_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.5,
        topics=[{"name": "ai safety", "confidence": 0.5, "reason": "loose"}],
    )
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert record.management["topics"] == [{"name": "llm", "source": "user"}]
    assert record.ai_suggestions == [
        {
            "kind": "topic_suggestion",
            "source": "ai_source",
            "value": "ai safety",
            "confidence": 0.5,
            "reason": "loose",
        }
    ]


def test_topic_at_or_above_threshold_appends_with_source():
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.9,
        topics=[{"name": "ai safety", "confidence": 0.9, "reason": "clear"}],
    )
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert {"name": "ai safety", "source": "ai"} in record.management["topics"]
    assert record.ai_suggestions == []


def test_topic_with_label_key_is_accepted():
    # 真实模型可能输出 label 而非 name，必须同样写入 management
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.9,
        topics=[{"label": "reinforcement learning", "confidence": 0.9, "reason": "clear"}],
    )
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert {"name": "reinforcement learning", "source": "ai"} in record.management["topics"]
    assert record.ai_suggestions == []


def test_topic_with_topic_key_is_accepted():
    # 回归：真实缓存里模型输出 {topic: ...} 键，旧代码只认 name/label 会静默丢弃 74% 标签
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.9,
        topics=[{"topic": "Monte Carlo", "confidence": 0.9, "reason": "clear"}],
    )
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert {"name": "Monte Carlo", "source": "ai"} in record.management["topics"]
    assert record.ai_suggestions == []


def test_parent_topic_written_to_management():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.9, parent_topic="LLM")
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert record.management["parent_topics"] == [{"name": "LLM", "source": "ai"}]
    assert record.ai_suggestions == []


def test_parent_topic_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.5, parent_topic="LLM")
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert "parent_topics" not in record.management
    assert record.ai_suggestions == [
        {
            "kind": "parent_topic_suggestion",
            "source": "ai_source",
            "value": "LLM",
            "confidence": 0.5,
            "reason": "r",
        }
    ]


def test_parent_topic_missing_is_noop():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.9)  # parent_topic 缺省 None
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert "parent_topics" not in record.management
    assert record.ai_suggestions == []


def test_topic_dedup_with_existing_same_name():
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.9,
        topics=[{"name": "llm", "confidence": 0.9, "reason": "dup"}],
    )
    cfg = {**_no_cluster_config(), "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8}}

    _apply(record, item, cfg)

    assert record.management["topics"] == [{"name": "llm", "source": "user"}]


def test_apply_topics_to_management_false_forces_suggestions():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.95, topics=[{"name": "ai safety", "confidence": 0.95, "reason": "r"}])
    cfg = {
        **_no_cluster_config(),
        "apply_topics_to_management": False,
        "thresholds": {**DEFAULT_AI_ENHANCE_CONFIG["thresholds"], "topics": 0.8},
    }

    _apply(record, item, cfg)

    assert record.management["topics"] == [{"name": "llm", "source": "user"}]
    assert record.ai_suggestions[0]["kind"] == "topic_suggestion"


def test_tag_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.5, tags=["needs-review"])

    _apply(record, item)

    assert record.management["tags"] == []
    assert record.ai_suggestions[0]["kind"] == "tag_suggestion"


def test_tag_above_threshold_appends():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.9, tags=["recommended"])

    _apply(record, item)

    assert {"name": "recommended", "source": "ai"} in record.management["tags"]


def test_ai_keywords_written_without_wiki_files():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.9, ai_keywords=["robustness", "scaling"])

    _apply(record, item)

    assert record.management["ai_keywords"] == ["robustness", "scaling"]


def test_ai_keywords_dedup_with_existing():
    record = _record(record_id="a", title="A", existing_keywords=["robustness"])
    item = _enhancement(confidence=0.9, ai_keywords=["robustness", "scaling"])

    _apply(record, item)

    assert record.management["ai_keywords"] == ["robustness", "scaling"]


def test_ai_keywords_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.4, ai_keywords=["speculative"])

    _apply(record, item)

    assert record.management["ai_keywords"] == []
    assert record.ai_suggestions[0]["kind"] == "keyword_suggestion"


# --------------------------------------------------------------------------- #
# 摘要：只写 management.ai_abstract，绝不写 fact
# --------------------------------------------------------------------------- #


def test_abstract_written_to_management_not_fact():
    record = _record(record_id="a", title="A", abstract=None)
    item = _enhancement(confidence=0.9, abstract="AI inferred abstract.")

    _apply(record, item)

    assert record.management["ai_abstract"]["text"] == "AI inferred abstract."
    assert record.management["ai_abstract"]["confidence"] == 0.9
    assert record.management["ai_abstract"]["model"] == "deepseek-test"
    assert record.fact.get("abstract_note") is None


def test_abstract_skipped_when_fact_abstract_present():
    record = _record(record_id="a", title="A", abstract="real abstract")
    item = _enhancement(confidence=0.9, abstract="AI inferred abstract.")

    _apply(record, item)

    assert "ai_abstract" not in record.management
    assert record.fact["abstract_note"] == "real abstract"


def test_abstract_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A", abstract=None)
    item = _enhancement(confidence=0.4, abstract="AI inferred abstract.")

    _apply(record, item)

    assert "ai_abstract" not in record.management
    assert record.ai_suggestions[0]["kind"] == "abstract_suggestion"


# --------------------------------------------------------------------------- #
# 年份：仅缺失且 conf>=0.9 才写 fact，不覆盖已有
# --------------------------------------------------------------------------- #


def test_year_written_when_missing_and_confident():
    record = _record(record_id="a", title="A", year=None)
    item = _enhancement(confidence=0.95, year=2019)

    _apply(record, item)

    assert record.fact["year"] == 2019
    assert record.field_sources["year"] == "ai_source"
    assert record.decisions[0].kind == "fact_enhancement"
    assert record.decisions[0].source == "ai_source"


def test_year_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A", year=None)
    item = _enhancement(confidence=0.85, year=2019)

    _apply(record, item)

    assert record.fact.get("year") is None
    assert record.ai_suggestions[0]["kind"] == "year_suggestion"


def test_year_never_overrides_existing():
    record = _record(record_id="a", title="A", year=2020)
    item = _enhancement(confidence=0.99, year=2021)

    _apply(record, item)

    assert record.fact["year"] == 2020
    assert record.field_sources.get("year") is None
    assert record.ai_suggestions == []


# --------------------------------------------------------------------------- #
# 元数据候选：只进 suggestions
# --------------------------------------------------------------------------- #


def test_metadata_candidates_only_suggestions():
    record = _record(record_id="a", title="A", abstract=None)
    item = _enhancement(
        confidence=0.9,
        metadata_candidates=[
            MetadataCandidate(field="doi", value="10.1000/xyz", confidence=0.8, reason="from title"),
        ],
    )

    _apply(record, item)

    assert record.ai_suggestions[0]["kind"] == "metadata_suggestion"
    assert record.ai_suggestions[0]["value"]["field"] == "doi"
    assert record.ai_suggestions[0]["value"]["meets_threshold"] is True
    assert record.fact.get("doi") is None


def test_metadata_candidate_below_threshold_marks_meets_threshold_false():
    record = _record(record_id="a", title="A")
    item = _enhancement(
        confidence=0.9,
        metadata_candidates=[
            MetadataCandidate(field="doi", value="10.1000/xyz", confidence=0.3, reason="weak"),
        ],
    )

    _apply(record, item)

    assert record.ai_suggestions[0]["value"]["meets_threshold"] is False


# --------------------------------------------------------------------------- #
# 重要性：写 management
# --------------------------------------------------------------------------- #


def test_importance_written_to_management():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.9, importance=5, importance_reason="landmark")

    _apply(record, item)

    assert record.management["importance"] == 5
    assert record.management["importance_reason"] == "landmark"


def test_importance_below_threshold_becomes_suggestion():
    record = _record(record_id="a", title="A")
    item = _enhancement(confidence=0.5, importance=5)

    _apply(record, item)

    assert "importance" not in record.management
    assert record.ai_suggestions[0]["kind"] == "importance_suggestion"


# --------------------------------------------------------------------------- #
# 缓存 round-trip
# --------------------------------------------------------------------------- #


def test_cache_round_trip_preserves_everything():
    item = _enhancement(confidence=0.9, year=2019, importance=4, parent_topic="LLM")
    result = AiEnhancementResult(
        items={"a": item},
        order=["a"],
        cluster_descriptions={("llm", "language model"): "研究语言模型。"},
        usage=[{"total_tokens": 150}],
        errors=[{"record_id": "b", "error": "schema_error:ValidationError"}],
        meta={"model": "deepseek-test", "mode": "run", "version": AI_ENHANCE_VERSION},
    )

    restored = AiEnhancementResult.from_dict(result.to_dict())

    assert restored.items["a"].year == 2019
    assert restored.items["a"].parent_topic == "LLM"
    assert restored.order == ["a"]
    assert restored.cluster_descriptions[("llm", "language model")] == "研究语言模型。"
    assert restored.usage == [{"total_tokens": 150}]
    assert restored.errors[0]["record_id"] == "b"
    assert restored.meta["model"] == "deepseek-test"


def test_cache_version_mismatch_raises():
    with pytest.raises(AiEnhanceError, match="版本不匹配"):
        AiEnhancementResult.from_dict({"version": 99, "items": {}, "order": []})


# --------------------------------------------------------------------------- #
# 配置 patch 语义
# --------------------------------------------------------------------------- #


def test_load_ai_enhance_config_patches_defaults(tmp_path):
    path = tmp_path / "ai_enhance.yaml"
    path.write_text(
        json.dumps(
            {
                "model": "deepseek-test",
                "batch_size": 5,
                "max_records": 3,
                "thresholds": {"topics": 0.5, "bogus": 1},
                "cluster_descriptions": {"enabled": False},
                "apply_topics_to_management": False,
            }
        ),
        encoding="utf-8",
    )

    config = load_ai_enhance_config(path)

    assert config["model"] == "deepseek-test"
    assert config["batch_size"] == 5
    assert config["max_records"] == 3
    assert config["thresholds"]["topics"] == 0.5
    assert config["thresholds"]["year"] == 0.9  # 未知键忽略，其余保持默认
    assert "bogus" not in config["thresholds"]
    assert config["cluster_descriptions"]["enabled"] is False
    assert config["apply_topics_to_management"] is False


def test_load_ai_enhance_config_patches_retry(tmp_path):
    path = tmp_path / "ai_enhance.yaml"
    path.write_text(
        json.dumps(
            {
                "retry": {
                    "max_attempts": 5,
                    "backoff_seconds": 1.5,
                    "max_backoff_seconds": 60,
                    "bogus": 1,
                }
            }
        ),
        encoding="utf-8",
    )

    config = load_ai_enhance_config(path)

    assert config["retry"]["max_attempts"] == 5
    assert config["retry"]["backoff_seconds"] == 1.5
    assert config["retry"]["max_backoff_seconds"] == 60.0
    assert "bogus" not in config["retry"]


def test_load_ai_enhance_config_patches_thinking(tmp_path):
    path = tmp_path / "ai_enhance.yaml"
    path.write_text(
        json.dumps({"thinking": {"mode": "enabled", "effort": "max", "bogus": 1}}),
        encoding="utf-8",
    )

    config = load_ai_enhance_config(path)

    assert config["thinking"] == {"mode": "enabled", "effort": "max"}
    assert "bogus" not in config["thinking"]


def test_thinking_params_disabled_by_default():
    params = _thinking_params(load_ai_enhance_config(Path("config/ai_enhance.yaml")))

    assert params == {
        "reasoning_effort": "low",
        "extra_body": {"thinking": {"type": "disabled"}},
    }


def test_thinking_params_enabled_omits_extra_body():
    params = _thinking_params(
        {"thinking": {"mode": "enabled", "effort": "high"}}
    )

    assert params == {"reasoning_effort": "high"}


def test_load_ai_enhance_config_missing_file_returns_default(tmp_path):
    config = load_ai_enhance_config(tmp_path / "none.yaml")
    assert config["batch_size"] == 10
    assert config["thresholds"]["topics"] == 0.8
    assert config["retry"]["max_attempts"] == 3  # 默认开重试
    assert config["thinking"]["mode"] == "disabled"  # 默认禁 thinking


def test_max_records_limits_selected_records():
    records = [_record(record_id=f"r{i}", title=f"T{i}") for i in range(5)]
    cfg = {**_no_cluster_config(), "max_records": 2}
    client, _completions = _fake_client([_batch_payload([_base_item(), _base_item()])])

    result = run_ai_enhance(records, cfg, client=client)

    assert result.order == ["r0", "r1"]
