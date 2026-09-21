"""Zotero Desktop 本地文献导入：一键 ingest，内部 plan → apply → verify。

读取使用 Zotero 内置 Local API；写入只调用本机 PaperClean Bridge。
本模块不读取 Zotero API key，不调用 zotero.org，PDF 只允许
``linked_file``。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
import time
from pathlib import Path
from typing import Any, Literal, Protocol
from urllib import error as urlerror
from urllib import request as urlrequest

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .agent_api.envelope import artifact_hash
from .agent_api.library import load_normalized_records
from .model import NormalizedRecord
from .normalizer import normalize_doi
from .validator import DOI_RE
from .zotero_local import _make_local_client


SCHEMA_INPUT = "paperclean.local-ingest-input.v1"
SCHEMA_PLAN = "paperclean.local-ingest-plan.v1"
SCHEMA_RECEIPT = "paperclean.local-ingest-receipt.v1"
SCHEMA_VERIFY = "paperclean.local-ingest-verify.v1"
SCHEMA_RUN = "paperclean.local-ingest-run.v1"
BRIDGE_BASE = "http://127.0.0.1:23119/paperclean-bridge"
DEFAULT_COLLECTION = "多目标优化问题"
DEFAULT_LINKED_ROOT = Path("/Users/cyx/Documents/ZoteroLinkedPapers")
TITLE_PREFIX_RE = re.compile(r"^\s*【\d{4}\s+[^】]+】\s*")
ARXIV_RE = re.compile(r"(?i)(?:arxiv\s*:\s*|arxiv\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5}(?:v\d+)?)")
ARXIV_DOI_RE = re.compile(r"(?i)^10\.48550/arxiv\.(\d{4}\.\d{4,5}(?:v\d+)?)$")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Creator(StrictModel):
    given: str = ""
    family: str
    creator_type: str = "author"


class IngestPaper(StrictModel):
    paper_id: str
    title: str
    year: int = Field(ge=1000, le=2999)
    venue: str | None = None
    publication_status: Literal["conference", "journal", "preprint"] = "preprint"
    item_type: Literal["conferencePaper", "journalArticle", "preprint"] | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    url: str | None = None
    abstract_note: str | None = None
    creators: list[Creator] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    pdf_path: str | None = None
    extra: str | None = None

    @model_validator(mode="after")
    def fill_presentation_metadata(self) -> "IngestPaper":
        self.title = TITLE_PREFIX_RE.sub("", self.title).strip()
        if not self.title:
            raise ValueError("title must not be empty")
        if not self.venue:
            self.venue = "arXiv"
            self.publication_status = "preprint"
        if not self.item_type:
            self.item_type = {
                "conference": "conferencePaper",
                "journal": "journalArticle",
                "preprint": "preprint",
            }[self.publication_status]
        if self.doi:
            normalized_doi = normalize_doi(self.doi)
            if not normalized_doi or not DOI_RE.fullmatch(normalized_doi):
                raise ValueError("doi is invalid")
            self.doi = normalized_doi
        if self.arxiv_id:
            self.arxiv_id = _normalize_arxiv_id(self.arxiv_id)
            if not self.arxiv_id:
                raise ValueError("arxiv_id is invalid")
        return self


class IngestRequest(StrictModel):
    schema_version: Literal["paperclean.local-ingest-input.v1"] = SCHEMA_INPUT
    collection: str = DEFAULT_COLLECTION
    linked_root: str = str(DEFAULT_LINKED_ROOT)
    papers: list[IngestPaper] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def restrict_linked_root(self) -> "IngestRequest":
        root = Path(self.linked_root).expanduser().resolve()
        allowed = DEFAULT_LINKED_ROOT.expanduser().resolve()
        try:
            root.relative_to(allowed)
        except ValueError as exc:
            raise ValueError(f"linked_root must stay under {allowed}") from exc
        self.linked_root = str(root)
        paper_ids = [paper.paper_id for paper in self.papers]
        if len(set(paper_ids)) != len(paper_ids):
            raise ValueError("paper_id values must be unique within a batch")
        for index, paper in enumerate(self.papers):
            for earlier in self.papers[:index]:
                same_doi = bool(paper.doi and earlier.doi and paper.doi == earlier.doi)
                same_arxiv = bool(
                    paper.arxiv_id and earlier.arxiv_id and paper.arxiv_id == earlier.arxiv_id
                )
                same_title_author = bool(
                    _normalized_title(paper.title) == _normalized_title(earlier.title)
                    and _first_author_family_from_paper(paper)
                    and _first_author_family_from_paper(paper)
                    == _first_author_family_from_paper(earlier)
                )
                same_title_without_complete_authors = bool(
                    _normalized_title(paper.title) == _normalized_title(earlier.title)
                    and not (
                        _first_author_family_from_paper(paper)
                        and _first_author_family_from_paper(earlier)
                    )
                )
                if same_doi or same_arxiv or same_title_author or same_title_without_complete_authors:
                    raise ValueError(
                        f"duplicate candidate papers in one batch: {earlier.paper_id!r} and {paper.paper_id!r}"
                    )
        return self


class BridgeLike(Protocol):
    def ping(self) -> dict[str, Any]: ...

    def ingest(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def verify(self, parent_keys: list[str]) -> dict[str, Any]: ...


class BridgeError(RuntimeError):
    """PaperClean Bridge 不可用或返回失败。"""


class BridgeRejected(BridgeError):
    """Bridge 已明确拒绝请求，不是网络结果不明。"""


class LocalIngestBridgeClient:
    """127.0.0.1 窄权限 bridge 客户端，强制绕过环境代理。"""

    def __init__(self, *, opener: Any | None = None, base_url: str = BRIDGE_BASE) -> None:
        if base_url != BRIDGE_BASE:
            raise ValueError(f"bridge base is fixed to {BRIDGE_BASE}")
        self.base_url = base_url
        self.opener = opener or urlrequest.build_opener(urlrequest.ProxyHandler({}))

    def ping(self) -> dict[str, Any]:
        return self._request("/ping", method="GET", timeout=5.0)

    def ingest(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("/ingest", method="POST", payload=payload, timeout=30.0)

    def verify(self, parent_keys: list[str]) -> dict[str, Any]:
        return self._request("/verify", method="POST", payload={"parentKeys": parent_keys}, timeout=15.0)

    def _request(
        self,
        path: str,
        *,
        method: str,
        payload: dict[str, Any] | None = None,
        timeout: float,
    ) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urlrequest.Request(
            f"{self.base_url}{path}",
            data=body,
            method=method,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Zotero-Allowed-Request": "1",
            },
        )
        try:
            with self.opener.open(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
                status = int(getattr(response, "status", 200))
        except urlerror.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            status = int(exc.code)
        except (OSError, urlerror.URLError) as exc:
            raise BridgeError("PaperClean Zotero bridge unavailable; write outcome may be unknown") from exc
        try:
            envelope = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BridgeError(f"PaperClean Zotero bridge returned invalid JSON (HTTP {status})") from exc
        if status >= 400 or not isinstance(envelope, dict) or not envelope.get("ok"):
            message = envelope.get("error") if isinstance(envelope, dict) else None
            raise BridgeRejected(str(message or f"PaperClean Zotero bridge rejected the request (HTTP {status})"))
        result = envelope.get("result")
        if not isinstance(result, dict):
            raise BridgeError("PaperClean Zotero bridge returned an invalid result")
        return result


def load_input(path: str | Path) -> IngestRequest:
    source = Path(path)
    data = json.loads(source.read_text(encoding="utf-8"))
    if isinstance(data, list):
        data = {"papers": data}
    return IngestRequest.model_validate(data)


def format_library_title(year: int, venue: str, title: str) -> str:
    original = TITLE_PREFIX_RE.sub("", title).strip()
    return f"【{year} {venue.strip()}】{original}"


def _normalized_title(title: str | None) -> str:
    base = TITLE_PREFIX_RE.sub("", str(title or "")).casefold()
    return re.sub(r"[^\w]+", " ", base, flags=re.UNICODE).strip()


def _normalize_arxiv_id(value: str | None) -> str:
    text = str(value or "").strip()
    text = re.sub(r"(?i)^arxiv\s*:\s*", "", text)
    match = re.fullmatch(r"(\d{4}\.\d{4,5})(?:v\d+)?", text)
    return match.group(1).casefold() if match else ""


def _first_author_family_from_paper(paper: IngestPaper) -> str:
    return paper.creators[0].family.casefold().strip() if paper.creators else ""


def _first_author_family_from_record(record: NormalizedRecord) -> str:
    creators = record.fact.get("creators") or []
    if not creators:
        return ""
    creator = creators[0]
    return str(creator.get("family") or creator.get("lastName") or creator.get("name") or "").casefold().strip()


def _record_arxiv_id(record: NormalizedRecord) -> str | None:
    for value in (record.fact.get("extra"), record.fact.get("url")):
        match = ARXIV_RE.search(str(value or ""))
        if match:
            return _normalize_arxiv_id(match.group(1))
    doi_match = ARXIV_DOI_RE.match(normalize_doi(record.fact.get("doi")) or "")
    if doi_match:
        return _normalize_arxiv_id(doi_match.group(1))
    return None


def _load_collections() -> list[dict[str, str]]:
    client = _make_local_client("0", "user")
    rows = client.everything(client.collections())
    result: list[dict[str, str]] = []
    for row in rows:
        data = row.get("data", row) if isinstance(row, dict) else {}
        key = str(data.get("key") or "")
        name = str(data.get("name") or "")
        if key and name:
            result.append({"key": key, "name": name})
    return result


def _resolve_collection(collection_name: str, collections: list[dict[str, str]]) -> dict[str, str]:
    exact = [
        {"key": str(item.get("key") or ""), "name": str(item.get("name") or "")}
        for item in collections
        if str(item.get("name") or "") == collection_name or str(item.get("key") or "") == collection_name
    ]
    if len(exact) != 1:
        raise ValueError(
            f"collection must resolve to exactly one local collection: {collection_name!r} (matches={len(exact)})"
        )
    return exact[0]


def _validate_pdf(path_text: str, linked_root: Path) -> dict[str, Any]:
    path = Path(path_text).expanduser()
    if not path.is_absolute():
        raise ValueError("PDF path must be absolute")
    resolved = path.resolve(strict=True)
    root = linked_root.expanduser().resolve(strict=True)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"PDF must stay under linked root: {root}") from exc
    if not resolved.is_file():
        raise ValueError("PDF path is not a regular file")
    size = resolved.stat().st_size
    if size < 6:
        raise ValueError("PDF is empty or truncated")
    with resolved.open("rb") as handle:
        signature = handle.read(5)
    if signature != b"%PDF-":
        raise ValueError("PDF signature is invalid")
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    return {
        "action": "link",
        "status": "present",
        "path": str(resolved),
        "size": size,
        "sha256": digest,
    }


def _record_identity(record: NormalizedRecord) -> dict[str, str]:
    return {
        "key": str(record.fact.get("zotero_key") or ""),
        "doi": normalize_doi(record.fact.get("doi")) or "",
        "arxiv_id": _record_arxiv_id(record) or "",
        "title": _normalized_title(record.fact.get("title")),
        "author": _first_author_family_from_record(record),
    }


def _match_paper(paper: IngestPaper, records: list[NormalizedRecord]) -> tuple[str, list[NormalizedRecord]]:
    indexed = [(record, _record_identity(record)) for record in records]
    doi = normalize_doi(paper.doi) or ""
    if doi:
        matches = [record for record, identity in indexed if identity["doi"] == doi]
        if matches:
            return "doi", matches
    arxiv_id = _normalize_arxiv_id(paper.arxiv_id)
    if arxiv_id:
        matches = [record for record, identity in indexed if identity["arxiv_id"] == arxiv_id]
        if matches:
            return "arxiv_id", matches
    title = _normalized_title(paper.title)
    author = _first_author_family_from_paper(paper)
    same_title = [record for record, identity in indexed if identity["title"] == title]
    if same_title:
        if not author:
            return "title_without_author", same_title
        strong = [record for record in same_title if _first_author_family_from_record(record) == author]
        if strong:
            return "title_author", strong
        return "same_title_different_author", same_title
    return "none", []


def _zotero_fields(paper: IngestPaper, desired_title: str) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "title": desired_title,
        "date": str(paper.year),
        "creators": [
            {
                "creatorType": creator.creator_type,
                "firstName": creator.given,
                "lastName": creator.family,
            }
            for creator in paper.creators
        ],
        "tags": [{"tag": tag, "type": 0} for tag in dict.fromkeys(paper.tags) if tag.strip()],
    }
    optional = {
        "DOI": paper.doi,
        "url": paper.url,
        "abstractNote": paper.abstract_note,
    }
    fields.update({key: value for key, value in optional.items() if value})
    if paper.item_type == "conferencePaper":
        fields["proceedingsTitle"] = paper.venue
    elif paper.item_type == "journalArticle":
        fields["publicationTitle"] = paper.venue
    elif paper.item_type == "preprint":
        fields["repository"] = paper.venue
    extra_lines = [line for line in [paper.extra, f"arXiv: {paper.arxiv_id}" if paper.arxiv_id else None] if line]
    if extra_lines:
        fields["extra"] = "\n".join(dict.fromkeys(extra_lines))
    return fields


def _pdf_action_for_existing(
    record: NormalizedRecord,
    candidate_pdf: dict[str, Any],
    bridge_item: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if candidate_pdf.get("action") != "link":
        return candidate_pdf
    expected = str(candidate_pdf.get("path") or "")
    source_attachments = (
        bridge_item.get("attachments", [])
        if bridge_item is not None
        else record.management.get("attachments", [])
    )
    pdf_attachments = [
        attachment
        for attachment in source_attachments
        if attachment.get("kind") == "pdf" or attachment.get("content_type") == "application/pdf"
    ]
    for attachment in pdf_attachments:
        actual = str(attachment.get("path") or "")
        if actual:
            try:
                actual = str(Path(actual).expanduser().resolve())
            except OSError:
                pass
        if attachment.get("link_mode") == "linked_file" and actual == expected:
            return {
                **candidate_pdf,
                "action": "skip",
                "status": "present",
                "attachment_key": attachment.get("key"),
            }
    other_linked = [a for a in pdf_attachments if a.get("link_mode") == "linked_file"]
    if other_linked:
        return {
            **candidate_pdf,
            "action": "conflict",
            "status": "failed",
            "reason": "existing linked PDF points to a different path",
            "existing_attachment_keys": [a.get("key") for a in other_linked],
        }
    if pdf_attachments:
        return {
            **candidate_pdf,
            "status": "present",
            "warning": "stored PDF preserved; an additional local linked_file will be created",
        }
    return candidate_pdf


def _plan_item(
    paper: IngestPaper,
    records: list[NormalizedRecord],
    collection: dict[str, str],
    linked_root: Path,
    bridge_inventory: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    desired_title = format_library_title(paper.year, paper.venue or "arXiv", paper.title)
    try:
        pdf = (
            _validate_pdf(paper.pdf_path, linked_root)
            if paper.pdf_path
            else {"action": "skip", "status": "unavailable", "path": None}
        )
    except (OSError, ValueError) as exc:
        return {
            "paper_id": paper.paper_id,
            "action": "conflict",
            "matched_by": None,
            "parent_key": None,
            "desired_title": desired_title,
            "collection_action": "none",
            "pdf": {"action": "conflict", "status": "failed", "path": paper.pdf_path},
            "reason": str(exc),
            "item_type": paper.item_type,
            "fields": _zotero_fields(paper, desired_title),
        }

    matched_by, matches = _match_paper(paper, records)
    if len(matches) > 1 or matched_by in ("title_without_author", "same_title_different_author"):
        return {
            "paper_id": paper.paper_id,
            "action": "conflict",
            "matched_by": matched_by,
            "parent_key": None,
            "candidate_keys": [str(record.fact.get("zotero_key") or "") for record in matches],
            "desired_title": desired_title,
            "collection_action": "none",
            "pdf": pdf,
            "reason": "identity match is ambiguous",
            "item_type": paper.item_type,
            "fields": _zotero_fields(paper, desired_title),
        }
    if not matches:
        return {
            "paper_id": paper.paper_id,
            "action": "create",
            "matched_by": None,
            "parent_key": None,
            "current_title": None,
            "desired_title": desired_title,
            "collection_action": "add",
            "pdf": pdf,
            "reason": "not found in local Zotero library",
            "item_type": paper.item_type,
            "fields": _zotero_fields(paper, desired_title),
        }

    record = matches[0]
    identity = _record_identity(record)
    candidate_doi = normalize_doi(paper.doi) or ""
    candidate_arxiv = _normalize_arxiv_id(paper.arxiv_id)
    identity_conflict = None
    if candidate_doi and identity["doi"] and candidate_doi != identity["doi"]:
        identity_conflict = "matched item has a different DOI"
    elif candidate_arxiv and identity["arxiv_id"] and candidate_arxiv != identity["arxiv_id"]:
        identity_conflict = "matched item has a different arXiv ID"
    elif matched_by in ("doi", "arxiv_id") and _normalized_title(paper.title) != identity["title"]:
        identity_conflict = "strong identifier match has a different title body"
    if identity_conflict:
        return {
            "paper_id": paper.paper_id,
            "action": "conflict",
            "matched_by": matched_by,
            "parent_key": identity["key"],
            "desired_title": desired_title,
            "collection_action": "none",
            "pdf": pdf,
            "reason": identity_conflict,
            "item_type": paper.item_type,
            "fields": _zotero_fields(paper, desired_title),
        }
    current_title = str(record.fact.get("title") or "")
    desired_title = format_library_title(paper.year, paper.venue or "arXiv", current_title)
    pdf = _pdf_action_for_existing(record, pdf, bridge_inventory.get(identity["key"]))
    collection_keys = [str(key) for key in record.management.get("zotero_collection_keys", [])]
    collection_action = "skip" if collection["key"] in collection_keys else "add"
    title_action = "skip" if current_title == desired_title else "update"
    action = "reuse"
    if pdf.get("action") == "conflict":
        action = "conflict"
    elif collection_action == "skip" and title_action == "skip" and pdf.get("action") == "skip":
        action = "skip"
    return {
        "paper_id": paper.paper_id,
        "action": action,
        "matched_by": matched_by,
        "parent_key": identity["key"],
        "current_title": current_title,
        "desired_title": desired_title,
        "title_action": title_action,
        "collection_action": collection_action,
        "pdf": pdf,
        "reason": "existing local item reused",
        "item_type": str(record.fact.get("item_type") or paper.item_type),
        "fields": _zotero_fields(paper, desired_title),
    }


def _plan_hash_content(plan: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in plan.items() if key != "artifact_hash"}


def build_plan(
    papers: list[IngestPaper],
    *,
    collection_name: str = DEFAULT_COLLECTION,
    linked_root: str | Path = DEFAULT_LINKED_ROOT,
    records: list[NormalizedRecord] | None = None,
    collections: list[dict[str, str]] | None = None,
    bridge_inventory: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    live_records = records is None
    records = records if records is not None else load_normalized_records(library_id="0", library_type="user")
    collections = collections if collections is not None else _load_collections()
    collection = _resolve_collection(collection_name, collections)
    root = Path(linked_root).expanduser().resolve()
    if bridge_inventory is None:
        bridge_inventory = {}
        if live_records and any(paper.pdf_path for paper in papers):
            matched_keys = sorted(
                {
                    str(record.fact.get("zotero_key") or "")
                    for paper in papers
                    for record in _match_paper(paper, records)[1]
                    if record.fact.get("zotero_key")
                }
            )
            if matched_keys:
                bridge_result = LocalIngestBridgeClient().verify(matched_keys)
                bridge_inventory = {
                    str(item.get("parentKey") or ""): item
                    for item in bridge_result.get("items", [])
                    if item.get("parentKey")
                }
    items = [_plan_item(paper, records, collection, root, bridge_inventory) for paper in papers]
    stats: dict[str, int] = {}
    for item in items:
        stats[item["action"]] = stats.get(item["action"], 0) + 1
    plan: dict[str, Any] = {
        "schema_version": SCHEMA_PLAN,
        "write_mode": "LOCAL_BRIDGE",
        "library": {"type": "user", "id": "0"},
        "collection": collection,
        "linked_root": str(root),
        "papers": [paper.model_dump(mode="json") for paper in papers],
        "items": items,
        "stats": stats,
        "artifact_hash": "",
    }
    plan["artifact_hash"] = artifact_hash(_plan_hash_content(plan))
    return plan


def rebuild_plan(plan: dict[str, Any]) -> dict[str, Any]:
    papers = [IngestPaper.model_validate(item) for item in plan.get("papers", [])]
    return build_plan(
        papers,
        collection_name=str(plan.get("collection", {}).get("key") or plan.get("collection", {}).get("name") or ""),
        linked_root=str(plan.get("linked_root") or DEFAULT_LINKED_ROOT),
    )


def _bridge_payload(plan: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    pdf = item.get("pdf") or {}
    return {
        "paperID": item["paper_id"],
        "parentKey": item.get("parent_key"),
        "itemType": item["item_type"],
        "expectedCurrentTitle": item.get("current_title"),
        "desiredTitle": item["desired_title"],
        "fields": item["fields"],
        "collectionKey": plan["collection"]["key"],
        "pdfPath": pdf.get("path") if pdf.get("action") == "link" else None,
        "pdfSha256": pdf.get("sha256") if pdf.get("action") == "link" else None,
    }


def apply_plan(
    plan: dict[str, Any],
    *,
    approved_hash: str,
    bridge: BridgeLike | None = None,
    current_plan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if approved_hash != plan.get("artifact_hash"):
        raise ValueError("STALE_APPROVAL: approved hash does not match plan")
    current = current_plan if current_plan is not None else rebuild_plan(plan)
    if current.get("artifact_hash") != plan.get("artifact_hash"):
        raise ValueError("STALE_PLAN: Zotero library, collection, input, or PDF evidence changed")
    bridge = bridge or LocalIngestBridgeClient()
    bridge_info = bridge.ping()
    results: list[dict[str, Any]] = []
    summary = {"created": 0, "reused": 0, "skipped": 0, "conflicts": 0, "failed": 0}
    for item in current.get("items", []):
        if item["action"] in ("skip", "conflict"):
            summary["conflicts" if item["action"] == "conflict" else "skipped"] += 1
            results.append(
                {
                    "paper_id": item["paper_id"],
                    "status": item["action"],
                    "parent_key": item.get("parent_key"),
                    "attachment_key": item.get("pdf", {}).get("attachment_key"),
                    "reason": item.get("reason"),
                }
            )
            continue
        try:
            outcome = bridge.ingest(_bridge_payload(current, item))
        except BridgeRejected as exc:
            summary["failed"] += 1
            results.append(
                {
                    "paper_id": item["paper_id"],
                    "status": "failed",
                    "parent_key": item.get("parent_key"),
                    "attachment_key": None,
                    "reason": str(exc),
                    "write_outcome": "rejected",
                }
            )
            continue
        except BridgeError as exc:
            summary["failed"] += 1
            results.append(
                {
                    "paper_id": item["paper_id"],
                    "status": "failed",
                    "parent_key": item.get("parent_key"),
                    "attachment_key": None,
                    "reason": str(exc),
                    "write_outcome": "ambiguous",
                }
            )
            continue
        status = "created" if outcome.get("parentCreated") else "reused"
        summary[status] += 1
        attachment = outcome.get("attachment") or {}
        results.append(
            {
                "paper_id": item["paper_id"],
                "status": status,
                "parent_key": outcome.get("parentKey"),
                "attachment_key": attachment.get("key"),
                "updated_fields": outcome.get("updatedFields", []),
                "collection_added": bool(outcome.get("collectionAdded")),
                "pdf_status": attachment.get("status") or item.get("pdf", {}).get("status"),
            }
        )
    receipt = {
        "schema_version": SCHEMA_RECEIPT,
        "write_mode": "LOCAL_BRIDGE",
        "artifact_hash": plan["artifact_hash"],
        "bridge": bridge_info,
        "summary": summary,
        "results": results,
        "side_effects": (
            "partial"
            if summary["failed"]
            else "applied"
            if summary["created"] or summary["reused"]
            else "none"
        ),
    }
    return receipt


def verify_receipt(
    plan: dict[str, Any],
    receipt: dict[str, Any],
    *,
    records: list[NormalizedRecord] | None = None,
    bridge_items: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if receipt.get("artifact_hash") != plan.get("artifact_hash"):
        raise ValueError("receipt does not belong to this plan")
    successful = [
        result
        for result in receipt.get("results", [])
        if result.get("status") in ("created", "reused", "skip") and result.get("parent_key")
    ]
    keys = [str(result.get("parent_key") or "") for result in successful if result.get("parent_key")]
    if records is None:
        if not keys:
            records = []
        else:
            from .normalizer import normalize_record
            from .zotero_local import fetch_local_records

            raw = fetch_local_records(library_id="0", library_type="user", item_keys=keys).records
            records = [normalize_record(record) for record in raw]
    by_key = {str(record.fact.get("zotero_key") or ""): record for record in records}
    if bridge_items is None:
        bridge_result = LocalIngestBridgeClient().verify(keys) if keys else {"items": []}
        bridge_items = {
            str(item.get("parentKey") or ""): item
            for item in bridge_result.get("items", [])
            if item.get("parentKey")
        }
    plan_items = {str(item["paper_id"]): item for item in plan.get("items", [])}
    failures: list[dict[str, Any]] = []
    for result in successful:
        paper_id = str(result.get("paper_id") or "")
        expected = plan_items.get(paper_id)
        key = str(result.get("parent_key") or "")
        record = by_key.get(key)
        bridge_item = bridge_items.get(key)
        if expected is None or record is None:
            failures.append({"paper_id": paper_id, "parent_key": key, "reason": "exact parent key not found"})
            continue
        if str(record.fact.get("title") or "") != expected.get("desired_title"):
            failures.append(
                {
                    "paper_id": paper_id,
                    "parent_key": key,
                    "field": "title",
                    "expected": expected.get("desired_title"),
                    "actual": record.fact.get("title"),
                }
            )
        collection_key = str(plan.get("collection", {}).get("key") or "")
        collection_keys = [
            str(value)
            for value in (
                bridge_item.get("collectionKeys", [])
                if bridge_item is not None
                else record.management.get("zotero_collection_keys", [])
            )
        ]
        if collection_key not in collection_keys:
            failures.append(
                {"paper_id": paper_id, "parent_key": key, "field": "collection", "expected": collection_key}
            )
        expected_pdf = expected.get("pdf") or {}
        if expected_pdf.get("path") and expected_pdf.get("action") in ("link", "skip"):
            attachment_key = str(result.get("attachment_key") or "")
            attachment_source = (
                bridge_item.get("attachments", [])
                if bridge_item is not None
                else record.management.get("attachments", [])
            )
            attachment = next(
                (
                    value
                    for value in attachment_source
                    if str(value.get("key") or "") == attachment_key
                ),
                None,
            )
            actual_path = str((attachment or {}).get("path") or "")
            if actual_path:
                try:
                    actual_path = str(Path(actual_path).expanduser().resolve())
                except OSError:
                    pass
            if (
                attachment is None
                or attachment.get("link_mode") != "linked_file"
                or actual_path != str(expected_pdf.get("path") or "")
            ):
                failures.append(
                    {
                        "paper_id": paper_id,
                        "parent_key": key,
                        "field": "linked_pdf",
                        "expected_path": expected_pdf.get("path"),
                        "attachment_key": attachment_key,
                    }
                )
            else:
                try:
                    actual_hash = hashlib.sha256(Path(actual_path).read_bytes()).hexdigest()
                except OSError as exc:
                    failures.append(
                        {
                            "paper_id": paper_id,
                            "parent_key": key,
                            "field": "linked_pdf_hash",
                            "reason": str(exc),
                        }
                    )
                else:
                    if actual_hash != expected_pdf.get("sha256"):
                        failures.append(
                            {
                                "paper_id": paper_id,
                                "parent_key": key,
                                "field": "linked_pdf_hash",
                                "expected": expected_pdf.get("sha256"),
                                "actual": actual_hash,
                            }
                        )
    return {
        "schema_version": SCHEMA_VERIFY,
        "verified": len(successful) - len({failure["paper_id"] for failure in failures}),
        "total": len(successful),
        "failures": failures,
    }


def run_ingest(
    request: IngestRequest,
    *,
    artifacts_root: str | Path | None = None,
    plan_builder: Any | None = None,
    apply_runner: Any | None = None,
    verify_runner: Any | None = None,
) -> dict[str, Any]:
    """Run the safe local ingest workflow while keeping preview artifacts internal.

    The ordinary path still performs the write-time rebuild inside ``apply_plan``.
    Injected callables exist only to make orchestration behavior testable without a
    live Zotero library.
    """

    started = time.monotonic()
    builder = plan_builder or build_plan
    applier = apply_runner or apply_plan
    verifier = verify_runner or verify_receipt
    base = Path(artifacts_root).expanduser().resolve() if artifacts_root else None
    if base is not None:
        base.mkdir(parents=True, exist_ok=True)
    artifact_dir = Path(
        tempfile.mkdtemp(
            prefix="paperclean-local-ingest-",
            dir=str(base) if base is not None else None,
        )
    ).resolve()
    paths = {
        "plan": artifact_dir / "plan.json",
        "receipt": artifact_dir / "receipt.json",
        "verify": artifact_dir / "verify.json",
    }
    try:
        plan = builder(
            request.papers,
            collection_name=request.collection,
            linked_root=request.linked_root,
        )
        _write_json(paths["plan"], plan)
        receipt = applier(plan, approved_hash=str(plan["artifact_hash"]))
        _write_json(paths["receipt"], receipt)
        verification = verifier(plan, receipt)
        _write_json(paths["verify"], verification)
    except Exception as exc:
        error_path = artifact_dir / "error.json"
        _write_json(
            error_path,
            {
                "schema_version": SCHEMA_RUN,
                "status": "failed",
                "write_mode": "LOCAL_BRIDGE",
                "api_key_required": False,
                "error": str(exc),
                "artifacts": {
                    name: str(path)
                    for name, path in {**paths, "error": error_path}.items()
                    if path.exists() or name == "error"
                },
            },
        )
        raise RuntimeError(f"{exc}; evidence: {error_path}") from exc

    summary = dict(receipt.get("summary") or {})
    results = list(receipt.get("results") or [])
    receipt_issues = [
        {
            "paper_id": result.get("paper_id"),
            "status": result.get("status"),
            "reason": result.get("reason"),
            "write_outcome": result.get("write_outcome"),
        }
        for result in results
        if result.get("status") in ("conflict", "failed")
    ]
    verify_failures = list(verification.get("failures") or [])
    status = "ok" if not receipt_issues and not verify_failures else "partial"
    return {
        "schema_version": SCHEMA_RUN,
        "status": status,
        "write_mode": "LOCAL_BRIDGE",
        "api_key_required": False,
        "library": plan.get("library"),
        "collection": plan.get("collection"),
        "summary": summary,
        "linked_pdfs": sum(1 for result in results if result.get("attachment_key")),
        "verify": {
            "verified": verification.get("verified", 0),
            "total": verification.get("total", 0),
            "failures": verify_failures,
        },
        "issues": receipt_issues,
        "artifact_hash": plan.get("artifact_hash"),
        "artifacts": {name: str(path) for name, path in paths.items()},
        "duration_seconds": round(time.monotonic() - started, 3),
    }


def _write_json(path: str | Path | None, payload: dict[str, Any]) -> None:
    if not path:
        return
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperclean-local-ingest")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("ingest", help="一条命令完成内部计划、写入和精确核验")
    ingest.add_argument("--input", required=True)
    ingest.add_argument(
        "--artifacts",
        default=None,
        help="证据根目录；默认使用系统临时目录，每次运行自动创建独立子目录",
    )
    sub.add_parser("status", help="检查 Local API 和 PaperClean Bridge")
    preview = sub.add_parser("preview", help="去重并生成精确写入计划")
    preview.add_argument("--input", required=True)
    preview.add_argument("--out", required=True)
    apply = sub.add_parser("apply", help="按已审批 hash 执行本地写入")
    apply.add_argument("--plan", required=True)
    apply.add_argument("--approved-hash", required=True)
    apply.add_argument("--out", required=True)
    verify = sub.add_parser("verify", help="按回执中的精确 keys 回读验证")
    verify.add_argument("--plan", required=True)
    verify.add_argument("--receipt", required=True)
    verify.add_argument("--out", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "ingest":
            payload = run_ingest(load_input(args.input), artifacts_root=args.artifacts)
        elif args.command == "status":
            bridge = LocalIngestBridgeClient().ping()
            records = load_normalized_records(library_id="0", library_type="user", limit=1)
            payload = {
                "status": "ok",
                "write_mode": "LOCAL_BRIDGE",
                "bridge": bridge,
                "local_api": "ok",
                "sample_items": len(records),
                "api_key_required": False,
            }
        elif args.command == "preview":
            request = load_input(args.input)
            payload = build_plan(
                request.papers,
                collection_name=request.collection,
                linked_root=request.linked_root,
            )
            _write_json(args.out, payload)
        elif args.command == "apply":
            plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            payload = apply_plan(plan, approved_hash=args.approved_hash)
            _write_json(args.out, payload)
        else:
            plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
            payload = verify_receipt(plan, receipt)
            _write_json(args.out, payload)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        if args.command == "ingest" and payload.get("status") != "ok":
            return 6
        if args.command == "apply" and payload.get("summary", {}).get("failed"):
            return 6
        if args.command == "verify" and payload.get("failures"):
            return 6
        return 0
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
