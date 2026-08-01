import unittest

from zotero_lit.loader import load_records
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


if __name__ == "__main__":
    unittest.main()
