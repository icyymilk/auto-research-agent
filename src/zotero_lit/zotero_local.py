from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Protocol
from urllib.parse import urlencode

from .model import RawRecord


CHILD_ITEM_TYPES = {"attachment", "note", "annotation"}


class ZoteroReadClient(Protocol):
    def items(self, **kwargs: Any) -> Any: ...

    def top(self, **kwargs: Any) -> Any: ...

    def collection_items_top(self, collection: str, **kwargs: Any) -> Any: ...

    def collections(self, **kwargs: Any) -> Any: ...

    def children(self, item: str, **kwargs: Any) -> Any: ...

    def everything(self, query: Any) -> list[dict[str, Any]]: ...


@dataclass(frozen=True)
class LocalFetchResult:
    records: list[RawRecord]
    summary: dict[str, int | str | None]


class LocalZoteroError(RuntimeError):
    """A read failure at the Zotero Local API boundary."""


def fetch_local_records(
    *,
    library_id: str | int = "0",
    library_type: str = "user",
    collection: str | None = None,
    limit: int | None = None,
    item_keys: list[str] | tuple[str, ...] | None = None,
    client: ZoteroReadClient | None = None,
) -> LocalFetchResult:
    if limit is not None and limit < 1:
        raise ValueError("limit must be greater than zero")
    try:
        return _fetch_local_records(
            library_id=library_id,
            library_type=library_type,
            collection=collection,
            limit=limit,
            item_keys=item_keys,
            client=client,
        )
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as error:
        raise LocalZoteroError(f"Unable to read Zotero Local API: {error}") from error


def _fetch_local_records(
    *,
    library_id: str | int,
    library_type: str,
    collection: str | None,
    limit: int | None,
    item_keys: list[str] | tuple[str, ...] | None,
    client: ZoteroReadClient | None,
) -> LocalFetchResult:
    zotero = client or _make_local_client(library_id, library_type)
    top_items = _fetch_top_items(zotero, collection, limit, item_keys)

    collection_names = _collection_names(zotero)
    prepared_items: list[
        tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]
    ] = []
    attachment_keys: set[str] = set()
    attachment_count = 0
    note_count = 0
    annotation_count = 0

    bibliographic_items = [
        item
        for item in top_items
        if _data(item).get("itemType") not in CHILD_ITEM_TYPES
    ]
    bibliographic_items.sort(
        key=lambda item: (
            str(_data(item).get("title") or "").casefold(),
            str(_data(item).get("key") or ""),
        )
    )

    for item in bibliographic_items:
        item_data = _data(item)
        key = str(item_data.get("key") or "")
        children = _children(zotero, key)
        attachments = [
            _attachment(child)
            for child in children
            if _data(child).get("itemType") == "attachment"
        ]
        notes = [
            _note(child)
            for child in children
            if _data(child).get("itemType") == "note"
        ]
        attachments.sort(key=lambda value: str(value.get("key") or ""))
        notes.sort(key=lambda value: str(value.get("key") or ""))
        attachment_keys.update(
            str(attachment.get("key"))
            for attachment in attachments
            if attachment.get("key")
        )
        prepared_items.append((item_data, attachments, notes))

    annotations_by_attachment = _annotation_index(zotero, attachment_keys)
    records: list[RawRecord] = []
    for item_data, attachments, notes in prepared_items:
        key = str(item_data.get("key") or "")
        annotations = [
            annotation
            for attachment in attachments
            for annotation in annotations_by_attachment.get(
                str(attachment.get("key") or ""),
                [],
            )
        ]
        annotations.sort(key=_annotation_sort_key)
        raw_data = _bibliographic_data(
            item_data,
            collection_names=collection_names,
            attachments=attachments,
            notes=notes,
            annotations=annotations,
        )
        records.append(
            RawRecord(
                data=raw_data,
                source_path=f"zotero://select/library/items/{key}",
                source_format="zotero",
                source_meta={
                    "library_id": str(library_id),
                    "library_type": library_type,
                    "collection": collection,
                    "zotero_key": key,
                    "version": item_data.get("version"),
                },
            )
        )
        attachment_count += len(attachments)
        note_count += len(notes)
        annotation_count += len(annotations)

    summary: dict[str, int | str | None] = {
        "items": len(records),
        "attachments": attachment_count,
        "notes": note_count,
        "annotations": annotation_count,
        "collection": collection,
    }
    if item_keys:
        summary["requested_keys"] = len(item_keys)
    return LocalFetchResult(records=records, summary=summary)


def _fetch_top_items(
    client: ZoteroReadClient,
    collection: str | None,
    limit: int | None,
    item_keys: list[str] | tuple[str, ...] | None,
) -> list[dict[str, Any]]:
    if item_keys:
        if collection is not None or limit is not None:
            raise ValueError("item_keys cannot be combined with collection or limit")
        items: list[dict[str, Any]] = []
        unique_keys = list(dict.fromkeys(str(key) for key in item_keys if str(key)))
        for start in range(0, len(unique_keys), 50):
            query = client.items(itemKey=",".join(unique_keys[start : start + 50]))
            items.extend(client.everything(query))
        return items
    if limit is None:
        query = client.collection_items_top(collection) if collection else client.top()
        return list(client.everything(query))
    # Zotero Local API 单页上限 100；limit>100 时按 start/limit 翻页，
    # 否则 `limit=min(limit, 100)` 会静默截断结果。
    items: list[dict[str, Any]] = []
    start = 0
    while len(items) < limit:
        page_size = min(100, limit - len(items))
        query = (
            client.collection_items_top(collection, start=start, limit=page_size)
            if collection
            else client.top(start=start, limit=page_size)
        )
        page = list(query)
        if not page:
            break
        items.extend(page)
        start += len(page)
        if len(page) < page_size:
            break
    return items


def _annotation_index(
    zotero: ZoteroReadClient,
    attachment_keys: set[str],
) -> dict[str, list[dict[str, Any]]]:
    if not attachment_keys:
        return {}

    indexed: dict[str, list[dict[str, Any]]] = {}
    annotations = zotero.everything(zotero.items(itemType="annotation"))
    for item in annotations:
        data = _data(item)
        parent_item = str(data.get("parentItem") or "")
        if parent_item not in attachment_keys:
            continue
        indexed.setdefault(parent_item, []).append(
            _annotation(item, attachment_key=parent_item)
        )

    for values in indexed.values():
        values.sort(key=_annotation_sort_key)
    return indexed


def _make_local_client(library_id: str | int, library_type: str) -> ZoteroReadClient:
    try:
        import httpx
        from pyzotero import zotero
    except ImportError as error:  # pragma: no cover - packaging failure
        raise RuntimeError(
            "Pyzotero is required. Install the project dependencies before local sync."
        ) from error
    http_client = httpx.Client(
        headers={
            "User-Agent": "zotero-lit/1",
            "Zotero-API-Version": "3",
        },
        follow_redirects=True,
        timeout=30,
        trust_env=False,
    )
    return zotero.Zotero(
        library_id,
        library_type,
        local=True,
        client=http_client,
    )


def _collection_names(client: ZoteroReadClient) -> dict[str, str]:
    return {
        str(data.get("key")): str(data.get("name"))
        for item in client.everything(client.collections())
        if (data := _data(item)).get("key") and data.get("name")
    }


def _children(client: ZoteroReadClient, key: str) -> list[dict[str, Any]]:
    if not key:
        return []
    return list(client.everything(client.children(key)))


def _bibliographic_data(
    data: dict[str, Any],
    *,
    collection_names: dict[str, str],
    attachments: list[dict[str, Any]],
    notes: list[dict[str, Any]],
    annotations: list[dict[str, Any]],
) -> dict[str, Any]:
    tags = [
        {
            "name": str(tag.get("tag")),
            "source": "automatic" if tag.get("type") == 1 else "manual",
        }
        for tag in data.get("tags", [])
        if tag.get("tag")
    ]
    manual_topics = [tag["name"] for tag in tags if tag["source"] == "manual"]
    collection_keys = [str(key) for key in data.get("collections", [])]
    return {
        "zotero_key": data.get("key"),
        "item_type": data.get("itemType"),
        "title": data.get("title"),
        "creators": list(data.get("creators", [])),
        "authors": [
            creator
            for creator in data.get("creators", [])
            if creator.get("creatorType") == "author"
        ],
        "publication_title": (
            data.get("publicationTitle")
            or data.get("proceedingsTitle")
            or data.get("conferenceName")
            or data.get("repository")
        ),
        "isbn": data.get("ISBN"),
        "issn": data.get("ISSN"),
        "doi": data.get("DOI"),
        "url": data.get("url"),
        "abstract_note": data.get("abstractNote"),
        "date": data.get("date"),
        "date_added": data.get("dateAdded"),
        "date_modified": data.get("dateModified"),
        "access_date": data.get("accessDate"),
        "pages": data.get("pages"),
        "issue": data.get("issue"),
        "volume": data.get("volume"),
        "journal_abbreviation": data.get("journalAbbreviation"),
        "short_title": data.get("shortTitle"),
        "series": data.get("series"),
        "series_number": data.get("seriesNumber"),
        "series_text": data.get("seriesText"),
        "series_title": data.get("seriesTitle"),
        "publisher": data.get("publisher"),
        "place": data.get("place"),
        "language": data.get("language"),
        "license": data.get("rights"),
        "archive": data.get("archive"),
        "archive_location": data.get("archiveLocation"),
        "library_catalog": data.get("libraryCatalog"),
        "call_number": data.get("callNumber"),
        "extra": data.get("extra"),
        "citation_key": _citation_key(data),
        "topics": manual_topics,
        "collections": [
            collection_names.get(key, key)
            for key in collection_keys
        ],
        "collection_keys": collection_keys,
        "tags": tags,
        "attachments": attachments,
        "notes": notes,
        "annotations": annotations,
    }


def _attachment(item: dict[str, Any]) -> dict[str, Any]:
    data = _data(item)
    content_type = str(data.get("contentType") or "")
    return {
        "key": data.get("key"),
        "kind": "pdf" if content_type == "application/pdf" else "attachment",
        "title": data.get("title"),
        "filename": data.get("filename"),
        "content_type": data.get("contentType"),
        "link_mode": data.get("linkMode"),
        "path": data.get("attachmentPath"),
        "status": "available",
        "zotero_uri": (
            f"zotero://open-pdf/library/items/{data.get('key')}"
            if content_type == "application/pdf" and data.get("key")
            else None
        ),
    }


def _note(item: dict[str, Any]) -> dict[str, Any]:
    data = _data(item)
    return {
        "key": data.get("key"),
        "html": data.get("note") or "",
        "date_added": data.get("dateAdded"),
        "date_modified": data.get("dateModified"),
        "tags": [
            str(tag.get("tag"))
            for tag in data.get("tags", [])
            if tag.get("tag")
        ],
    }


def _annotation(item: dict[str, Any], *, attachment_key: str) -> dict[str, Any]:
    data = _data(item)
    key = str(data.get("key") or "")
    page_label = str(data.get("annotationPageLabel") or "").strip() or None
    uri = f"zotero://open-pdf/library/items/{attachment_key}"
    parameters: dict[str, str] = {}
    if page_label:
        parameters["page"] = page_label
    if key:
        parameters["annotation"] = key
    if parameters:
        uri = f"{uri}?{urlencode(parameters)}"
    return {
        "key": key,
        "attachment_key": attachment_key,
        "type": data.get("annotationType"),
        "text": data.get("annotationText") or "",
        "comment": data.get("annotationComment") or "",
        "color": data.get("annotationColor"),
        "page_label": page_label,
        "sort_index": data.get("annotationSortIndex"),
        "position": _json_value(data.get("annotationPosition")),
        "tags": [
            str(tag.get("tag"))
            for tag in data.get("tags", [])
            if tag.get("tag")
        ],
        "date_added": data.get("dateAdded"),
        "date_modified": data.get("dateModified"),
        "zotero_uri": uri,
    }


def _annotation_sort_key(annotation: dict[str, Any]) -> tuple[str, str]:
    return (
        str(annotation.get("sort_index") or ""),
        str(annotation.get("key") or ""),
    )


def _citation_key(data: dict[str, Any]) -> str | None:
    direct = str(data.get("citationKey") or "").strip()
    if direct:
        return direct
    match = re.search(
        r"(?im)^\s*Citation Key\s*:\s*(\S+)\s*$",
        str(data.get("extra") or ""),
    )
    return match.group(1) if match else None


def _json_value(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def _data(item: dict[str, Any]) -> dict[str, Any]:
    data = item.get("data", item)
    return data if isinstance(data, dict) else {}
