from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_FILE = ROOT / "data" / "raw" / "calendar_cache.json"

# ---------------------------------------------------------------------------
# 實測錨定輸入 (MEASURED INPUTS) — 2026-12-10 拉取之 TrainingPeaks 實測數據
# 來源檔：~/workspace/training-analysis/2026-12-10-activities-14d.md
# （最近 14 天 2026-11-26～12-10，共 17 場完整細節；體能快照為同日截圖）
# 精確化體現在「輸入是實測值而非假設值」；預估區間維持模型原算法，不縮小。
# ---------------------------------------------------------------------------
# 游泳 CSS：甜甜課表自由式主項實游配速約 1:53/100m = 113 秒/100m。
# 注意：快取裡游泳平均速度 3.00 km/h（2:00/100m）是含技術段稀釋後的數字，
# 不要用它當 CSS。
MEASURED_CSS_SEC_PER_100M = 113
# 單車：FTP 215W（模型既有基底）；長騎實測 NP 179W（2026-12-05 台北～中角灣～台北
# 111.08km）與 NP 193W（2026-11-28 同路線 88.11km），皆高於比賽目標 IF 0.69
#（約 148W），顯示目標功率有餘裕。
MEASURED_FTP_W = 215
MEASURED_LONG_RIDE_NP_W_20261205 = 179  # 111.08km，IF 0.835，TSS 273.3
MEASURED_LONG_RIDE_NP_W_20261128 = 193  # 88.11km，IF 0.899
MEASURED_LONGEST_BIKE_KM = 111.08       # 2026-12-05，全期最長一騎
# 跑步：轉換跑實測 5:01/km（2026-12-03，3.98km／20 分鐘）；另一場 5:23/km
#（2026-11-26，3.71km／20 分鐘）。最長單次跑步 11.71km（2026-12-01 800m 間歇）。
MEASURED_BRICK_RUN_PACE_SEC_PER_KM = 301  # 5:01/km，2026-12-03 轉換跑
MEASURED_BRICK_RUN_PACE_SEC_PER_KM_20261126 = 323  # 5:23/km，2026-11-26 轉換跑
MEASURED_LONGEST_RUN_KM = 11.71           # 2026-12-01
# 長騎實測 IF（TrainingPeaks 記錄，2026-12-10 逐場分析）：注意 IF 以
# TrainingPeaks 內的 FTP 設定計算，不等於 NP / 模型 FTP 215W，引用時
# 用記錄值，不要自行用 NP / 215W 重算。
MEASURED_LONG_RIDE_IF_20261205 = 0.835  # 2026-12-05，NP 179W
MEASURED_LONG_RIDE_IF_20261128 = 0.899  # 2026-11-28，NP 193W
MEASURED_LONG_RIDE_PLANNED_IF = 0.78    # 兩場長騎課表計畫 IF 皆為 0.78
MEASURED_LONGEST_RUN_NOTE = "800m 間歇課總里程（含暖身與休息），非連續長跑"
# 長騎實測清單（與 validated_long_rides.json 內容一致；產生器會以該檔
# 的最新內容覆寫，見 generate_web_dashboard._refresh_benchmark_advice）。
MEASURED_LONG_RIDES = [
    {"date": "2026-12-05", "np_w": 179, "if_value": 0.835,
     "planned_if": 0.78, "distance_km": 111.08, "flags": []},
    {"date": "2026-11-28", "np_w": 193, "if_value": 0.899,
     "planned_if": 0.78, "distance_km": 88.11, "flags": ["low_tire"]},
]
# 體能快照（TrainingPeaks 截圖，2026-12-10）：Fitness 91／Fatigue 84／Form -1。
MEASURED_FITNESS = 91
MEASURED_FATIGUE = 84
MEASURED_FORM = -1
# 近 4 週均量（2026-11-09～12-06，快取實算）：游泳 8.81／單車 146.8／跑步 16.4 km/週；
# 執行率 71.2%（實際 2413 分鐘／計畫 3391 分鐘）；長騎 ≥120 分鐘 4 場、
# 長跑 ≥70 分鐘 4 場。跑步是瓶頸（週均 16.4km vs 目標 35km），馬拉松準備度約 55%。
MEASURED_4W_AVG_SWIM_KM = 8.81
MEASURED_4W_AVG_BIKE_KM = 146.8
MEASURED_4W_AVG_RUN_KM = 16.4
MEASURED_4W_EXEC_RATE_PCT = 71.2
MEASURED_INPUTS_DATE = "2026-12-10"
MEASURED_INPUTS_SOURCE = "TrainingPeaks API（2026-12-10 拉取，最近 14 天 17 場）+ TrainingPeaks 體能截圖（2026-12-10）"

# ---------------------------------------------------------------------------
# 歷年比賽成績校準 (RACE-HISTORY CALIBRATION) — 2026-12-12 起
# 資料：data/processed/race_history.json（使用者提供 Excel，2013–2026 共
# 26 場鐵人；由 scripts/build_race_history.py 結構化，異常場次已標註）。
# 問題：模型基底（游泳 71.6／單車 330／跑步 240 分）是 Sub-11 藍圖水準，
# 歷年比賽從未整組達成（226 最佳 11:38:24，2024 普悠瑪；各分項歷史最佳
# 拼湊亦僅 11:23）。直接用藍圖基底預估會系統性偏樂觀。
# 方法（透明、可重算）：每分項取「最近 3 場有效比賽分段平均」為實證水準，
# 校準偏移 = max(0, 實證水準 − 模型基底) × 0.5，四捨五入到分鐘，上限 30 分。
# 取一半的理由：差距一半視為結構性（開放水域損耗、比賽日執行、賽道條件），
# 一半假設可由 2027-04 澎湖賽前訓練、FTP 進步與配速紀律補上；不全額採用
# 歷史中位數（早期體能較低），也不過度擬合單一最佳場次（2024 普悠瑪）。
# 異常排除：游泳排除 2025 澎湖（35:49 疑縮短）；單車排除山路（尼斯、
# 蘭卡威）與爆掉場（2022 墾丁）；跑步排除爆掉（2022 CT、2022 墾丁）與
# 炎熱（蘭卡威）。缺檔或無有效數據時偏移為 0，維持原模型，不編造。
# ---------------------------------------------------------------------------
RACE_HISTORY_FILE = ROOT / "data" / "processed" / "race_history.json"
CALIBRATION_GAP_CLOSURE = 0.5
CALIBRATION_OFFSET_CAP_MINS = 30
_CALIBRATION_CACHE = None

_SPLIT_EXCLUSIONS = {
    "swim": {"swim_shortened_suspected"},
    "bike": {"mountain_course", "run_blowup"},
    "run": {"run_blowup", "heat"},
    "t1": {"transitions_not_recorded"},
    "t2": {"transitions_not_recorded"},
}


def _split_stats(races, split):
    """有效分段統計：場次、最佳、中位數、最近 3 場平均（分鐘）。"""
    excluded = _SPLIT_EXCLUSIONS[split]
    values = [r[f"{split}_mins"] for r in races
              if r.get(f"{split}_mins") is not None
              and not (set(r.get("flags", [])) & excluded)]
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    median = (ordered[mid] if len(ordered) % 2
              else (ordered[mid - 1] + ordered[mid]) / 2.0)
    recent = values[-3:]
    return {
        "n": len(values),
        "best_mins": round(min(values), 1),
        "median_mins": round(median, 1),
        "recent3_mean_mins": round(sum(recent) / len(recent), 1),
    }


def _calibration_offset(stats, base_mins):
    if not stats:
        return 0
    gap = stats["recent3_mean_mins"] - base_mins
    return int(min(CALIBRATION_OFFSET_CAP_MINS,
                   round(max(0.0, gap) * CALIBRATION_GAP_CLOSURE)))


def load_race_history_calibration(base_226: dict, base_703: dict) -> dict:
    """依歷年成績計算各分項校準偏移；base_* 為校準前基底（分鐘）。"""
    global _CALIBRATION_CACHE
    if _CALIBRATION_CACHE is not None:
        return _CALIBRATION_CACHE
    result = {"available": False, "offsets_226": {}, "offsets_703": {},
              "stats_226": {}, "stats_703": {},
              "bases_226": dict(base_226), "bases_703": dict(base_703)}
    try:
        with open(RACE_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    except Exception:
        _CALIBRATION_CACHE = result
        return result
    tri = history.get("triathlon", [])
    for cat, bases, off_key, stat_key in (
            ("226", base_226, "offsets_226", "stats_226"),
            ("113", base_703, "offsets_703", "stats_703")):
        races = [r for r in tri if r.get("category") == cat]
        for split in ("swim", "t1", "bike", "t2", "run"):
            stats = _split_stats(races, split)
            result[stat_key][split] = stats
            result[off_key][split] = _calibration_offset(stats, bases[split])

    def _pb(cat):
        rows = [r for r in tri if r.get("category") == cat and r.get("total_mins")]
        if not rows:
            return None
        best = min(rows, key=lambda r: r["total_mins"])
        return {"date": best["date"], "name": best["name"],
                "total": best["total"], "total_mins": best["total_mins"]}

    marathons = [r for r in history.get("running", [])
                 if r.get("distance_km") == 42.195 and r.get("time_mins")]
    marathon_pb = min(marathons, key=lambda r: r["time_mins"]) if marathons else None
    # 各分項歷史最佳拼湊（不同場次）：Sub-11 差距的誠實參照。
    best_splits = [result["stats_226"][s]["best_mins"]
                   for s in ("swim", "t1", "bike", "t2", "run")
                   if result["stats_226"].get(s)]
    result.update({
        "available": True,
        "source": history.get("source", ""),
        "method": ("每分項實證水準＝最近 3 場有效比賽分段平均；"
                   "校準偏移＝max(0, 實證水準−模型基底)×0.5（上限 30 分），"
                   "一半差距假設可由賽前訓練補上"),
        "gap_closure": CALIBRATION_GAP_CLOSURE,
        "exclusions": ("游泳排除 2025 澎湖（疑縮短）；單車排除山路（尼斯、蘭卡威）"
                       "與爆掉場（2022 CT、2022 墾丁）；跑步排除爆掉（2022 CT、2022 墾丁）"
                       "與炎熱（蘭卡威）"),
        "pb_226": _pb("226"),
        "pb_113": _pb("113"),
        "marathon_pb": ({"date": marathon_pb["date"], "name": marathon_pb["name"],
                         "time": marathon_pb["time"]} if marathon_pb else None),
        "marathon_count": len(marathons),
        "combined_best_splits_226_mins": (round(sum(best_splits), 1)
                                          if len(best_splits) == 5 else None),
        "total_offset_226_mins": sum(result["offsets_226"].values()),
        "total_offset_703_mins": sum(result["offsets_703"].values()),
    })
    _CALIBRATION_CACHE = result
    return result

def format_minutes(total_minutes: float) -> str:
    hours = int(total_minutes // 60)
    mins = int(round(total_minutes % 60))
    if mins == 60:
        hours += 1
        mins = 0
    return f"{hours:02d}:{mins:02d}"


# ---------------------------------------------------------------------------
# Sub-11 基準對比建議（2026-12-10 起改用實測數據生成，取代寫死文字）
# 藍圖（AGENTS.md 賽事體系）：游泳 1h12m｜單車 5h30m / 約 148W｜全馬 4h00m。
# 游泳標竿以藍圖 1h12m 為準（3.8km 約 1:54/100m）；舊儀表板卡片寫
# 1h05m–1h10m 與藍圖不符，已對齊（見 generate_web_dashboard.py）。
# 建議只用已算出的數字與實測錨定值；沒數據就誠實少寫，不編造。
# 生成的文字不含 '<'、'>'、'&'，可直接嵌進儀表板 HTML。
# ---------------------------------------------------------------------------
BLUEPRINT_SWIM_MINS = 72.0
BLUEPRINT_SWIM_PACE_SEC_PER_100M = BLUEPRINT_SWIM_MINS * 60.0 / 38.0  # ≈113.7
BLUEPRINT_BIKE_TARGET_W = 148  # 比賽目標瓦數（2026-12-11 使用者決定：FTP 215W 下 IF 0.69，約 148W；原 140–145W）
BLUEPRINT_BIKE_TARGET_IF = 0.69
BENCH_SWIM_KM_PER_WEEK = (7.0, 9.0)
BENCH_BIKE_KM_PER_WEEK = (120.0, 150.0)
BENCH_RUN_KM_PER_WEEK = 35.0


def _fmt_pace_100m(seconds: float) -> str:
    """113 -> '1:53'."""
    total = int(round(seconds))
    return f"{total // 60}:{total % 60:02d}"


def _fmt_pace_km(seconds: float) -> str:
    """301 -> '5:01'."""
    total = int(round(seconds))
    return f"{total // 60}:{total % 60:02d}"


def _flag_text(flag: str) -> str:
    return {"low_tire": "低胎壓"}.get(flag, flag)


def attach_recorded_long_ride_if(rides):
    """Attach recorded TrainingPeaks IFs to long rides by date.

    The recorded IF comes from the estimator's measured constants (e.g.
    2026-12-05 IF 0.835). Rides without a recorded IF keep if_value None
    and are judged on NP alone — never compute IF as NP / 215W, because
    TrainingPeaks uses its own FTP setting and the result would
    contradict the recorded IF.
    """
    by_date = {r.get("date", ""): r for r in MEASURED_LONG_RIDES}
    out = []
    for ride in rides or []:
        if not isinstance(ride, dict):
            continue
        row = dict(ride)
        known = by_date.get(str(row.get("date", "")))
        if known is not None:
            row.setdefault("if_value", known.get("if_value"))
            row.setdefault("planned_if", known.get("planned_if"))
        out.append(row)
    return out


def benchmark_metrics_from_result(result: dict) -> dict:
    """Extract build_benchmark_advice inputs from a
    calculate_dynamic_226_estimate return value."""
    result = result or {}
    mi = result.get("measured_inputs") or {}

    def _val(container, key):
        v = (container or {}).get(key)
        return v.get("value") if isinstance(v, dict) else v

    rides = []
    for r in (mi.get("long_ride_np_w") or []):
        if isinstance(r, dict) and r.get("value") is not None:
            rides.append({"date": r.get("date", ""), "np_w": r.get("value"),
                          "distance_km": None, "flags": []})
    rides = attach_recorded_long_ride_if(rides)
    return {
        "css_sec_per_100m": _val(mi, "swim_css_sec_per_100m"),
        "swim_avg_km": result.get("rolling_4w_avg_swim_km"),
        "bike_avg_km": result.get("rolling_4w_avg_bike_km"),
        "run_avg_km": result.get("rolling_4w_avg_run_km"),
        "swim_fade_mins": result.get("swim_fade_penalty_mins"),
        "bike_fade_mins": result.get("bike_fade_penalty_mins"),
        "run_fade_mins": result.get("run_fade_penalty_mins"),
        "marathon_shape_score": result.get("marathon_shape_score"),
        "long_rides": rides,
        "brick_pace_sec_per_km": _val(mi, "brick_run_pace_sec_per_km"),
        "longest_run_km": _val(mi, "longest_run_km"),
        "longest_run_note": MEASURED_LONGEST_RUN_NOTE,
    }


def build_benchmark_advice(metrics: dict) -> dict:
    """Generate data-driven Sub-11 benchmark advice from computed metrics.

    metrics keys (all optional; missing values fall back to neutral wording):
      css_sec_per_100m, swim_avg_km, bike_avg_km, run_avg_km,
      swim_fade_mins, bike_fade_mins, run_fade_mins,
      marathon_shape_score,
      long_rides: [{date, np_w, if_value?, planned_if?, distance_km?, flags?}],
      brick_pace_sec_per_km, longest_run_km, longest_run_note.
    Returns {"swim_advice": [...], "bike_advice": [...], "run_advice": [...],
             "summary": "..."}.
    """
    def _num(value, default=0.0):
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    css = metrics.get("css_sec_per_100m")
    css = float(css) if css is not None else None
    swim_avg = _num(metrics.get("swim_avg_km"))
    bike_avg = _num(metrics.get("bike_avg_km"))
    run_avg = _num(metrics.get("run_avg_km"))
    swim_fade = _num(metrics.get("swim_fade_mins"))
    bike_fade = _num(metrics.get("bike_fade_mins"))
    run_fade = _num(metrics.get("run_fade_mins"))
    shape = metrics.get("marathon_shape_score")
    shape = float(shape) if shape is not None else None
    rides = [r for r in (metrics.get("long_rides") or [])
             if isinstance(r, dict) and r.get("np_w") is not None]
    brick = metrics.get("brick_pace_sec_per_km")
    brick = float(brick) if brick is not None else None
    longest_run = metrics.get("longest_run_km")
    longest_run = float(longest_run) if longest_run is not None else None
    longest_note = str(metrics.get("longest_run_note") or "")

    has_data = (swim_avg > 0 or bike_avg > 0 or run_avg > 0
                or css is not None or bool(rides))
    if not has_data:
        neutral = ["尚無 4 週滾動數據，待數據累積後再判讀。"]
        return {
            "swim_advice": list(neutral),
            "bike_advice": list(neutral),
            "run_advice": list(neutral),
            "summary": "尚無 4 週滾動數據，無法判定瓶頸；先依課表執行並累積紀錄。",
        }

    # ---- Swim: measured CSS vs blueprint pace, volume vs 7.0–9.0km ----
    swim_advice = []
    bp_pace = _fmt_pace_100m(BLUEPRINT_SWIM_PACE_SEC_PER_100M)
    if css is None:
        swim_advice.append("尚無實測 CSS，游泳配速待實測數據確認；先以體感輕鬆有氧游、定位動作保持流暢。")
    else:
        css_text = _fmt_pace_100m(css)
        predicted = 38.0 * css / 60.0
        gap = css - BLUEPRINT_SWIM_PACE_SEC_PER_100M
        if gap <= 0.5:
            swim_advice.append(
                f"實測 CSS {css_text}/100m，已達藍圖配速（3.8km 1h12m 約 {bp_pace}/100m）；"
                f"以此推算 3.8km 約 {predicted:.0f} 分。")
        elif gap <= 5:
            swim_advice.append(
                f"實測 CSS {css_text}/100m，比藍圖配速 {bp_pace}/100m 慢約 {gap:.0f} 秒/100m；"
                f"3.8km 約 {predicted:.0f} 分，優先穩住划水效率再追速度。")
        else:
            swim_advice.append(
                f"實測 CSS {css_text}/100m，比藍圖配速 {bp_pace}/100m 慢約 {gap:.0f} 秒/100m；"
                f"3.8km 約 {predicted:.0f} 分，游泳是目前落差較大的一項。")
    lo_s, hi_s = BENCH_SWIM_KM_PER_WEEK
    if swim_avg > 0:
        if lo_s <= swim_avg <= hi_s:
            vol = f"週均 {swim_avg:.2f}km，在標竿區間 {lo_s:.1f}–{hi_s:.1f}km 內。"
        elif swim_avg < lo_s:
            vol = f"週均 {swim_avg:.2f}km，低於標竿下限 {lo_s:.1f}km；先把量補到區間內。"
        else:
            vol = f"週均 {swim_avg:.2f}km，已超過標竿區間上限 {hi_s:.1f}km；量已足夠，重點轉為配速與開放水域定位。"
        if swim_fade > 0:
            vol += f"游泳衰退約 {swim_fade:.1f} 分。"
        elif css is not None:
            vol += "游泳衰退 0 分；比賽照藍圖配速游、定位動作保持流暢，保留體力給單車與全馬。"
        swim_advice.append(vol)

    # ---- Bike: long-ride NP/IF vs 約 148W, volume vs 120–150km ----
    bike_advice = []
    if rides:
        ordered = sorted(rides, key=lambda r: str(r.get("date", "")), reverse=True)
        shown = ordered[:2]
        np_text = "與 ".join(
            f"{int(round(float(r['np_w'])))}W（{str(r.get('date', ''))[5:].replace('-', '/')}）"
            for r in shown)
        target_w = BLUEPRINT_BIKE_TARGET_W
        if all(float(r["np_w"]) > target_w for r in shown):
            bullet = f"長騎實測 NP {np_text}，皆高於比賽目標約 {target_w}W，目標瓦數有餘裕。"
        elif any(float(r["np_w"]) > target_w for r in shown):
            bullet = f"長騎實測 NP {np_text}，部分高於比賽目標約 {target_w}W。"
        else:
            bullet = f"長騎實測 NP {np_text}，尚未達到比賽目標約 {target_w}W。"
        ifs = [float(r["if_value"]) for r in shown if r.get("if_value") is not None]
        if ifs:
            if_text = "／".join(f"{v:.2f}" for v in ifs)
            if all(v > BLUEPRINT_BIKE_TARGET_IF for v in ifs):
                bullet += f"長騎實際 IF {if_text}，高於比賽目標 IF {BLUEPRINT_BIKE_TARGET_IF:.2f}。"
            else:
                bullet += f"長騎實際 IF {if_text}，約當比賽目標 IF {BLUEPRINT_BIKE_TARGET_IF:.2f}。"
            planned = [float(r["planned_if"]) for r in shown
                       if r.get("planned_if") is not None]
            if planned and all(v > p for v, p in zip(ifs, planned)):
                bullet += f"也高於課表計畫 IF {planned[0]:.2f}，留意長騎是否每次都騎過頭。"
            bullet += "比賽日仍以約 148W 為目標，不要照長騎的強度騎。"
        flag_notes = []
        for r in shown:
            for flag in (r.get("flags") or []):
                flag_notes.append(
                    f"{str(r.get('date', ''))[5:].replace('-', '/')} 場次有{_flag_text(flag)}干擾")
        if flag_notes:
            bullet += "（註：" + "；".join(flag_notes) + "，該場數值僅供參考）"
        bike_advice.append(bullet)
    else:
        bike_advice.append("尚無長騎實測 NP，比賽目標約 148W 的餘裕待長騎數據確認。")
    lo_b, hi_b = BENCH_BIKE_KM_PER_WEEK
    if bike_avg > 0:
        if lo_b <= bike_avg <= hi_b:
            vol_b = f"週均 {bike_avg:.1f}km，在標竿區間 {lo_b:.0f}–{hi_b:.0f}km 內。"
        elif bike_avg < lo_b:
            vol_b = f"週均 {bike_avg:.1f}km，低於標竿下限 {lo_b:.0f}km；先把量補到區間內。"
        else:
            vol_b = f"週均 {bike_avg:.1f}km，已超過標竿區間上限 {hi_b:.0f}km。"
        if bike_fade > 0:
            vol_b += f"單車衰退約 {bike_fade:.1f} 分。"
        else:
            vol_b += "單車衰退 0 分。"
        bike_advice.append(vol_b)

    # ---- Run: volume vs 35km, shape + fade, longest run + brick pace ----
    run_advice = []
    target_run = BENCH_RUN_KM_PER_WEEK
    if run_avg > 0:
        pct = run_avg / target_run * 100
        if run_avg >= target_run:
            bullet_r = f"週均 {run_avg:.1f}km，已達標竿 {target_run:.0f}km"
        else:
            bullet_r = f"週均 {run_avg:.1f}km，僅達標竿 {target_run:.0f}km 的 {pct:.0f}%"
        bits = []
        if shape is not None:
            bits.append(f"馬拉松準備度 {shape:.1f}%")
        if run_fade > 0:
            bits.append(f"後段衰退約 {run_fade:.1f} 分")
        if bits:
            bullet_r += "；" + "、".join(bits)
        bullet_r += "。"
        run_advice.append(bullet_r)
    else:
        run_advice.append("本週尚無跑步里程數據，無法評估跑量落差。")
    second = []
    if longest_run is not None:
        if longest_note:
            second.append(f"最長單次跑步 {longest_run:.1f}km 還是 {longest_note}，長距離衝擊剛性尚未建立")
        else:
            second.append(f"最長單次跑步 {longest_run:.1f}km")
    if brick is not None:
        second.append(
            f"轉換跑實測 {_fmt_pace_km(brick)}/km，快於比賽目標配速 5:41/km，短程強度足夠")
    if second:
        run_advice.append("；".join(second) + "。優先把週跑量穩步拉升，避免一次補足差額。")
    else:
        run_advice.append("待跑步數據累積後再判讀長距離剛性；優先把週跑量穩步拉升，避免一次補足差額。")

    # ---- Summary: bottleneck follows the computed gaps/fades ----
    def _gap(avg, target):
        if avg <= 0:
            return None
        return max(0.0, 1.0 - avg / target)

    gaps = {
        "swim": _gap(swim_avg, BENCH_SWIM_KM_PER_WEEK[0]),
        "bike": _gap(bike_avg, BENCH_BIKE_KM_PER_WEEK[0]),
        "run": _gap(run_avg, BENCH_RUN_KM_PER_WEEK),
    }
    fades = {"swim": swim_fade, "bike": bike_fade, "run": run_fade}
    if css is None:
        swim_frag = "游泳尚無實測 CSS"
    elif css <= BLUEPRINT_SWIM_PACE_SEC_PER_100M + 0.5:
        swim_frag = f"游泳 CSS {_fmt_pace_100m(css)} 已達藍圖配速"
    else:
        swim_frag = f"游泳 CSS {_fmt_pace_100m(css)} 未達藍圖配速"
    if bike_avg <= 0:
        bike_frag = "單車尚無週均數據"
    elif bike_avg >= BENCH_BIKE_KM_PER_WEEK[0]:
        bike_frag = f"單車週均 {bike_avg:.1f}km 已達標竿"
        if rides and all(float(r["np_w"]) > BLUEPRINT_BIKE_TARGET_W for r in rides):
            np_all = "/".join(str(int(round(float(r["np_w"])))) for r in
                              sorted(rides, key=lambda r: str(r.get("date", "")), reverse=True)[:2])
            bike_frag += f"，長騎 NP {np_all}W 顯示目標瓦數有餘裕"
    else:
        bike_frag = f"單車週均 {bike_avg:.1f}km，未達標竿 {BENCH_BIKE_KM_PER_WEEK[0]:.0f}km"
    if run_avg <= 0:
        run_frag = "跑步尚無週均數據"
    elif run_avg >= BENCH_RUN_KM_PER_WEEK:
        run_frag = f"跑步週均 {run_avg:.1f}km 已達標竿"
    else:
        run_frag = f"跑步週均 {run_avg:.1f}km 僅 {run_avg / BENCH_RUN_KM_PER_WEEK * 100:.0f}%"
    known_gaps = {k: v for k, v in gaps.items() if v is not None}
    bottleneck = None
    if known_gaps and max(known_gaps.values()) > 0:
        bottleneck = max(known_gaps, key=lambda k: (known_gaps[k], {"run": 2, "bike": 1, "swim": 0}[k]))
    elif max(fades.values()) > 5:
        bottleneck = max(fades, key=lambda k: (fades[k], {"run": 2, "bike": 1, "swim": 0}[k]))
    if bottleneck == "run":
        shape_txt = f"馬拉松準備度 {shape:.1f}%" if shape is not None else ""
        fade_txt = f"衰退約 {run_fade:.1f} 分" if run_fade > 0 else ""
        detail = "、".join(t for t in [shape_txt, fade_txt] if t)
        tail = f"全馬仍是 Sub-11 的最關鍵瓶頸——{detail}，優先穩步拉升跑量、建立長距離衝擊剛性。" if detail else \
            "全馬仍是 Sub-11 的最關鍵瓶頸——優先穩步拉升跑量、建立長距離衝擊剛性。"
    elif bottleneck == "bike":
        tail = "單車是目前最關鍵瓶頸——優先把量與長騎次數補到標竿區間。"
    elif bottleneck == "swim":
        tail = "游泳是目前最關鍵瓶頸——優先穩住划水效率並把量補到標竿區間。"
    else:
        tail = "三項皆已達標竿，重點轉為維持狀態與比賽執行（配速紀律、補給、轉換）。"
    summary = f"{swim_frag}；{bike_frag}；{run_frag}。{tail}"
    return {
        "swim_advice": swim_advice,
        "bike_advice": bike_advice,
        "run_advice": run_advice,
        "summary": summary,
    }


def calculate_dynamic_226_estimate(target_monday: date) -> dict:
    """
    Calculates dynamic IM226 & IM70.3 finish time predictions using a Multi-Model Hybrid Engine:
    1. Critical Swim Speed (CSS) & Open-Water / Wetsuit Dynamics
    2. Best Bike Split (BBS) Aerodynamic Pacing & Couzens/Friel FTP Cohort (FTP 215W)
    3. Jack Daniels VDOT & Bike-to-Run Fatigue + Runalyze/Vickers Marathon Shape Penalty
    4. Rolling 4-week TrainingPeaks Load & Execution Rate Dynamic Bonus/Penalty
    5. TriRating Course Rating & Extreme Heat Modifier (e.g. Langkawi Tropical Hills)
    6. Cross-Validation with Peter Riegel Power Law & 70.3 Multiplier
    """
    cache = {}
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except Exception as e:
            print("Error reading cache for 226 estimator:", e)

    # 4-week window ending on the Sunday before target_monday
    window_end = target_monday - timedelta(days=1)
    window_start = window_end - timedelta(days=27)

    events_in_window = []
    for uid, ev in cache.items():
        try:
            ev_date = date.fromisoformat(ev.get("date", ""))
            if window_start <= ev_date <= window_end:
                events_in_window.append(ev)
        except Exception:
            continue

    total_run_dist = sum(ev.get("actual_dist", 0) for ev in events_in_window if ev.get("type") == "Run")
    total_bike_dist = sum(ev.get("actual_dist", 0) for ev in events_in_window if ev.get("type") == "Bike")
    total_swim_dist = sum(ev.get("actual_dist", 0) for ev in events_in_window if ev.get("type") == "Swim")

    total_actual_time = sum(ev.get("actual_time", 0) for ev in events_in_window)
    total_planned_time = sum(ev.get("original_plan", {}).get("planned_time", ev.get("planned_time", 0)) for ev in events_in_window)

    long_bike_sessions = sum(1 for ev in events_in_window if ev.get("type") == "Bike" and ev.get("actual_time", 0) >= 120)
    long_run_sessions = sum(1 for ev in events_in_window if ev.get("type") == "Run" and ev.get("actual_time", 0) >= 70)

    # Calculate average swim speed if available
    swim_speeds = [ev.get("speed", 0) for ev in events_in_window if ev.get("type") == "Swim" and ev.get("speed", 0) > 0]
    avg_swim_speed = (sum(swim_speeds) / len(swim_speeds)) if swim_speeds else 3.0

    # 視窗為 window_start～window_end 共 28 天（含首尾）＝正好 4 週；舊寫法用
    # (window_end - window_start).days / 7 = 27/7 = 3.857，會把週均量高估約 3.7%，
    # 與儀表板總覽（除以 4 個 ISO 週）不一致，故修正為 4.0（2026-12-10）。
    active_weeks = 4.0

    avg_weekly_run_dist = total_run_dist / active_weeks
    avg_weekly_bike_dist = total_bike_dist / active_weeks
    avg_weekly_swim_dist = total_swim_dist / active_weeks

    exec_rate = (total_actual_time / total_planned_time * 100) if total_planned_time > 0 else None  # 無計畫時數時為 None，不顯示執行率

    # -------------------------------------------------------------
    # 1. 🏊 SWIM MODEL (CSS + Open-Water / Wetsuit Dynamics)
    # -------------------------------------------------------------
    # Sub-11 Benchmark Swim: 1h10m - 1h12m (1:50-1:53/100m)
    # 70.3 Benchmark Swim: 33m - 35m (1:45-1:50/100m)
    # 實測錨定（2026-12-10 修）：游泳基底由實測 CSS 直接推導：
    # 3.8km @ 113 秒/100m = 3800/100*113/60 = 71.6 分鐘（舊寫死 72 分，差 0.4 分）。
    # 70.3 基底 34 分維持原模型（1.9km @ 1:47/100m，短距離配速與 CSS 不同，不硬套）。
    base_swim_mins = round(3.8 * 10 * MEASURED_CSS_SEC_PER_100M / 60.0, 1)  # 71.6
    base_swim_703 = 34.0        # IM70.3: 1.9km @ 1:47.4/100m

    # Swim volume readiness factor (Target 7.0km/wk)
    swim_vol_ratio = min(1.0, avg_weekly_swim_dist / 7.0)
    swim_fade_mins = 6.0 * (1.0 - swim_vol_ratio)

    # -------------------------------------------------------------
    # 2. 🚴 BIKE MODEL (Best Bike Split Physics & Couzens FTP 215W Pacing)
    # -------------------------------------------------------------
    # FTP = 215W
    # IM226: Target 0.69 IF（約 148W，FTP 215W；2026-12-11 使用者決定由 140–145W 上調）-> 單車基底 5h30m (330 mins) 維持既有設定，不以新目標瓦數重推（原錨點 141.5W -> BBS Flat Speed ~32.7 km/h 保留）
    # IM70.3: Target 0.80 IF（約 172W，FTP 215W；2026-12-11 使用者決定由 162–166W 上調）-> BBS Flat Speed ~33.5 km/h -> 2h41m (161 mins)；單車基底 161 分維持既有設定，不以新目標瓦數重推
    base_bike_mins = 330.0      # IM226 180km @ 32.7 km/h
    base_bike_703 = 161.0       # IM70.3 90km @ 33.5 km/h

    # Bike volume & long session readiness (Target: 120km/wk, 1.0 long ride/wk)
    bike_vol_ratio = min(1.0, avg_weekly_bike_dist / 120.0)
    bike_long_ratio = min(1.0, (long_bike_sessions / active_weeks) / 1.0)
    bike_fade_penalty_mins = 25.0 * (1.0 - (0.5 * bike_vol_ratio + 0.5 * bike_long_ratio))

    # -------------------------------------------------------------
    # 3. 🏃 RUN MODEL (Jack Daniels VDOT + Runalyze Marathon Shape + Bike-to-Run)
    # -------------------------------------------------------------
    # VDOT baseline for sub-11 athlete: ~44-46 VDOT (Open Marathon ~3h35m-3h45m)
    # Bike-to-Run Transition Penalty (Couzens standard: +10% to +15% over open marathon)
    # Baseline Tri-Marathon = 4h00m (240 mins, 5:41/km)
    # Baseline Tri-Half-Marathon = 1h54m (114 mins, 5:24/km)
    base_run_mins = 240.0       # IM226 42.2km @ 5:41/km
    base_run_703 = 114.0        # IM70.3 21.1km @ 5:24/km

    # Run Durability & Vickers/Runalyze Marathon Shape Factor
    # (Target: 35km/wk, 1.5 long/brick runs per week)
    run_vol_ratio = min(1.0, avg_weekly_run_dist / 35.0)
    run_long_ratio = min(1.0, (long_run_sessions / active_weeks) / 1.5)
    marathon_shape_score = round((0.6 * run_vol_ratio + 0.4 * run_long_ratio) * 100, 1)

    # If Marathon Shape is low, non-linear fade kicks in after 28km
    run_fade_penalty_mins = 35.0 * (1.0 - (0.6 * run_vol_ratio + 0.4 * run_long_ratio))

    # -------------------------------------------------------------
    # 4. ⏱️ TRANSITION (T1 & T2)
    # -------------------------------------------------------------
    base_t1_mins = 6.0
    base_t2_mins = 6.0
    base_transitions_mins = base_t1_mins + base_t2_mins

    base_t1_703 = 3.0
    base_t2_703 = 3.0
    base_transitions_703 = base_t1_703 + base_t2_703

    # -------------------------------------------------------------
    # 4.5 歷年比賽成績校準 (2026-12-12 起，方法見檔頭 RACE-HISTORY 區塊)
    # 基底加上實證偏移；情境轉換時間於下方各情境同步加上同一偏移。
    # -------------------------------------------------------------
    calibration = load_race_history_calibration(
        {"swim": base_swim_mins, "t1": base_t1_mins, "bike": base_bike_mins,
         "t2": base_t2_mins, "run": base_run_mins},
        {"swim": base_swim_703, "t1": base_t1_703, "bike": base_bike_703,
         "t2": base_t2_703, "run": base_run_703})
    off = calibration["offsets_226"]
    off703 = calibration["offsets_703"]
    base_swim_mins += off.get("swim", 0)
    base_bike_mins += off.get("bike", 0)
    base_run_mins += off.get("run", 0)
    base_t1_mins += off.get("t1", 0)
    base_t2_mins += off.get("t2", 0)
    base_transitions_mins = base_t1_mins + base_t2_mins
    base_swim_703 += off703.get("swim", 0)
    base_bike_703 += off703.get("bike", 0)
    base_run_703 += off703.get("run", 0)
    base_t1_703 += off703.get("t1", 0)
    base_t2_703 += off703.get("t2", 0)
    base_transitions_703 = base_t1_703 + base_t2_703

    # -------------------------------------------------------------
    # 5. 📈 TRAININGPEAKS EXECUTION RATE & RECOVERY BONUS/PENALTY
    # -------------------------------------------------------------
    if exec_rate is None:
        exec_bonus = 0.0
        exec_status_text = "無計畫時數可比對，不顯示執行率"
    elif exec_rate >= 85.0:
        exec_bonus = -10.0
        exec_status_text = "極佳 (有氧峰值，能量轉換順暢，執行率達標)"
    elif exec_rate >= 70.0:
        exec_bonus = 0.0
        exec_status_text = "良好 (維持基本盤發揮，有氧底層穩定)"
    else:
        exec_bonus = 15.0
        exec_status_text = "偏低 (有體力下滑、跑量不足與後程抽筋風險)"

    fade_total = run_fade_penalty_mins + bike_fade_penalty_mins + swim_fade_mins
    base_total_mins = base_swim_mins + base_transitions_mins + base_bike_mins + base_run_mins

    # -------------------------------------------------------------
    # 6. SCENARIO FORMULATION: IM226
    # 總數一律由同一組分項加總得出（2026-12-10 修：舊總數公式漏了分項的
    # 游泳 -2/+4 分與 T1/T2 -1/+2 分，樂觀差 -4 分、保守差 +8 分）。
    # -------------------------------------------------------------
    def _splits(swim, t1, bike, t2, run):
        return {"swim": swim, "t1": t1, "bike": bike, "t2": t2, "run": run}

    opt_num = _splits(base_swim_mins - 2.0 + (0.20 * swim_fade_mins), 5.0 + off.get("t1", 0),
                      base_bike_mins + (0.20 * bike_fade_penalty_mins), 5.0 + off.get("t2", 0),
                      base_run_mins + (0.20 * run_fade_penalty_mins) + min(0.0, exec_bonus))
    neu_num = _splits(base_swim_mins + (0.60 * swim_fade_mins), 6.0 + off.get("t1", 0),
                      base_bike_mins + (0.60 * bike_fade_penalty_mins), 6.0 + off.get("t2", 0),
                      base_run_mins + (0.60 * run_fade_penalty_mins) + max(0.0, exec_bonus * 0.5))
    con_num = _splits(base_swim_mins + 4.0 + (1.10 * swim_fade_mins), 8.0 + off.get("t1", 0),
                      base_bike_mins + (1.10 * bike_fade_penalty_mins), 8.0 + off.get("t2", 0),
                      base_run_mins + (1.10 * run_fade_penalty_mins) + max(10.0, exec_bonus))
    opt_mins = sum(opt_num.values())
    neu_mins = sum(neu_num.values())
    con_mins = sum(con_num.values())

    # 順序護欄：調整時同步調整跑步分項，維持「分項和＝總數」。
    if opt_mins >= neu_mins:
        opt_num["run"] -= opt_mins - (neu_mins - 12.0)
        opt_mins = neu_mins - 12.0
    if neu_mins >= con_mins:
        con_num["run"] += (neu_mins + 15.0) - con_mins
        con_mins = neu_mins + 15.0

    opt_splits = {k: format_minutes(v) for k, v in opt_num.items()}
    neu_splits = {k: format_minutes(v) for k, v in neu_num.items()}
    con_splits = {k: format_minutes(v) for k, v in con_num.items()}

    # -------------------------------------------------------------
    # 7. SCENARIO FORMULATION: IM70.3 (113km)
    # -------------------------------------------------------------
    base_total_703 = base_swim_703 + base_transitions_703 + base_bike_703 + base_run_703
    fade_total_703 = 0.45 * (run_fade_penalty_mins + bike_fade_penalty_mins + swim_fade_mins)

    # 總數一律由同一組分項加總得出（2026-12-10 修，同 226 情境）。
    opt_num_703 = _splits(base_swim_703 - 1.0 + (0.15 * 0.45 * swim_fade_mins), 2.5 + off703.get("t1", 0),
                          base_bike_703 + (0.15 * 0.45 * bike_fade_penalty_mins), 2.5 + off703.get("t2", 0),
                          base_run_703 + (0.15 * 0.45 * run_fade_penalty_mins) + min(0.0, exec_bonus * 0.5))
    neu_num_703 = _splits(base_swim_703 + (0.50 * 0.45 * swim_fade_mins), 3.0 + off703.get("t1", 0),
                          base_bike_703 + (0.50 * 0.45 * bike_fade_penalty_mins), 3.0 + off703.get("t2", 0),
                          base_run_703 + (0.50 * 0.45 * run_fade_penalty_mins) + max(0.0, exec_bonus * 0.3))
    con_num_703 = _splits(base_swim_703 + 2.0 + (1.00 * 0.45 * swim_fade_mins), 4.0 + off703.get("t1", 0),
                          base_bike_703 + (1.00 * 0.45 * bike_fade_penalty_mins), 4.0 + off703.get("t2", 0),
                          base_run_703 + (1.00 * 0.45 * run_fade_penalty_mins) + max(6.0, exec_bonus * 0.6))
    opt_mins_703 = sum(opt_num_703.values())
    neu_mins_703 = sum(neu_num_703.values())
    con_mins_703 = sum(con_num_703.values())

    if opt_mins_703 >= neu_mins_703:
        opt_num_703["run"] -= opt_mins_703 - (neu_mins_703 - 8.0)
        opt_mins_703 = neu_mins_703 - 8.0
    if neu_mins_703 >= con_mins_703:
        con_num_703["run"] += (neu_mins_703 + 10.0) - con_mins_703
        con_mins_703 = neu_mins_703 + 10.0

    opt_splits_703 = {k: format_minutes(v) for k, v in opt_num_703.items()}
    neu_splits_703 = {k: format_minutes(v) for k, v in neu_num_703.items()}
    con_splits_703 = {k: format_minutes(v) for k, v in con_num_703.items()}

    # -------------------------------------------------------------
    # 8. 🏆 2027 ULTIMATE MAIN TARGET: IRONMAN PENGHU 226KM (2027)
    # 2026-12-10 稽核（ironman.com/races/im-penghu/course）：日期 2027-04-11 確認；
    # 游泳 Ocean、單車 Rolling、跑步 Flat；歷史高溫 2026 年 29°C；平均水溫官方欄位空白
    # （24°C 為 2025 年實測值）；游泳 2 圈、上岸再下水經 IRONMAN Taiwan 官方 FB 確認。
    # 單車總爬升官方未公布（模板 820m 為既有賽道圖估算；第三方量測 1,128–1,251m 不一致），
    # 故下方澎湖修正（中性：游泳 +2、單車 +13、跑步 +7 分鐘，合計 +21 分鐘）維持模型假設，
    # 不以第三方數字改寫；待官方賽道圖確認後再檢討。
    # -------------------------------------------------------------
    # Penghu 226: Shili 2 laps swim with Australian Exit (澳式出水), Great Bridge 3 loops with strong Northeast Monsoon Crosswinds (跨海大橋 3 圈東北季風抗側風), Guanyinting 4 laps run (觀音亭/媽祖神像 4 圈制)
    p_opt_swim = base_swim_mins - 2.0 + (0.20 * swim_fade_mins)
    p_opt_t1 = 5.0 + off.get("t1", 0)
    p_opt_bike = base_bike_mins + 2.0 + (0.20 * bike_fade_penalty_mins)
    p_opt_t2 = 4.0 + off.get("t2", 0)
    p_opt_run = base_run_mins + 2.0 + (0.20 * run_fade_penalty_mins) + min(0.0, exec_bonus)
    penghu_opt_mins = p_opt_swim + p_opt_t1 + p_opt_bike + p_opt_t2 + p_opt_run

    p_neu_swim = base_swim_mins + 2.0 + (0.60 * swim_fade_mins)
    p_neu_t1 = 6.0 + off.get("t1", 0)
    p_neu_bike = base_bike_mins + 13.0 + (0.60 * bike_fade_penalty_mins)
    p_neu_t2 = 5.0 + off.get("t2", 0)
    p_neu_run = base_run_mins + 7.0 + (0.60 * run_fade_penalty_mins) + max(0.0, exec_bonus * 0.5)
    penghu_neu_mins = p_neu_swim + p_neu_t1 + p_neu_bike + p_neu_t2 + p_neu_run

    p_con_swim = base_swim_mins + 6.0 + (1.10 * swim_fade_mins)
    p_con_t1 = 8.0 + off.get("t1", 0)
    p_con_bike = base_bike_mins + 32.0 + (1.10 * bike_fade_penalty_mins)
    p_con_t2 = 7.0 + off.get("t2", 0)
    p_con_run = base_run_mins + 17.0 + (1.10 * run_fade_penalty_mins) + max(10.0, exec_bonus)
    penghu_con_mins = p_con_swim + p_con_t1 + p_con_bike + p_con_t2 + p_con_run

    penghu_opt_splits = {
        "swim": format_minutes(p_opt_swim),
        "t1": format_minutes(p_opt_t1),
        "bike": format_minutes(p_opt_bike),
        "t2": format_minutes(p_opt_t2),
        "run": format_minutes(p_opt_run)
    }
    penghu_neu_splits = {
        "swim": format_minutes(p_neu_swim),
        "t1": format_minutes(p_neu_t1),
        "bike": format_minutes(p_neu_bike),
        "t2": format_minutes(p_neu_t2),
        "run": format_minutes(p_neu_run)
    }
    penghu_con_splits = {
        "swim": format_minutes(p_con_swim),
        "t1": format_minutes(p_con_t1),
        "bike": format_minutes(p_con_bike),
        "t2": format_minutes(p_con_t2),
        "run": format_minutes(p_con_run)
    }

    penghu_penalty_neu = penghu_neu_mins - neu_mins

    # -------------------------------------------------------------
    # 9. CROSS-VALIDATION FORMULAS (Riegel, 70.3 Multiplier, VDOT)
    # -------------------------------------------------------------
    ref_703_mins = neu_mins_703
    riegel_opt = ref_703_mins * (2.0 ** 1.06)
    riegel_neu = ref_703_mins * (2.0 ** 1.08)
    riegel_con = ref_703_mins * (2.0 ** 1.11)

    mult_opt = ref_703_mins * 2.12
    mult_neu = ref_703_mins * 2.20
    mult_con = ref_703_mins * 2.28

    # 基準對比提醒與總結由實測數據生成（2026-12-10 起，取代寫死文字）：
    # 游泳看實測 CSS 對藍圖配速、單車看長騎 NP／IF 對目標瓦數、跑步看
    # 跑量趨勢／衰退／準備度；總結由算出的瓶頸自動生成。
    bench_metrics = {
        "css_sec_per_100m": MEASURED_CSS_SEC_PER_100M,
        "swim_avg_km": avg_weekly_swim_dist,
        "bike_avg_km": avg_weekly_bike_dist,
        "run_avg_km": avg_weekly_run_dist,
        "swim_fade_mins": swim_fade_mins,
        "bike_fade_mins": bike_fade_penalty_mins,
        "run_fade_mins": run_fade_penalty_mins,
        "marathon_shape_score": marathon_shape_score,
        "long_rides": MEASURED_LONG_RIDES,
        "brick_pace_sec_per_km": MEASURED_BRICK_RUN_PACE_SEC_PER_KM,
        "longest_run_km": MEASURED_LONGEST_RUN_KM,
        "longest_run_note": MEASURED_LONGEST_RUN_NOTE,
    }
    bench_advice = build_benchmark_advice(bench_metrics)

    return {
        "window_date_range": f"{window_start:%Y/%m/%d} – {window_end:%Y/%m/%d} (截至上週日)",
        # 實測錨定誠實說明（2026-12-10 修）：真正進計算的實測值只有游泳 CSS
        #（推游泳基底 71.6 分）與 4 週滾動均量／執行率（推各項衰退與執行獎懲）。
        # FTP 215W 與磚跑配速 5:01/km 僅供對照，未直接進入單車／跑步基底計算；
        # 2026-12-12 起各分項基底另加歷年比賽成績校準偏移（見
        # race_history_calibration），體能快照僅供對照。
        "measured_inputs": {
            "source": MEASURED_INPUTS_SOURCE,
            "date": MEASURED_INPUTS_DATE,
            "swim_css_sec_per_100m": {"value": MEASURED_CSS_SEC_PER_100M, "source": "2026-12-10 活動細部分析：甜甜課表自由式主項實游配速約 1:53/100m；快取游泳均速 3.00 km/h（2:00/100m）含技術段稀釋，不採用", "note": "游泳基底由本 CSS 直接推導：3.8km @ 113 秒/100m = 71.6 分鐘"},
            "ftp_w": {"value": MEASURED_FTP_W, "source": "模型既有基底 FTP 215W，目標功率約 148W（IF 0.69）", "note": "僅供對照：未直接進入單車基底計算（基底 330 分為 FTP 215W 目標配速既有設定，2026-12-12 起另加歷年成績校準偏移）"},
            "long_ride_np_w": [
                {"value": MEASURED_LONG_RIDE_NP_W_20261205, "date": "2026-12-05", "source": "台北～中角灣～台北 111.08km，NP 179W、IF 0.835、TSS 273.3"},
                {"value": MEASURED_LONG_RIDE_NP_W_20261128, "date": "2026-11-28", "source": "同路線 88.11km，NP 193W、IF 0.899"},
            ],
            "brick_run_pace_sec_per_km": {"value": MEASURED_BRICK_RUN_PACE_SEC_PER_KM, "date": "2026-12-03", "source": "轉換跑 3.98km／20 分鐘 = 5:01/km；另 2026-11-26 轉換跑 3.71km／20 分鐘 = 5:23/km", "note": "僅供交叉對照：未直接進入跑步基底計算（跑步基底 240 分維持原模型，2026-12-12 起另加歷年成績校準偏移）"},
            "longest_bike_km": {"value": MEASURED_LONGEST_BIKE_KM, "date": "2026-12-05", "source": "全期最長一騎 111.08km"},
            "longest_run_km": {"value": MEASURED_LONGEST_RUN_KM, "date": "2026-12-01", "source": "800m 間歇 11.71km（全期最長單次跑步）"},
            "trainingpeaks_fitness": {"fitness": MEASURED_FITNESS, "fatigue": MEASURED_FATIGUE, "form": MEASURED_FORM, "date": "2026-12-10", "source": "TrainingPeaks 體能快照截圖"},
            "rolling_4w_avg_km_per_week": {"swim": MEASURED_4W_AVG_SWIM_KM, "bike": MEASURED_4W_AVG_BIKE_KM, "run": MEASURED_4W_AVG_RUN_KM, "window": "2026-11-09～12-06", "source": "data/raw/calendar_cache.json 實算"},
            "rolling_4w_exec_rate_pct": {"value": MEASURED_4W_EXEC_RATE_PCT, "source": "快取實算：實際 2413 分鐘／計畫 3391 分鐘"},
            "run_bottleneck_note": "跑步是瓶頸：週均 16.4km vs 目標 35km，馬拉松準備度約 55%",
        },
        "rolling_4w_avg_run_km": round(avg_weekly_run_dist, 2),
        "rolling_4w_avg_bike_km": round(avg_weekly_bike_dist, 2),
        "rolling_4w_avg_swim_km": round(avg_weekly_swim_dist, 2),
        "rolling_4w_exec_rate": (round(exec_rate, 1) if exec_rate is not None else None),
        "exec_status_text": exec_status_text,
        "marathon_shape_score": marathon_shape_score,
        "run_fade_penalty_mins": round(run_fade_penalty_mins, 1),
        "bike_fade_penalty_mins": round(bike_fade_penalty_mins, 1),
        "swim_fade_penalty_mins": round(swim_fade_mins, 1),
        "optimistic_range": f"{format_minutes(opt_mins - 7.5)} – {format_minutes(opt_mins + 7.5)}",
        "neutral_range": f"{format_minutes(neu_mins - 12.0)} – {format_minutes(neu_mins + 12.0)}",
        "conservative_range": f"{format_minutes(con_mins - 15.0)} – {format_minutes(con_mins + 20.0)}",
        "optimistic_mid": format_minutes(opt_mins),
        "neutral_mid": format_minutes(neu_mins),
        "conservative_mid": format_minutes(con_mins),
        "opt_splits": opt_splits,
        "neu_splits": neu_splits,
        "con_splits": con_splits,
        "optimistic_range_703": f"{format_minutes(opt_mins_703 - 5.0)} – {format_minutes(opt_mins_703 + 5.0)}",
        "neutral_range_703": f"{format_minutes(neu_mins_703 - 6.0)} – {format_minutes(neu_mins_703 + 6.0)}",
        "conservative_range_703": f"{format_minutes(con_mins_703 - 8.0)} – {format_minutes(con_mins_703 + 10.0)}",
        "optimistic_mid_703": format_minutes(opt_mins_703),
        "neutral_mid_703": format_minutes(neu_mins_703),
        "conservative_mid_703": format_minutes(con_mins_703),
        "opt_splits_703": opt_splits_703,
        "neu_splits_703": neu_splits_703,
        "con_splits_703": con_splits_703,
        "penghu_226_estimate": {
            "title": "IRONMAN 澎湖 (2027 年度終極主要賽事 🏆)",
            "optimistic": f"{format_minutes(penghu_opt_mins - 8.0)} – {format_minutes(penghu_opt_mins + 8.0)} (中位: {format_minutes(penghu_opt_mins)})",
            "neutral": f"{format_minutes(penghu_neu_mins - 12.0)} – {format_minutes(penghu_neu_mins + 12.0)} (中位: {format_minutes(penghu_neu_mins)})",
            "conservative": f"{format_minutes(penghu_con_mins - 15.0)} – {format_minutes(penghu_con_mins + 20.0)} (中位: {format_minutes(penghu_con_mins)})",
            "course_modifier": f"+{int(round(penghu_penalty_neu))} 分鐘 (蒔裡沙灘海泳 3.8k + 跨海大橋 3 圈 180k/東北季風抗風 + 觀音亭 4 圈全馬 42.2k)",
            "role": "2027 年度主要賽事 (終極對標 Sub-11 10:54 藍圖)",
            "opt_splits": penghu_opt_splits,
            "neu_splits": penghu_neu_splits,
            "con_splits": penghu_con_splits,
            "course_meta": {
                "swim_location": "蒔裡沙灘 (Shili Beach) 3.8km 雙圈澳式出水",
                "bike_route": "跨海大橋 3 圈折返 + 西嶼西臺 + 東北季風抗側風 (10 處補給站)",
                "run_route": "觀音亭休閒園區＋媽祖神像 4 圈制 (集滿 4 條手環)",
                "water_temp_c": 24,
                "air_temp_high_c": 29
            }
        },
        "race_history_calibration": calibration,
        "formulas": {
            "hybrid_engine": "結合 CSS 臨界水速 + BBS 物理力學 + Couzens 功率區間 + VDOT/Runalyze 馬拉松準備度 + TP 執行率 + 歷年比賽成績校準（2026-12-12 起）",
            "riegel_power_law": f"樂觀 {format_minutes(riegel_opt)} | 中性 {format_minutes(riegel_neu)} | 保守 {format_minutes(riegel_con)} (指數 1.06–1.11)",
            "multiplier_703": f"樂觀 {format_minutes(mult_opt)} (2.12x) | 中性 {format_minutes(mult_neu)} (2.20x) | 保守 {format_minutes(mult_con)} (2.28x)",
            "couzens_pacing": f"FTP 215W (目標約 148W) | 單車 {format_minutes(base_bike_mins)} (含歷年校準 +{off.get('bike', 0)} 分) | 馬拉松 {format_minutes(base_run_mins + run_fade_penalty_mins)} (含歷年校準 +{off.get('run', 0)} 分)"
        },
        "benchmark_comparison": {
            "cohort_ftp": "215 W (69% 功率出巡: 約 148W)",
            "marathon_shape_status": f"Runalyze 馬拉松準備度指數：{marathon_shape_score}%",
            "benchmark_run_volume": "35–40 km / 週 (Sub-11 標竿)",
            "benchmark_bike_volume": "120–150 km / 週 (Sub-11 標竿)",
            "sub11_bike_target_time": "05:20 – 05:30",
            "sub11_run_target_time": "03:45 – 04:00",
            "user_run_status": f"您目前 4 週均量 {avg_weekly_run_dist:.1f} km / 週 (達標率 {run_vol_ratio*100:.0f}%)",
            "user_bike_status": f"您目前 4 週均量 {avg_weekly_bike_dist:.1f} km / 週 (達標率 {bike_vol_ratio*100:.0f}%)",
            "marathon_fade_risk": "高 (需補足長距離衝擊剛性)" if run_fade_penalty_mins > 15 else "低 (肌肉適應良好)",
            # 提醒與總結由 build_benchmark_advice() 以實測數據生成（2026-12-10 起）；
            # 舊版寫死句「單車有氧基礎相當優異……」已移除，瓶頸變了句子跟著變。
            "sub11_coach_advice": bench_advice["summary"],
            "swim_advice": bench_advice["swim_advice"],
            "bike_advice": bench_advice["bike_advice"],
            "run_advice": bench_advice["run_advice"],
        }
    }

def _last_monday(today=None):
    """最近一個週一（target_monday 的預設值；2026-12-10 修：舊寫死 2026-08-10）。
    即本週週一：4 週視窗截至其前一日（上週日）。如今天 2026-12-10（週四）取 2026-12-07。"""
    today = today or date.today()
    return today - timedelta(days=today.weekday())

if __name__ == "__main__":
    _parser = argparse.ArgumentParser(description="226/70.3 完賽預估（預設取上一個週一）")
    _parser.add_argument("--date", default=None, help="目標週一 YYYY-MM-DD，預設為上一個週一")
    _args = _parser.parse_args()
    _monday = date.fromisoformat(_args.date) if _args.date else _last_monday()
    res = calculate_dynamic_226_estimate(_monday)
    print(json.dumps(res, indent=2, ensure_ascii=False))
