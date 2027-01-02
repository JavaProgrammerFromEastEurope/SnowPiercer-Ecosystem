import unittest
from dataclasses import replace

from simulation.factory import Arrival, Farm, Intake, Registry, Window
from simulation.food import Lot, Welfare


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.site = Farm("field", "crop", "north", True)
        self.lot = Lot("A", "field", "crop", True, 50)

    def test_registry(self):
        self.assertIsNone(self.registry.origin(self.lot))
        for _ in range(2):
            self.assertTrue(self.registry.register(self.site))
        self.assertFalse(self.registry.register(replace(self.site, zone="south")))
        self.assertEqual(self.registry.origin(self.lot), self.site)
        self.assertIsNone(self.registry.origin(replace(self.lot, kind="fish")))

    def test_unknown(self):
        for bad in (dict(owned=1), dict(owned=False), dict(site=" "),
                    dict(kind="invalid"), dict(zone="")):
            self.assertFalse(self.registry.register(replace(self.site, **bad)))
        self.assertIsNone(self.registry.origin(self.lot))


class IntakeTests(unittest.TestCase):
    def setUp(self):
        registry = Registry()
        registry.register(Farm("field", "crop", "north", True))
        self.stock = Intake(registry)
        self.slot = Window(1, 5, "stop-A", "north", True)
        self.stock.schedule(self.slot)
        self.a = Arrival("T", Lot("A", "field", "crop", True, 50), self.slot, "C")

    def test_receipt(self):
        self.assertEqual(self.stock.receive(self.a, 5), "ON_BOARD")
        self.assertEqual(self.stock.receive(self.a, 6), "REPLAY")
        new = replace(self.a.lot, code="B")
        for conflict in (replace(self.a, trip="U", confirmation="D"),
                         replace(self.a, lot=new, confirmation="D"),
                         replace(self.a, lot=new, trip="U")):
            self.assertEqual(self.stock.receive(conflict, 5), "CONFLICT")
        self.assertIsNone(self.stock.received("B"))
        self.assertEqual(self.stock.received("A"), self.a)

    def test_move(self):
        moved = replace(self.slot, revision=2, position="stop-B")
        self.assertTrue(self.stock.schedule(moved))
        self.assertFalse(self.stock.schedule(self.slot))
        self.assertEqual(self.stock.receive(self.a, 5), "WINDOW_HOLD")
        self.assertEqual(self.stock.receive(replace(self.a, planned=moved), 5), "ON_BOARD")

    def test_refusals(self):
        for change in (dict(source="other"), dict(expires=5), dict(quality_ok=False)):
            self.assertNotEqual(self.stock.receive(
                replace(self.a, lot=replace(self.a.lot, **change)), 5), "ON_BOARD")
        self.assertEqual(self.stock.receive(self.a, 4), "WINDOW_HOLD")
        self.assertEqual(self.stock.receive(replace(self.a, confirmation=""), 5), "INVALID")
        for n, change in enumerate((dict(open=False), dict(zone="south")), 2):
            window = replace(self.slot, revision=n, **change)
            self.stock.schedule(window)
            self.assertEqual(self.stock.receive(replace(self.a, planned=window), 5), "WINDOW_HOLD")
        self.assertIsNone(self.stock.received("A"))


class AnimalTests(unittest.TestCase):
    def setUp(self):
        registry = Registry()
        registry.register(Farm("hen", "poultry", "east", True))
        self.stock = Intake(registry)
        slot = Window(1, 8, "platform", "east", True)
        self.stock.schedule(slot)
        self.a = Arrival("T", Lot("P", "hen", "poultry", True, 50), slot, "C")
        self.report = Welfare("P", 4, 10, True, True, True, True, "hen", "poultry")

    def test_scoped_report(self):
        for field in ("source", "kind", "lot"):
            report = replace(self.report, **{field: "other"})
            self.assertEqual(self.stock.receive(self.a, 8, report), "QUALITY_HOLD")
            self.assertIsNone(self.stock.received("P"))
        self.assertEqual(self.stock.receive(self.a, 8, self.report), "ON_BOARD")

    def test_alert_history(self):
        failed = replace(self.report, health=0, water=None, sanitation=False)
        for _ in range(2):
            self.assertEqual(self.stock.receive(self.a, 8, failed), "QUALITY_HOLD")
        self.assertEqual(self.stock.alerts(), (
            (8, "P", "hen", "poultry", ("water.missing", "sanitation.violation", "health.invalid")),
        ))
        self.assertEqual(self.stock.receive(self.a, 8, self.report), "ON_BOARD")
        self.assertEqual(len(self.stock.alerts()), 1)

    def test_report_errors(self):
        self.stock.receive(self.a, 8)
        self.stock.receive(self.a, 8, replace(self.report, valid_until=8))
        self.stock.receive(self.a, 8, replace(self.report, source="other"))
        self.assertEqual([a[-1] for a in self.stock.alerts()],
                         [("NO_REPORT",), ("OUTSIDE_VALIDITY",), ("WRONG_SUBJECT",)])
