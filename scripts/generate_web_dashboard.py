from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.append(str(ROOT / "scripts"))

from estimator_226 import (
    attach_recorded_long_ride_if,
    benchmark_metrics_from_result,
    build_benchmark_advice,
    calculate_dynamic_226_estimate,
)
from generate_articles_page import parse_articles_md_to_body_html
from weekly_review import build_weekly_training_reviews, build_weekly_coach_html
from activity_coach import (
    build_activity_advice,
    dedupe_body_signals,
    grade_for_session,
    merge_measured_into_events,
    session_numbers,
    session_title,
)

CACHE_FILE = ROOT / "data" / "raw" / "calendar_cache.json"
MEASURED_FILE = ROOT / "data" / "processed" / "measured_sessions_2026-12-10.json"
PLAN_PERIODS_FILE = ROOT / "config" / "training_plan_periods.json"
OUT_INDEX = ROOT / "outputs" / "index.html"
WEEKLY_DIR = ROOT / "outputs" / "weekly"
WEEKDAYS = ["一", "二", "三", "四", "五", "六", "日"]

def simple_md_to_html(md_text: str) -> str:
    """Converts basic Markdown syntax (headings, bold, lists, tables) into clean HTML."""
    if not md_text:
        return "<p style='color: var(--text-muted);'>尚無詳細內容</p>"

    lines = md_text.split("\n")
    html_lines = []
    in_table = False
    table_has_header = False

    for line in lines:
        stripped = line.strip()

        # Table processing
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if all(set(c).issubset({"-", ":", " "}) for c in cells):
                # Separator line
                continue

            processed_cells = []
            for c in cells:
                c_proc = re.sub(r"\[([^\]]+)\]\((https?://[^\)]+)\)", r'<a href="\2" target="_blank" style="color:#0284C7; font-weight:700; text-decoration:none; background:rgba(56,189,248,0.12); padding:4px 10px; border-radius:6px; border:1px solid rgba(56,189,248,0.3); display:inline-block; font-size:0.85rem;">\1 ↗</a>', c)
                c_proc = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", c_proc)
                processed_cells.append(c_proc)
            
            if not in_table:
                in_table = True
                html_lines.append('<table class="table-custom">')
                html_lines.append('<thead><tr>' + ''.join(f'<th>{c}</th>' for c in processed_cells) + '</tr></thead><tbody>')
            else:
                html_lines.append('<tr>' + ''.join(f'<td>{c}</td>' for c in processed_cells) + '</tr>')
            continue
        elif in_table:
            in_table = False
            html_lines.append('</tbody></table>')

        # Convert Markdown links [text](url) to HTML <a href="url" target="_blank">text ↗</a>
        line_processed = re.sub(
            r"\[([^\]]+)\]\((https?://[^\)]+)\)",
            r'<a href="\2" target="_blank" style="color:#0284C7; font-weight:700; text-decoration:none;">\1 <span style="font-size:0.8em; color:var(--accent-cyan);">↗</span></a>',
            stripped
        )

        # Headings
        if line_processed.startswith("### "):
            html_lines.append(f'<h3 style="color:#0284C7; margin-top:20px; margin-bottom:8px;">{line_processed[4:]}</h3>')
        elif line_processed.startswith("## "):
            html_lines.append(f'<h2 style="color:#0284C7; margin-top:24px; margin-bottom:12px; border-bottom: 1px solid var(--border-color); padding-bottom:6px;">{line_processed[3:]}</h2>')
        elif line_processed.startswith("# "):
            html_lines.append(f'<h1 style="color:#0F172A; margin-top:28px; margin-bottom:14px; font-size:1.5rem;">{line_processed[2:]}</h1>')
        # Lists
        elif line_processed.startswith("- ") or line_processed.startswith("* "):
            content = line_processed[2:]
            content = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", content)
            html_lines.append(f'<li style="margin-left:20px; margin-bottom:6px; color:var(--text-main);">{content}</li>')
        elif line_processed.startswith("1. ") or line_processed.startswith("2. ") or line_processed.startswith("3. "):
            content = line_processed[3:]
            content = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", content)
            html_lines.append(f'<div style="margin-left:12px; margin-bottom:6px;"><strong>{line_processed[:2]}</strong> {content}</div>')
        elif line_processed.startswith("> "):
            html_lines.append(f'<blockquote style="background:rgba(6,182,212,0.1); border-left:4px solid var(--accent-cyan); padding:10px 14px; margin:12px 0; border-radius:4px; font-size:0.9rem;">{line_processed[2:]}</blockquote>')
        elif line_processed == "---":
            html_lines.append('<hr style="border:none; border-top:1px solid var(--border-color); margin:20px 0;">')
        elif line_processed:
            text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", line_processed)
            html_lines.append(f'<p style="margin-bottom:10px; color:var(--text-main);">{text}</p>')

    if in_table:
        html_lines.append('</tbody></table>')

    return "\n".join(html_lines)


def load_cache():
    if not CACHE_FILE.exists():
        raise FileNotFoundError(f"Calendar cache file not found: {CACHE_FILE}")
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)
    if not isinstance(cache, dict):
        raise ValueError(f"Invalid calendar cache format in {CACHE_FILE}: expected JSON object.")
    return cache


def build_daily_feedback_cards(events, measured=None):
    """Compact daily review: one row per completed session, oldest first.

    Measured sessions are merged by (date, sport) so a session the cache
    has not synced yet still appears with its measured values. Each row
    shows the key numbers and one data-driven coach advice (see
    scripts/activity_coach.py); sessions without measured detail get a
    generic advice built only from the time-achievement rate.
    """
    merged = merge_measured_into_events(events, measured or {})
    completed = [
        ev for ev in merged
        if (ev.get("actual_time", 0) or 0) > 0 or (ev.get("actual_dist", 0) or 0) > 0
    ]
    completed.sort(key=lambda x: (str(x.get("date", "")), str(x.get("type", ""))))
    dedupe_body_signals(completed)

    if not completed:
        return "<p style='color:var(--text-muted); font-size:0.88rem; margin-top:6px;'>當週尚無已執行完畢之課表紀錄。系統將於您完成 TrainingPeaks 課表並上傳更新後，自動顯示個別訓練成果建議與注意事項。</p>"

    weekdays_zh = "一二三四五六日"
    rows_html = []
    for ev in completed:
        try:
            ev_date = date.fromisoformat(ev["date"])
            date_disp = f"{ev_date:%m/%d} 週{weekdays_zh[ev_date.weekday()]}"
        except Exception:
            date_disp = ev.get("date", "")

        t = ev.get("type", "Other")
        icon = "🚴‍♂️" if t == "Bike" else "🏃‍♂️" if t == "Run" else "🏊‍♂️" if t == "Swim" else "🏋️‍♂️" if t == "Strength" else "📌"
        color = "#0284C7" if t == "Bike" else "#D97706" if t == "Run" else "#0891B2" if t == "Swim" else "#059669"
        grade_label, grade_cls = grade_for_session(ev)
        rows_html.append(f"""
        <div class="dw-row" style="border-left-color: {color};">
            <div class="dw-row-head">
                <span class="dw-date">{escape(date_disp)}</span>
                <span class="dw-sport-icon">{icon}</span>
                <span class="dw-name">{escape(session_title(ev))}</span>
                <span class="dw-grade {grade_cls}">{escape(grade_label)}</span>
            </div>
            <div class="dw-row-body">
                <div class="dw-nums">{escape(session_numbers(ev))}</div>
                <div class="dw-advice">💬 {escape(build_activity_advice(ev))}</div>
            </div>
        </div>
        """)
    return '<div class="daily-compact-list">\n' + "\n".join(rows_html) + "\n</div>"


OVERVIEW_SPORTS = (("Swim", "游泳"), ("Bike", "騎車"), ("Run", "跑步"))


def load_measured():
    """Load the measured-sessions bridge file (TSS/RPE/fitness/body signals).

    Returns {} when the file is absent so weeks without measured data
    simply show '—' for TSS instead of failing the dashboard build.
    """
    if MEASURED_FILE.exists():
        try:
            with open(MEASURED_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("Warning loading measured sessions:", e)
    return {}


def load_all_measured():
    """Merge every measured-sessions bridge file (new files appear as the
    cron adds them) for the weekly coach box.

    Sessions are keyed by (date, sport); a later file wins on duplicates.
    Body signals are deduped by (date, text). The fitness snapshot is the
    latest by date. Returns {} when no file exists, so weeks without
    measured data simply fall back to the time-based coach messages.
    """
    merged = {"sessions": [], "body_signals": [], "fitness_snapshot": {},
              "metadata": {}}
    files = sorted((ROOT / "data" / "processed").glob("measured_sessions_*.json"))
    by_key = {}
    seen_signals = set()
    latest_fitness = None
    latest_fitness_date = ""
    latest_pulled = ""
    for path in files:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print("Warning loading measured sessions:", path, e)
            continue
        for s in data.get("sessions", []) or []:
            key = (str(s.get("date", "")), str(s.get("sport", "")).strip().lower())
            by_key[key] = s
        for b in data.get("body_signals", []) or []:
            row = (str(b.get("date", "")), str(b.get("text", "")))
            if row not in seen_signals:
                seen_signals.add(row)
                merged["body_signals"].append(b)
        snap = data.get("fitness_snapshot") or {}
        snap_date = str(snap.get("date", ""))
        if snap and snap_date >= latest_fitness_date:
            latest_fitness = snap
            latest_fitness_date = snap_date
        pulled = str((data.get("metadata") or {}).get("pulled_date", ""))
        if pulled >= latest_pulled:
            latest_pulled = pulled
            merged["metadata"] = data.get("metadata") or {}
    merged["sessions"] = [by_key[k] for k in sorted(by_key)]
    merged["body_signals"].sort(key=lambda b: (str(b.get("date", "")), str(b.get("text", ""))))
    if latest_fitness:
        merged["fitness_snapshot"] = latest_fitness
    return merged


VALIDATED_LONG_RIDES_FILE = ROOT / "data" / "processed" / "validated_long_rides.json"


def _refresh_benchmark_advice(est_snap):
    """Rebuild the Sub-11 benchmark advice with the freshest long-ride NP
    list from validated_long_rides.json (cron-maintained: new outdoor long
    rides are appended there; see validate_bike_exponent.py).

    Returns a new benchmark_comparison dict, or None to keep the
    estimator's version when the file is missing or has no usable rides.
    Recorded IFs are attached by date from the estimator's measured
    constants; rides without a recorded IF are judged on NP alone
    (never computed as NP/FTP, which would contradict TrainingPeaks).
    """
    try:
        with open(VALIDATED_LONG_RIDES_FILE, "r", encoding="utf-8") as f:
            db = json.load(f)
        rides = []
        for r in (db.get("rides") or []):
            if not isinstance(r, dict) or r.get("np_w") is None:
                continue
            rides.append({
                "date": str(r.get("date", "")),
                "np_w": r.get("np_w"),
                "distance_km": r.get("distance_km"),
                "flags": list(r.get("flags") or []),
            })
        if not rides:
            return None
        metrics = benchmark_metrics_from_result(est_snap)
        metrics["long_rides"] = attach_recorded_long_ride_if(rides)
        advice = build_benchmark_advice(metrics)
        bench = dict((est_snap or {}).get("benchmark_comparison") or {})
        bench["swim_advice"] = advice["swim_advice"]
        bench["bike_advice"] = advice["bike_advice"]
        bench["run_advice"] = advice["run_advice"]
        bench["sub11_coach_advice"] = advice["summary"]
        return bench
    except Exception as e:
        print("Warning refreshing benchmark advice:", e)
        return None


def _fmt_num(value):
    """Format a number with up to 2 decimals, trimming trailing zeros."""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def build_week_overview(week, w_monday, w_sunday, events, review, est_snap,
                        measured, as_of, cache_last_sync, cache, weekly_reviews):
    """Build the per-week overview dict for the dashboard.

    Planned/actual time & distance come from the TrainingPeaks calendar
    cache only; actuals never count events dated after ``as_of`` (no
    look-ahead). TSS comes only from the measured-sessions bridge file,
    merged by date; weeks without measured data get tss_total None.
    Fitness snapshot / key-session ratings / body signals are attached
    only to the week containing their date, except that the week holding
    the bridge file's pulled_date also lists every body signal from that
    analysis (all date-labelled) so the current week's warnings are
    complete. Near-4-week distance means are computed from the cache
    over the same completed-week set as training_review's
    previous_four_mean_hours (NOT the estimator's rolling values: the
    estimator divides the 28-day total by 4.0 weeks).
    """
    monday_s = w_monday.isoformat()
    sunday_s = w_sunday.isoformat()
    sports = {}
    for code, name in OVERVIEW_SPORTS:
        planned_min = 0.0
        planned_km = 0.0
        actual_min = 0.0
        actual_km = 0.0
        sessions = 0
        for ev in events:
            if ev.get("type") != code:
                continue
            original = ev.get("original_plan") or {}
            planned_min += float(original.get("planned_time", ev.get("planned_time", 0)) or 0)
            planned_km += float(original.get("planned_dist", ev.get("planned_dist", 0)) or 0)
            try:
                ev_date = date.fromisoformat(ev.get("date", ""))
            except (ValueError, TypeError):
                continue
            if ev_date > as_of:
                continue
            actual_min += float(ev.get("actual_time", 0) or 0)
            actual_km += float(ev.get("actual_dist", 0) or 0)
            if float(ev.get("actual_time", 0) or 0) > 0:
                sessions += 1
        sports[code.lower()] = {
            "sport": code, "name": name,
            "planned_minutes": planned_min, "actual_minutes": actual_min,
            "planned_km": round(planned_km, 2), "actual_km": round(actual_km, 2),
            "sessions": sessions, "tss": None,
        }

    week_sessions = [
        s for s in measured.get("sessions", [])
        if monday_s <= str(s.get("date", "")) <= sunday_s
    ]
    tss_total = None
    if week_sessions:
        tss_total = 0.0
        for s in week_sessions:
            tss = s.get("tss")
            if tss is None:
                continue
            tss_total += float(tss)
            key = str(s.get("sport", "")).lower()
            if key in sports:
                sports[key]["tss"] = round(
                    (sports[key]["tss"] or 0.0) + float(tss), 2)
        tss_total = round(tss_total, 2)

    # Key-session ratings, built from the measured fields only.
    key_ratings = []
    for s in sorted(week_sessions, key=lambda x: str(x.get("date", ""))):
        parts = [f"TSS {_fmt_num(s['tss'])}"] if s.get("tss") is not None else []
        if s.get("tss_achievement_pct") is not None:
            parts.append(f"達成率 {_fmt_num(s['tss_achievement_pct'])}%")
        if s.get("planned_if") is not None and s.get("actual_if") is not None:
            parts.append(f"計畫 IF {s['planned_if']}／實際 IF {s['actual_if']}")
        elif s.get("if") is not None:
            parts.append(f"IF {s['if']}")
        if s.get("avg_hr") is not None:
            parts.append(f"均心率 {s['avg_hr']}")
        if s.get("rpe") is not None:
            parts.append(f"RPE {s['rpe']}")
        if s.get("hr_note"):
            parts.append(str(s["hr_note"]))
        if s.get("note"):
            parts.append(str(s["note"]))
        key_ratings.append({
            "date": str(s.get("date", "")),
            "sport": str(s.get("sport", "")),
            "title": str(s.get("title", "")),
            "detail": "，".join(parts),
            "source": str(s.get("source", "")),
        })

    snapshot = measured.get("fitness_snapshot") or {}
    fitness = None
    if monday_s <= str(snapshot.get("date", "")) <= sunday_s:
        fitness = {
            "date": str(snapshot.get("date", "")),
            "fitness": snapshot.get("fitness_ctl"),
            "fatigue": snapshot.get("fatigue_atl"),
            "form": snapshot.get("form_tsb"),
            "source": str(snapshot.get("source", "")),
        }

    body_signals = [
        {"date": str(b.get("date", "")), "text": str(b.get("text", "")),
         "source": str(b.get("source", ""))}
        for b in measured.get("body_signals", [])
        if monday_s <= str(b.get("date", "")) <= sunday_s
    ]
    # The week holding the bridge file's pulled_date also lists every
    # body signal from that analysis (date-labelled), so the current
    # week's warnings are complete even when a signal dates to last week.
    pulled_date = str((measured.get("metadata") or {}).get("pulled_date", ""))
    include_recent_signals = bool(pulled_date) and monday_s <= pulled_date <= sunday_s
    if include_recent_signals:
        seen = {(b["date"], b["text"]) for b in body_signals}
        for b in measured.get("body_signals", []):
            row = {"date": str(b.get("date", "")), "text": str(b.get("text", "")),
                   "source": str(b.get("source", ""))}
            if (row["date"], row["text"]) not in seen:
                body_signals.append(row)
                seen.add((row["date"], row["text"]))
        body_signals.sort(key=lambda b: b["date"])

    # Near-4-week actual-distance means from the cache, over the same
    # completed-week set as previous_four_mean_hours.
    prior_weeks = [
        ww for ww in range(max(1, week - 4), week)
        if weekly_reviews.get(ww, {}).get("hours", {}).get("total") is not None
        and not weekly_reviews.get(ww, {}).get("is_partial")
    ]
    rolling_4w_avg_km = {"swim": None, "bike": None, "run": None}
    if len(prior_weeks) >= 3:
        # 只加總 prior_weeks 各週的距離（以 ISO 週歸屬判定），分子分母同一週集合；
        # 舊寫法取首週週一至末週週日的整段（含被跳過的那週），缺 1 週時均量高估約 33%。
        prior_set = set(prior_weeks)
        for code in ("Swim", "Bike", "Run"):
            total_km = 0.0
            for ev in cache.values():
                if ev.get("type") != code:
                    continue
                try:
                    ev_date = date.fromisoformat(ev.get("date", ""))
                except (ValueError, TypeError):
                    continue
                iso = ev_date.isocalendar()
                if iso.year == review["year"] and iso.week in prior_set and ev_date <= as_of:
                    total_km += float(ev.get("actual_dist", 0) or 0)
            rolling_4w_avg_km[code.lower()] = round(total_km / len(prior_weeks), 2)

    # Planned sessions not yet executed (date after as_of, still planned).
    remaining = []
    for ev in sorted(events, key=lambda x: str(x.get("date", ""))):
        try:
            ev_date = date.fromisoformat(ev.get("date", ""))
        except (ValueError, TypeError):
            continue
        if ev_date <= as_of:
            continue
        original = ev.get("original_plan") or {}
        planned_min = float(original.get("planned_time", ev.get("planned_time", 0)) or 0)
        if planned_min <= 0:
            continue
        planned_km = float(original.get("planned_dist", ev.get("planned_dist", 0)) or 0)
        remaining.append({
            "date": ev_date.isoformat(),
            "sport": str(ev.get("type", "")),
            "summary": str(ev.get("summary", "")),
            "planned_minutes": planned_min,
            "planned_km": round(planned_km, 2),
        })

    if review.get("is_partial"):
        status_note = "本週累計（尚未結算）"
    elif review.get("is_future"):
        status_note = "尚未開始，僅列計畫"
    else:
        status_note = "本週結算"

    return {
        "week": week, "monday": monday_s, "sunday": sunday_s,
        "status_note": status_note,
        "is_partial": bool(review.get("is_partial")),
        "is_future": bool(review.get("is_future")),
        "sports": sports,
        "planned_minutes_total": round(
            sum(v["planned_minutes"] for v in sports.values()), 1),
        "actual_minutes_total": round(
            sum(v["actual_minutes"] for v in sports.values()), 1),
        "tss_total": tss_total,
        "tss_source": str(measured.get("metadata", {}).get("sources", {}).get("sessions", "")),
        "cache_last_sync": cache_last_sync,
        "previous_four_mean_hours": review.get("previous_four_mean_hours"),
        "previous_four_count": review.get("previous_four_count"),
        "rolling_4w_avg_km": rolling_4w_avg_km,
        "rolling_4w_weeks": prior_weeks,
        "fitness": fitness,
        "key_ratings": key_ratings,
        "body_signals": body_signals,
        "body_signals_include_recent": include_recent_signals,
        "remaining": remaining,
    }


def build_week_overview_html(ov):
    """Render the week-overview dict as HTML for the overview subtab."""
    rows = ""
    for key in ("swim", "bike", "run"):
        v = ov["sports"][key]
        tss = _fmt_num(v["tss"]) if v["tss"] is not None else "—"
        rows += (
            "<tr><td><strong>" + escape(v["name"]) + "</strong></td>"
            "<td>" + _fmt_num(v["planned_minutes"]) + " 分鐘</td>"
            "<td>" + _fmt_num(v["actual_minutes"]) + " 分鐘（" + str(v["sessions"]) + " 次）</td>"
            "<td>" + (_fmt_num(v["planned_km"]) + " km" if v["planned_km"] else "—") + "</td>"
            "<td>" + _fmt_num(v["actual_km"]) + " km</td>"
            "<td>" + tss + "</td></tr>"
        )
    tss_total = _fmt_num(ov["tss_total"]) if ov["tss_total"] is not None else "—"
    rows += (
        "<tr><td><strong>合計</strong></td>"
        "<td><strong>" + _fmt_num(ov["planned_minutes_total"]) + " 分鐘</strong></td>"
        "<td><strong>" + _fmt_num(ov["actual_minutes_total"]) + " 分鐘</strong></td>"
        "<td>—</td><td>—</td>"
        "<td><strong>" + tss_total + "</strong></td></tr>"
    )

    prev4 = ov.get("previous_four_mean_hours")
    prev4_text = (
        f"前四週平均 {prev4:.2f} 小時／週（{ov.get('previous_four_count')}/4 週完整資料）"
        if prev4 is not None else "前四週完整時數不足 3 週，暫無平均")
    avg = ov.get("rolling_4w_avg_km") or {}
    avg_text = (
        f"游泳 {_fmt_num(avg['swim'])} km／週、單車 {_fmt_num(avg['bike'])} km／週、"
        f"跑步 {_fmt_num(avg['run'])} km／週（前 {len(ov.get('rolling_4w_weeks') or [])} 週完整週）"
        if all(avg.get(k) is not None for k in ("swim", "bike", "run"))
        else "近四週距離均量資料不足")

    fitness_html = ""
    if ov.get("fitness"):
        f = ov["fitness"]
        fitness_html = (
            '<h4>體能快照（僅當週）</h4><p>Fitness ' + escape(str(f["fitness"])) +
            "／Fatigue " + escape(str(f["fatigue"])) +
            "／Form " + escape(str(f["form"])) +
            "（" + escape(f["source"]) + "，" + escape(f["date"]) + "）。</p>")

    ratings_html = ""
    if ov.get("key_ratings"):
        items = "".join(
            "<li>" + escape(r["date"]) + " " + escape(r["title"]) + "："
            + escape(r["detail"]) + "</li>" for r in ov["key_ratings"])
        ratings_html = "<h4>關鍵課表評分</h4><ul>" + items + "</ul>"

    signals_html = ""
    if ov.get("body_signals"):
        items = "".join(
            "<li>" + escape(b["date"]) + "：" + escape(b["text"]) + "</li>"
            for b in ov["body_signals"])
        recent_note = ("（含本次分析收到的上週警訊，皆標註日期）"
                       if ov.get("body_signals_include_recent") else "")
        signals_html = "<h4>身體警訊" + escape(recent_note) + "</h4><ul>" + items + "</ul>"

    remaining_html = ""
    if ov.get("remaining"):
        items = "".join(
            "<li>" + escape(r["date"]) + " " + escape(r["summary"]) + "：計畫 "
            + _fmt_num(r["planned_minutes"]) + " 分鐘"
            + (f"／{_fmt_num(r['planned_km'])} km" if r["planned_km"] else "")
            + "</li>" for r in ov["remaining"])
        remaining_html = "<h4>尚未執行（計畫，非實際）</h4><ul>" + items + "</ul>"

    tss_note = (
        "TSS 僅列入實測中介檔有紀錄的場次；無紀錄的週顯示 —。"
        "本週為進行中週，時間／距離欄僅含快取已同步場次（快取最後同步 "
        + escape(ov.get("cache_last_sync", "")) +
        "），TSS 欄含該筆實測。"
        if ov["tss_total"] is not None and ov.get("is_partial")
        else "TSS 僅列入實測中介檔有紀錄的場次；無紀錄的週顯示 —。")
    source_note = (
        "資料來源：時間／距離為 TrainingPeaks 行事曆快取（最後同步 "
        + escape(ov.get("cache_last_sync", "")) + "）；TSS 為 "
        + escape(ov.get("tss_source", "")) + "；"
        "近四週時數平均沿用 training_review 的 previous_four_mean_hours，"
        "距離均量為快取實算之前四週完整週均值（與 previous_four_mean_hours 同一週集合）。"
        "身體警訊與體能快照來自分析快照（日期見各項標註，體能快照日期為 " + escape(str((ov.get("fitness") or {}).get("date", ""))) + "），僅列於當週並標註日期。")

    return (
        '<section class="section-box week-overview-box" id="weekOverviewBox">'
        '<div class="section-title">📊 本週總覽 · W' + f"{ov['week']:02d}" + " — "
        + escape(ov["status_note"]) + "</div>"
        '<table class="table-custom"><thead><tr><th>分項</th><th>計畫時間</th>'
        "<th>實際時間</th><th>計畫距離</th><th>實際距離</th><th>TSS</th>"
        "</tr></thead><tbody>" + rows + "</tbody></table>"
        "<p><strong>本週總 TSS：" + tss_total + "</strong>（" + escape(tss_note) + "）</p>"
        "<p><strong>近 4 週均量：</strong>" + escape(avg_text) + "；"
        + escape(prev4_text) + "。</p>"
        + fitness_html + ratings_html + signals_html + remaining_html
        + '<p class="weekly-review-note">' + escape(source_note) + "</p>"
        "</section>"
    )


RACE_HISTORY_FILE = ROOT / "data" / "processed" / "race_history.json"

_FLAG_LABELS = {
    "swim_shortened_suspected": "⚠️ 游泳疑縮短",
    "mountain_course": "⛰️ 山路",
    "heat": "🌡️ 炎熱",
    "run_blowup": "💥 爆掉",
    "transitions_not_recorded": "T 未記錄",
    "swim_time_corrected": "游泳欄已修正",
}


def _fmt_hhmm(mins):
    if mins is None:
        return "—"
    total = int(round(mins))
    return f"{total // 60}:{total % 60:02d}"


def build_race_history_html(calibration):
    """歷年比賽成績＋校準依據區塊（2026-12-12 起，置於預估分頁）。

    資料來自 data/processed/race_history.json；校準數字來自
    estimator 的 race_history_calibration。缺檔時回空字串，不報錯。
    """
    try:
        with open(RACE_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    except Exception:
        return ""
    tri = history.get("triathlon", [])
    if not tri:
        return ""
    cal = calibration or {}

    def race_table(cat, title):
        rows = [r for r in tri if r.get("category") == cat]
        if not rows:
            return ""
        pb_candidates = [r for r in rows if r.get("total_mins")
                         and "swim_shortened_suspected" not in r.get("flags", [])]
        pb = min(pb_candidates, key=lambda r: r["total_mins"]) if pb_candidates else None
        body = []
        for r in rows:
            is_pb = pb is not None and r is pb
            row_style = ("background:rgba(5,150,105,0.10);font-weight:700;"
                         if is_pb else "")
            flags = "、".join(_FLAG_LABELS.get(fl, fl) for fl in r.get("flags", []))
            note = escape(r.get("note") or "")
            note_cell = "；".join(x for x in [flags, note] if x)
            cells = [r.get("date") or "—", escape(r.get("name") or ""),
                     r.get("swim") or "—", r.get("t1") or "—",
                     r.get("bike") or "—", r.get("t2") or "—",
                     r.get("run") or "—",
                     (r.get("total") or "—") + (" 🏆 PB" if is_pb else "")]
            tds = "".join(
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);'
                f'white-space:nowrap;">{c}</td>' for c in cells)
            body.append(
                f'<tr style="{row_style}">{tds}'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);'
                f'font-size:0.76rem;color:var(--text-muted);min-width:180px;">{note_cell}</td></tr>')
        head = "".join(
            f'<th style="padding:6px 8px;text-align:left;border-bottom:2px solid var(--border-color);'
            f'white-space:nowrap;color:#475569;">{h}</th>'
            for h in ["日期", "賽事", "游泳", "T1", "騎車", "T2", "跑步", "總時間", "備註"])
        return (
            f'<div style="font-weight:700;color:#0F172A;margin:16px 0 8px;">{title}（{len(rows)} 場）</div>'
            f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;'
            f'font-size:0.84rem;width:100%;"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')

    def offset_table(cat_label, bases_key, offsets_key, stats_key):
        bases = cal.get(bases_key) or {}
        offsets = cal.get(offsets_key) or {}
        stats = cal.get(stats_key) or {}
        labels = {"swim": "🏊 游泳", "t1": "⏱️ T1", "bike": "🚴 騎車",
                  "t2": "⏱️ T2", "run": "🏃 跑步"}
        rows = []
        for split in ("swim", "t1", "bike", "t2", "run"):
            st = stats.get(split) or {}
            base = bases.get(split)
            off = offsets.get(split, 0)
            rows.append(
                '<tr>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{labels[split]}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{_fmt_hhmm(base)}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">+{off} 分</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;"><strong>{_fmt_hhmm((base or 0) + off)}</strong></td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{_fmt_hhmm(st.get("recent3_mean_mins"))}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{_fmt_hhmm(st.get("median_mins"))}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{_fmt_hhmm(st.get("best_mins"))}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap;">{st.get("n", "—")}</td>'
                '</tr>')
        head = "".join(
            f'<th style="padding:6px 8px;text-align:left;border-bottom:2px solid var(--border-color);'
            f'white-space:nowrap;color:#475569;">{h}</th>'
            for h in ["分項", "模型基底", "校準偏移", "校準後基底",
                      "實證水準（近3場均）", "歷年中位數", "歷年最佳", "有效場次"])
        return (
            f'<div style="font-weight:700;color:#0F172A;margin:16px 0 8px;">{cat_label} 校準偏移對照</div>'
            f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;'
            f'font-size:0.84rem;width:100%;"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')

    pb226 = cal.get("pb_226") or {}
    pb113 = cal.get("pb_113") or {}
    mpb = cal.get("marathon_pb") or {}
    combined = cal.get("combined_best_splits_226_mins")
    summary = (
        f'226 共 {sum(1 for r in tri if r.get("category") == "226")} 場，'
        f'最佳 <strong>{escape(str(pb226.get("total", "—")))}</strong>'
        f'（{escape(str(pb226.get("date", "")))} {escape(str(pb226.get("name", "")))}）；'
        f'113 共 {sum(1 for r in tri if r.get("category") == "113")} 場，'
        f'最佳 <strong>{escape(str(pb113.get("total", "—")))}</strong>'
        f'（{escape(str(pb113.get("date", "")))} {escape(str(pb113.get("name", "")))}）；'
        f'全程馬拉松 {cal.get("marathon_count", "—")} 場，'
        f'PB <strong>{escape(str(mpb.get("time", "—")))}</strong>'
        f'（{escape(str(mpb.get("date", "")))} {escape(str(mpb.get("name", "")))}）。'
        + (f'各分項歷史最佳拼湊（不同場次）合計 {_fmt_hhmm(combined)}，'
           f'距 Sub-11 藍圖 10:54 仍有差距，校準後預估已反映此現實。'
           if combined else ""))
    method = escape(cal.get("method") or "")
    exclusions = escape(cal.get("exclusions") or "")
    return f"""
                    <!-- RACE HISTORY & CALIBRATION (2026-12-12) -->
                    <div class="section-box" style="margin-top: 20px; line-height: 1.7;">
                        <div class="section-title">🏅 歷年比賽成績與預估校準依據</div>
                        <p style="font-size:0.88rem;color:#334155;">{summary}</p>
                        <p style="font-size:0.84rem;color:var(--text-muted);margin-top:6px;">
                            校準方法：{method}。{exclusions}。
                            226 總偏移 +{cal.get("total_offset_226_mins", 0)} 分、113 總偏移 +{cal.get("total_offset_703_mins", 0)} 分，
                            已套用到上方三情境與澎湖預估；訓練量衰退懲罰另計。
                            資料來源：{escape(cal.get("source") or "使用者提供之歷年成績")}。
                        </p>
                        {offset_table("226", "bases_226", "offsets_226", "stats_226")}
                        {offset_table("113", "bases_703", "offsets_703", "stats_703")}
                        {race_table("226", "226 歷年成績")}
                        {race_table("113", "113 歷年成績")}
                    </div>"""


def generate_52_week_dashboard():
    today = date.today()
    current_year = today.year
    current_week_num = today.isocalendar().week

    cache = load_cache()
    measured = load_measured()
    measured_all = load_all_measured()
    cache_last_sync = ""
    try:
        cache_last_sync = max(
            str(ev.get("last_synced", "")) for ev in cache.values()
        ).replace("T", " ")[:16]
    except ValueError:
        cache_last_sync = ""
    weekly_reviews = build_weekly_training_reviews(cache, current_year, today)

    plan_periods = {}
    if PLAN_PERIODS_FILE.exists():
        try:
            with open(PLAN_PERIODS_FILE, "r", encoding="utf-8") as f:
                plan_periods = json.load(f)
        except Exception as e:
            print("Warning loading plan periods config:", e)

    cache_by_week = {}
    for uid, ev in cache.items():
        try:
            ev_date = date.fromisoformat(ev["date"])
            w_num = ev_date.isocalendar().week
            if w_num not in cache_by_week:
                cache_by_week[w_num] = []
            cache_by_week[w_num].append(ev)
        except Exception:
            pass

    weeks_data = {}
    for w in range(1, 54):
        try:
            w_monday = date.fromisocalendar(current_year, w, 1)
        except ValueError:
            continue
        w_sunday = w_monday + timedelta(days=6)

        events = cache_by_week.get(w, [])

        swim_dist = sum(ev.get("actual_dist", 0) for ev in events if ev.get("type") == "Swim")
        bike_dist = sum(ev.get("actual_dist", 0) for ev in events if ev.get("type") == "Bike")
        run_dist = sum(ev.get("actual_dist", 0) for ev in events if ev.get("type") == "Run")

        planned_time = sum(ev.get("original_plan", {}).get("planned_time", ev.get("planned_time", 0)) for ev in events)
        actual_time = sum(ev.get("actual_time", 0) for ev in events)
        exec_rate = (actual_time / planned_time * 100) if planned_time > 0 else None  # 無計畫時數時不顯示執行率

        if w < current_week_num:
            status_tag = "Past"
            status_label = "已完成"
        elif w == current_week_num:
            status_tag = "Current"
            status_label = "本週進行中"
        else:
            status_tag = "Future"
            status_label = "預計計畫"

        # Training phase / ATP Period lookup (Authoritative config -> Dynamic -> Fallback)
        phase = plan_periods.get(str(w)) or plan_periods.get(w)
        if not phase:
            monday_events = [ev for ev in events if ev.get("date") == str(w_monday)]
            for ev in monday_events:
                summary = ev.get("summary", "")
                match = re.search(r"\b(Base|Build)\s*(\d+)-(\d+)\b", summary, re.IGNORECASE)
                if match:
                    phase_type = match.group(1).capitalize()
                    phase_cycle = match.group(2)
                    phase_week = match.group(3)
                    phase = f"{phase_type} {phase_cycle} - Week {phase_week}"
                    break

        if not phase:
            if w <= 15:
                phase = "Base 1"
            elif w <= 27:
                phase = "Base 2"
            elif w == 28:
                phase = "Base 2 - Week 1"
            elif w == 29:
                phase = "Base 2 - Week 2"
            elif w == 30:
                phase = "Base 2 - Week 3"
            elif w == 31:
                phase = "Base 2 - Week 4 (Recovery)"
            elif w == 32:
                phase = "Base 3 - Week 1"
            elif w == 33:
                phase = "Base 3 - Week 2"
            elif w == 34:
                phase = "Base 3 - Week 3"
            elif w == 35:
                phase = "Base 3 - Week 4 (Recovery)"
            elif w == 36:
                phase = "Build 1 - Week 1"
            elif w == 37:
                phase = "Build 1 - Week 2"
            elif w == 38:
                phase = "Build 1 - Week 3"
            elif w == 39:
                phase = "Build 1 - Week 4 (Recovery)"
            elif w == 40:
                phase = "Peak - Week 1"
            elif 41 <= w <= 43:
                phase = f"Taper - Week {w - 40}"
            elif w == 44:
                phase = "Race Week 🏆 (墾丁 70.3)"
            elif w == 45:
                phase = "Transition - Week 1"
            elif w == 46:
                phase = "Transition - Week 2"
            elif w == 47:
                phase = "Base 1 - Week 1"
            elif w == 48:
                phase = "Base 1 - Week 2"
            elif w == 49:
                phase = "Base 1 - Week 3"
            elif w == 50:
                phase = "Base 1 - Week 4 (Recovery)"
            elif w == 51:
                phase = "Base 2 - Week 1"
            elif w == 52:
                phase = "Base 2 - Week 2"
            elif w == 53:
                phase = "Base 2 - Week 3"
            else:
                phase = "Off-Season / Maintenance"

        # Read reports content if available
        art_md_file = WEEKLY_DIR / f"{current_year}-W{w:02d}_當週鐵人新知與文章整理_中文版.md"
        if art_md_file.exists():
            art_html = parse_articles_md_to_body_html(
                art_md_file.read_text(encoding="utf-8"), week_num=w, year=current_year)
        else:
            art_html = "<p style='color:var(--text-muted);'>該週尚未產生鐵人新知報告</p>"

        # Read Strength Plan content if available
        str_md_file1 = WEEKLY_DIR / f"{current_year}-W{w:02d}_第{w:02d}週肌力訓練計畫.md"
        str_md_file2 = WEEKLY_DIR / f"{current_year}-W{w:02d}_當週肌力訓練計畫.md"
        if str_md_file1.exists():
            str_html = simple_md_to_html(str_md_file1.read_text(encoding="utf-8"))
        elif str_md_file2.exists():
            str_html = simple_md_to_html(str_md_file2.read_text(encoding="utf-8"))
        else:
            str_html = "<p style='color:var(--text-muted);'>該週尚未產生肌力訓練計畫與課表報告</p>"

        # Target execution review report for current week: '上週' for week w should be prev_w (w - 1)
        prev_w = w - 1 if w > 1 else 1
        prev_rev_file = WEEKLY_DIR / f"{current_year}-W{prev_w:02d}_當週執行率回顧報告.md"
        curr_rev_file = WEEKLY_DIR / f"{current_year}-W{w:02d}_當週執行率回顧報告.md"
        
        # Target execution review report for week w
        # If the week itself has an execution review report (e.g. past weeks or current week after Sunday generation), show it!
        # Otherwise fallback to previous week's report if available.
        if curr_rev_file.exists():
            rev_html = simple_md_to_html(curr_rev_file.read_text(encoding="utf-8"))
            rev_target = w
        elif prev_rev_file.exists():
            rev_html = simple_md_to_html(prev_rev_file.read_text(encoding="utf-8"))
            rev_target = prev_w
        else:
            rev_html = "<p style='color:var(--text-muted);'>該週執行率回顧報告將於結算後自動生成</p>"
            rev_target = w

        daily_schedule = []
        curr_d = w_monday
        while curr_d <= w_sunday:
            day_events = [ev for ev in events if ev.get("date") == str(curr_d)]
            day_text_list = [ev.get("summary", "") for ev in day_events]
            summary_str = " ＋ ".join(day_text_list) if day_text_list else "未排定"
            
            day_name = WEEKDAYS[curr_d.weekday()]
            strength_str = "不排肌力；專注完成主課。"
            if curr_d.weekday() == 0:
                strength_str = "主課 A/B (30–40 分鐘)；保留 2–3 下餘裕。"
            elif "Swim" in summary_str:
                strength_str = "短課 (15–20 分鐘)；游泳後或晚間執行。"
            elif "Rest" in summary_str or "Day Off" in summary_str:
                strength_str = "全身滾筒與活動度拉伸。"

            daily_schedule.append({
                "date": f"{curr_d:%m/%d}",
                "day_name": f"週{day_name}",
                "summary": summary_str,
                "strength": strength_str
            })
            curr_d += timedelta(days=1)

        est_snap = calculate_dynamic_226_estimate(w_monday)
        refreshed_bench = _refresh_benchmark_advice(est_snap)
        if refreshed_bench is not None:
            est_snap["benchmark_comparison"] = refreshed_bench
        daily_feedback_html = build_daily_feedback_cards(events, measured)
        coach_insights_box_html = build_weekly_coach_html(
            weekly_reviews[w], phase, measured_all)
        week_overview = build_week_overview(
            w, w_monday, w_sunday, events, weekly_reviews[w], est_snap,
            measured, today, cache_last_sync, cache, weekly_reviews)
        week_overview_html = build_week_overview_html(week_overview)

        weeks_data[w] = {
            "week_num": w,
            "prev_week_num": rev_target,
            "monday": f"{w_monday:%Y/%m/%d}",
            "sunday": f"{w_sunday:%Y/%m/%d}",
            "date_range": f"{w_monday:%m/%d} – {w_sunday:%m/%d}",
            "status_tag": status_tag,
            "status_label": status_label,
            "phase": phase,
            "exec_rate": (round(exec_rate, 1) if exec_rate is not None else None),
            "actual_time_hrs": round(actual_time / 60.0, 1),
            "training_review": weekly_reviews[w],
            "planned_time_hrs": round(planned_time / 60.0, 1),
            "swim_km": round(swim_dist, 2),
            "bike_km": round(bike_dist, 2),
            "run_km": round(run_dist, 2),
            "daily_schedule": daily_schedule,
            "estimator": est_snap,
            "week_overview": week_overview,
            "week_overview_html": week_overview_html,
            "daily_feedback_html": daily_feedback_html,
            "coach_insights_box_html": coach_insights_box_html,
            "art_html": art_html,
            "str_html": str_html,
            "rev_html": rev_html,
            "docx_strength": f"{current_year}-W{w:02d}_第{w}週肌力訓練計畫.docx",
            "docx_articles": f"{current_year}-W{w:02d}_當週鐵人新知與文章整理_中文版.docx",
            "docx_review": f"{current_year}-W{w:02d}_當週執行率回顧報告.docx"
        }

    weeks_json_str = json.dumps(weeks_data, ensure_ascii=False)
    _calibration = next(
        (w["estimator"].get("race_history_calibration")
         for w in weeks_data.values() if w.get("estimator")), None)
    race_history_html = build_race_history_html(_calibration)

    html = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TrainingPeaks 52 週運動自動化全景儀表板 (網頁版內容閱覽)</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&family=Noto+Sans+TC:wght@400;500;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-primary: #FFFFFF;
            --bg-sidebar: #F8FAFC;
            --bg-card: #FFFFFF;
            --bg-card-hover: #E2E8F0;
            --accent-cyan: #0891B2;
            --accent-blue: #2563EB;
            --accent-green: #059669;
            --accent-orange: #D97706;
            --accent-red: #DC2626;
            --text-main: #0F172A;
            --text-muted: #64748B;
            --border-color: #E2E8F0;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: 'Inter', 'Noto Sans TC', sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-main);
            display: flex;
            height: 100vh;
            overflow: hidden;
        }}
        /* NAVIGATION TOGGLE & OVERLAY */
        .sidebar-header-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }}
        .btn-toggle-desktop, .btn-toggle-mobile {{
            background: linear-gradient(135deg, rgba(6, 182, 212, 0.2), rgba(59, 130, 246, 0.2));
            border: 1px solid rgba(56, 189, 248, 0.4);
            color: #0284C7;
            padding: 7px 12px;
            border-radius: 8px;
            font-weight: 700;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.2s ease;
            white-space: nowrap;
        }}
        .btn-toggle-desktop:hover, .btn-toggle-mobile:hover {{
            background: var(--accent-cyan);
            color: #FFFFFF;
            border-color: transparent;
        }}
        .btn-close-sidebar {{
            background: transparent;
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 3px 8px;
            border-radius: 6px;
            font-size: 0.78rem;
            cursor: pointer;
        }}
        .btn-close-sidebar:hover {{ color: #DC2626; border-color: var(--accent-red); background: rgba(239, 68, 68, 0.2); }}

        .sidebar-overlay {{
            display: none;
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(15, 23, 42, 0.45);
            backdrop-filter: blur(4px);
            z-index: 9998;
        }}

        /* MOBILE RESPONSIVE LAYOUT (< 769px) */
        @media (max-width: 768px) {{
            body {{
                flex-direction: column;
                height: auto;
                overflow-y: auto;
            }}
            .sidebar {{
                display: none;
                position: fixed;
                top: 0; left: 0;
                width: 290px;
                height: 100vh;
                z-index: 9999;
                box-shadow: 10px 0 30px rgba(15, 23, 42, 0.25);
            }}
            .sidebar.mobile-open {{
                display: flex;
            }}
            .sidebar-overlay.mobile-open {{
                display: block;
            }}
            .main-content {{
                width: 100%;
                min-width: 0;
                padding: 16px 12px;
                overflow-x: hidden;
            }}
            .main-header {{
                flex-direction: column;
                align-items: flex-start;
                gap: 12px;
            }}
            .subnav-tabs {{
                flex-wrap: wrap;
                gap: 6px;
            }}
            .subtab-btn {{
                flex: 1 1 45%;
                font-size: 0.82rem;
                padding: 8px 6px;
            }}
            .grid-kpi, .target-grid, .articles-grid {{
                grid-template-columns: 1fr !important;
            }}
            .table-custom {{
                display: block;
                overflow-x: auto;
                white-space: nowrap;
                width: 100%;
            }}
            .btn-toggle-desktop {{ display: none !important; }}
        }}

        /* DESKTOP COLLAPSED SIDEBAR (> 768px) */
        @media (min-width: 769px) {{
            .btn-toggle-mobile {{ display: none !important; }}
            .sidebar.desktop-collapsed {{
                display: none;
            }}
        }}

        /* SIDEBAR */
        .sidebar {{
            width: 330px;
            background: var(--bg-sidebar);
            border-right: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            flex-shrink: 0;
        }}
        .sidebar-header {{
            padding: 20px;
            border-bottom: 1px solid var(--border-color);
            background: linear-gradient(135deg, #EFF6FF, #E0F2FE);
        }}
        .sidebar-header h1 {{
            font-size: 1.2rem;
            font-weight: 800;
            background: linear-gradient(90deg, #0284C7, #6366F1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .sidebar-header .sub {{ font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; }}
        .sidebar-controls {{ padding: 10px 16px; border-bottom: 1px solid var(--border-color); }}
        .btn-current {{
            width: 100%;
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-cyan));
            color: #FFF;
            border: none;
            padding: 8px 12px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.85rem;
            cursor: pointer;
        }}
        .week-list {{ flex: 1; overflow-y: auto; padding: 10px; }}
        .week-item {{
            padding: 10px 12px;
            border-radius: 8px;
            margin-bottom: 6px;
            background: rgba(226, 232, 240, 0.4);
            border: 1px solid transparent;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .week-item:hover {{ background: var(--bg-card-hover); }}
        .week-item.active {{
            background: linear-gradient(135deg, rgba(6, 182, 212, 0.2), rgba(59, 130, 246, 0.2));
            border-color: var(--accent-cyan);
        }}
        .week-title {{ font-weight: 700; font-size: 0.9rem; }}
        .week-dates {{ font-size: 0.75rem; color: var(--text-muted); }}
        .badge-status {{ font-size: 0.72rem; padding: 2px 7px; border-radius: 10px; font-weight: 600; }}
        .badge-past {{ background: rgba(16, 185, 129, 0.15); color: var(--accent-green); border: 1px solid rgba(16, 185, 129, 0.3); }}
        .badge-current {{ background: rgba(6, 182, 212, 0.25); color: #0284C7; border: 1px solid #0284C7; }}
        .badge-future {{ background: rgba(148, 163, 184, 0.15); color: var(--text-muted); border: 1px solid rgba(148, 163, 184, 0.3); }}

        /* MAIN CONTENT */
        .main-content {{
            flex: 1;
            overflow-y: auto;
            padding: 24px 32px;
        }}
        .main-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 14px;
            border-bottom: 1px solid var(--border-color);
        }}
        .subnav-tabs {{
            display: flex;
            width: 100%;
            gap: 10px;
            margin-bottom: 20px;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 10px;
            overflow-x: auto;
        }}
        .subtab-btn {{
            flex: 1;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 10px 10px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 700;
            font-size: 0.88rem;
            text-align: center;
            transition: all 0.2s ease;
            white-space: nowrap;
        }}
        .subtab-btn:hover, .subtab-btn.active {{
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-cyan));
            color: #FFF;
            border-color: transparent;
        }}
        .subtab-view {{ display: none; }}
        .subtab-view.active {{ display: block; animation: fadeIn 0.25s ease-in-out; }}
        @keyframes fadeIn {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}

        .grid-kpi {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 14px;
            margin-bottom: 20px;
        }}
        .kpi-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 14px 18px;
        }}
        .kpi-title {{ font-size: 0.78rem; color: var(--text-muted); font-weight: 600; text-transform: uppercase; }}
        .kpi-val {{ font-size: 1.5rem; font-weight: 800; margin-top: 4px; }}

        .section-box {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 22px;
            margin-bottom: 20px;
        }}
        .section-title {{
            font-size: 1.1rem;
            font-weight: 700;
            color: #0284C7;
            margin-bottom: 14px;
        }}
        .table-custom {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.92rem;
            margin-top: 8px;
        }}
        .table-custom th, .table-custom td {{
            padding: 10px 12px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        .table-custom th {{
            background: rgba(226, 232, 240, 0.5);
            color: #64748B;
            font-weight: 600;
        }}
        .target-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 12px;
            margin-top: 10px;
        }}
        .target-card {{ border-radius: 10px; padding: 12px; border: 1px solid var(--border-color); }}
        .target-opt {{ background: rgba(16, 185, 129, 0.1); border-color: rgba(16, 185, 129, 0.4); }}
        .target-neu {{ background: rgba(245, 158, 11, 0.1); border-color: rgba(245, 158, 11, 0.4); }}
        .target-con {{ background: rgba(239, 68, 68, 0.1); border-color: rgba(239, 68, 68, 0.4); }}
        .target-tag {{ font-weight: 700; font-size: 0.82rem; margin-bottom: 4px; }}
        .target-opt .target-tag {{ color: var(--accent-green); }}
        .target-neu .target-tag {{ color: var(--accent-orange); }}
        .target-con .target-tag {{ color: var(--accent-red); }}
        .target-time {{ font-size: 1.25rem; font-weight: 800; }}
        .downloads {{ display: flex; gap: 10px; margin-top: 14px; flex-wrap: wrap; }}
        .btn-dl {{
            background: rgba(226, 232, 240, 0.6);
            border: 1px solid var(--border-color);
            color: #0284C7;
            padding: 8px 12px;
            border-radius: 8px;
            text-decoration: none;
            font-size: 0.82rem;
            font-weight: 600;
        }}
        .btn-dl:hover {{ background: var(--accent-blue); color: #FFF; }}

        /* ARTICLES CATEGORIZED CARDS & NAV CHIPS */
        .nav-quick-bar {{
            position: sticky;
            top: 0;
            z-index: 90;
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(56, 189, 248, 0.3);
            border-radius: 12px;
            padding: 10px 16px;
            margin-bottom: 24px;
            display: flex;
            align-items: center;
            gap: 10px;
            overflow-x: auto;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
        }}
        .nav-label {{ font-size: 0.85rem; font-weight: 700; color: #0284C7; white-space: nowrap; }}
        .nav-chip {{
            padding: 6px 14px;
            border-radius: 20px;
            text-decoration: none;
            font-size: 0.82rem;
            font-weight: 700;
            white-space: nowrap;
            transition: all 0.2s ease;
        }}
        .chip-summary {{ background: rgba(245, 158, 11, 0.15); color: #B45309; border: 1px solid rgba(245, 158, 11, 0.4); }}
        .chip-swim {{ background: rgba(6, 182, 212, 0.15); color: #0891B2; border: 1px solid rgba(6, 182, 212, 0.4); }}
        .chip-bike {{ background: rgba(59, 130, 246, 0.15); color: #2563EB; border: 1px solid rgba(59, 130, 246, 0.4); }}
        .chip-run {{ background: rgba(245, 158, 11, 0.15); color: #B45309; border: 1px solid rgba(245, 158, 11, 0.4); }}
        .chip-recovery {{ background: rgba(16, 185, 129, 0.15); color: #059669; border: 1px solid rgba(16, 185, 129, 0.4); }}
        .chip-home {{ background: rgba(56, 189, 248, 0.15); color: #0284C7; border: 1px solid rgba(56, 189, 248, 0.4); }}
        .nav-chip:hover {{ transform: translateY(-2px); filter: brightness(1.2); }}

        .summary-box {{
            background: linear-gradient(135deg, rgba(255, 251, 235, 0.95), rgba(254, 243, 199, 0.65));
            border: 1px solid rgba(245,158,11,0.4);
            border-radius: 14px;
            padding: 22px;
            margin-bottom: 28px;
            box-shadow: 0 4px 16px rgba(245,158,11,0.1);
        }}
        .summary-box h2 {{ color: #B45309; font-size: 1.2rem; margin-bottom: 14px; }}
        .cat-group {{ margin-bottom: 32px; }}
        .cat-header {{
            font-size: 1.25rem;
            color: #0284C7;
            margin-bottom: 14px;
            padding-bottom: 6px;
            border-bottom: 1px solid var(--border-color);
            scroll-margin-top: 70px;
        }}
        .articles-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 18px;
        }}
        .art-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 18px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: all 0.2s ease;
        }}
        .art-card:hover {{
            border-color: var(--accent-cyan);
            transform: translateY(-3px);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
        }}
        .art-title {{ font-size: 1.05rem; font-weight: 700; color: #0F172A; margin-bottom: 8px; line-height: 1.4; }}
        .art-title a {{ color: #0284C7; text-decoration: none; }}
        .art-title a:hover {{ color: var(--accent-cyan); text-decoration: underline; }}
        .art-meta {{ font-size: 0.8rem; color: #475569; margin-bottom: 10px; line-height: 1.5; }}
        .art-desc {{
            font-size: 0.88rem;
            color: #475569;
            background: rgba(226, 232, 240, 0.5);
            padding: 10px 12px;
            border-radius: 8px;
            margin-bottom: 14px;
            flex: 1;
            line-height: 1.6;
        }}
        .art-footer {{ display: flex; justify-content: flex-end; }}
        .art-btn {{
            background: rgba(6, 182, 212, 0.15);
            border: 1px solid rgba(6, 182, 212, 0.4);
            color: var(--accent-cyan);
            padding: 8px 14px;
            border-radius: 8px;
            text-decoration: none;
            font-size: 0.84rem;
            font-weight: 700;
            transition: all 0.2s ease;
        }}
        .art-btn:hover {{ background: var(--accent-cyan); color: #FFFFFF; }}
        .ext-link {{ color: #0284C7; text-decoration: none; }}
        .ext-link:hover {{ text-decoration: underline; }}
        .ext-icon {{ font-size: 0.8em; color: var(--accent-cyan); }}

        /* DAILY COMPACT REVIEW — one row per session + coach advice */
        .daily-compact-list {{
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}
        .dw-row {{
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 5px solid #0284C7;
            border-radius: 10px;
            padding: 10px 14px;
        }}
        .dw-row-head {{
            display: flex;
            align-items: baseline;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .dw-date {{
            font-weight: 800;
            font-size: 0.88rem;
            color: #0F172A;
            white-space: nowrap;
        }}
        .dw-sport-icon {{ font-size: 1rem; }}
        .dw-name {{
            font-weight: 700;
            font-size: 0.92rem;
            color: #0F172A;
        }}
        .dw-grade {{
            margin-left: auto;
            font-size: 0.74rem;
            padding: 2px 9px;
            border-radius: 20px;
            font-weight: 800;
            white-space: nowrap;
        }}
        .dw-grade-aplus {{ background: rgba(16, 185, 129, 0.15); color: #059669; border: 1px solid #059669; }}
        .dw-grade-a {{ background: rgba(2, 132, 199, 0.12); color: #0284C7; border: 1px solid #0284C7; }}
        .dw-grade-aminus {{ background: rgba(16, 185, 129, 0.10); color: #047857; border: 1px solid rgba(5, 150, 105, 0.5); }}
        .dw-grade-b {{ background: rgba(245, 158, 11, 0.12); color: #B45309; border: 1px solid rgba(217, 119, 6, 0.5); }}
        .dw-grade-c {{ background: rgba(220, 38, 38, 0.12); color: #DC2626; border: 1px solid #DC2626; }}
        .dw-grade-extra {{ background: rgba(147, 51, 234, 0.10); color: #7E22CE; border: 1px solid rgba(147, 51, 234, 0.4); }}
        .dw-row-body {{
            margin-top: 4px;
            display: flex;
            flex-direction: column;
            gap: 2px;
            font-size: 0.85rem;
            line-height: 1.6;
        }}
        .dw-nums {{ color: #0F172A; font-weight: 600; }}
        .dw-advice {{ color: #475569; }}
    </style>
</head>
<body>
    <div class="sidebar-overlay" id="sidebarOverlay" onclick="toggleMobileSidebar(false)"></div>
    <div class="sidebar" id="sidebar">
        <div class="sidebar-header">
            <div class="sidebar-header-top">
                <h1 style="font-size: 1.1rem; margin: 0;">TrainingPeaks 52 週儀表板</h1>
                <button class="btn-close-sidebar" onclick="closeSidebar()">✕ 收起</button>
            </div>
            <div class="sub">全網頁內容即時閱讀 & 地端資料分析</div>
        </div>
        <div class="sidebar-controls" style="display:flex; flex-direction:column; gap:8px;">
            <button class="btn-current" onclick="selectWeek({current_week_num}, true)">🎯 跳至本週 (W{current_week_num:02d})</button>
            <a href="predictor/index.html" style="display:flex; align-items:center; justify-content:center; gap:6px; width:100%; padding:10px 12px; border-radius:8px; background:linear-gradient(135deg, #0284C7, #2563EB); color:#FFFFFF; font-weight:700; font-size:0.86rem; text-decoration:none; box-shadow:0 4px 12px rgba(37,99,235,0.35); border:1px solid rgba(56,189,248,0.45); transition:all 0.2s;">
                🚀 AI 賽道與完賽預估系統 ↗
            </a>
        </div>
        <div class="week-list" id="weekList"></div>
    </div>

    <div class="main-content" id="mainContent"></div>

    <script src="weekly-review.js?v=20261024"></script>
    <script>
        const WEEKS_DATA = {weeks_json_str};
        const CURRENT_WEEK = {current_week_num};
        let selectedWeekNum = CURRENT_WEEK;

        function toggleMobileSidebar(open) {{
            const sidebar = document.getElementById('sidebar');
            const overlay = document.getElementById('sidebarOverlay');
            if (open) {{
                sidebar.classList.add('mobile-open');
                overlay.classList.add('mobile-open');
            }} else {{
                sidebar.classList.remove('mobile-open');
                overlay.classList.remove('mobile-open');
            }}
        }}

        function toggleDesktopSidebar() {{
            const sidebar = document.getElementById('sidebar');
            const btn = document.getElementById('btnToggleDesktop');
            const isCollapsed = sidebar.classList.toggle('desktop-collapsed');
            if (btn) {{
                btn.style.display = isCollapsed ? 'inline-flex' : 'none';
            }}
        }}

        function closeSidebar() {{
            if (window.innerWidth <= 768) {{
                toggleMobileSidebar(false);
            }} else {{
                toggleDesktopSidebar();
            }}
        }}

        function renderSidebar() {{
            const listEl = document.getElementById('weekList');
            listEl.innerHTML = '';

            for (let w = 1; w <= 52; w++) {{
                const data = WEEKS_DATA[w];
                if (!data) continue;

                const item = document.createElement('div');
                item.id = `week-item-${{w}}`;
                item.className = `week-item ${{w === selectedWeekNum ? 'active' : ''}}`;
                item.onclick = () => selectWeek(w, false);

                let badgeClass = 'badge-future';
                if (data.status_tag === 'Past') badgeClass = 'badge-past';
                if (data.status_tag === 'Current') badgeClass = 'badge-current';

                item.innerHTML = `
                    <div>
                        <div class="week-title">第 ${{w}} 週 (W${{String(w).padStart(2, '0')}})</div>
                        <div class="week-dates">${{data.date_range}} | ${{data.phase}}</div>
                    </div>
                    <span class="badge-status ${{badgeClass}}">${{data.status_label}}</span>
                `;
                listEl.appendChild(item);
            }}
        }}

        function scrollToActiveWeekItem() {{
            const activeEl = document.getElementById(`week-item-${{selectedWeekNum}}`);
            if (activeEl) {{
                activeEl.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
            }}
        }}

        function selectWeek(wNum, scrollSidebar = true) {{
            selectedWeekNum = wNum;
            renderSidebar();
            renderMainContent(wNum);
            checkUrlHash();
            if (scrollSidebar) {{
                setTimeout(scrollToActiveWeekItem, 60);
            }}
            const mainEl = document.getElementById('mainContent');
            if (mainEl) {{
                mainEl.scrollTo({{ top: 0, behavior: 'smooth' }});
            }}
            if (window.innerWidth <= 768) {{
                toggleMobileSidebar(false);
            }}
        }}

        let currentSubtab = 'estimate';

        function openSubtab(tabName, syncUrl = true) {{
            // Manual tab changes leave article anchors; hash routing preserves shared links.
            if (syncUrl && window.location.hash) {{
                window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search);
            }}
            currentSubtab = tabName;
            document.querySelectorAll('.subtab-view').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.subtab-btn').forEach(el => el.classList.remove('active'));
            
            const targetView = document.getElementById('subview-' + tabName);
            if (targetView) targetView.classList.add('active');

            const targetBtn = document.querySelector(`.subtab-btn[data-tab="${{tabName}}"]`);
            if (targetBtn) targetBtn.classList.add('active');
        }}

        function checkUrlHash() {{
            const hash = window.location.hash.toLowerCase().replace('#', '');
            if (!hash) return;

            if (hash === 'recovery') {{
                openSubtab('articles', false);
                setTimeout(() => {{
                    if (window.location.hash.toLowerCase().replace('#', '') !== hash) return;
                    const target = document.getElementById('recovery');
                    if (target) target.scrollIntoView({{ behavior: 'smooth' }});
                }}, 200);
            }} else if (hash === 'swim' || hash === 'bike' || hash === 'run' || hash === 'summary') {{
                openSubtab('articles', false);
                setTimeout(() => {{
                    if (window.location.hash.toLowerCase().replace('#', '') !== hash) return;
                    const target = document.getElementById(hash);
                    if (target) target.scrollIntoView({{ behavior: 'smooth' }});
                }}, 200);
            }} else if (hash === 'articles' || hash === 'article' || hash === 'news') {{
                openSubtab('articles', false);
            }} else if (hash === 'targets' || hash === 'target-races' || hash === 'races') {{
                openSubtab('targets', false);
            }} else if (hash === 'plan' || hash === 'workout' || hash === 'strength') {{
                openSubtab('overview', false);
            }} else if (hash === 'review' || hash === 'execution') {{
                openSubtab('review', false);
            }} else if (hash === 'overview') {{
                openSubtab('overview', false);
            }} else if (hash === 'estimate' || hash === 'estimates' || hash === 'prediction' || hash === 'predictions' || hash === '226' || hash === '113' || hash === 'race') {{
                openSubtab('estimate', false);
            }} else if (hash === 'recovery-guideline' || hash === 'coach-recovery') {{
                openSubtab('overview', false);
                setTimeout(() => {{
                    if (window.location.hash.toLowerCase().replace('#', '') !== hash) return;
                    const target = document.getElementById('recovery-guideline') || document.getElementById('coachInsightsBox');
                    if (target) target.scrollIntoView({{ behavior: 'smooth' }});
                }}, 200);
            }}
        }}

        function renderMainContent(wNum) {{
            const data = WEEKS_DATA[wNum];
            const mainEl = document.getElementById('mainContent');
            if (!data) return;

            const est = data.estimator;
            const bench = est.benchmark_comparison;
            const forms = est.formulas;

            let scheduleRowsHtml = '';
            data.daily_schedule.forEach(item => {{
                scheduleRowsHtml += `
                    <tr>
                        <td><strong>${{item.date}} (${{item.day_name}})</strong></td>
                        <td style="color: var(--accent-cyan);">${{item.summary}}</td>
                        <td>${{item.strength}}</td>
                    </tr>
                `;
            }});

            // Sub-11 benchmark advice: generated from measured data by the
            // estimator (2026-12-10); escape before embedding in HTML.
            const escBench = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
            const benchListHtml = list => (Array.isArray(list) ? list : []).map(a => `• ${{escBench(a)}}<br>`).join('');
            const benchAdviceHtml = {{
                swim_advice: benchListHtml(bench.swim_advice),
                bike_advice: benchListHtml(bench.bike_advice),
                run_advice: benchListHtml(bench.run_advice),
            }};

            const sidebar = document.getElementById('sidebar');
            const isDesktopCollapsed = sidebar ? sidebar.classList.contains('desktop-collapsed') : false;

            mainEl.innerHTML = `
                <div class="main-header">
                    <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap;">
                        <button class="btn-toggle-mobile" onclick="toggleMobileSidebar(true)">📅 週次選單 ☰</button>
                        <button class="btn-toggle-desktop" id="btnToggleDesktop" onclick="toggleDesktopSidebar()" style="display: ${{isDesktopCollapsed ? 'inline-flex' : 'none'}};">📅 展開 52 週選單 ☰</button>
                        <div>
                            <h2 style="font-size: 1.4rem; margin: 0;">第 ${{data.week_num}} 週訓練報告與內容 (W${{String(data.week_num).padStart(2, '0')}})</h2>
                            <div style="color: var(--text-muted); font-size: 0.88rem; margin-top: 4px;">
                                週期：${{data.monday}} – ${{data.sunday}} ｜ 階段：<strong style="color: #0284C7;">${{data.phase}}</strong>
                            </div>
                        </div>
                    </div>
                    <span class="badge-status ${{data.status_tag === 'Current' ? 'badge-current' : data.status_tag === 'Past' ? 'badge-past' : 'badge-future'}}" style="font-size: 0.85rem; padding: 5px 12px;">
                        ${{data.status_label}}
                    </span>
                </div>

                <!-- SUBNAV TABS FOR ONLINE READING -->
                <div class="subnav-tabs">
                    <button class="subtab-btn ${{currentSubtab === 'estimate' ? 'active' : ''}}" data-tab="estimate" onclick="openSubtab('estimate')">🔮 預估完賽時間</button>
                    <button class="subtab-btn ${{currentSubtab === 'targets' ? 'active' : ''}}" data-tab="targets" onclick="openSubtab('targets')">🏁 目標賽事</button>
                    <button class="subtab-btn ${{currentSubtab === 'overview' ? 'active' : ''}}" data-tab="overview" onclick="openSubtab('overview')">📊 當週總覽</button>
                    <button class="subtab-btn ${{currentSubtab === 'articles' ? 'active' : ''}}" data-tab="articles" onclick="openSubtab('articles')">📰 鐵人新知</button>
                    <button class="subtab-btn ${{currentSubtab === 'review' ? 'active' : ''}}" data-tab="review" onclick="openSubtab('review')">📈 執行率回顧</button>
                    <a href="predictor/index.html" class="subtab-btn" style="text-decoration:none; background:linear-gradient(135deg, rgba(2,132,199,0.28), rgba(37,99,235,0.32)); color:#0284C7; border:1px solid rgba(56,189,248,0.5); font-weight:800; display:inline-flex; align-items:center; gap:5px;">
                        🚀 AI 賽道完賽預估與攻略網站 ↗
                    </a>
                </div>

                <!-- SUBTAB 1: ESTIMATE (預估完賽時間) -->
                <div id="subview-estimate" class="subtab-view ${{currentSubtab === 'estimate' ? 'active' : ''}}">
                    <!-- PROMINENT CTA BANNER TO AI RACE PREDICTOR -->
                    <div style="background: linear-gradient(135deg, rgba(2,132,199,0.22), rgba(241, 245, 249,0.85)); border: 1px solid rgba(56,189,248,0.45); border-radius: 12px; padding: 14px 18px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                        <div>
                            <div style="font-size: 1.02rem; font-weight: 800; color: #0284C7;">🚀 三項鐵人 AI 賽道氣象解析與多模型動態完賽預估系統</div>
                            <div style="font-size: 0.84rem; color: #475569; margin-top: 3px;">貼上比賽網址自動判讀賽道等高線與當日天氣 (WBGT/露點/落山風)，提供瀑布拆解圖、五維雷達圖、互動式六段配瓦攻略與單車上管戰術貼紙！</div>
                        </div>
                        <a href="predictor/index.html" style="background: linear-gradient(135deg, #0284C7, #2563EB); color: #FFFFFF; padding: 10px 18px; border-radius: 999px; font-weight: 800; font-size: 0.88rem; text-decoration: none; white-space: nowrap; box-shadow: 0 4px 14px rgba(37,99,235,0.4); border: 1px solid rgba(125,211,252,0.5);">
                            ⚡ 開啟 AI 完賽預估與賽道攻略網站 ➔
                        </a>
                    </div>
                    <!-- IM226 DYNAMIC ESTIMATE -->
                    <div class="section-box">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; margin-bottom: 14px;">
                            <div class="section-title" style="margin-bottom:0;">🔮 IM226 綜合多模型動態完賽預估 (截至上週 ${{est.window_date_range}})</div>
                            <p style="font-size:0.8rem; color:var(--text-muted); margin:6px 0 0;">⚠️ 本頁 Python 模型與預測器（前端）定義不同：執行率以實際／計畫時間計，前端用三項準備度平均；跑步衰退以 ≥70 分鐘長跑場次／週計，前端用最長單次跑／26km。兩者預估不可直接比較。本頁預估已含歷年比賽成績校準（226 +${{est.race_history_calibration.total_offset_226_mins || 0}} 分、113 +${{est.race_history_calibration.total_offset_703_mins || 0}} 分，見本分頁下方「歷年比賽成績與預估校準依據」）。</p>
                            <div style="font-size:0.8rem; background:rgba(56,189,248,0.12); color:#0284C7; padding:4px 10px; border-radius:20px; border:1px solid rgba(56,189,248,0.3);">
                                🧬 演算法：CSS水速 + BBS物理力學 + Couzens功率 + VDOT/Runalyze馬拉松準備度 (${{est.marathon_shape_score}}%)
                            </div>
                        </div>
                        <div class="target-grid">
                            <div class="target-card target-opt">
                                <div class="target-tag">🟢 樂觀目標 (高峰發揮 / 無抽筋)</div>
                                <div class="target-time">${{est.optimistic_range}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.optimistic_mid}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km</span><strong>${{est.opt_splits.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.opt_splits.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 180km</span><strong>${{est.opt_splits.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.opt_splits.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 42.2km</span><strong>${{est.opt_splits.run}}</strong></div>
                                </div>
                            </div>
                            <div class="target-card target-neu">
                                <div class="target-tag">🟠 中性目標 (穩定配速完賽)</div>
                                <div class="target-time">${{est.neutral_range}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.neutral_mid}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km</span><strong>${{est.neu_splits.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.neu_splits.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 180km</span><strong>${{est.neu_splits.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.neu_splits.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 42.2km</span><strong>${{est.neu_splits.run}}</strong></div>
                                </div>
                            </div>
                            <div class="target-card target-con">
                                <div class="target-tag">🔴 保守目標 (後半程馬拉松掉速/抽筋)</div>
                                <div class="target-time">${{est.conservative_range}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.conservative_mid}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km</span><strong>${{est.con_splits.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.con_splits.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 180km</span><strong>${{est.con_splits.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.con_splits.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 42.2km</span><strong>${{est.con_splits.run}}</strong></div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- IM70.3 (113km) DYNAMIC ESTIMATE -->
                    <div class="section-box" style="margin-top: 20px;">
                        <div class="section-title">🔮 IM70.3 (113km) 綜合多模型動態完賽預估 (截至上週 ${{est.window_date_range}})</div>
                        <div class="target-grid">
                            <div class="target-card target-opt">
                                <div class="target-tag">🟢 樂觀目標 (高峰發揮 / 無抽筋)</div>
                                <div class="target-time">${{est.optimistic_range_703}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.optimistic_mid_703}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 1.9km</span><strong>${{est.opt_splits_703.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.opt_splits_703.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 90km</span><strong>${{est.opt_splits_703.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.opt_splits_703.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 21.1km</span><strong>${{est.opt_splits_703.run}}</strong></div>
                                </div>
                            </div>
                            <div class="target-card target-neu">
                                <div class="target-tag">🟠 中性目標 (穩定配速完賽)</div>
                                <div class="target-time">${{est.neutral_range_703}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.neutral_mid_703}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 1.9km</span><strong>${{est.neu_splits_703.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.neu_splits_703.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 90km</span><strong>${{est.neu_splits_703.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.neu_splits_703.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 21.1km</span><strong>${{est.neu_splits_703.run}}</strong></div>
                                </div>
                            </div>
                            <div class="target-card target-con">
                                <div class="target-tag">🔴 保守目標 (後半程路跑掉速/抽筋)</div>
                                <div class="target-time">${{est.conservative_range_703}}</div>
                                <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px; margin-bottom: 8px;">預估中位數：${{est.conservative_mid_703}}</div>
                                <div style="font-size: 0.8rem; border-top: 1px dashed rgba(15, 23, 42, 0.15); padding-top: 8px; line-height: 1.6;">
                                    <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 1.9km</span><strong>${{est.con_splits_703.swim}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 轉換區</span><strong>${{est.con_splits_703.t1}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🚴 騎車 90km</span><strong>${{est.con_splits_703.bike}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 轉換區</span><strong>${{est.con_splits_703.t2}}</strong></div>
                                    <div style="display:flex; justify-content:space-between;"><span>🏃 跑步 21.1km</span><strong>${{est.con_splits_703.run}}</strong></div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- SUB-11 BENCHMARK & COACH ADVICE SECTION -->
                    <div class="section-box" style="margin-top: 20px; line-height: 1.8;">
                        <div class="section-title">🎯 Sub-11 完賽目標基準對比與教練關鍵訓練提醒</div>
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-bottom: 16px;">
                            <div style="background: rgba(226, 232, 240, 0.6); padding: 14px 18px; border-radius: 10px; border: 1px solid var(--border-color);">
                                <div style="font-weight: 700; color: #0891B2; margin-bottom: 6px;">🏊‍♂️ 游泳項目 (Sub-11 藍圖：1h12m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-cyan);">${{est.rolling_4w_avg_swim_km}} km/週</strong> (達標率 ${{Math.min(100, Math.round(est.rolling_4w_avg_swim_km / 7.0 * 100))}}%，標竿 7.0–9.0km/週)<br>
                                    ${{benchAdviceHtml.swim_advice}}
                                </div>
                            </div>
                            <div style="background: rgba(226, 232, 240, 0.6); padding: 14px 18px; border-radius: 10px; border: 1px solid var(--border-color);">
                                <div style="font-weight: 700; color: #0284C7; margin-bottom: 6px;">🚴‍♂️ 單車項目 (Sub-11 標竿：5h20m – 5h30m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-green);">${{est.rolling_4w_avg_bike_km}} km/週</strong> (達標率 ${{Math.min(100, Math.round(est.rolling_4w_avg_bike_km / 120.0 * 100))}}%，標竿 120–150km/週)<br>
                                    ${{benchAdviceHtml.bike_advice}}
                                </div>
                            </div>
                            <div style="background: rgba(226, 232, 240, 0.6); padding: 14px 18px; border-radius: 10px; border: 1px solid var(--border-color);">
                                <div style="font-weight: 700; color: #D97706; margin-bottom: 6px;">🏃‍♂️ 跑步項目 (Sub-11 標竿：3h45m – 4h00m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-orange);">${{est.rolling_4w_avg_run_km}} km/週</strong> (達標率 ${{Math.min(100, Math.round(est.rolling_4w_avg_run_km / 35.0 * 100))}}%，標竿 35–40km/週)<br>
                                    ${{benchAdviceHtml.run_advice}}
                                </div>
                            </div>
                        </div>
                        <div style="background: rgba(6, 182, 212, 0.1); border: 1px solid rgba(6, 182, 212, 0.3); border-radius: 10px; padding: 14px 18px; font-size: 0.9rem; color: #334155;">
                            💡 <strong>Sub-11 總教練策略總結</strong>：${{bench.sub11_coach_advice}}
                        </div>
                    </div>
                    {race_history_html}
                </div>

                <!-- TARGET RACES: separate view after estimates -->
                <div id="subview-targets" class="subtab-view ${{currentSubtab === 'targets' ? 'active' : ''}}">
                    <!-- TARGET RACES HIERARCHY & COURSE SPECIFIC PREDICTIONS -->
                    <div class="section-box" style="margin-top: 20px; border-left: 4px solid #0284C7; background: linear-gradient(135deg, rgba(241, 245, 249,0.7), rgba(226, 232, 240,0.9));">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; margin-bottom: 12px; gap:8px;">
                            <div class="section-title" style="margin-bottom:0; color:#0284C7;">🏁 目標賽事階層與賽道特化完賽預估 (Target Races Hierarchy)</div>
                            <div style="font-size:0.8rem; background:rgba(16,185,129,0.15); color:#059669; padding:4px 12px; border-radius:20px; border:1px solid rgba(16,185,129,0.3); font-weight:600;">
                                🎯 2027 澎湖 (終極主要賽事 🏆)
                            </div>
                        </div>

                        <!-- 2027 ULTIMATE MAIN TARGET: PENGHU 226KM -->
                        <div style="background: rgba(16, 185, 129, 0.06); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 10px; padding: 14px 16px;">
                            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
                                <div>
                                    <span style="font-size:1.02rem; font-weight:800; color:#059669;">🏆 2027 年度主要賽事 (終極對標 Sub-11)：IRONMAN 澎湖 (226km)</span>
                                    <a href="https://www.ironman.com/races/im-penghu/course#swim" target="_blank" style="margin-left:8px; font-size:0.76rem; color:#059669; text-decoration:none; background:rgba(16,185,129,0.15); padding:2px 8px; border-radius:4px; border:1px solid rgba(16,185,129,0.3);">🏊 蒔裡海泳雙圈 ↗</a>
                                    <a href="https://www.ironman.com/races/im-penghu/course#bike" target="_blank" style="margin-left:4px; font-size:0.76rem; color:#059669; text-decoration:none; background:rgba(16,185,129,0.15); padding:2px 8px; border-radius:4px; border:1px solid rgba(16,185,129,0.3);">🚴 跨海大橋 180km ↗</a>
                                    <a href="https://www.ironman.com/races/im-penghu/course#run" target="_blank" style="margin-left:4px; font-size:0.76rem; color:#059669; text-decoration:none; background:rgba(16,185,129,0.15); padding:2px 8px; border-radius:4px; border:1px solid rgba(16,185,129,0.3);">🏃 觀音亭全馬 42.2km ↗</a>
                                </div>
                                <span style="font-size:0.76rem; background:rgba(16,185,129,0.15); color:#059669; padding:3px 8px; border-radius:6px; font-weight:600;">修正加成：${{est.penghu_226_estimate.course_modifier}}</span>
                            </div>
                            <div style="font-size:0.84rem; color:#475569; margin-bottom:10px; line-height:1.6;">
                                <strong>賽事任務與官方地形特化</strong>：依據 IRONMAN 澎湖官方賽道地圖精算（蒔裡沙灘 3.8km 雙圈澳式出水海泳 ＋ 縣道203跨海大橋 3 圈折返 180km ＋ 觀音亭/媽祖神像 4 圈制 42.2km 全馬）。作為 2027 年度終極主要賽事 🏆，全面落實 <strong>IM226 Sub-11 完賽目標藍圖 (10:54:00)</strong>！以高抗風空力巡航（約 148W）正面迎擊跨海大橋 8–10 級強烈東北季風，全馬路跑守住 5:41/km (4h00m)，達成歷史性 Sub-11 榮耀！
                            </div>
                            <!-- 3 ESTIMATE CARDS WITH 5 SEGMENT SPLITS -->
                            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; margin-bottom: 12px;">
                                <div style="background: rgba(226, 232, 240, 0.7); padding: 12px 14px; border-radius: 8px; border: 1px solid rgba(16, 185, 129, 0.3);">
                                    <div style="font-size:0.76rem; color:#059669; font-weight:700;">🟢 澎湖樂觀目標 (Sub-11 破標巔峰發揮)</div>
                                    <div style="font-size:1.05rem; font-weight:800; color:#059669; margin-top:2px; margin-bottom:6px;">${{est.penghu_226_estimate.optimistic}}</div>
                                    <div style="font-size:0.78rem; border-top:1px dashed rgba(15, 23, 42, 0.15); padding-top:6px; line-height:1.55; color:#334155;">
                                        <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km (澳式出水)</span><strong>${{est.penghu_226_estimate.opt_splits.swim}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 蒔裡沙灘</span><strong>${{est.penghu_226_estimate.opt_splits.t1}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🚴 單車 180km (跨海大橋)</span><strong>${{est.penghu_226_estimate.opt_splits.bike}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 體育館/文化中心</span><strong>${{est.penghu_226_estimate.opt_splits.t2}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🏃 路跑 42.2km (觀音亭4圈)</span><strong>${{est.penghu_226_estimate.opt_splits.run}}</strong></div>
                                    </div>
                                </div>
                                <div style="background: rgba(226, 232, 240, 0.7); padding: 12px 14px; border-radius: 8px; border: 1px solid rgba(245, 158, 11, 0.25);">
                                    <div style="font-size:0.76rem; color:#B45309; font-weight:700;">🟠 澎湖中性目標 (東北季風穩健巡航)</div>
                                    <div style="font-size:1.05rem; font-weight:800; color:#0F172A; margin-top:2px; margin-bottom:6px;">${{est.penghu_226_estimate.neutral}}</div>
                                    <div style="font-size:0.78rem; border-top:1px dashed rgba(15, 23, 42, 0.15); padding-top:6px; line-height:1.55; color:#334155;">
                                        <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km (澳式出水)</span><strong>${{est.penghu_226_estimate.neu_splits.swim}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 蒔裡沙灘</span><strong>${{est.penghu_226_estimate.neu_splits.t1}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🚴 單車 180km (跨海大橋)</span><strong>${{est.penghu_226_estimate.neu_splits.bike}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 體育館/文化中心</span><strong>${{est.penghu_226_estimate.neu_splits.t2}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🏃 路跑 42.2km (觀音亭4圈)</span><strong>${{est.penghu_226_estimate.neu_splits.run}}</strong></div>
                                    </div>
                                </div>
                                <div style="background: rgba(226, 232, 240, 0.7); padding: 12px 14px; border-radius: 8px; border: 1px solid rgba(239, 68, 68, 0.25);">
                                    <div style="font-size:0.76rem; color:#DC2626; font-weight:700;">🔴 澎湖保守目標 (強側逆陣風與後程衰退)</div>
                                    <div style="font-size:1.05rem; font-weight:800; color:#0F172A; margin-top:2px; margin-bottom:6px;">${{est.penghu_226_estimate.conservative}}</div>
                                    <div style="font-size:0.78rem; border-top:1px dashed rgba(15, 23, 42, 0.15); padding-top:6px; line-height:1.55; color:#334155;">
                                        <div style="display:flex; justify-content:space-between;"><span>🏊 游泳 3.8km (澳式出水)</span><strong>${{est.penghu_226_estimate.con_splits.swim}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T1 蒔裡沙灘</span><strong>${{est.penghu_226_estimate.con_splits.t1}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🚴 單車 180km (跨海大橋)</span><strong>${{est.penghu_226_estimate.con_splits.bike}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>⏱️ T2 體育館/文化中心</span><strong>${{est.penghu_226_estimate.con_splits.t2}}</strong></div>
                                        <div style="display:flex; justify-content:space-between;"><span>🏃 路跑 42.2km (觀音亭4圈)</span><strong>${{est.penghu_226_estimate.con_splits.run}}</strong></div>
                                    </div>
                                </div>
                            </div>
                            <!-- OFFICIAL COURSE BREAKDOWN ACCORDION/BOX -->
                            <div style="background: rgba(226, 232, 240, 0.5); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 8px; padding: 10px 12px; font-size: 0.8rem; line-height: 1.6; color: #475569;">
                                <div style="font-weight:700; color:#059669; margin-bottom:4px; display:flex; align-items:center; gap:6px;">
                                    <span>🗺️ 依據官方路線圖特化之三項賽道解析與配速戰術：</span>
                                </div>
                                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 10px; margin-top: 6px;">
                                    <div style="background:rgba(241, 245, 249,0.5); padding:8px 10px; border-radius:6px; border-left:3px solid #059669;">
                                        <div style="font-weight:700; color:#0F172A; margin-bottom:2px;">🏊 蒔裡沙灘 3.8km 雙圈澳式出水海泳</div>
                                        <div style="font-size:0.77rem; color:#64748B;">蒔裡沙灘起跑，逆時針兩圈三角形外海折返。第一圈完成後需衝刺上沙灘「澳式出水 (Australian Exit)」繞過感應墊再入水展開第二圈。水溫約 23~24°C (防寒衣合法)。戰術：穿著防寒衣善用浮力，第一圈放鬆找水感，澳式出水跑沙灘時嚴格控制呼吸與心率勿暴衝；直線段維持 1:50~1:53/100m 長划幅巡航，目標 70–74 分鐘輕鬆起水。</div>
                                    </div>
                                    <div style="background:rgba(241, 245, 249,0.5); padding:8px 10px; border-radius:6px; border-left:3px solid #B45309;">
                                        <div style="font-weight:700; color:#0F172A; margin-bottom:2px;">🚴 跨海大橋 180km (東北季風 3 圈折返＋西嶼西臺特需袋)</div>
                                        <div style="font-size:0.77rem; color:#64748B;">由蒔裡出發走縣道 201/204，接縣道 203 一路北上通過「澎湖跨海大橋」，在折返點 A (白沙) 與折返點 B (西嶼西臺停車場，特需袋 Special Needs 站) 進行 3 圈高強度抗風折返，共經過 10 次補給站！戰術：FTP 215W 設定目標約 148W（IF 0.69）。大橋橫風段下沉重心防側風陣風晃動；北向逆風段踏頻拉高 85–90rpm、瓦數上限壓在 165W 內防乳酸堆積；南向順風段保持空力低風阻以 135W 高速滑行。下車前最後 10km 降瓦排酸。</div>
                                    </div>
                                    <div style="background:rgba(241, 245, 249,0.5); padding:8px 10px; border-radius:6px; border-left:3px solid #DC2626;">
                                        <div style="font-weight:700; color:#0F172A; margin-bottom:2px;">🏃 觀音亭休閒園區＋媽祖神像 42.2km 全馬 (4 圈信物手環制)</div>
                                        <div style="font-size:0.77rem; color:#64748B;">T2 (同和路) 出發，串聯觀音亭、西瀛虹橋、世界最高媽祖銅像與喜來登港灣。採 4 圈制 (A-B 跑 2 圈、C-H 跑 2 圈)，必須集滿 4 條不同顏色手環方能衝線！平坦濱海賽道但無遮蔭且海風強勁。戰術：Lap 1 下車轉換前 5k 壓在 5:45/km 防暴衝；Lap 2 進入 5:38/km 有氧節奏；Lap 3 頂住午後高溫疲勞，補給站強制拿冰塊塞帽子降溫並補可樂/鹽錠；Lap 4 靠高步頻 (180 spm) 堅定推進，全力守住 Sub-11 (4h00m 完賽)。</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                </div>

                <!-- SUBTAB 2: OVERVIEW (當週總覽) -->
                <div id="subview-overview" class="subtab-view ${{currentSubtab === 'overview' ? 'active' : ''}}">
                    ${{data.week_overview_html}}
                    <div class="grid-kpi">
                        <div class="kpi-card">
                            <div class="kpi-title">訓練時間完成率</div>
                            <div class="kpi-val" style="color: ${{data.exec_rate == null ? 'var(--text-muted)' : (data.exec_rate >= 80 ? 'var(--accent-green)' : 'var(--accent-orange)')}};">
                                ${{data.exec_rate == null ? '—' : data.exec_rate + '%'}}
                            </div>
                            <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 4px;">
                                實際 ${{data.actual_time_hrs}}h / 計畫 ${{data.planned_time_hrs}}h
                            </div>
                        </div>
                        <div class="kpi-card">
                            <div class="kpi-title">跑步累計里程</div>
                            <div class="kpi-val">${{data.run_km}} km</div>
                            <div style="font-size: 0.78rem; color: var(--accent-cyan); margin-top: 4px;">滾動均量 ${{est.rolling_4w_avg_run_km}} km/週</div>
                        </div>
                        <div class="kpi-card">
                            <div class="kpi-title">單車累計里程</div>
                            <div class="kpi-val">${{data.bike_km}} km</div>
                            <div style="font-size: 0.78rem; color: var(--accent-cyan); margin-top: 4px;">滾動均量 ${{est.rolling_4w_avg_bike_km}} km/週</div>
                        </div>
                        <div class="kpi-card">
                            <div class="kpi-title">游泳累計里程</div>
                            <div class="kpi-val">${{data.swim_km}} km</div>
                            <div style="font-size: 0.78rem; color: var(--accent-cyan); margin-top: 4px;">滾動均量 ${{est.rolling_4w_avg_swim_km}} km/週</div>
                        </div>
                    </div>

                    <!-- COACH COMPREHENSIVE ANALYSIS & RECOVERY PROTOCOL -->
                    ${{data.coach_insights_box_html}}

                    <!-- DAILY WORKOUT ACCOMPLISHMENTS & EXECUTION STATUS -->
                    <div class="section-box">
                        <div class="section-title">📋 每日訓練精簡回顧（每場一行＋教練建議）</div>
                        <div>${{data.daily_feedback_html}}</div>
                    </div>
                </div>

                <!-- SUBTAB 4: ARTICLES (鐵人新知) -->
                <div id="subview-articles" class="subtab-view ${{currentSubtab === 'articles' ? 'active' : ''}}">
                    <div class="section-box" style="line-height: 1.8;">
                        <div class="section-title" style="margin-bottom: 20px;">📰 第 ${{data.week_num}} 週鐵人新知與權威文章（分類整理與100字重點摘要）</div>
                        <div>${{data.art_html}}</div>
                    </div>
                </div>



                <!-- SUBTAB 5: REVIEW (全年時數與逐週教練解析) -->
                <div id="subview-review" class="subtab-view ${{currentSubtab === 'review' ? 'active' : ''}}">
                    <div id="weeklyReviewChart"></div>
                    ${{data.coach_insights_box_html.replace('id="coachInsightsBox"', 'id="reviewCoachInsightsBox"')}}
                    <details class="section-box weekly-review-detail">
                        <summary>展開${{data.prev_week_num === data.week_num ? '當週' : '上週'}} (W${{data.prev_week_num}}) 原始文字回顧報告</summary>
                        <div>${{data.rev_html}}</div>
                    </details>
                </div>

            `;
            renderWeeklyReview(WEEKS_DATA, wNum);
        }}

        renderSidebar();
        renderMainContent(CURRENT_WEEK);
        checkUrlHash();
        setTimeout(scrollToActiveWeekItem, 120);

        window.addEventListener('hashchange', checkUrlHash);
    </script>
</body>
</html>
"""

    OUT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    (OUT_INDEX.parent / "weekly-review.js").write_text(
        (Path(__file__).resolve().parent / "assets" / "weekly-review.js").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    OUT_INDEX.write_text(html, encoding="utf-8")
    print("Full Web-Native 52-Week Dashboard generated successfully at:", OUT_INDEX)

    from generate_articles_page import generate_current_articles_page
    generate_current_articles_page()

if __name__ == "__main__":
    generate_52_week_dashboard()
