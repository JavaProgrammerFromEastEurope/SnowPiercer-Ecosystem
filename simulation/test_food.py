import unittest
from dataclasses import replace

from simulation import food as f

LOT = f.Lot("L1", "farm-1", "fish", True, 100)


class ChainTests(unittest.TestCase):
    def test_quality(self):
        self.assertTrue(LOT.eligible(90))
        self.assertFalse(LOT.eligible(100))
        for bad in ({"source": " "}, {"quality_ok": 1}, {"kind": "other"},
                    {"code": ""}, {"expires": True}):
            self.assertFalse(replace(LOT, **bad).eligible(10))
