"""Sub-11 benchmark advice is generated from measured data (2026-12-10).

The three sport reminders and the summary in the dashboard benchmark section
used to be hardcoded strings; they are now produced by
estimator_226.build_benchmark_advice() from computed metrics. These tests
pin the current-window wording and the data-follows-bottleneck behaviour.
"""
import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.estimator_226 import (
    attach_recorded_long_ride_if,
    benchmark_metrics_from_result,
    build_benchmark_advice,
    calculate_dynamic_226_estimate,
)

BASE = dict(
    css_sec_per_100m=113,
    swim_avg_km=8.81, bike_avg_km=146.84, run_avg_km=16.44,
    swim_fade_mins=0.0, bike_fade_mins=0.0, run_fade_mins=15.8,
    marathon_shape_score=54.8,
    long_rides=[
        {"date": "2026-12-05", "np_w": 179, "if_value": 0.835,
         "planned_if": 0.78, "distance_km": 111.08, "flags": []},
        {"date": "2026-11-28", "np_w": 193, "if_value": 0.899,
         "planned_if": 0.78, "distance_km": 88.11, "flags": ["low_tire"]},
    ],
    brick_pace_sec_per_km=301,
    longest_run_km=11.71,
    longest_run_note="800m 間歇課總里程（含暖身與休息），非連續長跑",
)


class TestBenchmarkAdvice(unittest.TestCase):
    def test_current_window_matches_measured_data(self):
        res = calculate_dynamic_226_estimate(date(2026, 12, 7))
        bench = res["benchmark_comparison"]
        swim = " ".join(bench["swim_advice"])
        bike = " ".join(bench["bike_advice"])
        run = " ".join(bench["run_advice"])
        # swim: measured CSS 1:53 meets the 1h12m blueprint pace (~1:54)
        self.assertIn("1:53", swim)
        self.assertIn("1:54", swim)
        self.assertIn("8.81", swim)
        # bike: long-ride NP 179/193W, IF 0.83/0.90 vs 140-145W target
        self.assertIn("179", bike)
        self.assertIn("193", bike)
        self.assertIn("0.83", bike)
        self.assertIn("0.90", bike)
        # run: 16.4km is 47% of the 35km benchmark, fade 15.8, shape 54.8
        self.assertIn("16.4", run)
        self.assertIn("47%", run)
        self.assertIn("15.8", run)
        self.assertIn("54.8", run)
        self.assertIn("11.7", run)
        self.assertIn("5:01", run)
        # summary names the computed bottleneck
        self.assertIn("全馬仍是 Sub-11 的最關鍵瓶頸", bench["sub11_coach_advice"])
        # old hardcoded strings must be gone
        self.assertNotIn("單車有氧基礎相當優異", bench["sub11_coach_advice"])
        self.assertNotIn("1:42", swim)
        for text in (bench["swim_advice"] + bench["bike_advice"]
                     + bench["run_advice"] + [bench["sub11_coach_advice"]]):
            self.assertNotIn("<", text)
            self.assertNotIn(">", text)

    def test_swim_css_below_blueprint_says_so(self):
        m = dict(BASE, css_sec_per_100m=120)
        advice = build_benchmark_advice(m)
        swim = " ".join(advice["swim_advice"])
        self.assertIn("2:00", swim)
        self.assertIn("慢約 6 秒/100m", swim)
        self.assertIn("未達藍圖配速", advice["summary"])

    def test_bottleneck_follows_data(self):
        # run fixed (35km, low fade, high shape), bike volume halved:
        # the bottleneck must move from run to bike.
        m = dict(BASE, run_avg_km=35.0, run_fade_mins=2.0,
                 marathon_shape_score=82.0, bike_avg_km=60.0,
                 bike_fade_mins=12.0)
        advice = build_benchmark_advice(m)
        self.assertIn("單車是目前最關鍵瓶頸", advice["summary"])
        self.assertNotIn("全馬仍是 Sub-11 的最關鍵瓶頸", advice["summary"])

    def test_no_data_falls_back_neutral(self):
        advice = build_benchmark_advice({})
        self.assertIn("尚無", advice["swim_advice"][0])
        self.assertIn("尚無", advice["summary"])
        for text in (advice["swim_advice"] + advice["bike_advice"]
                     + advice["run_advice"]):
            self.assertNotIn("1:53", text)
            self.assertNotIn("179", text)

    def test_no_long_rides_says_so(self):
        m = dict(BASE, long_rides=[])
        advice = build_benchmark_advice(m)
        self.assertIn("尚無長騎實測 NP", advice["bike_advice"][0])

    def test_recorded_if_attached_by_date(self):
        rides = attach_recorded_long_ride_if([
            {"date": "2026-12-05", "np_w": 179},
            {"date": "2026-12-20", "np_w": 170},
        ])
        self.assertEqual(rides[0]["if_value"], 0.835)
        self.assertEqual(rides[0]["planned_if"], 0.78)
        self.assertIsNone(rides[1].get("if_value"))

    def test_metrics_from_result_round_trips(self):
        res = calculate_dynamic_226_estimate(date(2026, 12, 7))
        metrics = benchmark_metrics_from_result(res)
        self.assertEqual(metrics["css_sec_per_100m"], 113)
        self.assertEqual(metrics["run_avg_km"], 16.44)
        self.assertEqual(metrics["marathon_shape_score"], 54.8)
        self.assertEqual(len(metrics["long_rides"]), 2)
        self.assertEqual(metrics["long_rides"][0]["if_value"], 0.835)
        self.assertEqual(metrics["brick_pace_sec_per_km"], 301)
        self.assertEqual(metrics["longest_run_km"], 11.71)


if __name__ == "__main__":
    unittest.main()
