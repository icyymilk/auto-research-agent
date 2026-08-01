from __future__ import annotations

from .model import NormalizedRecord


def attach_stub_suggestions(records: list[NormalizedRecord]) -> list[NormalizedRecord]:
    for record in records:
        suggestions = []
        title = record.fact.get("title") or "Untitled"
        warnings = [warning.code for warning in record.warnings]

        suggestions.append(
            {
                "kind": "summary_suggestion",
                "source": "local_stub",
                "text": f"Review metadata evidence for '{title}' before accepting this record.",
            }
        )

        if "missing_topics" in warnings:
            suggestions.append(
                {
                    "kind": "topic_suggestion",
                    "source": "local_stub",
                    "topics": _suggest_topics(record),
                    "reason": "Generated deterministically from title and existing Zotero fields; does not update management.topics.",
                }
            )

        missing = [code for code in warnings if code.startswith("missing_")]
        if missing:
            suggestions.append(
                {
                    "kind": "missing_field_explanation",
                    "source": "local_stub",
                    "missing_codes": missing,
                    "text": "Missing fields are exposed as evidence and were not filled by the stub.",
                }
            )

        record.ai_suggestions.extend(suggestions)
    return records


def _suggest_topics(record: NormalizedRecord) -> list[str]:
    text = " ".join(
        str(value or "")
        for value in [
            record.fact.get("title"),
            record.fact.get("publication_title"),
            record.fact.get("abstract_note"),
        ]
    ).lower()
    topics = []
    if "reinforcement" in text or "policy" in text:
        topics.append("reinforcement learning")
    if "debug" in text or "test" in text or "software" in text:
        topics.append("software testing")
    return topics or ["needs manual topic review"]

