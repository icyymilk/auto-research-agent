from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class WarningItem:
    code: str
    message: str
    severity: str = "warning"
    field: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
        }
        if self.field:
            data["field"] = self.field
        return data


@dataclass(frozen=True)
class Decision:
    kind: str
    value: Any
    source: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "value": self.value,
            "source": self.source,
            "reason": self.reason,
        }


@dataclass
class RawRecord:
    data: dict[str, Any]
    source_path: str
    source_format: str = "yaml"
    source_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class NormalizedRecord:
    id: str
    fact: dict[str, Any]
    management: dict[str, Any]
    warnings: list[WarningItem] = field(default_factory=list)
    field_sources: dict[str, str] = field(default_factory=dict)
    decisions: list[Decision] = field(default_factory=list)
    ai_suggestions: list[dict[str, Any]] = field(default_factory=list)
    external_candidates: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "fact": self.fact,
            "management": self.management,
            "warnings": [warning.to_dict() for warning in self.warnings],
            "field_sources": self.field_sources,
            "decisions": [decision.to_dict() for decision in self.decisions],
            "ai_suggestions": self.ai_suggestions,
            "external_candidates": self.external_candidates,
        }
