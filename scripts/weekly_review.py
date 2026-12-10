"""Weekly actual-hour review and transparent, data-driven coaching notes."""
from __future__ import annotations
from datetime import date, timedelta
from html import escape
import math

SPORTS = {"Swim": "游泳", "Bike": "騎車", "Run": "跑步"}

def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else 0.0
    except (ValueError, TypeError):
        return 0.0

def build_weekly_training_reviews(cache, year, as_of):
    """Return W01-W53 by ISO year (W53 only exists in 53-week ISO years); actual_time is stored in minutes."""
    buckets = {w: [] for w in range(1, 54)}
    for event in cache.values():
        try:
            event_date = date.fromisoformat(event["date"])
            iso = event_date.isocalendar()
        except (KeyError, ValueError, TypeError):
            continue
        if iso.year == year and iso.week in buckets and event.get("type") in SPORTS:
            buckets[iso.week].append((event_date, event))
    result = {}
    for week in range(1, 54):
        try:
            monday = date.fromisocalendar(year, week, 1)
        except ValueError:
            continue  # no W53 in this ISO year
        sunday = monday + timedelta(days=6)
        actual = {s: 0.0 for s in SPORTS}
        planned = {s: 0.0 for s in SPORTS}
        sessions = {s: 0 for s in SPORTS}
        longest = {s: 0.0 for s in SPORTS}
        missing = {s: 0 for s in SPORTS}
        active_days = set()
        for event_date, event in buckets[week]:
            sport = event["type"]
            original = event.get("original_plan")
            original = original if isinstance(original, dict) else {}
            planned[sport] += number(original.get("planned_time", event.get("planned_time")))
            if event_date > as_of:
                continue
            minutes = number(event.get("actual_time"))
            if minutes > 0:
                actual[sport] += minutes
                sessions[sport] += 1
                longest[sport] = max(longest[sport], minutes)
                active_days.add(event_date)
            elif number(event.get("actual_dist")) > 0:
                missing[sport] += 1
                active_days.add(event_date)
        has_data = bool(active_days)
        hours = {s.lower(): (round(actual[s] / 60, 6) if has_data and not missing[s] else None) for s in SPORTS}
        hours["total"] = round(sum(actual.values()) / 60, 6) if has_data and not sum(missing.values()) else None
        plan_hours = {s.lower(): round(planned[s] / 60, 6) for s in SPORTS}
        plan_hours["total"] = round(sum(planned.values()) / 60, 6)
        result[week] = {
            "year": year, "week": week, "as_of": as_of.isoformat(),
            "monday": monday.isoformat(), "sunday": sunday.isoformat(),
            "is_future": monday > as_of, "is_partial": monday <= as_of <= sunday,
            "has_actual_data": has_data, "hours": hours, "planned_hours": plan_hours,
            "sessions": {s.lower(): sessions[s] for s in SPORTS},
            "longest_hours": {s.lower(): round(longest[s] / 60, 6) for s in SPORTS},
            "missing_time_count": sum(missing.values()),
            "active_days": len(active_days),
            "recorded_hours": round(sum(actual.values()) / 60, 6),
            "completion_pct": (round(hours["total"] / plan_hours["total"] * 100, 2)
                               if hours["total"] is not None and plan_hours["total"] > 0 else None),
        }
    for week, item in result.items():
        previous = [result[w]["hours"]["total"] for w in range(max(1, week - 4), week)
                    if result[w]["hours"]["total"] is not None and not result[w]["is_partial"]]
        item["previous_four_count"] = len(previous)
        item["previous_four_mean_hours"] = round(sum(previous) / len(previous), 6) if len(previous) >= 3 else None
        mean = item["previous_four_mean_hours"]
        item["trend_pct"] = (round((item["hours"]["total"] / mean - 1) * 100, 2)
                             if mean and item["hours"]["total"] is not None and not item["is_partial"] else None)
    return result

def _fmt_num(value):
    """Format a number with up to 2 decimals, trimming trailing zeros."""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def _week_measured(review, measured):
    """Split the merged measured bridge file into this week's data.

    Returns (sessions, signals, fitness): sessions dated within the
    week; body signals dated within the week plus the 7 days before it
    (prior-week ones flagged, so a warning from last week stays visible
    but is never presented as this week's event); fitness snapshot when
    its date falls in the week. Anything absent yields empty results --
    measured fields are never invented.
    """
    monday = str(review["monday"])
    sunday = str(review["sunday"])
    sessions = []
    for s in (measured or {}).get("sessions", []) or []:
        d = str(s.get("date", ""))
        if monday <= d <= sunday:
            sessions.append(s)
    try:
        trail_start = (date.fromisoformat(monday) - timedelta(days=7)).isoformat()
    except ValueError:
        trail_start = monday
    signals = []
    for b in (measured or {}).get("body_signals", []) or []:
        d = str(b.get("date", ""))
        if monday <= d <= sunday or trail_start <= d < monday:
            signals.append({"date": d, "text": str(b.get("text", "")),
                            "prior": d < monday})
    signals.sort(key=lambda x: x["date"])
    snap = (measured or {}).get("fitness_snapshot") or {}
    fitness = snap if monday <= str(snap.get("date", "")) <= sunday else None
    return sessions, signals, fitness


def _measured_findings(review, sessions, signals, fitness, phase=""):
    """Week-level findings built only from measured fields present.

    Returns (analysis_lines, advice_lines, sport_notes) where sport_notes
    maps 'swim'/'bike'/'run' to a measured sentence for that sport's card.
    Empty inputs yield empty outputs; nothing is invented. A pattern
    claim (e.g. swim intensity running high) needs >= 3 measured
    sessions of that sport -- a single session only ever yields a
    single-session finding.
    """
    analysis = []
    advice = []
    sport_notes = {}
    if not sessions and not signals and not fitness:
        return analysis, advice, sport_notes

    # --- weekly TSS, from measured sessions only ---
    tss_by_sport = {}
    tss_total = 0.0
    has_tss = False
    for s in sessions:
        t = s.get("tss")
        if t is None:
            continue
        has_tss = True
        tss_total += float(t)
        key = str(s.get("sport", "")).strip().lower()
        tss_by_sport[key] = tss_by_sport.get(key, 0.0) + float(t)
    if has_tss:
        parts = []
        for code, name in (("swim", "游泳"), ("bike", "騎車"), ("run", "跑步")):
            if code in tss_by_sport:
                parts.append(f"{name} {_fmt_num(tss_by_sport[code])}")
        analysis.append(
            "【實測】本週實測 TSS 合計 " + _fmt_num(tss_total)
            + ("（" + "、".join(parts) + "）" if parts else "") + "。"
        )

    # --- per-session findings, each gated on its own measured fields ---
    for s in sorted(sessions, key=lambda x: str(x.get("date", ""))):
        d = str(s.get("date", ""))[5:].replace("-", "/")
        sport = str(s.get("sport", "")).strip().lower()
        title = str(s.get("title", "") or "")
        planned_if = s.get("planned_if")
        actual_if = s.get("actual_if", s.get("if"))
        tss_pct = s.get("tss_achievement_pct")
        rpe = s.get("rpe")
        avg_hr = s.get("avg_hr")
        note = str(s.get("note", "") or "")
        hr_note = str(s.get("hr_note", "") or "")
        if sport == "run" and planned_if is not None and actual_if is not None \
                and float(actual_if) - float(planned_if) >= 0.15:
            tss_txt = f"，TSS 達成率高達 {_fmt_num(tss_pct)}%" if tss_pct is not None else ""
            hr_txt = f"（{hr_note}，強度確實有吃到）" if hr_note else ""
            analysis.append(
                f"【實測】{d} {title}：計畫 IF 僅 {planned_if}、實際 IF {actual_if}，"
                f"計畫強度設太低{tss_txt}是計畫失真所致{hr_txt}。"
            )
            advice.append("【實測】下次同類閾值課表上修計畫 IF，避免 TSS 達成率失真。")
            sport_notes["run"] = (
                f"實測：{d} 閾值跑計畫 IF 僅 {planned_if}、實際 {actual_if}，"
                "建議上修下次同類課表的計畫 IF。"
            )
        elif sport == "run" and rpe is not None and float(rpe) >= 6 \
                and tss_pct is not None and float(tss_pct) < 90:
            analysis.append(
                f"【實測】{d} {title}：RPE {rpe} 偏高但 TSS 達成率僅 {_fmt_num(tss_pct)}%，"
                "組間休息偏長、後段掉速。"
            )
            advice.append("【實測】間歇課表先縮短組間休息、強化肌力與間歇耐受度，再求配速。")
            sport_notes["run"] = (
                f"實測：{d} RPE {rpe} 偏高但 TSS 達成率僅 {_fmt_num(tss_pct)}%，"
                "肌力與間歇耐受度待加強。"
            )
        elif sport == "run" and "轉換" in title and tss_pct is not None \
                and float(tss_pct) >= 115:
            analysis.append(
                f"【實測】{d} 轉換跑 TSS 達成率 {_fmt_num(tss_pct)}%，超標完成。"
            )
            advice.append("【實測】轉換跑下車後前 5 公里務必守住配速紀律，避免前段衝太快。")
            sport_notes["run"] = (
                f"實測：{d} 轉換跑 TSS 達成率 {_fmt_num(tss_pct)}%，"
                "下車後前段配速要守住。"
            )
        elif sport == "swim" and avg_hr is not None and float(avg_hr) <= 120 \
                and "恢復" in note:
            tss_txt = ""
            if s.get("tss") is not None and tss_pct is not None:
                tss_txt = f"，TSS {_fmt_num(s['tss'])}（達成率 {_fmt_num(tss_pct)}%）"
            analysis.append(
                f"【實測】{d} {title}：均心率 {avg_hr} bpm 的低心率恢復游，"
                f"動態排酸效果很好{tss_txt}。"
            )
            advice.append("【實測】恢復游後留意身體反應，隔日再回到正常強度，不必追時間達成率。")
            sport_notes["swim"] = (
                f"實測：{d} 均心率 {avg_hr} bpm 的低心率恢復游，重點是放鬆恢復。"
            )
        elif sport == "bike" and planned_if is not None and actual_if is not None \
                and float(actual_if) - float(planned_if) >= 0.15:
            analysis.append(
                f"【實測】{d} {title}：實際 IF {actual_if} 明顯高於計畫 IF {planned_if}，強度超標。"
            )
            advice.append("【實測】下次同類課表把瓦數上限守住，長騎留意恢復。")
            sport_notes["bike"] = (
                f"實測：{d} 實際 IF {actual_if} 高於計畫 {planned_if}，強度超標。"
            )
        elif sport == "bike" and rpe is not None and float(rpe) <= 3 \
                and s.get("planned_minutes") and s.get("actual_minutes"):
            pt = float(s["planned_minutes"])
            at = float(s["actual_minutes"])
            pct = at / pt * 100 if pt > 0 else 0
            if 95 <= pct <= 105:
                tss_txt = f"、TSS 達成率 {_fmt_num(tss_pct)}%" if tss_pct is not None else ""
                analysis.append(
                    f"【實測】{d} {title}：時間達成率 {pct:.1f}%{tss_txt}、RPE {rpe}，"
                    "精準達標且體感輕鬆。"
                )
                sport_notes["bike"] = (
                    f"實測：{d} 時間達成率 {pct:.1f}%、RPE {rpe}，強度控制得宜。"
                )
        elif sport == "bike" and not s.get("planned_minutes") \
                and s.get("tss") is not None and float(s["tss"]) < 10:
            analysis.append(
                f"【實測】{d} {title}：無計畫短騎，TSS 僅 {_fmt_num(s['tss'])}，負荷可忽略。"
            )
            sport_notes["bike"] = f"實測：{d} 無計畫短騎，負荷可忽略，當作動態恢復。"

    # --- swim intensity pattern: needs >= 3 measured swim sessions ---
    swim_ifs = [float(s["actual_if"]) for s in sessions
                if str(s.get("sport", "")).strip().lower() == "swim"
                and s.get("actual_if") is not None]
    if len(swim_ifs) >= 3 and sum(1 for v in swim_ifs if v >= 0.93) >= 3:
        analysis.append(
            "【實測】游泳強度連續偏高：本週有實測數據的 "
            f"{len(swim_ifs)} 場游泳 IF 介於 {min(swim_ifs):.2f}–{max(swim_ifs):.2f}，"
            "長時間高強度划水，留意恢復。"
        )
        advice.append("【實測】游泳連續高強度時，先排一場低心率恢復游，不要連續疊加強度。")
        sport_notes["swim"] = (
            f"實測：游泳 IF 連續偏高（{min(swim_ifs):.2f}–{max(swim_ifs):.2f}），"
            "留意恢復。"
        )

    # --- body signals, date-labelled; prior-week ones marked 上週 ---
    for sig in signals:
        tag = "（上週）" if sig["prior"] else ""
        analysis.append(
            f"【實測】身體訊號 {sig['date'][5:].replace('-', '/')}{tag}：{sig['text']}"
        )
    warn_words = ("緊繃", "肌力不夠", "喘", "疼痛", "痠痛")
    if any(any(w in sig["text"] for w in warn_words) for sig in signals):
        # Only call this week a deload week when its phase actually says
        # so (e.g. W50 "Base 1 - Week 4 (Recovery)"); a build week such
        # as W49 must not be described as a recovery week.
        if any(k in phase for k in ("Recovery", "減量", "恢復")):
            advice.append(
                "【實測】身體已發出疲勞警訊，本週減量週正好降載；"
                "警訊持續時先減量、就醫評估，不要硬上強度。"
            )
        else:
            advice.append(
                "【實測】身體已發出疲勞警訊；"
                "警訊持續時先減量、就醫評估，不要硬上強度。"
            )

    # --- fitness snapshot ---
    if fitness:
        ctl = fitness.get("fitness_ctl")
        atl = fitness.get("fatigue_atl")
        tsb = fitness.get("form_tsb")
        fdate = str(fitness.get("date", ""))
        if ctl is not None or atl is not None or tsb is not None:
            analysis.append(
                f"【實測】體能快照（{fdate[5:].replace('-', '/')}）："
                f"Fitness {ctl}、Fatigue {atl}、Form {tsb}。"
            )
            if tsb is not None and float(tsb) < 0:
                advice.append(
                    f"【實測】Form 為 {tsb}，疲勞 {atl}；減量週先讓 Form 回正再上量，勿追時數。"
                )
    return analysis, advice, sport_notes


def coaching_messages(review, phase="", measured=None):
    r = review
    phase = str(phase)
    low_phase = any(word in phase.lower() for word in ("taper", "recovery", "off-season", "減量", "恢復"))
    if not r["has_actual_data"]:
        message = ("此週尚未開始，圖表不以預定時數冒充實際完成量。"
                   if r["is_future"] else "沒有已同步的實際訓練時間，不能據此判定完全休息或未完成課表。")
        return {"summary": message, "analysis": [f"原訂三項時數 {r['planned_hours']['total']:.2f} 小時；尚無可評估的實際紀錄。"],
                "advice": ["先確認 TrainingPeaks 活動是否完成同步，再依原課表與訓練週期安排執行；不根據缺漏資料補課或加量。"],
                "sports": []}
    analysis = [f"本週已記錄 {r['recorded_hours']:.2f} 小時、{sum(r['sessions'].values())} 次有時間紀錄的三項訓練，分布於 {r['active_days']} 個有活動紀錄的日子。"]
    advice = []
    if r["missing_time_count"]:
        analysis.append(f"另有 {r['missing_time_count']} 筆活動已有里程但缺少實際時間，相關分項與總時數留空，不計完整執行率。")
        advice.append("優先補齊缺漏的實際時間，再判讀本週總量與分項落差。")
    if r["is_partial"]:
        summary = "本週進行中：以截至資料日期的累計表現判讀，不把剩餘課表視為未完成。"
        if r["completion_pct"] is not None:
            analysis.append(f"目前三項時間累計為全週原訂的 {r['completion_pct']:.1f}%；這是進度，不是週末結算執行率。")
        advice.append("剩餘日依原排程與當日主觀恢復調整，避免為追數字集中補量。")
    else:
        summary = "已結束週：對照該週原課表與之前四週的實際時數，辨識執行分配。"
        if r["completion_pct"] is not None:
            analysis.append(f"三項實際時間為原訂 {r['planned_hours']['total']:.2f} 小時的 {r['completion_pct']:.1f}%；時數完成不等同強度或訓練品質達標。")
        else:
            analysis.append("該週沒有有效原訂時數，僅回顧實際完成量，不給出執行率百分比。")
        trend = r["trend_pct"]
        if trend is not None:
            direction = "增加" if trend >= 0 else "減少"
            analysis.append(f"相對之前四週可用資料的平均 {r['previous_four_mean_hours']:.2f} 小時，本週{direction} {abs(trend):.1f}%（使用 {r['previous_four_count']}/4 週）。")
            advice.append("先核對這個量的變化是否符合課表週期，再結合主觀疲勞與完成品質調整下一週；不把時數增減直接當成體能或恢復指標。")
        else:
            analysis.append(f"之前四週僅有 {r['previous_four_count']}/4 週完整時數，近期趨勢資料不足。")
    if low_phase:
        advice.append(f"目前週期為 {phase}：以原訂減量／恢復安排為優先，不以追高時數作為本週目標。")
    else:
        advice.append("下週先維持原課表的規律與分項目的；實際時間少於計畫時，先確認原因，避免把差額全部補回。")
    # Measured detail (TrainingPeaks API): week-level findings built only
    # from fields actually present. Weeks without measured data keep the
    # time-based messages above, unchanged.
    m_sessions, m_signals, m_fitness = _week_measured(r, measured)
    m_analysis, m_advice, m_sport_notes = _measured_findings(
        r, m_sessions, m_signals, m_fitness, phase)
    has_measured = bool(m_analysis or m_advice or m_sport_notes)
    analysis.extend(m_analysis)
    advice.extend(m_advice)
    sport_notes = []
    priorities = {"swim": "維持原訂的水感、動作與穩定划水練習", "bike": "按原課表控制騎乘用力與長騎節奏", "run": "維持規律跑頻與原訂強度分配"}
    for sport, name in (("swim", "游泳"), ("bike", "騎車"), ("run", "跑步")):
        actual, plan = r["hours"][sport], r["planned_hours"][sport]
        fact = f"{name}：實際 {'待補' if actual is None else format(actual, '.2f') + ' 小時'}／原訂 {plan:.2f} 小時；{r['sessions'][sport]} 次，最長一次 {r['longest_hours'][sport]:.2f} 小時。"
        if actual is None:
            note = "實際時間不足，補齊紀錄後再評估分項執行。"
        elif actual == 0:
            note = ("目前未見該分項紀錄；先查是否尚未同步或原本未排課，不能僅據此判定能力退步。")
        elif low_phase:
            note = priorities[sport] + "，依減量週安排收斂總量，不追加補量。"
        elif plan > 0 and actual > plan:
            note = "時數高於原訂；核對是否加課或延長暖收操，下一週先守住課表目的，避免連續疊加時數。"
        elif plan > 0 and actual < plan and not r["is_partial"]:
            note = "時數低於原訂；確認漏課或縮短的原因，" + priorities[sport] + "，不集中補齊時數差額。"
        else:
            note = priorities[sport] + "；以完成品質與後續可恢復性優先。"
        if sport in m_sport_notes:
            note = note + " " + m_sport_notes[sport]
        sport_notes.append({"sport": sport, "title": name, "fact": fact, "advice": note})
    return {"summary": summary, "analysis": analysis, "advice": advice,
            "sports": sport_notes, "has_measured": has_measured}

def build_weekly_coach_html(review, phase="", measured=None):
    messages = coaching_messages(review, phase, measured)
    def items(lines):
        return "".join("<li>" + escape(line) + "</li>" for line in lines)
    cards = "".join(
        '<div class="weekly-coach-sport"><h4>' + escape(row["title"]) + '</h4><p>' +
        escape(row["fact"]) + '</p><p>' + escape(row["advice"]) + '</p></div>'
        for row in messages["sports"]
    )
    if messages.get("has_measured"):
        footer_note = ("本週已納入 TrainingPeaks 實測細節（TSS／IF／心率／RPE／身體警訊），"
                       "標示【實測】的判讀與建議皆以該週及此前實測數據為依據；"
                       "未標示者仍為時間型判讀。")
    else:
        footer_note = "依該週原課表、已同步時間及此前四週資料整理；不包含未提供的心率、功率、強度或主觀恢復評估。"
    return (
        '<section class="section-box weekly-coach-box" id="coachInsightsBox">'
        '<div class="section-title">🧭 教練視角綜合解析與後續建議 · W' + f'{review["week"]:02d}' + '</div>'
        '<p class="weekly-review-note">' + escape(messages["summary"]) + '</p>'
        '<div class="weekly-coach-columns"><div><h4>本週資料判讀</h4><ul>' +
        items(messages["analysis"]) + '</ul></div><div><h4>後續執行建議</h4><ul>' +
        items(messages["advice"]) + '</ul></div></div><div class="weekly-coach-sports">' + cards +
        '</div><p class="weekly-review-note">' + escape(footer_note) +
        '參考 <a href="https://help.trainingpeaks.com/hc/en-us/articles/204861204-Workout-Card-Overview" target="_blank" rel="noopener">TrainingPeaks 課表與完成資料判讀</a>。'
        '資料日期：' + escape(review["as_of"]) + '。</p></section>'
    )
