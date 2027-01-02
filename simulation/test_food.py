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

    box = f.Product("box", True, True, 100)
    order = f.Order("order-A", box, route, 450, 20)

    def stocked(self):
        market = f.Market()
        slot = f.Window(1, 12, "dock", "zone", True)
        market.schedule(slot)
        crop = f.Lot("L2", "field", "crop", True, 100)
        for lot in (LOT, crop):
            market.registry.register(f.Farm(lot.source, lot.kind, "zone", True))
            event = f.Arrival("trip"+lot.code, lot, slot, "ack"+lot.code)
            self.assertEqual(market.receive(event, 12, self.report), "ON_BOARD")
        self.assertTrue(market.produce(f.Batch(("L1",), (self.box,), 15), self.report))
        return market

    def test_inventory(self):
        market = self.stocked()
        self.assertFalse(market.reserve(self.order))
        self.assertFalse(market.reserve(replace(self.order, cents=0), self.report))
        closed = replace(self.route, allowed=False)
        self.assertFalse(market.reserve(replace(self.order, route=closed), self.report))
        self.assertTrue(market.reserve(self.order, self.report))
        self.assertTrue(market.reserve(self.order, self.report))
        self.assertFalse(market.reserve(replace(self.order, key="B"), self.report))
        self.assertFalse(market.reserve(replace(self.order, cents=50), self.report))

    def test_pay(self):
        m = self.stocked()
        self.assertTrue(m.reserve(self.order, self.report))
        for args in (("bad", "R", 450, 25), ("order-A", "R", 449, 25),
                     ("order-A", "", 450, 25), ("order-A", "R", 450, 19),
                     ("order-A", "R", 450, 80)):
            self.assertFalse(m.pay(*args, self.report))
        for _ in range(2):
            self.assertTrue(m.pay("order-A", "R", 450, 25, self.report))
        self.assertFalse(m.pay("order-A", "R2", 450, 25, self.report))
        crop = replace(self.box, code="plant")
        self.assertTrue(m.produce(f.Batch(("L2",), (crop,), 16)))
        self.assertTrue(m.reserve(replace(self.order, key="B", lot=crop)))
        self.assertFalse(m.pay("B", "R", 450, 26))

    def test_delivery(self):
        self.assertEqual(f.demo(), dict(reserved=True, unpaid="PAYMENT_REQUIRED",
                                        paid=True, hold="QUALITY_HOLD",
                                        event="SIMULATED_DISPATCH", repeat="DUPLICATE",
                                        operationalReady=False))

    def test_revalidate(self):
        market = self.stocked()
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

    def test_factory_gate(self):
        m = self.stocked()
        for item in (LOT, replace(self.box, expires=110), replace(self.box, code="fake")):
            self.assertFalse(m.reserve(replace(self.order, lot=item), self.report))
        self.assertFalse(m.reserve(replace(self.order, created=14), self.report))
        plant = replace(self.box, code="plant")
        for item in (replace(plant, quality_ok=1), replace(plant, packaged=False), self.box):
            self.assertFalse(m.produce(f.Batch(("L2",), (item,), 16)))
        for inputs in (("absent",), ("L2", "L2"), ("L1",)):
            self.assertFalse(m.produce(f.Batch(inputs, (plant,), 16), self.report))
        self.assertTrue(m.produce(f.Batch(("L2",), (plant,), 16)))
        self.assertTrue(m.reserve(self.order, self.report))
        self.assertFalse(m.produce(f.Batch(("box",), (replace(plant, code="X"),), 21), self.report))

    def test_recall_gates(self):
        for code in ("L1", "box"):
            m = self.stocked()
            self.assertFalse(m.recall("unknown"))
            self.assertTrue(m.recall(code))
            self.assertFalse(m.reserve(self.order, self.report))
            m = self.stocked()
            self.assertTrue(m.reserve(self.order, self.report))
            self.assertTrue(m.recall(code))
            self.assertFalse(m.pay("order-A", "R", 450, 25, self.report))
            m = self.stocked()
            self.assertTrue(m.reserve(self.order, self.report))
            self.assertTrue(m.pay("order-A", "R", 450, 25, self.report))
            self.assertTrue(m.recall(code))
            self.assertEqual(m.dispatch("order-A", 26, self.route, self.report,
                                        cold_chain_ok=True), "QUALITY_HOLD")

    def test_trace_split_merge_and_replay(self):
        m = self.stocked()
        a, b, c, d, e = (replace(self.box, code=x) for x in "abcde")
        reports = {"L1": self.report}
        self.assertTrue(m.produce(f.Batch(("box",), (a, b, c), 16), reports))
        self.assertTrue(m.produce(f.Batch(("b", "c"), (d,), 17), reports))
        self.assertTrue(m.produce(f.Batch(("L2",), (e,), 17)))
        for item in (a, d, e):
            key = "order-" + item.code
            self.assertTrue(m.reserve(replace(self.order, key=key, lot=item), reports))
            self.assertTrue(m.pay(key, "r-" + key, 450, 21, reports))
        self.assertEqual(m.dispatch("order-a", 22, self.route, reports,
                                    cold_chain_ok=True), "SIMULATED_DISPATCH")
        for _ in range(2):
            self.assertTrue(m.recall("L1"))
        self.assertEqual(m.recall_log(), (
            f.Recall("L1", ("L1", "a", "b", "box", "c", "d"),
                     ("order-a", "order-d"), ("order-a",)),
        ))
        self.assertEqual(m.dispatch("order-d", 23, self.route, reports,
                                    cold_chain_ok=True), "QUALITY_HOLD")
        self.assertEqual(m.dispatch("order-e", 23, self.route, reports,
                                    cold_chain_ok=True), "SIMULATED_DISPATCH")

    def test_recalled_input_cannot_gain_children(self):
        m = self.stocked()
        self.assertTrue(m.recall("box"))
        self.assertFalse(m.produce(f.Batch(("box", "L2"), (replace(self.box, code="a"),), 18),
                                   self.report))
        self.assertTrue(m.recall("box"))
        self.assertFalse(m.recall("a"))
        self.assertEqual(m.recall_log(), (f.Recall("box", ("box",), (), ()),))
