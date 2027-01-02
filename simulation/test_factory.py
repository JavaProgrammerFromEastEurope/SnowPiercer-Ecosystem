import unittest
from dataclasses import replace

from simulation.factory import Farm, Registry
from simulation.food import Lot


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
