import json
import unittest

from scripts.ci.trace_v107 import MATRIX, REQUIREMENTS, report, trace


class TraceTest(unittest.TestCase):
    def setUp(self):
        self.md = REQUIREMENTS.read_text(encoding="utf-8")
        self.matrix = json.loads(MATRIX.read_text(encoding="utf-8"))

    def test_requirements_have_sources_and_gaps(self):
        result = report()
        rows = result["requirements"]
        self.assertEqual([r["id"] for r in rows], [f"TRN107-REQ-{i:02}" for i in range(1, 11)])
        for row in rows:
            self.assertTrue(row["checkType"] and row["outstanding"] and row["cases"])
            self.assertTrue(any(c["evidence"] for c in row["cases"]))
        self.assertFalse(result["operationalReady"])
        self.assertEqual(rows[6]["cases"][0]["status"], "FAIL_SAFETY_BOUNDARY")
        self.assertEqual(rows[2]["cases"][0]["status"], "NOT_EXECUTED")

    def test_missing_and_duplicate_requirements(self):
        for text in (self.md.replace("TRN107-REQ-02", "TRN107-REQ-01"),
                     self.md.replace("TRN107-REQ-02", "omitted")):
            with self.assertRaises(ValueError):
                trace(text, self.matrix)

    def test_missing_case(self):
        self.matrix["cases"].pop(0)
        with self.assertRaises(ValueError):
            trace(self.md, self.matrix)

    def test_missing_evidence(self):
        self.matrix["cases"][0]["evidence"] = "AUDIT/absent.json"
        with self.assertRaises(ValueError):
            trace(self.md, self.matrix)

    def test_duplicates_cannot_hide_a_failure(self):
        self.matrix["cases"].append(self.matrix["cases"][0])
        with self.assertRaises(ValueError):
            trace(self.md, self.matrix)
