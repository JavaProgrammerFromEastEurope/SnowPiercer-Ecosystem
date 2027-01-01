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

    def test_welfare(self):
        self.assertTrue(f.ready(replace(LOT, kind="crop"), 20))
        self.assertTrue(f.ready(LOT, 20, self.report))
        for bad in (None, replace(self.report, lot="other"),
                    replace(self.report, observed=21),
                    replace(self.report, valid_until=20)):
            self.assertFalse(f.ready(LOT, 20, bad))
        for field in ("health", "water", "nutrition", "sanitation"):
            self.assertFalse(f.ready(LOT, 20, replace(self.report, **{field: 0})))

    report = f.Welfare("L1", 10, 80, True, True, True, True)

    route = f.Route("station", 200, 200, 500, 500, True)

    def test_zone(self):
        self.assertTrue(self.route.available())
        for bad in ({"distance_m": 201}, {"distance_m": -1}, {"payload_g": 501},
                    {"allowed": False}, {"capacity_g": True}, {"destination": ""}):
            self.assertFalse(replace(self.route, **bad).available())

    order = f.Order("order-A", LOT, route, 450, 20)

    def test_inventory(self):
        market = f.Market()
        self.assertFalse(market.reserve(self.order))
        self.assertFalse(market.reserve(replace(self.order, cents=0), self.report))
        closed = replace(self.route, allowed=False)
        self.assertFalse(market.reserve(replace(self.order, route=closed), self.report))
        self.assertTrue(market.reserve(self.order, self.report))
        self.assertTrue(market.reserve(self.order, self.report))
        self.assertFalse(market.reserve(replace(self.order, key="B"), self.report))
        self.assertFalse(market.reserve(replace(self.order, cents=50), self.report))
