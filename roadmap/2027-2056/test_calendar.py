import unittest
from datetime import date, timedelta

from calendar_plan import rows, TEAMS


class CalendarTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len({name for group in TEAMS for name in group}), 36)
        for n, (day, key, area, title, month, goal, parent, kind) in enumerate(rows(), 1):
            delta = max(0, (n - 7) // 6)
            self.assertEqual(day, (date(2027, 1, 1) + timedelta(days=delta)).isoformat())
            self.assertEqual(key, f"SP-{n:05}")
            self.assertEqual(parent, f"SP-{n-1:05}" if n % 2 == 0 else "")
            self.assertTrue(all((area, title, month, goal)))
            self.assertEqual(kind, "launch" if n <= 12 else "plan")
        self.assertEqual((n, day), (65754, "2056-12-31"))
