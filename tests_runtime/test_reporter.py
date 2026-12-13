"""Offline DOCX formatting checks with synthetic inventory records."""
import builtins
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document
from plugins.reporter import ReportGenerator


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.state = patch.object(builtins, "document", None, create=True)
        self.state.start()
        self.addCleanup(self.state.stop)
        self.report = ReportGenerator()
        self.report.newdoc()

    def test_table_fills_allocated_rows(self):
        self.report.addtable([(2, 17, "Washer"), (3, 18, "Bolt")], 3, 3)
        table = builtins.document.tables[0]
        self.assertEqual(len(table.rows), 3)
        self.assertEqual([c.text for c in table.rows[0].cells], ["Qty", "Id", "Desc"])
        self.assertEqual([c.text for c in table.rows[1].cells], ["2", "17", "Washer"])
        self.assertEqual([c.text for c in table.rows[2].cells], ["3", "18", "Bolt"])

    def test_table_grows_for_records(self):
        self.report.addtable([(0, None, "Fixture")], 1, 3)
        table = builtins.document.tables[0]
        self.assertEqual(len(table.rows), 2)
        self.assertEqual([c.text for c in table.rows[1].cells], ["0", "", "Fixture"])

    def test_table_rejects_invalid_dimensions(self):
        for rows, cols in ((0, 3), (1, 2)):
            with self.assertRaises(ValueError):
                self.report.addtable([], rows, cols)
        self.assertEqual(len(builtins.document.tables), 0)

    def test_malformed_records_do_not_mutate_document(self):
        with self.assertRaises(ValueError):
            self.report.addtable([(1, "A", "Valid"), (2, "B")], 1, 3)
        self.assertEqual(len(builtins.document.tables), 0)

    def test_docx_round_trip(self):
        self.report.addtitle("Inventory fixture")
        self.report.addtable([(1, "A", "Fixture part")], 2, 3)
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "fixture.docx"
            self.report.savefile(filename)
            reopened = Document(filename)
        self.assertEqual(reopened.paragraphs[0].text, "Inventory fixture")
        self.assertEqual(reopened.tables[0].cell(1, 2).text, "Fixture part")


if __name__ == "__main__":
    unittest.main()
