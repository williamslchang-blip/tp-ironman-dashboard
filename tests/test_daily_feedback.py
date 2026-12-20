import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_web_dashboard import build_daily_feedback_cards


def event(day, sport="Run", title="課表"):
    return {"date": day, "type": sport, "summary": f"{sport}: {title}",
            "planned_time": 60, "planned_dist": 10,
            "actual_time": 60, "actual_dist": 10}


class DailyFeedbackWeekFilterTests(unittest.TestCase):
    def test_measured_sessions_outside_week_do_not_leak_in(self):
        # 2026-12-20 regression: W51 (12/14-12/20) showed 12/08-12/10
        # rows because measured sessions were synthesised unfiltered.
        events = [event("2026-12-15", "Bike", "AC 20\"x4"),
                  event("2026-12-19", "Run", "28k (輕鬆)")]
        measured = {"sessions": [
            {"date": "2026-12-08", "sport": "Run", "title": "上週閾值跑",
             "planned_minutes": 69, "actual_minutes": 68, "actual_km": 8.77},
            {"date": "2026-12-19", "sport": "Run", "title": "28k (輕鬆)",
             "planned_minutes": 180, "actual_minutes": 148, "actual_km": 22.0},
        ], "body_signals": []}
        html = build_daily_feedback_cards(
            events, measured, date(2026, 12, 14), date(2026, 12, 20))
        self.assertNotIn("12/08", html)
        self.assertNotIn("上週閾值跑", html)
        self.assertIn("12/15", html)
        self.assertIn("12/19", html)

    def test_measured_only_session_inside_week_still_shows(self):
        measured = {"sessions": [
            {"date": "2026-12-20", "sport": "Bike", "title": "4小時",
             "planned_minutes": 240, "actual_minutes": 120, "actual_km": 45.6},
        ], "body_signals": []}
        html = build_daily_feedback_cards(
            [], measured, date(2026, 12, 14), date(2026, 12, 20))
        self.assertIn("12/20", html)
        self.assertIn("4小時", html)


if __name__ == "__main__":
    unittest.main()
