import unittest
from datetime import date, timedelta
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from weekly_review import build_weekly_training_reviews, coaching_messages, build_weekly_coach_html

def event(day, sport="Run", actual=60, planned=60, distance=5, **extra):
    return {"date": day, "type": sport, "actual_time": actual, "planned_time": planned, "actual_dist": distance, **extra}

class WeeklyReviewTests(unittest.TestCase):
    def test_minutes_sports_and_total(self):
        cache={"s":event("2026-09-28","Swim",30),"b":event("2026-09-29","Bike",90),"r":event("2026-09-30","Run",60),"other":event("2026-09-30","Strength",500)}
        r=build_weekly_training_reviews(cache,2026,date(2026,10,24))[40]
        self.assertEqual(r["hours"],{"swim":.5,"bike":1.5,"run":1.0,"total":3.0})
        self.assertEqual(r["sessions"],{"swim":1,"bike":1,"run":1})

    def test_no_data_is_not_zero(self):
        reviews=build_weekly_training_reviews({},2026,date(2026,10,24))
        # 2026 是 53 週的 ISO 年，W53（12/28–12/31）須存在（2026-12-10 修）；
        # 無 W53 的年份（如 2025）仍為 52 週。
        self.assertEqual(len(reviews),53)
        self.assertEqual(reviews[53]["monday"],"2026-12-28")
        self.assertEqual(len(build_weekly_training_reviews({},2025,date(2025,12,31))),52)
        self.assertTrue(all(v is None for v in reviews[1]["hours"].values()))
        self.assertIsNone(reviews[50]["hours"]["total"])
        self.assertTrue(reviews[50]["is_future"])

    def test_future_actual_excluded_and_current_partial(self):
        cache={"past":event("2026-10-20","Run",30,60),"future":event("2026-10-25","Run",200,60)}
        r=build_weekly_training_reviews(cache,2026,date(2026,10,24))[43]
        self.assertEqual(r["hours"]["total"],.5)
        self.assertEqual(r["planned_hours"]["total"],2)
        self.assertTrue(r["is_partial"])
        self.assertIsNone(r["trend_pct"])
        self.assertIn("本週進行中",coaching_messages(r)["summary"])

    def test_original_plan_and_iso_year(self):
        cache={"iso":event("2025-12-29","Run",60,10,original_plan={"planned_time":120}),"wrongyear":event("2025-01-01","Run",900,900)}
        r=build_weekly_training_reviews(cache,2026,date(2026,10,24))[1]
        self.assertEqual(r["hours"]["total"],1)
        self.assertEqual(r["planned_hours"]["total"],2)
        self.assertEqual(r["completion_pct"],50)

    def test_missing_time_never_shown_as_complete(self):
        r=build_weekly_training_reviews({"x":event("2026-09-28","Run",0,60,10)},2026,date(2026,10,24))[40]
        self.assertEqual(r["missing_time_count"],1)
        self.assertIsNone(r["hours"]["run"])
        self.assertIsNone(r["hours"]["total"])
        self.assertIsNone(r["completion_pct"])
        self.assertIn("缺少實際時間","".join(coaching_messages(r)["analysis"]))

    def test_prior_trend_no_lookahead(self):
        cache={}
        for week in [36,37,38,39,40]:
            cache[str(week)]=event(date.fromisocalendar(2026,week,2).isoformat(),"Run",60 if week<40 else 120)
        reviews=build_weekly_training_reviews(cache,2026,date(2026,10,24))
        self.assertEqual(reviews[40]["previous_four_mean_hours"],1)
        self.assertEqual(reviews[40]["trend_pct"],100)
        baseline=coaching_messages(reviews[40])
        cache["later"]=event("2026-10-06","Run",999)
        self.assertEqual(coaching_messages(build_weekly_training_reviews(cache,2026,date(2026,10,24))[40]),baseline)

    def test_week_specific_advice_and_safe_phase(self):
        cache={"a":event("2026-09-22","Swim",30,60),"b":event("2026-09-29","Bike",180,90)}
        reviews=build_weekly_training_reviews(cache,2026,date(2026,10,24))
        first=coaching_messages(reviews[39])
        second=coaching_messages(reviews[40],"Taper 1")
        self.assertNotEqual(first,second)
        self.assertTrue(any("減量" in x for x in second["advice"]))
        html=build_weekly_coach_html(reviews[40],"<img src=x>Taper")
        self.assertNotIn("<img",html)
        self.assertIn("W40",html)
        self.assertIn("騎車",html)

    def _w50_review(self):
        cache={"run":event("2026-12-08","Run",68,34,8.77),
               "swim":event("2026-12-09","Swim",57,60,2.8),
               "bike":event("2026-12-10","Bike",45,45,1.16)}
        return build_weekly_training_reviews(cache,2026,date(2026,12,10))[50]

    def _w50_measured(self):
        return {"sessions":[
            {"date":"2026-12-08","sport":"Run","title":"1000m x4 閾值跑",
             "tss":60.7,"planned_tss":30.35,"planned_if":0.49,"actual_if":0.69,
             "avg_hr":182,"rpe":6,"note":"最後 200m 需咬牙"},
            {"date":"2026-12-09","sport":"Swim","title":"恢復游",
             "tss":77.55,"planned_tss":91.2,"avg_hr":111,"note":"恢復游"},
            {"date":"2026-12-10","sport":"Bike","title":"Endurance 45",
             "tss":32.26,"planned_tss":32.4,"rpe":2,
             "planned_minutes":45,"actual_minutes":45,
             "tss_achievement_pct":99.6},
            {"date":"2026-12-08","sport":"Bike","title":"短騎",
             "tss":5.42,"planned_tss":5.0},
            {"date":"2026-12-05","sport":"Bike","title":"長騎",
             "tss":273.34,"planned_tss":273.8,"planned_if":0.78,"actual_if":0.83,
             "note":"長騎 111.08 km"}],
            "body_signals":[
            {"date":"2026-12-03","text":"Garmin 顯示身體緊繃"},
            {"date":"2026-12-08","text":"左膝無不適"}],
            "fitness_snapshot":{"date":"2026-12-10","fitness_ctl":91,"fatigue_atl":84,"form_tsb":-1}}

    def test_measured_weekly_findings(self):
        msgs=coaching_messages(self._w50_review(),"Base 1 - Week 4 (Recovery)",
                               measured=self._w50_measured())
        self.assertTrue(msgs["has_measured"])
        joined="".join(msgs["analysis"]+msgs["advice"]+[s["advice"] for s in msgs["sports"]])
        # Weekly TSS total counts only in-week sessions: 60.7+77.55+32.26+5.42.
        self.assertIn("175.93",joined)
        self.assertNotIn("273.34",joined)
        self.assertIn("計畫 IF 僅 0.49",joined)
        self.assertIn("恢復游",joined)
        self.assertIn("111",joined)
        self.assertIn("精準達標",joined)
        self.assertIn("5.42",joined)
        # Prior-week body signal is kept but tagged; in-week signal is not.
        self.assertIn("12/03（上週）",joined)
        self.assertIn("12/08：左膝無不適",joined)
        self.assertIn("Fitness 91",joined)
        self.assertIn("Form 為 -1",joined)
        # W50 is a recovery week, so the deload wording applies here...
        self.assertIn("本週減量週正好降載",joined)
        # ...but a build week with the same warning signals must not be
        # described as a recovery week.
        build=coaching_messages(self._w50_review(),"Base 1 - Week 3",
                                measured=self._w50_measured())
        self.assertNotIn("減量週正好降載",
                         "".join(build["analysis"]+build["advice"]))
        html=build_weekly_coach_html(self._w50_review(),"Base 1 - Week 4 (Recovery)",
                                     measured=self._w50_measured())
        self.assertIn("已納入 TrainingPeaks 實測細節",html)
        self.assertNotIn("不包含未提供的心率",html)

    def test_no_measured_fallback_has_no_physiology_claims(self):
        msgs=coaching_messages(self._w50_review())
        self.assertFalse(msgs["has_measured"])
        joined="".join(msgs["analysis"]+msgs["advice"]+[s["advice"] for s in msgs["sports"]])
        for token in ("TSS","IF","心率","RPE","實測"):
            self.assertNotIn(token,joined)
        html=build_weekly_coach_html(self._w50_review())
        self.assertIn("不包含未提供的心率",html)
        self.assertNotIn("已納入",html)

    def test_measured_out_of_week_sessions_ignored(self):
        measured={"sessions":[
            {"date":"2026-12-05","sport":"Bike","title":"長騎","tss":273.34,
             "planned_tss":273.8}],
            "body_signals":[{"date":"2026-12-03","text":"Garmin 緊繃"}],
            "fitness_snapshot":{}}
        msgs=coaching_messages(self._w50_review(),measured=measured)
        joined="".join(msgs["analysis"]+msgs["advice"])
        self.assertNotIn("273",joined)
        self.assertNotIn("TSS",joined)
        self.assertIn("（上週）",joined)

if __name__=="__main__":
    unittest.main()
