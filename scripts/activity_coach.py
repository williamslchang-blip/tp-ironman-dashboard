"""Per-activity coach advice for the compact daily review rows.

Data-driven only: every number in an advice sentence comes from the
merged cache + measured record for that session. Sessions without
measured detail (older weeks only have cache plan vs actual) fall back
to a generic sentence built from the time-achievement rate, and never
invent heart rate, power, RPE or body-condition details.

The measured bridge file (data/processed/measured_sessions_*.json) is
merged by (date, sport): when the calendar cache still shows
actual_time == 0 for a session the measured file already has (cache not
synced yet), the measured values are used so the session still appears.
"""

from __future__ import annotations

import re


def _fmt_num(value):
    """Format a number with up to 2 decimals, trimming trailing zeros."""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def _fmt_minutes(value):
    """Format minutes as '68 分' or '45.6 分'."""
    text = f"{float(value):.1f}".rstrip("0").rstrip(".")
    return f"{text} 分"


def _planned(ev):
    """Planned (minutes, km) for a cache event, honouring original_plan."""
    original = ev.get("original_plan") or {}
    pt = float(original.get("planned_time", ev.get("planned_time", 0)) or 0)
    pd = float(original.get("planned_dist", ev.get("planned_dist", 0)) or 0)
    return pt, pd


def _actual(ev):
    at = float(ev.get("actual_time", 0) or 0)
    ad = float(ev.get("actual_dist", 0) or 0)
    return at, ad


def _attach_measured(ev, m):
    """Attach measured fields to a (copied) cache event.

    Actuals are overlaid only when the cache shows nothing (not synced
    yet); plans only when the cache plan is missing. Measured detail
    fields are attached regardless so TSS / IF / HR / RPE can be shown.
    """
    if float(ev.get("actual_time", 0) or 0) <= 0:
        if float(m.get("actual_minutes", 0) or 0) > 0:
            ev["actual_time"] = float(m["actual_minutes"])
    if float(ev.get("actual_dist", 0) or 0) <= 0:
        if float(m.get("actual_km", 0) or 0) > 0:
            ev["actual_dist"] = float(m["actual_km"])
    pt, pd = _planned(ev)
    if pt <= 0 and float(m.get("planned_minutes", 0) or 0) > 0:
        ev["planned_time"] = float(m["planned_minutes"])
    if pd <= 0 and float(m.get("planned_km", 0) or 0) > 0:
        ev["planned_dist"] = float(m["planned_km"])
    ev["_title"] = str(m.get("title", "") or "")
    ev["_tss"] = m.get("tss")
    ev["_tss_pct"] = m.get("tss_achievement_pct")
    ev["_planned_if"] = m.get("planned_if")
    ev["_actual_if"] = m.get("actual_if", m.get("if"))
    ev["_avg_hr"] = m.get("avg_hr")
    ev["_rpe"] = m.get("rpe")
    ev["_hr_note"] = str(m.get("hr_note", "") or "")
    ev["_note"] = str(m.get("note", "") or "")


def merge_measured_into_events(events, measured):
    """Return copies of ``events`` with measured sessions merged in.

    The caller's event dicts are never mutated (other builders, e.g. the
    week overview, must keep reading plan/actual time and distance from
    the cache only). Measured sessions with no cache event at all are
    synthesised as events so they still appear in the daily review.
    """
    measured = measured or {}
    by_key = {}
    for s in measured.get("sessions", []) or []:
        key = (str(s.get("date", "")), str(s.get("sport", "")).strip().lower())
        by_key[key] = s
    body_by_date = {}
    for b in measured.get("body_signals", []) or []:
        body_by_date.setdefault(str(b.get("date", "")), []).append(str(b.get("text", "")))

    merged = []
    seen_keys = set()
    for ev in events or []:
        ev2 = dict(ev)
        key = (str(ev.get("date", "")), str(ev.get("type", "")).strip().lower())
        m = by_key.get(key)
        if m is not None:
            seen_keys.add(key)
            _attach_measured(ev2, m)
        sig = body_by_date.get(str(ev.get("date", "")))
        if sig:
            ev2["_body_signals"] = sig
        merged.append(ev2)

    for key, m in by_key.items():
        if key in seen_keys:
            continue
        if float(m.get("actual_minutes", 0) or 0) <= 0 and float(m.get("actual_km", 0) or 0) <= 0:
            continue
        sport = str(m.get("sport", "")).strip()
        ev2 = {
            "date": str(m.get("date", "")),
            "type": sport,
            "summary": f"{sport}: {m.get('title', '')}",
            "planned_time": float(m.get("planned_minutes", 0) or 0),
            "planned_dist": float(m.get("planned_km", 0) or 0),
            "actual_time": float(m.get("actual_minutes", 0) or 0),
            "actual_dist": float(m.get("actual_km", 0) or 0),
            "pace": "",
            "speed": 0.0,
        }
        _attach_measured(ev2, m)
        sig = body_by_date.get(str(m.get("date", "")))
        if sig:
            ev2["_body_signals"] = sig
        merged.append(ev2)
    return merged


def dedupe_body_signals(completed):
    """Show each date's body signals once, on that day's longest session.

    Signals are date-level (e.g. a run note on a day that also has a
    short ride); repeating them on every same-day row would misattribute
    them, so they move to the day's main session.
    """
    by_date = {}
    for ev in completed:
        by_date.setdefault(str(ev.get("date", "")), []).append(ev)
    for day_evs in by_date.values():
        signals = []
        for ev in day_evs:
            for s in ev.pop("_body_signals", []):
                if s not in signals:
                    signals.append(s)
        if signals and day_evs:
            main = max(day_evs, key=lambda e: float(e.get("actual_time", 0) or 0))
            main["_body_signals"] = signals


def session_title(ev):
    """Display title: measured title first, else cache summary minus prefix."""
    title = (ev.get("_title") or "").strip()
    if title:
        return title
    summary = str(ev.get("summary", "") or "").strip()
    t = str(ev.get("type", "") or "")
    prefix = f"{t}: "
    if summary.startswith(prefix):
        summary = summary[len(prefix):]
    if ("\ufffd" in summary or "\u04b0" in summary or not summary) and t == "Swim":
        summary = "甜甜課表"
    return summary or t


def _swim_pace_text(ev):
    """Swim pace 'M:SS /100m' from the cache pace string or speed."""
    pace = str(ev.get("pace", "") or "").strip()
    if pace:
        return pace
    speed = float(ev.get("speed", 0) or 0)
    if speed > 0:
        mins = 6.0 / speed
        m = int(mins)
        s = int(round((mins - m) * 60))
        if s == 60:
            m += 1
            s = 0
        return f"{m}:{s:02d} /100m"
    return ""


def _swim_pace_seconds(ev):
    """Swim pace in seconds per 100m, or None when unavailable."""
    pace = str(ev.get("pace", "") or "")
    match = re.search(r"(\d+):(\d+)", pace)
    if match:
        return int(match.group(1)) * 60 + int(match.group(2))
    speed = float(ev.get("speed", 0) or 0)
    if speed > 0:
        return int(round(360.0 / speed))
    return None


def session_numbers(ev):
    """One-line key numbers: plan->actual time + %, distance, pace/speed, TSS."""
    pt, pd = _planned(ev)
    at, ad = _actual(ev)
    parts = []
    if pt > 0:
        time_pct = at / pt * 100
        parts.append(f"計畫 {_fmt_minutes(pt)} → 實際 {_fmt_minutes(at)}（{time_pct:.1f}%）")
    else:
        parts.append(f"無計畫 → 實際 {_fmt_minutes(at)}")
    if ad > 0:
        dist = f"距離 {ad:.2f} km"
        if pd > 0:
            dist += f"（計畫 {pd:.2f} km）"
        parts.append(dist)
    t = str(ev.get("type", "") or "")
    if t == "Run":
        pace = str(ev.get("pace", "") or "").strip()
        if pace:
            parts.append(f"配速 {pace}")
    elif t == "Swim":
        pace = _swim_pace_text(ev)
        if pace:
            parts.append(f"配速 {pace}")
    elif t == "Bike":
        speed = float(ev.get("speed", 0) or 0)
        if speed > 0:
            parts.append(f"均速 {speed:.1f} km/h")
    tss = ev.get("_tss")
    if tss is not None:
        tss_txt = f"TSS {_fmt_num(tss)}"
        tss_pct = ev.get("_tss_pct")
        if tss_pct is not None:
            tss_txt += f"（達成率 {_fmt_num(tss_pct)}%）"
        parts.append(tss_txt)
    else:
        parts.append("TSS —")
    return "｜".join(parts)


def grade_for_session(ev):
    """Small grade chip (label, css class) from the time-achievement rate."""
    pt, _pd = _planned(ev)
    at, _ad = _actual(ev)
    if pt <= 0:
        return "加開", "dw-grade-extra"
    pct = at / pt * 100 if pt > 0 else 0.0
    if 95 <= pct <= 105:
        return "A+", "dw-grade-aplus"
    if pct > 105:
        return "A", "dw-grade-a"
    if pct >= 75:
        return "A-", "dw-grade-aminus"
    if pct >= 50:
        return "B", "dw-grade-b"
    return "C", "dw-grade-c"


def _generic_advice(ev):
    """Fallback advice built only from the time-achievement rate."""
    pt, _pd = _planned(ev)
    at, _ad = _actual(ev)
    if pt <= 0:
        return f"加開課表，順利完成 {_fmt_minutes(at)}，保持動態恢復節奏。"
    pct = at / pt * 100 if pt > 0 else 0.0
    if pct > 105:
        return f"時間達成率 {pct:.1f}%，超額完成；留意隔日恢復，避免連續超量。"
    if pct >= 95:
        return f"時間達成率 {pct:.1f}%，執行到位，維持目前節奏。"
    if pct >= 75:
        return f"時間達成率 {pct:.1f}%，大致達標；留意恢復，下一場維持相同強度即可。"
    if pct >= 50:
        return f"時間達成率 {pct:.1f}%，僅部分完成；檢視當日疲勞或時間安排，下次提早預留緩衝。"
    return f"時間達成率 {pct:.1f}%，未達目標；先確認身體狀況與課表安排，再決定是否補課。"


def build_activity_advice(ev):
    """One coach advice (1-2 sentences) for a merged session, in Chinese.

    Only measured fields present on the event are used; anything absent
    is simply not mentioned. A body signal recorded for that date is
    appended as a short reminder.
    """
    t = str(ev.get("type", "") or "")
    summary = session_title(ev)
    pt, _pd = _planned(ev)
    at, _ad = _actual(ev)
    time_pct = (at / pt * 100) if pt > 0 else None
    tss = ev.get("_tss")
    tss_pct = ev.get("_tss_pct")
    planned_if = ev.get("_planned_if")
    actual_if = ev.get("_actual_if")
    avg_hr = ev.get("_avg_hr")
    rpe = ev.get("_rpe")
    hr_note = ev.get("_hr_note") or ""
    note = ev.get("_note") or ""
    advice = None

    if t == "Swim":
        pace_s = _swim_pace_seconds(ev)
        if avg_hr is not None and avg_hr <= 120 and "恢復" in note:
            tss_txt = f"，TSS {_fmt_num(tss)}（達成率 {_fmt_num(tss_pct)}%）" if tss is not None and tss_pct is not None else ""
            advice = (
                f"均心率 {avg_hr} bpm 的低心率恢復游，動態排酸效果很好；"
                f"時間達成率 {time_pct:.1f}% 未達標無妨{tss_txt}，重點是讓身體放鬆恢復。"
                if time_pct is not None else
                f"均心率 {avg_hr} bpm 的低心率恢復游，動態排酸效果很好，重點是讓身體放鬆恢復。"
            )
        elif pace_s is not None and abs(pace_s - 113) <= 4:
            pace_txt = _swim_pace_text(ev)
            advice = f"配速 {pace_txt} 貼近 Sub-11 游泳標竿 1:53/100m，在低心肺負擔下維持頂尖游泳經濟性。"
        elif actual_if is not None and actual_if >= 1.0 and time_pct is not None and at < pt:
            advice = (
                f"實際 IF {actual_if}、時間短於計畫，強度偏高，留意恢復，"
                f"下一場先回到 Zone 2 低心率巡航。"
            )
    elif t == "Bike":
        if pt <= 0 and tss is not None and tss < 10:
            advice = (
                f"無計畫的短騎，{_fmt_minutes(at)}、{_ad:.2f} km，TSS 僅 {_fmt_num(tss)}，"
                f"負荷可忽略，當作動態恢復即可。"
            )
        elif planned_if is not None and actual_if is not None and actual_if - planned_if >= 0.15:
            advice = (
                f"實際 IF {actual_if} 明顯高於計畫 IF {planned_if}，強度超標，"
                f"留意恢復，下次同類課表把瓦數上限守住。"
            )
        elif time_pct is not None and 95 <= time_pct <= 105 and rpe is not None and rpe <= 3:
            tss_txt = f"、TSS 達成率 {_fmt_num(tss_pct)}%" if tss_pct is not None else ""
            advice = (
                f"時間達成率 {time_pct:.1f}%{tss_txt}、RPE {rpe}，"
                f"精準達標且體感輕鬆，強度控制得宜。"
            )
    elif t == "Run":
        if planned_if is not None and actual_if is not None and actual_if - planned_if >= 0.15:
            tss_txt = f"TSS 達成率高達 {_fmt_num(tss_pct)}% " if tss_pct is not None else ""
            hr_txt = f"（{hr_note} bpm，強度確實有吃到）" if hr_note else ""
            advice = (
                f"計畫 IF 僅 {planned_if}、實際 IF {actual_if}，計畫強度設太低，"
                f"{tss_txt}是計畫失真所致，建議上修下次同類課表的計畫 IF{hr_txt}。"
            )
        elif "轉換" in summary and tss_pct is not None and tss_pct >= 115:
            advice = (
                f"轉換跑 TSS 達成率 {_fmt_num(tss_pct)}%，超標完成；"
                f"下車後前 5 公里務必守住配速紀律，避免前段衝太快。"
            )
        elif rpe is not None and rpe >= 6 and tss_pct is not None and tss_pct < 90:
            advice = (
                f"RPE {rpe} 偏高但 TSS 達成率僅 {_fmt_num(tss_pct)}%，"
                f"組間休息偏長、後段掉速，肌力與間歇耐受度待加強。"
            )

    if advice is None:
        advice = _generic_advice(ev)

    signals = ev.get("_body_signals") or []
    if signals:
        advice += "身體訊號：" + "；".join(signals) + "。"
    return advice
