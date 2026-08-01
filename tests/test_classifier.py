import unittest

from zotero_lit.classifier import classify_record, load_topic_map
from zotero_lit.loader import load_records
from zotero_lit.normalizer import normalize_record


class ClassifierTests(unittest.TestCase):
    def test_maps_topics_to_collections(self):
        record = normalize_record(load_records("examples/good/minimal.yaml")[0])
        classified = classify_record(record, load_topic_map())

        self.assertEqual(
            classified.management["collections"],
            ["AI Coding/Debugging", "Software Engineering/Testing"],
        )
        self.assertEqual(classified.decisions[0].source, "rule")


if __name__ == "__main__":
    unittest.main()

