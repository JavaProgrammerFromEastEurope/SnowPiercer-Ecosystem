import unittest

from subsystems.operations.branch_catalog import CONFIG, snapshot
from subsystems.operations.compare_branches import compare
from subsystems.operations.ops_core import InventoryError, load_json


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.archive = load_json(CONFIG / "catalog.json")

    def test_exact_differences_and_reproducibility(self):
        self.archive["modules"].reverse()
        result = compare(self.archive, snapshot())
        self.assertEqual(result, load_json(CONFIG.parent / "evidence/branch-comparison-2027-01-01.json"))
        delta = {r["moduleId"]: (r["archived"].split()[0], r["baseline"])
                 for r in result["differences"]}
        self.assertEqual(set(delta), {"SP-SW", "SP-RAIL", "SP-ENERGY", "SP-ISLAND", "SP-SAFE"})
        self.assertEqual(delta["SP-SW"], ("v101", "v107"))
        self.assertEqual(delta["SP-RAIL"], ("RAIL-TRUST-011", "RAIL-TRUST-015"))
        self.assertEqual(delta["SP-ENERGY"], ("ENERGY-CORE-021", "ENERGY-CORE-020"))

    def test_matching_labels_do_not_grant_authority(self):
        pins = snapshot()
        labels = {r["moduleId"]: r["baseline"] for r in pins["modules"]}
        for row in self.archive["modules"]:
            row["baseline"] = labels[row["moduleId"]]
        result = compare(self.archive, pins)
        self.assertEqual(result["differences"], [])
        self.assertEqual(result["decision"], "NO_GO")
        self.assertIs(result["operationalReady"], False)

    def test_incomplete_archive_rejected(self):
        self.archive["modules"].pop()
        with self.assertRaises(InventoryError):
            compare(self.archive, snapshot())
