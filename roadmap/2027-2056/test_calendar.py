import unittest
from datetime import date, timedelta

from calendar_plan import rows, TEAMS, AREAS
from collections import Counter
from itertools import islice


class CalendarTests(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(len(AREAS), 38)
        self.assertEqual(len(set(AREAS)), 38)
        self.assertEqual(AREAS[:36], sum(TEAMS, ()))
        first = list(islice(rows(), 12 + 38 * 6))
        counts = Counter()
        for start in range(12, len(first), 6):
            areas = [r[2] for r in first[start:start+6]]
            self.assertEqual(areas[::2], areas[1::2])
            self.assertEqual(len(set(areas)), 3)
            counts.update(areas[::2])
        self.assertEqual(counts, Counter({area: 3 for area in AREAS}))
        self.assertEqual([r[2] for r in first[12:24:2]], list(TEAMS[0] + TEAMS[1]))
        self.assertEqual([(r[0], r[1], r[2]) for r in first[84:90]], [
            ("2027-01-14", f"SP-{n:05}", area)
            for n, area in enumerate(["HIVE Station Infrastructure"] * 2 +
                                     ["HIVE Drone Transportation"] * 2 +
                                     ["Smart Agriculture"] * 2, 85)])

    def test_calendar(self):
        self.assertEqual(len({name for group in TEAMS for name in group}), 36)
        for n, (day, key, area, title, month, goal, parent, kind) in enumerate(rows(), 1):
            delta = max(0, (n - 7) // 6)
            if n > 12:
                self.assertEqual(area, AREAS[((n - 13) // 2) % 38])
            self.assertEqual(day, (date(2027, 1, 1) + timedelta(days=delta)).isoformat())
            self.assertEqual(key, f"SP-{n:05}")
            self.assertEqual(parent, f"SP-{n-1:05}" if n % 2 == 0 else "")
            self.assertTrue(all((area, title, month, goal)))
            self.assertEqual(kind, "launch" if n <= 12 else "plan")
        self.assertEqual((n, day), (65754, "2056-12-31"))
