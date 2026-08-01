from pathlib import Path
import unittest

from zotero_lit.loader import load_records
from zotero_lit.validator import has_errors, validate_record


class ValidatorTests(unittest.TestCase):
    def test_invalid_doi_is_error(self):
        raw = load_records(Path("examples/bad/invalid-doi.yaml"))[0]
        warnings = validate_record(raw)

        self.assertTrue(has_errors(warnings))
        self.assertIn("invalid_doi", [warning.code for warning in warnings])

    def test_missing_pdf_and_abstract_are_warnings(self):
        raw = load_records(Path("examples/good/minimal.yaml"))[0]
        warnings = validate_record(raw)

        codes = [warning.code for warning in warnings]
        self.assertIn("missing_pdf", codes)
        self.assertIn("missing_abstract", codes)
        self.assertFalse(has_errors(warnings))


if __name__ == "__main__":
    unittest.main()

