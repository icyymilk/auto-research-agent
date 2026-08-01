from pathlib import Path
import unittest

from zotero_lit.loader import load_records


class LoaderTests(unittest.TestCase):
    def test_loads_minimal_yaml(self):
        records = load_records(Path("examples/good/minimal.yaml"))

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].data["title"], "A Survey of Vibe Coding with LLMs")
        self.assertEqual(records[0].data["topics"], ["agent debugging", "software testing"])


if __name__ == "__main__":
    unittest.main()

