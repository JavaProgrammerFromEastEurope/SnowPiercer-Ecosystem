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
                    replace(self.report, source="other"),
                    replace(self.report, kind="poultry"),
                    replace(self.report, observed=21),
                    replace(self.report, valid_until=20)):
            self.assertFalse(f.ready(LOT, 20, bad))
        for field in ("health", "water", "nutrition", "sanitation"):
            self.assertFalse(f.ready(LOT, 20, replace(self.report, **{field: 0})))

    report = f.Welfare("L1", 10, 80, True, True, True, True, "farm-1", "fish")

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

    def test_pay(self):
        m = f.Market()
        self.assertTrue(m.reserve(self.order, self.report))
        for args in (("bad", "R", 450, 25), ("order-A", "R", 449, 25),
                     ("order-A", "", 450, 25), ("order-A", "R", 450, 19),
                     ("order-A", "R", 450, 80)):
            self.assertFalse(m.pay(*args, self.report))
        for _ in range(2):
            self.assertTrue(m.pay("order-A", "R", 450, 25, self.report))
        self.assertFalse(m.pay("order-A", "R2", 450, 25, self.report))
        crop = replace(LOT, code="L2", kind="crop")
        self.assertTrue(m.reserve(replace(self.order, key="B", lot=crop)))
        self.assertFalse(m.pay("B", "R", 450, 26))

    def test_delivery(self):
        self.assertEqual(f.demo(), dict(reserved=True, unpaid="PAYMENT_REQUIRED",
                                        paid=True, hold="QUALITY_HOLD",
                                        event="SIMULATED_DISPATCH", repeat="DUPLICATE",
                                        operationalReady=False))

    def test_revalidate(self):
        market = f.Market()
        self.assertTrue(market.reserve(self.order, self.report))
        self.assertTrue(market.pay("order-A", "R", 450, 25, self.report))
        for now, route, event in [
            (24, self.route, "CLOCK_HOLD"),
            (30, replace(self.route, destination="other"), "ROUTE_HOLD"),
            (30, replace(self.route, allowed=False), "ROUTE_HOLD"),
            (80, self.route, "QUALITY_HOLD"),
        ]:
            self.assertEqual(market.dispatch("order-A", now, route, self.report,
                                             cold_chain_ok=True), event)
