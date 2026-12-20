import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from strength_rotation import MAIN_ROTATION, SHORT_ROTATION, rotation_for_week


class StrengthRotationTest(unittest.TestCase):
    def test_before_start_is_legacy(self):
        self.assertIsNone(rotation_for_week(date(2026, 12, 14)))  # W51

    def test_adjacent_weeks_differ_and_cycle_four(self):
        monday = date(2026, 12, 21)  # W52
        seen = [rotation_for_week(monday + timedelta(weeks=i)) for i in range(8)]
        for prev, cur in zip(seen, seen[1:]):
            self.assertNotEqual(prev[0], cur[0])
            self.assertNotEqual(prev[1], cur[1])
        self.assertEqual(seen[0], seen[4])
        self.assertEqual({m for m, _ in seen[:4]}, {"A", "B", "C", "D"})
        self.assertEqual({s for _, s in seen[:4]}, {1, 2, 3, 4})

    def test_main_and_short_exercises_mostly_distinct(self):
        for i in range(4):
            main, short = rotation_for_week(date(2026, 12, 21) + timedelta(weeks=i))
            main_names = {n for n, _, _ in MAIN_ROTATION[main]}
            short_names = {n for n, _, _ in SHORT_ROTATION[short]}
            self.assertLessEqual(len(main_names & short_names), 1)

    def test_all_rows_have_dose_and_query(self):
        for rows in list(MAIN_ROTATION.values()) + list(SHORT_ROTATION.values()):
            self.assertGreaterEqual(len(rows), 5)
            for name, dose, query in rows:
                self.assertTrue(name and dose and query)


if __name__ == "__main__":
    unittest.main()
