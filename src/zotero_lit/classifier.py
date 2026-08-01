from __future__ import annotations

from pathlib import Path

from .loader import _parse_simple_yaml
from .model import Decision, NormalizedRecord, WarningItem


def load_topic_map(path: str | Path = "config/topic_map.yaml") -> dict[str, list[str]]:
    source = Path(path)
    if not source.exists():
        return {}
    data = _parse_simple_yaml(source.read_text(encoding="utf-8"))
    return {str(key).lower(): [str(item) for item in value] for key, value in data.items() if isinstance(value, list)}


def classify_record(record: NormalizedRecord, topic_map: dict[str, list[str]]) -> NormalizedRecord:
    collections: list[str] = []

    for topic_item in record.management.get("topics", []):
        topic = str(topic_item.get("name", "")).lower()
        mapped = topic_map.get(topic)
        if not mapped:
            record.warnings.append(
                WarningItem(
                    "unmapped_topic",
                    f"No collection mapping found for topic: {topic_item.get('name')}",
                    "warning",
                    "topics",
                )
            )
            continue
        for collection in mapped:
            if collection not in collections:
                collections.append(collection)
                record.decisions.append(
                    Decision(
                        kind="collection",
                        value=collection,
                        source="rule",
                        reason=f"Topic '{topic_item.get('name')}' mapped by config/topic_map.yaml.",
                    )
                )

    record.management["collections"] = collections
    return record

