import unittest

from zotero_lit.loader import load_records
from zotero_lit.model import RawRecord
from zotero_lit.normalizer import normalize_doi, normalize_record


class NormalizerTests(unittest.TestCase):
    def test_doi_normalization_is_case_insensitive(self):
        self.assertEqual(normalize_doi("HTTPS://DOI.ORG/10.1023/A:1017932429737"), "10.1023/a:1017932429737")

    def test_normalizes_minimal_record(self):
        raw = load_records("examples/good/minimal.yaml")[0]
        record = normalize_record(raw)

        self.assertEqual(record.fact["item_type"], "journalArticle")
        self.assertEqual(record.fact["doi"], "10.1145/example.vibe")
        self.assertEqual(record.fact["creators"][0]["family"], "A")

    def test_preserves_zotero_creator_types_from_csv(self):
        raw = load_records("examples/good/zotero-export-sample.csv")[0]
        record = normalize_record(raw)

        creator_types = [creator["creator_type"] for creator in record.fact["creators"]]
        self.assertEqual(
            creator_types,
            ["author", "author", "author", "editor", "translator", "contributor", "bookAuthor"],
        )
        self.assertEqual(record.fact["creators"][3]["family"], "Editor")
        self.assertEqual(
            record.field_sources["creators"],
            "csv:Author+csv:Editor+csv:Translator+csv:Contributor+csv:Book Author",
        )

    def test_explicit_null_list_fields_do_not_crash(self):
        # YAML 里显式 `topics:`（无值）PyYAML 解析为 None，之前的实现会直接 TypeError。
        raw = RawRecord(
            data={
                "title": "Null fields",
                "creators": None,
                "authors": None,
                "topics": None,
                "collections": None,
                "collection_keys": None,
                "tags": None,
                "attachments": None,
                "notes": None,
                "annotations": None,
                "pdf_path": None,
            },
            source_path="inline",
            source_format="yaml",
        )
        record = normalize_record(raw)

        self.assertEqual(record.fact["creators"], [])
        self.assertEqual(record.management["topics"], [])
        self.assertEqual(record.management["zotero_collections"], [])
        self.assertEqual(record.management["tags"], [])
        self.assertEqual(record.management["attachments"], [])
        self.assertEqual(record.management["annotations"], [])

    def test_single_string_list_fields_are_wrapped_not_splatted(self):
        raw = RawRecord(
            data={"title": "String topics", "topics": "AI"},
            source_path="inline",
            source_format="yaml",
        )
        record = normalize_record(raw)

        self.assertEqual(record.management["topics"], [{"name": "AI", "source": "user"}])


if __name__ == "__main__":
    unittest.main()
