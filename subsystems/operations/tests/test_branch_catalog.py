import unittest

from subsystems.operations.branch_catalog import BRANCHES, snapshot, validate_snapshot
from subsystems.operations.ops_core import InventoryError, MODULE_IDS


class BranchCatalogTests(unittest.TestCase):
    def test_exact_pins(self):
        rows = snapshot()["modules"]
        self.assertEqual(MODULE_IDS, set(BRANCHES))
        self.assertEqual(len({(r["moduleId"], r["sha"]) for r in rows}), 9)
        self.assertEqual(len({r["branch"] for r in rows}), 9)

    def test_reject_duplicate_missing_or_misbound_module(self):
        for change in (lambda r: r.pop(), lambda r: r.append(r[0]),
                       lambda r: r.__setitem__(1, r[0]),
                       lambda r: r[0].update(branch=r[1]["branch"])):
            data = snapshot()
            change(data["modules"])
            with self.assertRaises(InventoryError):
                validate_snapshot(data)

    def test_reject_bad_pin(self):
        for value in (None, "", "0" * 40, "x" * 40, "abcdef0", "a" * 40 + "\n"):
            data = snapshot()
            data["modules"][0]["sha"] = value
            with self.assertRaises(InventoryError):
                validate_snapshot(data)
