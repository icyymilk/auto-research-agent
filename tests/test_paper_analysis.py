from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from zotero_lit.model import NormalizedRecord
from zotero_lit.paper_analysis import (
    PaperAnalysisError,
    PaperAnalysisResponse,
    extract_pdf_evidence,
    generate_compatible_analysis,
    hydrate_cached_analyses,
    render_figure_crops,
    render_figure_pages,
    resolve_pdf_path,
    write_analysis_cache,
)


def _record(*, attachments: list[dict] | None = None) -> NormalizedRecord:
    return NormalizedRecord(
        id="paper-1",
        fact={
            "zotero_key": "PAPER1",
            "title": "Exploitation vs Exploration",
            "creators": [{"given": "Ada", "family": "Lovelace"}],
        },
        management={
            "attachments": attachments or [],
            "topics": [],
            "tags": [],
        },
    )


def _pdf(path: Path, *, pages: int = 2) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page()
        page.insert_text(
            (72, 72),
            f"Page {index + 1}: objective and experiment evidence.",
        )
    document.save(path)
    document.close()
    return path


def _analysis_payload() -> dict:
    score = {"score": 8, "reason": "有全文证据。"}
    return {
        "abstract_translation": "摘要翻译。",
        "key_points": ["关键点。"],
        "background_motivation": "研究背景。",
        "research_problem": "研究问题。",
        "method": "核心方法。",
        "key_equations": [
            {
                "page": 4,
                "title": "目标函数",
                "latex": r"L(\theta)=\mathbb{E}[r]",
                "explanation": "训练目标。",
            }
        ],
        "experiments": "实验结果。",
        "contributions": ["贡献。"],
        "limitations": ["局限。"],
        "applicability": "适用场景。",
        "deep_analysis": "深入分析。",
        "related_work": ["相关工作。"],
        "technical_roadmap": "技术路线。",
        "future_work": ["未来工作。"],
        "assessment": "综合评价。",
        "scores": {
            "innovation": score,
            "technical_quality": score,
            "experimental_rigor": score,
            "writing_quality": score,
            "practical_value": score,
        },
        "related_papers": [],
        "external_resources": [],
        "figures": [
            {
                "page": 2,
                "title": "Figure 1",
                "caption": "实验结果图。",
                "relevance": "支持核心结论。",
            }
        ],
    }


def test_resolve_pdf_path_uses_zotero_storage_fallback(tmp_path: Path):
    pdf = _pdf(tmp_path / "storage" / "PDF1" / "paper.pdf")
    record = _record(
        attachments=[
            {
                "key": "PDF1",
                "kind": "pdf",
                "filename": "paper.pdf",
                "path": None,
            }
        ]
    )

    source = resolve_pdf_path(record, storage_dir=tmp_path / "storage")

    assert source.attachment_key == "PDF1"
    assert source.path == pdf.resolve()


def test_resolve_pdf_path_rejects_missing_and_multiple_pdfs(tmp_path: Path):
    with pytest.raises(PaperAnalysisError, match="没有 PDF"):
        resolve_pdf_path(_record(), storage_dir=tmp_path)

    first = _pdf(tmp_path / "first.pdf")
    second = _pdf(tmp_path / "second.pdf")
    record = _record(
        attachments=[
            {"key": "PDF1", "kind": "pdf", "path": str(first)},
            {"key": "PDF2", "kind": "pdf", "path": str(second)},
        ]
    )
    with pytest.raises(PaperAnalysisError, match="多个 PDF"):
        resolve_pdf_path(record, storage_dir=tmp_path)


def test_extracts_full_pdf_text_and_renders_selected_pages(tmp_path: Path):
    pdf = _pdf(tmp_path / "paper.pdf")

    evidence = extract_pdf_evidence(pdf, tmp_path / "evidence")
    rendered = render_figure_pages(pdf, [2, 99], tmp_path / "pages")

    assert evidence.page_count == 2
    assert evidence.text_characters > 60
    assert "Page 1" in evidence.text_path.read_text(encoding="utf-8")
    assert len(evidence.text_sha256) == 64
    assert list(rendered) == [2]
    assert rendered[2].is_file()


def test_renders_caption_based_figure_crop_instead_of_full_page(tmp_path: Path):
    pdf = tmp_path / "figure-paper.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.draw_rect(pymupdf.Rect(100, 300, 500, 500))
    page.insert_text((100, 530), "Figure 1: Main experimental result.")
    document.save(pdf)
    document.close()

    rendered = render_figure_crops(
        pdf,
        [
            {
                "page": 1,
                "title": "Figure 1: Main experimental result.",
            }
        ],
        tmp_path / "crops",
    )

    image = pymupdf.Pixmap(rendered[0])
    assert image.height < 1000
    assert image.width > image.height


def test_renders_selected_column_when_page_has_multiple_captions(tmp_path: Path):
    pdf = tmp_path / "two-column-figures.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.draw_rect(pymupdf.Rect(60, 100, 280, 260))
    page.insert_text((60, 280), "Figure 3: Network architecture.")
    page.draw_rect(pymupdf.Rect(330, 100, 550, 260))
    page.insert_text((330, 290), "Figure 4: Learning curves.")
    document.save(pdf)
    document.close()

    rendered = render_figure_crops(
        pdf,
        [
            {
                "page": 1,
                "title": "运动任务学习曲线",
                "caption": "主要实验结果。",
            }
        ],
        tmp_path / "column-crops",
    )

    image = pymupdf.Pixmap(rendered[0])
    assert image.width < 900
    assert image.height < 700


class _FakeCompletions:
    def __init__(self, payload: dict):
        self.payload = payload
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            id="response-1",
            usage=SimpleNamespace(
                model_dump=lambda **_: {
                    "prompt_tokens": 1_200,
                    "prompt_cache_hit_tokens": 200,
                    "prompt_cache_miss_tokens": 1_000,
                    "completion_tokens": 300,
                    "total_tokens": 1_500,
                }
            ),
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(self.payload, ensure_ascii=False)
                    )
                )
            ],
        )


def test_deepseek_compatible_json_is_validated_and_mapped(tmp_path: Path):
    pdf = _pdf(tmp_path / "paper.pdf")
    evidence = extract_pdf_evidence(pdf, tmp_path / "evidence")
    completions = _FakeCompletions(_analysis_payload())
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions)
    )

    analysis, source = generate_compatible_analysis(
        evidence,
        _record(),
        client=client,
        model="deepseek-test",
    )

    assert analysis["status"] == "analyzed"
    assert analysis["quality_score"] == "8.0/10"
    assert analysis["figures"][0]["page"] == 2
    assert source == {
        "provider": "deepseek-openai-compatible",
        "model": "deepseek-test",
        "response_id": "response-1",
        "usage": {
            "prompt_tokens": 1_200,
            "prompt_cache_hit_tokens": 200,
            "prompt_cache_miss_tokens": 1_000,
            "completion_tokens": 300,
            "total_tokens": 1_500,
        },
    }
    assert completions.kwargs["response_format"] == {"type": "json_object"}
    assert "Page 1" in completions.kwargs["messages"][1]["content"]


def test_compatible_analysis_rejects_invalid_or_oversized_output(tmp_path: Path):
    pdf = _pdf(tmp_path / "paper.pdf")
    evidence = extract_pdf_evidence(pdf, tmp_path / "evidence")
    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=_FakeCompletions({"not": "the schema"})
        )
    )

    with pytest.raises(PaperAnalysisError, match="兼容 API 分析失败"):
        generate_compatible_analysis(evidence, _record(), client=client)

    with pytest.raises(PaperAnalysisError, match="超过当前输入上限"):
        generate_compatible_analysis(
            evidence,
            _record(),
            client=client,
            max_input_characters=10,
        )


def test_schema_rejects_scores_outside_zero_to_ten():
    payload = _analysis_payload()
    payload["scores"]["innovation"] = {
        "score": 11,
        "reason": "越界。",
    }

    with pytest.raises(ValueError):
        PaperAnalysisResponse.model_validate(payload)


def test_validated_analysis_cache_survives_future_syncs(tmp_path: Path):
    analysis = PaperAnalysisResponse.model_validate(
        _analysis_payload()
    ).to_management()
    analysis["figures"][0]["asset"] = "90 资源/PAPER1/page-002.png"
    analysis["source_evidence"] = {
        "provider": "deepseek-openai-compatible",
        "model": "deepseek-test",
        "usage": {"total_tokens": 1_500},
    }
    vault = tmp_path / "Vault"

    path = write_analysis_cache(vault, "PAPER1", analysis)
    fresh_record = _record()
    loaded = hydrate_cached_analyses([fresh_record], vault)

    assert path.is_file()
    assert loaded == 1
    restored = fresh_record.management["paper_analysis"]
    assert restored["quality_score"] == "8.0/10"
    assert restored["figures"][0]["asset"].endswith("page-002.png")
    assert restored["source_evidence"]["model"] == "deepseek-test"
    assert restored["source_evidence"]["usage"]["total_tokens"] == 1_500
