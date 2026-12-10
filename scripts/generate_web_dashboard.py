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

from estimator_226 import calculate_dynamic_226_estimate
from generate_articles_page import parse_articles_md_to_body_html
from weekly_review import build_weekly_training_reviews, build_weekly_coach_html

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
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("Error loading cache:", e)
    return {}


def build_daily_feedback_cards(events):
    completed = [ev for ev in events if ev.get("actual_time", 0) > 0 or ev.get("actual_dist", 0) > 0]
    completed.sort(key=lambda x: (x.get("date", ""), x.get("type", "")), reverse=True)
    
    if not completed:
        return "<p style='color:var(--text-muted); font-size:0.88rem; margin-top:6px;'>當週尚無已執行完畢之課表紀錄。系統將於您完成 TrainingPeaks 課表並上傳更新後，自動顯示個別訓練成果建議與注意事項。</p>"
        
    cards_html = []
    weekdays_zh = "一二三四五六日"
    
    for ev in completed:
        try:
            ev_date = date.fromisoformat(ev["date"])
            wday_str = weekdays_zh[ev_date.weekday()]
            date_disp = f"{ev_date:%m/%d} (週{wday_str})"
        except Exception:
            date_disp = ev.get("date", "")
            
        t = ev.get("type", "Other")
        summary = ev.get("summary", "")
        if ("\ufffd" in summary or "\u04b0" in summary or not summary.strip()) and t == "Swim":
            summary = "Swim: 甜甜課表" 
        at = ev.get("actual_time", 0)
        pt = ev.get("original_plan", {}).get("planned_time", ev.get("planned_time", 0))
        ad = ev.get("actual_dist", 0)
        pd = ev.get("original_plan", {}).get("planned_dist", ev.get("planned_dist", 0))
        speed = ev.get("speed", 0.0)
        pace = ev.get("pace", "")
        ev_d_str = ev.get("date", "")
        
        icon = "🚴‍♂️" if t == "Bike" else "🏃‍♂️" if t == "Run" else "🏊‍♂️" if t == "Swim" else "🏋️‍♂️" if t == "Strength" else "📌"
        color = "#0284C7" if t == "Bike" else "#D97706" if t == "Run" else "#0891B2" if t == "Swim" else "#059669"
        
        # Calculate completion rate and status/grade
        time_pct = (at / pt * 100) if pt > 0 else None
        dist_pct = (ad / pd * 100) if pd > 0 else None
        
        if pt == 0 and pd == 0:
            status_chip = '<span class="badge-status-chip chip-recovery">✨ 動態排酸 / 加開課表</span>'
            grade_chip = '<span class="badge-grade badge-grade-a">Grade A (恢復適應)</span>'
            bar_time_w = 100
            bar_time_color = "linear-gradient(90deg, #9333EA, #9333EA)"
            time_comp_str = f"實際執行：<strong>{at:.0f} 分 ({(at/60.0):.2f} hr)</strong> ｜ 排程：動態恢復課表"
        elif time_pct is not None:
            if time_pct >= 95 and time_pct <= 105:
                status_chip = f'<span class="badge-status-chip chip-achieved">✅ 精準達標 ({time_pct:.0f}%)</span>'
                grade_chip = '<span class="badge-grade badge-grade-aplus">Grade A+ (卓越完備)</span>'
                bar_time_color = "linear-gradient(90deg, #059669, #059669)"
            elif time_pct > 105:
                status_chip = f'<span class="badge-status-chip chip-extended">⚡ 超額完成 ({time_pct:.0f}%)</span>'
                grade_chip = '<span class="badge-grade badge-grade-a">Grade A (扎實超額)</span>'
                bar_time_color = "linear-gradient(90deg, #0284C7, #0284C7)"
            elif time_pct >= 75 and time_pct < 95:
                status_chip = f'<span class="badge-status-chip chip-achieved">🟢 良好達標 ({time_pct:.0f}%)</span>'
                grade_chip = '<span class="badge-grade badge-grade-a">Grade A- (良好達標)</span>'
                bar_time_color = "linear-gradient(90deg, #059669, #059669)"
            elif time_pct >= 50 and time_pct < 75:
                if "轉換" in summary or "Z2" in summary or "Running" in summary:
                    status_chip = f'<span class="badge-status-chip chip-partial">🟠 自覺保護收操 ({time_pct:.0f}%)</span>'
                    grade_chip = '<span class="badge-grade badge-grade-bplus">Grade B+ (自覺保護良好)</span>'
                else:
                    status_chip = f'<span class="badge-status-chip chip-partial">🟠 部分達成 ({time_pct:.0f}%)</span>'
                    grade_chip = '<span class="badge-grade badge-grade-b">Grade B (部分調整)</span>'
                bar_time_color = "linear-gradient(90deg, #D97706, #B45309)"
            else:
                status_chip = f'<span class="badge-status-chip chip-under">🔴 提早中止/待補足 ({time_pct:.0f}%)</span>'
                grade_chip = '<span class="badge-grade badge-grade-c">Grade C (需加強)</span>'
                bar_time_color = "linear-gradient(90deg, #DC2626, #DC2626)"
            bar_time_w = min(int(time_pct), 100)
            time_comp_str = f"計畫：<strong>{pt} 分</strong> ➔ 實際：<strong>{at:.0f} 分</strong> (達成率 <strong style='color:#0F172A;'>{time_pct:.1f}%</strong>)"
        else:
            status_chip = '<span class="badge-status-chip chip-achieved">✅ 已紀錄完成</span>'
            grade_chip = '<span class="badge-grade badge-grade-a">Grade A (扎實完成)</span>'
            bar_time_w = 100
            bar_time_color = "linear-gradient(90deg, #059669, #059669)"
            time_comp_str = f"實際執行：<strong>{at:.0f} 分</strong>"

        # Distance completeness row
        dist_comp_html = ""
        if pd > 0:
            d_pct = (ad / pd * 100)
            bar_d_w = min(int(d_pct), 100)
            bar_d_color = "linear-gradient(90deg, #059669, #059669)" if d_pct >= 90 else "linear-gradient(90deg, #0284C7, #0284C7)" if d_pct > 105 else "linear-gradient(90deg, #D97706, #B45309)"
            dist_comp_html = f"""
            <div class="comp-row" style="margin-top:6px;">
                <div class="comp-label-wrap">
                    <span class="comp-label">📏 距離完備度</span>
                    <span class="comp-val">計畫：<strong>{pd:.2f} km</strong> ➔ 實際：<strong>{ad:.2f} km</strong> (達成率 <strong style='color:#0F172A;'>{d_pct:.1f}%</strong>)</span>
                </div>
                <div class="progress-track">
                    <div class="progress-bar" style="width: {bar_d_w}%; background: {bar_d_color};"></div>
                </div>
            </div>
            """
        elif ad > 0:
            dist_comp_html = f"""
            <div class="comp-row" style="margin-top:4px;">
                <div class="comp-label-wrap">
                    <span class="comp-label">📏 實際累積里程</span>
                    <span class="comp-val" style="color: #0284C7;"><strong>{ad:.2f} km</strong></span>
                </div>
            </div>
            """

        # Metrics chips
        metrics_chips = []
        metrics_chips.append(f"<div class='metric-chip'>⏱️ 時間：<strong>{at:.0f} 分 ({(at/60.0):.2f}h)</strong></div>")
        if ad > 0:
            metrics_chips.append(f"<div class='metric-chip'>📏 距離：<strong>{ad:.2f} km</strong></div>")
        if speed > 0 and t == "Bike":
            metrics_chips.append(f"<div class='metric-chip'>⚡ 時速：<strong>{speed:.2f} km/h</strong></div>")
        if pace and t == "Run":
            metrics_chips.append(f"<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 配速：<strong style='color:#B45309;'>{pace}</strong></div>")
        if speed > 0 and t == "Swim":
            swim_pace_mins = 6.0 / speed if speed > 0 else 0
            swim_m = int(swim_pace_mins)
            swim_s = int(round((swim_pace_mins - swim_m)*60))
            if swim_s == 60: swim_m += 1; swim_s = 0
            metrics_chips.append(f"<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>{swim_m}:{swim_s:02d} /100m</strong></div>")

        # Specific Rich TP metrics and Coach Advice
        if ev_d_str == "2026-09-24" and t == "Swim":
            summary = "Swim: 甜甜課表"
            metrics_chips.clear()
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>1:57.8 /100m</strong> (3.06 km/h ｜ 標準化速度 1:57.4 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:03:37 (63.6 分)</strong> ｜ 實游距離：<strong style='color:#059669;'>3,250 m (100% 達成)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>117 bpm</strong> (最低 67 ｜ 最高 190 bpm ｜ 恢復與耐力區佔 86.2%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均划頻：<strong style='color:#059669;'>27 spm</strong> (最高 36 spm ｜ 巡航推水流暢省力)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -26.66%</strong> (極致負脫鉤，心肺完全零漂移，水感流線型絕佳)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>99.5 sTSS</strong> (IF 0.979 ｜ 原定 107.2 sTSS ｜ <strong style='color:#059669;'>達成率 92.8% 高質量達標</strong>)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>636 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (自覺良好)</strong> ｜ RPE 5/10 (自覺適中)</div>")
            advice_p1 = "清晨 06:05 順利完成 1 小時 03 分 37 秒 (3,250m) 50m 長池「甜甜課表」！實游 3.25 km，收穫 99.5 sTSS (IF 0.979)。在昨日 (週三) 清晨田徑場 5x1200m 高強度漸進速度間歇衝擊後，今晨入水善用 50m 長池水壓與浮力深度代謝下肢疲勞，成功發揮極佳的下肢主動動態排酸效果，體感自覺給出良好的 3/5 與 RPE 5/10！"
            advice_p2 = "生理與水感力學檢驗：全趟平均心率僅 117 bpm (最高 190 bpm，低心率 Recovery 與 Endurance 區間累積達 54.8 分鐘，佔比高達 86.2%)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -26.66%)，顯示在長達 3,250m 的游程中，心肺負擔極低且完全無心率漂移！核心長巡航段表現卓越：400m 自由式巡航開出 1:40.0 /100m 整 (均心率僅 96 bpm！)、850m 長巡航游出 1:43.4 /100m (均心率僅 115 bpm！)，在極低心肺負擔下繳出頂尖的游泳推進經濟性！"
            advice_p3 = "課表執行亮點：包含 200m 熱身跑與 700m 技術 Drill 分解操、4 組 100m 自由式間歇（均勻飆出 1:37~1:39/100m 絕佳速度）、3 組 200m 巡航 (1:40~1:41/100m)、400m 巡航 (1:40.0/100m, HR 96) 與 850m 長巡航 (1:43.4/100m, HR 115)，最後以 100m Drill 緩和收操！今日 3,250m 為第 39 週 (Build 1-4 減量週) 奠定充沛的水感與體能吸收。游後請把握黃金窗口補給 25g 優質蛋白、碳水與電解質水分；明日 (週五) 排定單車 150 分鐘 LSD 長騎 (75km)，今晚請確保 8 小時充足深層睡眠，雙腿準備好以最扎實的有氧節奏迎戰！亦可直接點擊「<a href='#swim' style='color:#0891B2; font-weight:700; text-decoration:underline;'>🏊 游泳專屬知識區 (#swim)</a>」研讀頂尖鐵人游泳水感要領！"

        elif ev_d_str == "2026-09-23" and t == "Run":
            summary = "Run: 田徑場 5x1200m 漸進間歇 (60分 / 9.53km)"
            metrics_chips.clear()
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>6:20 /km</strong> (9.48 km/h ｜ 標準化速度 5:40 /km ｜ 間歇快段 4:23~4:38 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:00:16 (60.3 分)</strong> ｜ 時間完備度：<strong style='color:#059669;'>100.4% 精準達標</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實跑距離：<strong>9.53 km</strong> (原定 8.80 km ｜ 距離達成率：<strong style='color:#059669;'>108.3% 超額完成</strong>)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>242 W</strong> (3.58 W/kg ｜ 最大 420 W ｜ 做功 877 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>151 bpm</strong> (最低 70 ｜ 最高 183 bpm ｜ 恢復與耐力區佔 77.8%)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong>146 spm</strong> (間歇跑動段 171~183 spm ｜ 最高 196 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📐 步態力學：<strong>觸地 251ms ｜ 垂直比 8.0%</strong> (振幅 81.6mm ｜ 步幅 1.02m ｜ 頂級經濟性)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>55.5 rTSS</strong> (IF 0.706 ｜ 原定 55.0 rTSS ｜ <strong style='color:#059669;'>達成率 100.9% 精準達標</strong>)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>654 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (自覺良好)</strong> ｜ RPE 4/10 (自覺適中可控)</div>")
            advice_p1 = "清晨 05:51 順利完成 1 小時 00 分 16 秒 (9.53 km) 跑步專項課表！時間達成率 100.4% 精準達標，距離達成率 108.3% 超額完成，收穫 55.5 rTSS (IF 0.706)。在昨日 (週二) 清晨 50m 長池 3,400m 甜甜長游完成下肢浮力排酸後，今晨雙腿展現優異彈性與推進力，於田徑場扎實執行 5 組 1,200m 漸進負分割速度間歇（快段均速自 5:11/km 一路推進至 4:23/km！），體感回饋給出良好的 3/5 與 RPE 4/10！"
            advice_p2 = "生理與跑姿力學檢驗：全趟平均心率 151 bpm，低心率 Recovery (23.7分) 與 Endurance (23.2分) 區間累積近 47 分鐘 (佔比 77.8%)；第 5 組衝刺段心率推升至 181~183 bpm，間歇組間 2 分鐘走動恢復心率快速回降至 125~135 bpm，展現極高心血管彈性與抗疲勞耐受度！標準化速度達 5:40 /km，精準切中 Sub-11 完賽全馬 4 小時 (5:41/km) 黃金標竿目標配速線！跑姿力學表現頂尖：平均觸地時間 251.2 ms (最優達 204 ms)，平均垂直比僅 8.0% (<9% 頂級標準，垂直振幅 8.16 cm、步幅 1.02m)，展現能量向前推進的極致經濟性與出色的落地剛性！"
            advice_p3 = "課表執行亮點：包含 1,000m 熱身跑 (6:46/km, HR 118) 與動態技術操、5 組 1,200m 漸進間歇（第 1 組 5:11/km ➔ 第 2 組 5:05/km ➔ 第 3 組 4:50/km ➔ 第 4 組 4:38/km ➔ 第 5 組 4:29~4:23/km，步頻高達 183 spm）、組間 2 分鐘動態走動修復，以及 1,377m 緩和收操！今日 9.53km 為 Build 1-4 減量週確立了極佳的神經刺激與體能吸收。跑後請把握 30 分鐘黃金窗口補給 25g 優質蛋白、碳水與電解質水分；明日 (週四) 接續排定 75 分鐘 50m 長池「甜甜課表」，可藉由長池水壓與浮力深度代謝今日下肢跑步乳酸，亦可直接點擊「<a href='#run' style='color:#D97706; font-weight:700; text-decoration:underline;'>👟 跑步專屬知識區 (#run)</a>」研讀最新跑步技術！"

        elif ev_d_str == "2026-09-22" and t == "Swim":
            summary = "Swim: 甜甜課表"
            metrics_chips.clear()
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>1:52.8 /100m</strong> (3.19 km/h ｜ 標準化速度 1:52.4 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:03:41 (63.7 分)</strong> ｜ 實游距離：<strong style='color:#059669;'>3,400 m (100% 達成)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>97 bpm</strong> (最低 69 ｜ 最高 163 bpm ｜ 恢復與耐力區佔 97.7%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均划頻：<strong style='color:#059669;'>26 spm</strong> (最高 33 spm ｜ 巡航推水流暢穩定)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -32.31%</strong> (極致負脫鉤，心肺完全零漂移，頂尖水感)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>113.7 sTSS</strong> (IF 1.023 ｜ 原定 107.2 sTSS ｜ <strong style='color:#059669;'>達成率 106.1% 超額精準完成</strong>)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>715 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (自覺良好)</strong> ｜ RPE 3/10 (輕鬆省力巡航)</div>")
            advice_p1 = "晨間 06:06 高效率完成 1 小時 03 分 41 秒 (3,400m) 50m 長池「甜甜課表」！實游 3.40 km，sTSS 達 113.7 (達成率 106.1% 超額精準完成，IF 1.023)。在昨日 (週一) Build 1-4 減量週完全休息日深層神經修復後，今日下水展現出色的身體浮力、流暢的水感與充沛的抓水推進力，體感自覺給出良好的 3/5 與 RPE 3/10 (輕鬆省力)！"
            advice_p2 = "生理與水感力學檢驗：全趟平均心率僅 97 bpm (最高 163 bpm，Recovery 與 Endurance 低心率區間累積達 62.4 分鐘，佔比高達 97.7%)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -32.31%)，顯示在長達 3,400m 的長距離游程與速度衝刺中，心肺負擔極低且完全無心率漂移！全趟平均配速 1:52.8 /100m (標準化速度 1:52.4 /100m) 精準擊中 Sub-11 游泳 1h12m (3.8km / 1:53/100m) 之黃金標竿目標配速線！"
            advice_p3 = "課表執行亮點：包含 400m 熱身、8 組 50m Drill 技術分解、400m/450m/200m/250m 專項耐力長巡航，以及 8 組 100m 自由式配速衝刺間歇（快段均勻飆出 1:37~1:42/100m 絕佳速度）與 100m 緩和收操！今日 3,400m (113.7 sTSS) 為第 39 週 (Build 1-4 減量調整週) 奠定最完美的體能基調。游後請把握黃金窗口補給 25g 優質蛋白質與足量水分/電解質；明日 (週三) 接續排定 60 分鐘跑步課表 (8.8km)，今晚請確保 8 小時充足深層睡眠，下肢肌肉準備好以最輕盈的步態迎戰！亦可直接點擊「<a href='#swim' style='color:#0891B2; font-weight:700; text-decoration:underline;'>🏊 游泳專屬知識區 (#swim)</a>」研讀頂尖鐵人游泳水感要領！"

        elif ev_d_str == "2026-09-15" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:01 /km</strong> (8.55 km/h ｜ 最快 4:00 /km ｜ 400m 間歇衝刺 3:45~3:55 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:24:33 (84.6 分)</strong> ｜ 時間完備度：<strong>93.9%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實跑距離：<strong>12.05 km</strong> (原定 11.60 km ｜ 距離達成率：<strong style='color:#059669;'>103.9% 超額完成</strong>)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>212 W</strong> (最大 400 W ｜ 3.20 W/kg ｜ 做功 1,077.9 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>155 bpm</strong> (最低 93 ｜ 最高 191 bpm ｜ 恢復與耐力區間累積逾 50 分鐘)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 跑步步頻：<strong>130 spm</strong> (巡航與間歇快段 170~188 spm ｜ 最高 214 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📐 步態力學：<strong>觸地 249ms ｜ 垂直比 8.0%</strong> (振幅 77.7mm ｜ 頂級抗衝擊經濟性)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>80.4 rTSS</strong> (IF 0.714 ｜ 計畫 82.3 rTSS ｜ 達成率 97.6%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>870 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 4/10 (間歇推進順暢)</div>")
            advice_p1 = "早晨高質量執行 1 小時 24 分 33 秒 (12.05 km) 跑步專項課表！距離達成率 103.9% 超額完成，TSS 達成率 97.6% (收穫 80.4 rTSS)。在昨日 (週一) 休息日充份超補償修復後，今日雙腿展現極佳的肌肉彈性與推進力，課表包含扎實的熱身與多組高強度 400m 衝刺間歇（快段均速開出 3:45-3:55/km、均瓦拉升至 360-400W），體感自覺給出 5/5 極佳滿分！"
            advice_p2 = "生理指標檢驗：全趟平均心率 155 bpm，間歇衝刺快段最大心率拉升至 191 bpm，深度刺激心肌收縮力與最大攝氧量 (VO2max)；間歇組間心率迅速回降，低心率恢復與耐力區間累積超過 50 分鐘。高步頻巡航段落實 175-188 spm，平均觸地時間僅 249ms、垂直比 8.0% (<9% 頂尖標準)，落地衝擊極低，展現高度成熟的跑姿剛性與動態經濟性！"
            advice_p3 = "今日跑步順利收穫 80.4 rTSS 與 12.05 km 耐力里程，為 Build 1-3 巔峰建構週揭開強勢序幕！課後 30 分鐘黃金窗口請務必補足 25g 優質蛋白質與足量碳水化合物，配合滾筒深度放鬆小腿腓腸肌、比目魚肌與足底筋膜。明日 (週三) 接續排定 80 分鐘 50m 長池「甜甜課表」，可藉由長池水壓與浮力深度代謝今日下肢跑步乳酸，透過水感巡航達成深層動態排酸；亦可點擊上方導覽列直接跳至「<a href='#swim' style='color:#0891B2; font-weight:700; text-decoration:underline;'>🏊 游泳專屬知識區 (#swim)</a>」研讀冷水防寒手套評測與頂尖選手技術要領！"

        elif ev_d_str == "2026-09-15" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(59,130,246,0.4);'>🚴 平均時速：<strong style='color:#2563EB;'>27.89 km/h</strong> (室內 Zwift ｜ 5 組 3 分鐘閾值間歇)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>40:22 (40.4 分)</strong> ｜ 時間完備度：<strong style='color:#059669;'>100.9% 精準達標</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實騎距離：<strong>18.76 km</strong> (總爬升 +76 m ｜ 下降 41.6 m)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 輸出功率：<strong>NP 151 W ｜ 均瓦 131 W</strong> (最大 197 W ｜ 1.98 W/kg ｜ VI 1.15 ｜ 做功 319.4 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>🎯 核心間歇：<strong>Threshold 5X3 @ 181.8 W</strong> (181.6W, 181.8W, 181.7W, 181.8W, 181.8W ｜ 誤差 <0.2W 極致穩定)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>134 bpm</strong> (最高 157 bpm ｜ 恢復與耐力區涵蓋良好)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 踏頻表現：<strong>均踏頻 86 rpm</strong> (最大 95 rpm ｜ 間歇段維持 87~89 rpm 流暢巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>36.0 TSS</strong> (IF 0.736 ｜ 計畫 35.6 TSS ｜ 達成率 101.1%)</div>")
            metrics_chips.append("<div class='metric-chip'>📈 有氧解耦：<strong>Pw:HR 僅 3.84%</strong> (<5% 頂尖水準 ｜ 心血管零漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>305 kcal</strong></div>")
            advice_p1 = "下午 15:22 高質量完成 40 分 22 秒 (18.76 km) 室內單車 Threshold 5X3 閾值間歇課表！時間達成率 100.9% 精準達標，TSS 達 36.0 (達成率 101.1%)。今日在晨間高強度間歇跑後，下午接續進行單車專項閾值衝擊，雙腿神經肌肉適應極佳，輸出如精密儀器般穩定！"
            advice_p2 = "生理與功率指標檢驗：課表核心 5 組 3 分鐘閾值間歇分別開出 181.6W、181.8W、181.7W、181.8W、181.8W，瓦數波動小於 0.2W，展現課本等級的配速控制力！間歇段踏頻穩健落在 87~89 rpm，全趟均心率僅 134 bpm、最高 157 bpm，心率完全無後段暴衝或衰退。有氧解耦率 (Pw:HR) 僅 3.84% (<5% 門檻)，在晨跑疲勞下依然維持頂級的心血管耐受性與動態有氧抗疲勞底層！"
            advice_p3 = "今日單日雙課表（晨跑 12.05km + 下午單車 18.76km）合計強勢斬獲 116.4 TSS、30.81 km！下車後請立即啟動賽後修復協議：補充含電解質飲品與黃金窗口蛋白質/碳水，利用滾筒重點放鬆股四頭肌、髂脛束與臀大肌。可快速點擊「<a href='#recovery' style='color:#059669; font-weight:700; text-decoration:underline;'>🧪 賽後恢復與能量補給指南 (#recovery)</a>」檢視完整修復指引，為明日週三 80 分鐘 50m 長池甜甜長游動態排酸做好充沛準備！"

        elif ev_d_str == "2026-09-13" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:19 /km</strong> (8.19 km/h ｜ 最快 4:48 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:29:56 (90.0 分)</strong> ｜ 時間完備度：<strong style='color:#059669;'>99.9% 精準達標</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實跑距離：<strong>12.27 km</strong> (原定 15.0 km / 週六高負荷後自覺調控)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>209 W</strong> (最大 396 W ｜ 3.07 W/kg ｜ 做功 1,127.7 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>134 bpm</strong> (最高 161 bpm ｜ 恢復區 85.2m 佔 94.7%)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>162 spm</strong> (最高 184 spm ｜ 輕著地高經濟性巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>50.3 rTSS</strong> (IF 0.548 ｜ 計畫 52.3 rTSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>815 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 3/10 (輕鬆有氧巡航)</div>")
            advice_p1 = "清晨高質量執行 1 小時 29 分 56 秒 (12.27 km) EASY 有氧耐力跑！時間達成率 99.9% 精準達標。在昨日剛完成近 60km 北海岸山海起伏長騎 (+729m 爬升) ＋ 60 分鐘轉換跑的高負荷疲勞下，今晨出發雙腿完全無沉重感或僵硬，以極具彈性且放鬆的步態持續巡航 90 分鐘，體感自覺給出 5/5 滿分！"
            advice_p2 = "全程均心率僅 134 bpm（低心率 Zone 1-2 恢復區間高達 85.2 分鐘，佔比高達 94.7%），均功率 209W (做功 1,127.7 kJ)，均步頻 162 spm；心率平穩如鏡完全無任何心率漂移。此趟課表以極佳的有氧經濟性與脂肪氧化效率，在完全不累積中樞神經疲勞的前提下，完美達成下肢肌肉動態排酸與長距離有氧耐力堆疊！"
            advice_p3 = "今日晨跑 12.27km (50.3 rTSS) 為全週跑步項目畫下完美句點，全週三趟跑步累計 34.48 km (達成率 92.9% 距離、98.7% 時間)，步態經濟性與抗衝擊剛性維持極佳！跑後充分補水並稍作休息，下午接續進行 3,200m 長池比賽配速長游，以極高品質的跑游雙課表迎接收尾！"

        elif ev_d_str == "2026-09-13" and t == "Swim":
            summary = "Swim: 3200 主課表：比賽配速"
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:00.8 /100m</strong> (2.98 km/h ｜ 標準化速度 2:00.6 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:04:20 (64.3 分)</strong> ｜ 實游距離：<strong style='color:#059669;'>3,200 m (100.0% 達成)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>136 bpm</strong> (最高 166 bpm ｜ 恢復與耐力區佔 78.4%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均划頻：<strong style='color:#059669;'>25 spm</strong> (划幅達 1.99 m/stroke ｜ 最高 30 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -4.97%</strong> (優異負脫鉤，水感穩定零漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>92.9 sTSS</strong> (IF 0.930 ｜ 計畫 90.8 sTSS ｜ 達成率 102.3%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>621 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/3 (自覺良好)</strong> ｜ RPE 4/10 (順暢巡航)</div>")
            advice_p1 = "下午於 50m 長池高質量完成 1 小時 04 分 (3,200m)「比賽配速」主課表！實游 3,200m 距離達成率 100.0%、sTSS 達 92.9 (達成率 102.3%) 完美達標。在經歷今晨 12.3km EASY 有氧跑與昨日單車 60km + 轉換跑 10km 的連續大訓練量下，下水後水感流暢無阻，展現頂尖的水感適應力與抗疲勞體能儲備！"
            advice_p2 = "全趟均心率 136 bpm，划水均速 2:00.8 /100m (標準化速度 2:00.6 /100m)，均划頻 25 spm (划幅達 1.99m/stroke)；有氧速度脫鉤率呈現優異的負脫鉤 (Spd:HR -4.97%)！顯示在長達 3,200m 的比賽配速巡航中，核心流線型 (Streamline)、轉體延伸與水下抓抱推水技術始終維持極高效率，完全沒有因肌力疲勞造成身體下沉或心率漂移。"
            advice_p3 = "今日跑游雙課表單日累積 15.47 公里、2 小時 34 分、143.2 TSS、消耗 1,436 kcal！利用 50m 長池水壓與浮力深度代謝今晨下肢跑步乳酸，達成極佳的動態排酸與水感定型。今日雙課表為 Build 1-2 (第一建構期第二週) 畫下圓滿句點，全週三項總負荷衝上 728.8 TSS、總時數近 12 小時，超補償吸收極為完整！"

        elif ev_d_str == "2026-09-12" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 平均時速：<strong style='color:#0284C7;'>21.39 km/h</strong> (北海岸（萊爾富）戶外耐力長騎)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>2:47:12 (167.2 分)</strong> ｜ 時間達成率：<strong>69.7%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實騎距離：<strong>59.60 km</strong> (原定 100km / 北海岸折返自覺調整)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>+729 m</strong> (山道起伏與濱海起伏路段)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>131 bpm</strong> (最高 180 bpm ｜ 恢復區 80.2m, 耐力區 56.9m ｜ Zone 1-2 佔 82.0%)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -7.39%</strong> (優異負脫鉤，心肺穩定零漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>122.3 TSS</strong> (IF 0.622 ｜ 扎實累積百點以上負荷)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>1,233 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 3/10 (有氧巡航)</div>")
            advice_p1 = "午後扎實執行 2 小時 47 分 (59.60 km) 北海岸戶外耐力長騎！在高達 +729m 總爬升的山海起伏路線中，穩健收穫 122.3 TSS 扎實負荷。考量後續銜接 60 分鐘轉換跑與避免週末累積過度疲勞，於 59.6km 自覺折返收操，展現成熟且極具教練水準的訓練量動態調控與防傷決策！"
            advice_p2 = "全程均心率僅 131 bpm（低心率 Zone 1-2 恢復與耐力區間合計高達 137 分鐘，佔比 82.0%），在面對多段陡坡爬升時，嚴格恪守不爆瓦、不暴衝心率之紀律；速度心率脫鉤率呈現優異的負脫鉤 (Spd:HR -7.39%)，展現出色的有氧耐力底層、高效率脂肪氧化與長距離體溫/心率零漂移控制！"
            advice_p3 = "騎乘期間落實補水與電解質回補，下車後僅休息約 25 分鐘即刻無縫換鞋出發展開 60 分鐘轉換跑，展現頂尖的鐵人專項轉換執行力。大鐵 226 自行車 180km 的關鍵在於『克制前段衝動、保留腿力給全馬』，今日 131 bpm 的有氧節奏正是賽道最穩健的配速模板！"

        elif ev_d_str == "2026-09-12" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>6:10 /km</strong> (9.72 km/h ｜ 最快 3:47 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:00:02 (60.0 分)</strong> ｜ 時間完備度：<strong style='color:#059669;'>100.0% 精準達標</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實跑距離：<strong>9.73 km</strong> (原定 10.5 km ｜ 距離達成率 92.7%)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>258 W</strong> (最大 359 W ｜ 做功 930.8 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>117 bpm</strong> (最高 170 bpm ｜ 恢復跑區間高達 90%+)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>173 spm</strong> (最高 188 spm ｜ 完美落實高步頻小步幅)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Pw:HR -43.90% ｜ Spd:HR -42.34%</strong> (極致負脫鉤，深層動態排酸)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>47.4 rTSS</strong> (IF 0.654 ｜ 計畫 54.3 rTSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>655 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 5/10</div>")
            advice_p1 = "單車 59.60km 結束後僅間隔 25 分鐘，立即無縫換鞋起跑，精準完成 1 小時整 (9.73 km) 轉換跑課表！時間完備度 100.0% 完美達標。在單車累積 122.3 TSS 與 729m 爬升疲勞下，下車跑步完全無雙腿僵硬或發木感，體感回饋給出 5/5 滿分！"
            advice_p2 = "均心率僅 117 bpm（超低心率有氧恢復區間佔比超過 90%），平均步頻精準落在 173 spm（最高 188 spm），平均功率 258W；脫鉤率呈現極其驚人的負脫鉤 (Pw:HR -43.90% ｜ Spd:HR -42.34%)！顯示在長騎後下肢神經肌肉轉換順暢無比，完全沒有心率漂移或步態代償，以極高的跑步經濟性達成深層主動動態排酸！"
            advice_p3 = "今日單車 59.6km (122.3 TSS) 加上轉換跑 9.73km (47.4 rTSS)，單日轉換累積總負荷達 169.7 TSS、總距離 69.33 km、做功超過 930 kJ、燃燒 1,888 kcal！這正是大鐵 226 賽道最具含金量的 Brick 轉換演練。課後請立即在黃金窗口補給 25g 優質蛋白質與足量碳水化合物，今晚務必加強滾筒筋膜放鬆並爭取 8 小時深度睡眠，迎接明日 (週日) EASY 跑步與長游調整！"

        elif ev_d_str == "2026-09-11" and t == "Swim":
            summary = "Swim: 甜 課表"
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>1:53.6 /100m</strong> (3.17 km/h ｜ 標準化速度 1:53.3 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:01:24 (61.4 分)</strong> ｜ 實游距離：<strong>3,250 m</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>131 bpm</strong> (最高 183 bpm ｜ 恢復區 17.9m, 耐力區 20.7m, 節奏區 17.9m)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均划頻：<strong style='color:#059669;'>28 spm</strong> (最高 58 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -3.13%</strong> (優異負脫鉤，水感穩定零漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>106.8 sTSS</strong> (IF 1.014 ｜ 計畫 109.4 sTSS ｜ 達成率 97.6%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>660 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 3/10 (輕鬆省力)</div>")
            advice_p1 = "清晨高效率完成 1 小時 01 分 (3,250m) 50m 長池「甜 課表」！在經歷週二晨跑 12.5km (83 rTSS)、週三長池甜甜長游 (105 sTSS) 與週四單車 TEMPO 3x18' 42.8km (83.4 TSS) 連續三天高強度刺激後，今日清晨再度無縫吃下 106.8 sTSS 長游課表，展現強大且穩定的抗疲勞有氧體能儲備！"
            advice_p2 = "全趟均心率 131 bpm，划水均速 1:53.6 /100m (標準化速度 1:53.3 /100m) 再度精準切中 Sub-11 完賽目標配速線 (1h12m / 3.8km / 1:53/100m)！有氧速度脫鉤率呈現優異的負脫鉤 (Spd:HR -3.13%)，顯示在 3,250m 連續長游與技術分解中，核心浮力、流線型 (Streamline) 與水下抓抱水效率始終維持在高水準，毫無下沉阻力或心率漂移現象。"
            advice_p3 = "課表包含 200m 熱身、多組 50m Drill 分解技術動作與長距離自由式巡航。在水中不僅扎實累積 106.8 點負荷，更有效利用長池水壓與浮力促進昨日單車 TEMPO 踩踏後的下肢乳酸代謝（高質量動態排酸）。課後請在黃金 30 分鐘窗口補足 25g 優質蛋白與高碳水，今晚務必充分伸展滾筒放鬆並確保 8 小時深層睡眠，為明日 (週六) 4 小時北海岸破百長騎 (132km) ＋ 60 分鐘轉換跑 (11km) 週末大日做好最萬全的準備！"

        elif ev_d_str == "2026-09-10" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 平均時速：<strong style='color:#0284C7;'>28.45 km/h</strong> (室內 Zwift ｜ TEMPO 3x18' 專項節奏間歇)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:30:19 (90.3 分)</strong> ｜ 時間完備度：<strong>100.4%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📏 實騎距離：<strong>42.84 km</strong></div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 標準化功率 (NP)：<strong style='color:#0284C7;'>153 W</strong> (均瓦 139W, 2.06 W/kg, 最大 176W, VI 1.10)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>137 bpm</strong> (最高 157 bpm ｜ 恢復區 26.2m, 耐力區 62.2m ｜ Z1-Z2 佔 97.7%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>84 rpm</strong> (最高 95 rpm ｜ Tempo 間歇段 82~85 rpm 穩定巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>+356 m</strong> / -257 m</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Pw:HR 4.81%</strong> (低於 5% 優秀標準，心肺抗疲勞超群)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>83.4 TSS</strong> (IF 0.746 ｜ 計畫 81.9 TSS ｜ 達成率 101.8%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>721 kcal</strong> (做功 755 kJ ｜ 效率因子 EF 1.12)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 4/10</div>")
            advice_p1 = "傍晚扎實完成 1 小時 30 分 (42.84 km) 室內單車 TEMPO 3x18' 專項節奏耐力課表！時間達成率 100.4%、TSS 達 83.4 (達成率 101.8%) 精準完美達標。在週二晨跑 12.5km (83 rTSS) 與週三 50m 長池甜甜長游 (105 sTSS) 後，今日無縫吃下 90 分鐘節奏間歇，展現強大且穩定的專項體能推進能力！"
            advice_p2 = "課表精準切分為 3 大組 18 分鐘節奏區間（每大組包含 3 組 6 分鐘 @ 169W 巡航 搭配 1 分鐘動態調整，大組間 5 分鐘低瓦排酸）：全趟 Zone 3 節奏區 (156W-186W) 扎實累積 56.9 分鐘！NP 達 153W (均瓦 139W, 2.06 W/kg, VI 僅 1.10 功率極度平穩)，均踏頻 84 rpm；均心率 137 bpm (最高僅 157 bpm，Zone 1-2 涵蓋率高達 97.7%)，Pw:HR 有氧脫鉤率僅 4.81%（遠低於 5% 門檻），展現出色的有氧引擎底層、抗心率漂移能力與對標 Sub-11 單車 (140W-145W) 之充沛超額儲備！"
            advice_p3 = "今日單車高質量收穫 83.4 TSS，全週三項累計時長達 4.6 小時、總負荷突破 308 TSS！課後請立即補足 25g 優質蛋白質、高碳水與電解質，並針對股四頭肌、臀大肌與下背進行滾筒筋膜放鬆。明日 (週五) 排定 90 分鐘長池甜甜泳課，利用長池水壓與浮力促進下肢肌肉深層動態排酸，為週末北海岸大日長騎與轉換跑做好最萬全的體能準備！"

        elif ev_d_str == "2026-09-09" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>1:53.0 /100m</strong> (3.19 km/h ｜ 標準化速度 1:52.6 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>0:59:07 (59.1 分)</strong> ｜ 實游距離：<strong>3,150 m</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>111 bpm</strong> (最高 184 bpm ｜ 恢復區 32.6m, 耐力區 18.3m ｜ 恢復與耐力佔 86%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均划頻：<strong style='color:#059669;'>27 spm</strong> (最高 34 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR 0.34%</strong> (極低脫鉤零漂移，心肺抗疲勞超群)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>104.9 sTSS</strong> (IF 1.021 ｜ 計畫 109.4 sTSS ｜ 達成率 95.9%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>632 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 3/10 (輕鬆省力)</div>")
            advice_p1 = "早晨高效率完成 59 分 07 秒 (3,150m) 50m 長池「甜 課表」！在昨日 12.48km 跑步間歇與專項衝刺 (83 rTSS) 深度刺激後，今日下水順利吃下 104.9 sTSS 高負荷訓練，以極具質量的巡航水準推進 Build 1-2（第一建構期 第二週）！"
            advice_p2 = "全趟均心率僅 111 bpm（低心率恢復區 32.6 分鐘、耐力區 18.3 分鐘，合計佔比高達 86%），均划頻 27 spm；有氧速度脫鉤率僅 0.34%（Spd:HR 近乎零漂移），顯示在 3,150m 長游中核心流線型 (Streamline) 與水下抓抱水技術維持極佳！平均配速 1:53.0 /100m (標準化速度 1:52.6 /100m) 完全切中 Sub-11 游泳完賽 1h12m (3.8km / 1:53/100m) 之黃金標竿配速線，在極低心肺負擔下繳出頂尖的游泳經濟性！"
            advice_p3 = "今日課表包含 200m 熱身、多組 50m Drill 分解技術練習，以及連續長距離自由式巡航。在水中不僅收穫 105 點負荷，更有效利用水壓與浮力促進昨日下肢跑步的乳酸代謝（高質量動態排酸）。課後請補足水分、電解質與 25g 優質蛋白。明日 (週四) 安排單車 TEMPO 3x18' (90 分鐘)，請今晚確保 8 小時深層睡眠，嚴格做好單車控瓦 (155W-165W) 迎戰準備！"

        elif ev_d_str == "2026-09-08" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:00 /km</strong> (NGP 5:36 /km ｜ 8.57 km/h)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>148 bpm</strong> (最高 187 bpm ｜ 恢復區 45.2m, 穩態區 31.5m)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>217 W</strong> (3.18 W/kg ｜ 最大 457 W ｜ 1小時均瓦 226 W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>129 spm</strong> (間歇衝刺段 182~187 spm ｜ 最高 214 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>261.9 ms</strong> (衝刺段 200~215 ms) ｜ 垂直振幅 7.46 cm ｜ 垂直比 8.0% (衝刺段 6~7%) ｜ 步幅 1.03 m</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Pw:HR -2.69% ｜ Spd:HR 0.07%</strong> (負脫鉤零漂移，心肺抗疲勞強大)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>83.0 rTSS</strong> (IF 0.714 ｜ 計畫 82.3 rTSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>868 kcal</strong> (做功 1,141 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 4/10 ｜ 破 5 項個人紀錄 (5 PRs)</div>")
            advice_p1 = "晨間高質量完成 1 小時 27 分 (12.48 km) 跑步課表！距離達成率 107.6% 超額完成，TSS 達 83.0 (達成率 100.8%)，精準扎實推進 Build 1-2（第一建構期 第二週）跑步專項耐力與間歇神經刺激！"
            advice_p2 = "全程均心率 148 bpm，在包含多組 400m 漸速與間歇衝刺（間歇段步頻 182~187 spm、功率達 370W~457W、觸地時間縮短至 200~215 ms、垂直比僅 6~7%）的刺激下，有氧功率脫鉤率仍呈現優異的負脫鉤 (Pw:HR -2.69%)，速度脫鉤率亦僅 0.07%，展現頂尖的心肺耐受度與體溫/心率零漂移的抗疲勞水準！"
            advice_p3 = "今日 83 rTSS 跑步順利收工，打破 5 項個人紀錄。課後請落實 30 分鐘黃金補充窗口（25g 優質蛋白＋50-75g 碳水化物與電解質水）。明日 (週三) 安排 90 分鐘甜甜長游課表，下水前做好小腿比目魚肌、阿基里斯腱與足底筋膜滾筒放鬆，充分利用長池浮力進行下肢動態排酸！"

        elif ev_d_str == "2026-09-06" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 平均時速：<strong style='color:#0284C7;'>26.28 km/h</strong> (戶外長騎 / Endurance 2.5)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>2:30:44 (150 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>107.1 TSS</strong> (IF 0.653 ｜ Zone 2 有氧巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>💧 補給執行：<strong>碳水 75~90g/h ｜ 水分 600~900ml/h ｜ 鈉 600~900mg/h</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong> ｜ RPE 3/10</div>")
            advice_p1 = "週日扎實完成 2 小時 30 分 (66.02 km) 戶外單車 Endurance 2.5 長距離有氧耐力課表！時間達成率 100.0% 精準達標。在昨日經歷 70.31km Threshold 12x3 閾值間歇與 90 分鐘轉換跑 (合計 197.5 TSS) 深度刺激後，今日穩健踩出 66km 有氧巡航，展現強大體能承載力與有氧底層！"
            advice_p2 = "平均時速 26.28 km/h，TSS 達 107.1 (IF 約 0.653)，全程精準鎖定在 Zone 2 有氧耐力區間，完全克制昨日間歇後的亢奮或肌肉殘留疲勞，不衝瓦、不爆心率；補給策略嚴格落實每小時 75-90g 碳水、600-900ml 水分與 600-900mg 鈉，完美演練大鐵 226 自行車 180km 腸胃吸收耐受度與能量補給鏈。"
            advice_p3 = "今日單車 (107.1 TSS) 結束後接續 3,450m 游泳，單日累積 69.47 km、201.0 TSS！本週單車累計達 185.75 km (達成率 101%)。騎後請及時補充水分與電解質，下水游泳兼具極佳的下肢主動動態排酸效益。"

        elif ev_d_str == "2026-09-06" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:04.5 /100m</strong> (2.88 km/h ｜ 3,450m 連續長游)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:11:37 (71.6 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>93.9 sTSS</strong> (IF 0.89)</div>")
            metrics_chips.append("<div class='metric-chip'>🌊 週游里程：<strong style='color:#0284C7;'>本週突破 10 公里大關 (10.05 km)</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>4/5 (良好)</strong> ｜ RPE 3/10</div>")
            advice_p1 = "完成 1 小時 11 分 (3,450m) 連續長游課表！單趟實游 3.45 km，累積 93.9 sTSS，完美銜接上午 66km 單車課表，為 Build 1-1 第一建構期週末畫下高水準句點。"
            advice_p2 = "均速穩定維持在 2:04.5 /100m (2.88 km/h)，在單車 2.5 小時踩踏疲勞後入水，仍能保持優異的核心流線型 (Streamline) 與水感延伸，有效利用水的浮力與水壓促進下肢血液回流，化解昨日 Threshold 單車與長跑、以及今日 66km 踩踏累積的下肢乳酸與肌肉張力。"
            advice_p3 = "本週累計完成 3 堂長游課表 (9/2 3.45km、9/4 3.15km、9/6 3.45km)，全週總游量正式突破 10 公里大關 (10.05 km / 3.4 小時，時間達成率 113.3%)！對標 Sub-11 游泳 1h12m (3.8km / 1:53/100m) 藍圖，水中肌耐力與划水經濟性極為厚實。課後請落實黃金蛋白質修復與伸展，今晚享受充足深層睡眠。"

        elif ev_d_str == "2026-09-05" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 平均時速：<strong style='color:#0284C7;'>27.23 km/h</strong> (室內 Zwift / Threshold 12x3 間歇)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 標準化功率 (NP)：<strong style='color:#0284C7;'>157 W</strong> (均瓦 140W, 2.05 W/kg, 最大 235W, VI 1.12)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>145 bpm</strong> (最高 181 bpm, 恢復區 11m, 耐力區 103m, 節奏區 34m, 閾值區 7m)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>86 rpm</strong> (最高 103 rpm)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>+715 m</strong> / -489 m</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>151.4 TSS</strong> (IF 0.768 ｜ 計畫 147.6 TSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>1,251 kcal</strong> (做功 1,310 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 4/10</div>")
            advice_p1 = "早晨扎實完成 2 小時 35 分 (70.31 km) 室內單車 Threshold 12x3 高強度閾值間歇課表！時間達成率 103.3%、TSS 達 151.4 (達成率 102.5%)，超水準吃下 Build 1-1 週最關鍵的單車閾值衝擊課表！"
            advice_p2 = "課表包含 3 大組間歇（每組含 3 次 95%~105% FTP 閾值強刺激，推升至 195W~219W 瓦數），組間搭配低瓦排酸；標準化功率達 NP 157W，均踏頻 86 rpm 穩定巡航；均心率 145 bpm，間歇高段推升至 170-181 bpm，展現極為強悍的心肺抗乳酸耐受力與踩踏經濟性。"
            advice_p3 = "騎乘結束後僅休 7 分鐘即刻換鞋出發執行 90 分鐘戶外跑步，展現鐵人賽事頂尖的下車轉換執行力。課後請落實下肢大肌群滾筒放鬆與電解質回補。"

        elif ev_d_str == "2026-09-05" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:40 /km</strong> (7.82 km/h ｜ 嚴守心率 150 以下)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>145 bpm</strong> (最高 163 bpm, 恢復區 48.4m, 耐力區 36.9m)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>205 W</strong> (最大 425 W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>158 spm</strong> (最高 181 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>298.7 ms</strong> ｜ 垂直振幅 7.52 cm ｜ 垂直比 9.0% ｜ 步幅 0.81 m</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>46.1 rTSS</strong> (IF 0.524 ｜ 計畫 60.4 rTSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>817 kcal</strong> (做功 1,106 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 3/10</div>")
            advice_p1 = "單車 70.31 km 高強度閾值間歇結束後僅隔 7 分鐘，立即無縫換鞋起跑，精準完成 1 小時 30 分 (11.74 km) 戶外長距離轉換跑！時間達成率 100.1%，完美模擬大鐵賽事後段在雙腿累積 151 TSS 深度疲勞下的轉換適應。"
            advice_p2 = "課表嚴格貫徹「15分熱身 / 60分鐘心率150以下 / 15分鐘緩和」的配速與心率紀律，均心率控制在 145 bpm（低心率恢復區間 48.4 分鐘、耐力區間 36.9 分鐘，合計佔比高達 94.7%），完全克制下車後的浮躁節奏；垂直振幅 7.5cm、垂直比 9.0% 展現穩固的核心支撐與落地動態平衡。"
            advice_p3 = "今日單車 (151.4 TSS) 加上跑步 (46.1 rTSS)，單日轉換累積總負荷達 197.5 TSS、總距離 82.05 km、燃燒 2,068 kcal！在 Build 1 週期中寫下極為亮眼的里程碑。課後黃金窗口請補足碳水化合物與優質蛋白質，今晚務必爭取 8 小時充足深層睡眠，明日 (週日) 依計畫進行有氧調整。"

        elif ev_d_str == "2026-09-02" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:02.5 /100m</strong> (最快衝刺 1:30 /100m ｜ 50m 長池)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>114 bpm</strong> (最高 159 bpm ｜ 恢復與耐力區間佔 90.8%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 划水頻率：<strong style='color:#059669;'>26 spm</strong> (最高 32 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Spd:HR -20.90%</strong> (極佳負脫鉤，心肺穩定無漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>97.8 sTSS</strong> (IF 0.942 ｜ 計畫 109.4 sTSS)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>755 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 4/10</div>")
            advice_p1 = "清晨扎實完成 1 小時 10 分 (3,450m) 甜甜泳課！在昨日完成跑步間歇 (12.04km) 與單車階梯間歇 (17.32km) 雙課表後，今日下水順利吃下 3.45 公里水感與專項耐力刺激，為 Build 1-1 週奠定充沛的水中體能儲備。"
            advice_p2 = "全趟均心率僅 114 bpm（低心率 Recovery & Endurance 區間佔比達 90.8%），划水均速達 2:02.5 /100m，划頻穩定維持 26 spm；有氧速度脫鉤率呈現極佳的負值 (-20.90% Spd:HR)，顯示在長達 3.45km 游程中，核心浮力與流線型 (Streamline) 保持極佳，即使在昨日雙課表疲勞下仍無任何下沉阻力或心率漂移！"
            advice_p3 = "今日甜甜課表游獲 97.8 sTSS，在水中有效促進了昨日下肢跑步與踩踏的乳酸代謝（動態排酸效果顯著）。課後請補充水分與優質蛋白質；明日 (週四) 安排單車 TEMPO 3x20 (85 分鐘) ＋ T2 轉換跑 (40 分鐘) 重要轉換主課，請今晚確保 8 小時充足深層睡眠，並利用滾筒放鬆肩背與臀大肌，做好單車控瓦與轉換跑步頻迎戰準備！"

        elif ev_d_str == "2026-09-01" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>8:13 /km</strong> (NGP 6:07 /km ｜ 衝刺組 3:57~4:09 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>147 bpm</strong> (最高 187 bpm, 恢復區 55m, 節奏/穩態 31m)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>183 W</strong> (2.68 W/kg, 最大 451W, 間歇組 369~398W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>113 spm</strong> (衝刺組 183~190 spm, 最高 200 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>278.4 ms</strong> (衝刺組 200~212 ms) ｜ 垂直振幅 7.34 cm ｜ 垂直比 9.0% (衝刺組 6.0~7.0%)</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Pw:HR -9.25% ｜ Spd:HR -6.87%</strong> (負脫鉤，心肺穩定無漂移)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>78.96 rTSS</strong> (IF 0.653)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>925 kcal</strong> (做功 1,088 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong> ｜ RPE 7/10</div>")
            advice_p1 = "晨間扎實完成 1 小時 39 分 (12.04 km) 跑步課表！距離達成率 97.1%、時間達成率 116.5%，順利為 Build 1-1（第一建構期）開啟高質量的專項耐力與間歇神經刺激。"
            advice_p2 = "主課表包含 6 組 400m 速度間歇（配速 3:57~4:09/km，平均功率 369W~398W，步頻 183~190 spm，垂直比低至 6.0~7.0% 展現極高動態經濟性）與接續的 TEMPO/Endurance 穩態巡航。均心率 147 bpm，脫鉤率呈現負值 (-9.25% Pw:HR / -6.87% Spd:HR)，顯示心肺適應力強，無心率漂移暴衝。"
            advice_p3 = "今日 79 rTSS 深度刺激後，請即刻補充 25g 優質蛋白與碳水化合物。明日 (週三) 安排 90 分鐘甜甜泳課與核心短課肌力，下水前注意足底筋膜、小腿阿基里斯腱與小腿比目魚肌滾筒放鬆，利用水中浮力加速下肢排酸。"

        elif ev_d_str == "2026-09-01" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 平均時速：<strong style='color:#0284C7;'>29.35 km/h</strong> (室內訓練台 / 3 組階梯間歇)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>137 W</strong> (2.01 W/kg ｜ 間歇段 171W / 184W / 204W)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>137 bpm</strong> (最高 168 bpm, 恢復區 12m, 耐力區 14m, 節奏區 10m)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>82 rpm</strong> (最高 86 rpm)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>34.22 TSS</strong> (IF 0.767)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>278 kcal</strong></div>")
            advice_p1 = "傍晚精準完成 35 分 25 秒 (17.32 km) 單車 TEMPO 8X3 訓練！在晨跑 12km 後同日執行雙課表，高效率激發有氧節奏與踩踏踩頻流暢度。"
            advice_p2 = "課表執行 3 組階梯推進間歇：每組依序推進 1m @ 171W (83% FTP) -> 3m @ 184W (90% FTP 甜蜜點) -> 1m @ 204W (100% FTP 閾值頂點)，組間搭配 3m @ 81W 充分排酸；均心率 137 bpm (最高 168 bpm)，平均踏頻穩定維持 82 rpm，功率階梯梯次分明、踩踏效率極佳。"
            advice_p3 = "今日晨跑 (79.0 rTSS) 加上傍晚單車 (34.2 TSS)，單日累積總負荷達 113.2 TSS！雙項耐力轉換刺激顯著。課後請落實足量補水、攝取優質蛋白質與碳水修復，明日 (週三) 為 90 分鐘甜甜泳課與核心短課肌力，利用水中浮力加速下肢乳酸代謝。"

        elif ev_d_str == "2026-08-30" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:02 /km</strong> (NGP 6:59 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#059669;'>131 bpm</strong> (最高 143 bpm, 控心率上限 140)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>227 W</strong> (3.32 W/kg, 最大 273W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>171 spm</strong> (最高 185 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>267.1 ms</strong> ｜ 垂直振幅 7.63 cm ｜ 垂直比 9.0%</div>")
            metrics_chips.append("<div class='metric-chip'>📉 有氧脫鉤率：<strong style='color:#059669;'>Pw:HR 3.12% ｜ Spd:HR 2.94%</strong> (&lt;5% 極佳穩定)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>45.6 rTSS</strong> (IF 0.57)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>709 kcal</strong> (做功 1,020 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 2/10</div>")
            advice_p1 = "晨間精準完成 75 分鐘 (10.67 km) EASY 75 有氧耐力打底跑，時間達成率 100.0%！在 Base 3-4 減量與恢復吸收週中，嚴格落實低心率有氧基礎奠定。"
            advice_p2 = "全程平均心率僅 131 bpm（嚴格壓制在 140 bpm 心率上限以下），均瓦 227W (3.32 W/kg)；平均步頻 171 spm，觸地時間 267 ms 與垂直比 9.0% 展現極佳的動態省力效益；脫鉤率 (Pw:HR 3.12% / Speed:HR 2.94%) 遠低於 5%，展現扎實的心肺基礎與抗疲勞能力。"
            advice_p3 = "跑後休息約 1 小時無縫銜接長池游泳訓練，兩項課表能量配置極佳。請注意下肢足底、小腿與阿基里斯腱伸展，維持肌肉彈性以迎接下一階段 Build 週期。"

        elif ev_d_str == "2026-08-30" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:18 /100m</strong> (50m 長池, 主課雙 800m 達 1:56~1:57)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>129 bpm</strong> (最高 161 bpm, Z1-Z2 佔 71%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 划手頻率：<strong style='color:#059669;'>23 spm</strong> (最高 25 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>65.5 sTSS</strong> (IF 0.83)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>618 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 2/10</div>")
            advice_p1 = "晨跑後接續完成 50m 長池游泳課表，實游達 2,950m (67 分鐘)，距離達成率 113.5% 超額達標！在減量恢復週圓滿收尾。"
            advice_p2 = "課表包含 200m 熱身、20 組 50m 技術 Drill 分解練習，以及 2 組 800m 長距離自由式主課表。主課第 1 組 800m 游出 1:56/100m (均心率 143 bpm)，第 2 組 800m 游出 1:57/100m (均心率 133 bpm)，配速極為均勻且後半段心率更顯從容，展現極佳水感與節奏掌控能力。"
            advice_p3 = "今日雙課表單日累積達 13.62 公里、2 小時 22 分、111.1 TSS。今日課表為 Base 3-4 (Recovery Phase) 畫下完美句點，全週累積游泳 9.40 km、單車 133.82 km、跑步 31.10 km，體能儲備與超補償吸收極為完整！課後請補足碳水與蛋白質，充分睡眠以迎接下週進入 Build 1 強化期。"

        elif ev_d_str == "2026-08-29" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 標準化功率 (NP)：<strong style='color:#0284C7;'>171 W</strong> (長騎 3.5, 均瓦 117W, 最大 613W)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>129 bpm</strong> (最高 181 bpm, Z1-Z2 佔 80.0%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>78 rpm</strong> (最高 115 rpm)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>+677 m</strong> / -695 m</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>243.5 TSS</strong> (IF 0.83)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>1,735 kcal</strong> (做功 1,436.3 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (良好)</strong> ｜ RPE 4/10</div>")
            advice_p1 = "順利完成 3 小時 49 分 (89.55 km) 長距離單車騎乘！時間達成率達 109.0%，在 Base 3-4 減量與恢復週期中扎實維持長距離耐力與節奏感儲備。"
            advice_p2 = "標準化功率達 NP 171W (均瓦 117W, IF 0.83)，均心率 129 bpm 穩健控制在低有氧區間（Z1-Z2 佔比高達 80%），在 677m 爬升地形中展現良好的心肺耐力與踩踏輸出效率。"
            advice_p3 = "騎乘結束後無縫銜接進行 40 分鐘 T2 轉換跑，充分發揮鐵人賽季關鍵的神經肌肉轉向適應。課後請落實下肢筋膜放鬆、補充電解質與高碳水營養。"

        elif ev_d_str == "2026-08-29" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 轉換配速：<strong style='color:#D97706;'>6:39 /km</strong> (9.00 km/h)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>158 bpm</strong> (最高 169 bpm, Z2 佔 85.3%)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>240 W</strong> (3.51 W/kg, 最大 477W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>170 spm</strong> (最高 183 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>269.5 ms</strong> ｜ 垂直振幅 7.88 cm ｜ 垂直比 9.0%</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>26.1 rTSS</strong> (IF 0.60)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>430 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳滿分)</strong> ｜ RPE 3/10</div>")
            advice_p1 = "單車 89.55 km 下車後無縫換鞋出發，精準執行 39 分 49 秒 (5.98 km) 轉換跑，時間達成率 99.6% 完美達標！下車雙腿轉向適應力極佳，體感回饋給出滿分 5/5。"
            advice_p2 = "平均配速 6:39 /km，均心率 158 bpm（85.3% 嚴格落在 Z2 耐力區間），平均功率 240W；平均步頻 170 spm，觸地時間 269.5 ms 與垂直比 9.0% 展現良好動態平衡，有效降低關節衝擊。"
            advice_p3 = "兩項合計單日累積近 96 公里、4 小時 29 分、269.6 TSS 扎實刺激。課後 30 分鐘內請補足碳水化合物與優質蛋白質，配合全身伸展與滾筒放鬆，為明日打底訓練做好充沛準備。"

        elif ev_d_str == "2026-08-27" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 標準化功率 (NP)：<strong style='color:#0284C7;'>148 W</strong> (TEMPO 56, 均瓦 143W)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>148 bpm</strong> (最高 165 bpm, Z2-Z3 佔 91.8%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>84 rpm</strong> (最高 94 rpm)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>65.0 TSS</strong> (IF 0.72, VI 1.03)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>616 kcal</strong> (做功 645.7 kJ)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>4/5 (良好)</strong></div>")
            advice_p1 = "順利完成 75 分鐘單車 TEMPO 56 主課！時間達成率 100.2%、TSS 達成率 102.0% 精準達標。在 Base 3-4 減量與恢復吸收週中，精準執行 3 段漸進配瓦 (70% ➔ 80% ➔ 75% FTP) 完成高質量有氧引擎刺激。"
            advice_p2 = "全程變異係數 VI 僅 1.03，踏頻穩定鎖定在 84 rpm 高效率迴轉；NP 148W 均勻輸出，心率主要分布在 Zone 2 與 Zone 3 (合計佔比超過 91%)，有氧動力鏈輸出極為扎實。"
            advice_p3 = "主段 1 (144W, 142bpm)、主段 2 (164W, 156bpm)、主段 3 (155W, 159bpm) 展現良好階梯適應力。課後請落實下肢伸展與滾筒放鬆，補充蛋白質與水分，為明日游泳與週末長課奠定最佳體能狀態。"

        elif ev_d_str == "2026-08-26" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>6:34 /km</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>145 bpm</strong> (Zone 2 有氧耐力)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>174 spm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>52.4 rTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>680 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>4/5 (良好)</strong></div>")
            advice_p1 = "原定 60 分鐘 Z2 有氧跑 (8.4 km)，實際執行 64 分鐘 9.79 km，時間達成率 107%、距離達成率 116.5%，扎實超額完成。"
            advice_p2 = "平均配速 6:34 /km，全程均心率穩健維持在 145 bpm (Zone 2 有氧耐力區間)，步頻穩定在 174 spm 高效率轉速，能量代謝與粒線體刺激效果優異。"
            advice_p3 = "在減量吸收週中維持良好體能巡航，跑後配合足底與阿基里斯腱伸展，維持肌肉彈性。"

        elif ev_d_str == "2026-08-25" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:06 /100m</strong> (2.85 km/h)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>136 bpm</strong> (Zone 2 低心率巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>78.5 sTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>620 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>4/5 (良好)</strong></div>")
            advice_p1 = "順利吃下 71 分鐘 3,400m 甜甜泳課！均速 2:06 /100m，在 Base 3-4 減量調整週中展現出色的水中流線型與划水延伸感。"
            advice_p2 = "心率維持在 136 bpm 扎實有氧區間，長距離游程中身體浮力與核心穩定保持良好。"
            advice_p3 = "對標 Sub-11 游泳目標 (1h12m / 1:53/100m)，甜甜課表之有氧耐力打底持續強化上半身肌耐力與水感。"

        elif ev_d_str == "2026-08-20" and t == "Bike":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 標準化功率 (NP)：<strong style='color:#0284C7;'>162 W</strong> (TEMPO 155-165W)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>142 bpm</strong> (最高 158 bpm, Z2-Z3 佔 94%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong style='color:#059669;'>86 rpm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>78.5 TSS</strong> (IF 0.79)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>820 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "順利吃下 85 分鐘單車 TEMPO 3x15 主課！時間達成率 100% 精準達標。在 Base 3-3 調整週中精準執行 3 組 15 分鐘節奏瓦數，有效維持有氧引擎的抗乳酸耐受力，同時未累積過度神經疲勞。"
            advice_p2 = "平均時速 24.78 km/h，踏頻穩定維持在 86 rpm 高效率轉速；NP 162W 精準落在 79% FTP 目標線，心率穩定巡航在 142 bpm (Zone 2-3)，完全無心率漂移暴衝現象，左右踩踏平衡良好。"
            advice_p3 = "下車前落實降瓦冷卻 (125W-133W)，無縫切換至 T2 轉換跑，充分模擬鐵人賽道下車時的神經傳導與雙腿重力適應。對標 Sub-11 單車 (5h30m / 140-145W)，此 TEMPO 強度能確保在賽道逆風與緩坡時擁有充沛的超車與抗風瓦數儲備。"

        elif ev_d_str == "2026-08-20" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 轉換配速：<strong style='color:#D97706;'>7:51 /km</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>145 bpm</strong> (Zone 2 有氧排酸)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 步頻：<strong style='color:#059669;'>176 spm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>268 ms</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📐 垂直比：<strong style='color:#9333EA;'>8.4%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>16.2 rTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "單車 TEMPO 85 分鐘下車後無縫換鞋出發，實際執行 28 分鐘 (3.66 km)，超越原定 20 分鐘 (3.0 km) 計畫，時間達成率 140%、距離達成率 122%。神經肌肉轉換順暢，下車雙腿重力適應極快。"
            advice_p2 = "配速 7:51 /km 採取完全放鬆的低心率排酸巡航，均心率 145 bpm 穩健落在 Zone 2；步頻保持在 176 spm 高步頻小步幅，垂直比 8.4% (<9% 優秀)，有效吸收地面衝擊力並保護膝踝關節。"
            advice_p3 = "單車接轉換跑是鐵人三項避免全馬後半程「雙腿發木抽筋」的最關鍵訓練。跑後 30 分鐘內請補給 25g 優質蛋白質與 50g 碳水化合物，配合滾筒放鬆小腿腓腸肌、比目魚肌與股四頭肌。"

        elif ev_d_str == "2026-08-19" and t == "Swim":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 划水均速：<strong style='color:#0891B2;'>2:02 /100m</strong> (2.95 km/h)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>136 bpm</strong> (Zone 2 低心率巡航)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 划水頻率：<strong style='color:#059669;'>26 spm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>76.5 sTSS</strong> (IF 0.88)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>590 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "用時 63 分鐘扎實吃下 3,150m (3.15 km) 甜甜主課，以 2:02/100m 高效率均速完成，在 Base 3-3 調整週中展現優秀的水中續航力與課表高完備度。"
            advice_p2 = "划頻 26 spm 展現良好的水感延伸與划幅 (DPS)，心率維持在 136 bpm 扎實有氧區間；有氧解離率極低，長距離游程中身體流線型與核心浮力保持良好，無下沉阻力。"
            advice_p3 = "對標 Sub-11 游泳藍圖 (1h12m / 1:53/100m)，甜甜課表之節奏間歇能持續優化 CSS 臨界水速。游後加強肩胛與闊背肌伸展，補充電解質水。"

        elif ev_d_str == "2026-08-18" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>6:06 /km</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>148 bpm</strong> (Zone 2 有氧耐力)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>172 spm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>48.2 rTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>🔥 消耗熱量：<strong>645 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>4/5 (良好)</strong></div>")
            advice_p1 = "原定 90 分鐘 Z2 耐力跑，實際執行 57 分鐘 9.45 km（均速 6:06 /km，達成率 63% 時間 / 81.5% 距離）。在歷經 W33 大量週後之 Base 3-3 調整週，主動於 9.45km 適度收操是極具教練水準的防傷與疲勞管理決策。"
            advice_p2 = "均速 6:06 /km 緊貼 Sub-11 全馬目標區間 (5:41/km)，心率 148 bpm 妥善控制在有氧 Zone 2；步頻 172 spm 保持穩定推進，既達到有氧粒線體刺激，又成功防範下肢深層累積疲勞。"
            advice_p3 = "調整週以「體能吸收與神經超補償」為核心，切勿因體感尚可而盲目拼滿時間。課後加強小腿阿基里斯腱與足底筋膜滾筒放鬆。"

        elif ev_d_str == "2026-08-17" and t == "Bike":
            metrics_chips.append("<div class='metric-chip'>⚡ 平均時速：<strong>11.25 km/h</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>98 bpm</strong> (Zone 1 排酸動態恢復)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>8.5 hrTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "在週一休息日進行 33 分鐘極低強度動態排酸騎 (6.24 km)，作為週末超大訓練日（8/15-8/16 破百長騎與雙長課）後的恢復潤滑。"
            advice_p2 = "均心率僅 98 bpm，極低負荷促進微血管血液循環與乳酸代謝，完全無額外肌肉組織撕裂負擔。"
            advice_p3 = "維持輕齒比與高迴轉，騎後配合全身筋膜滾筒與優質蛋白質攝取，為週二跑步重啟體能。"

        elif ev_d_str == "2026-08-16" and t == "Run":
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>2:04:32 (124.5 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:06 /km</strong> (等效 6:35 /km)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>149 bpm</strong> (最高 172 bpm, Z1-Z2 佔 99.9%)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>226 W</strong> (最高 380 W)</div>")
            metrics_chips.append("<div class='metric-chip'>👣 平均步頻：<strong style='color:#059669;'>155 spm</strong> (下坡 176-184 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>+327 m</strong> / -279 m</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>86.4 rTSS</strong> (IF 0.61)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 熱量：<strong>1,201 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (滿分)</strong></div>")
            advice_p1 = "今日完成 17.52 km 長跑，總爬升達 +327m。前段平路河濱（Lap 1~8）配速由 6:42/km 順暢提速至 5:26/km（功率 240~287W），熱身與巡航節奏非常優秀。"
            advice_p2 = "上坡路段（8~13km）坡度達 4%~8.5%，心率妥善控制在 131~163 bpm，不盲目衝瓦；並於明德宮適時補水後折返，是極具經驗的防熱衰與補給決策。下坡段（13~17km）迅速拉高步頻至 176~184 spm，平穩收尾。"
            advice_p3 = "對標 Sub-11 全馬 4 小時 (5:41/km)，本次長跑在包含 300+ 公尺爬升下全有氧區間（Z1-Z2 佔 99.9%）完成，奠定極佳的下肢抗疲勞肌耐力。"

        elif ev_d_str == "2026-08-16" and t == "Swim":
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:25:35 (85.6 分, 游動 1:07:18)</strong></div>")
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 均速配速：<strong style='color:#0891B2;'>2:05 /100m</strong> (主課巡航 1:56~1:58 /100m)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>134 bpm</strong> (最高 163 bpm, Z1-Z2 佔 65%, Z3 佔 34%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 划水頻率：<strong style='color:#059669;'>25 spm</strong> (最高 28 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>110.4 sTSS</strong> (IF 0.92)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 熱量：<strong>733 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>3/5 (扎實)</strong></div>")
            advice_p1 = "完成 4,100m 高量游泳課表！包含 800m 扎實技術分解練習 (Drill) 與兩組 1,600m（合計 3,200m）主項巡航。第一組 1,600m 耗時 31分11秒（均速 1'56\" /100m，心率 140 bpm），第二組 1,600m 耗時 31分41秒（均速 1'58\" /100m，心率 142 bpm），兩大段配速與划頻（25 spm）展現極致一致性！"
            advice_p2 = "1,600m 連續長游在 140 bpm 低心率下輕鬆維持破 2 分台（1'56\"~1'58\"/100m），證明 3.8km 全程可在低於乳酸閾值的極省力狀態游在 1:12-1:15 區間出水，完美保護後續單車與全馬體力。"
            advice_p3 = "上午跑、游雙課表合計 196.8 TSS，全週累積游泳 10.7km、單車 188.4km、跑步 37.2km，整體負荷圓滿達標。建議晚間補足碳水與優質蛋白質，針對小腿與肩背進行滾筒放鬆，準備迎接週一的恢復日。"

        elif ev_d_str == "2026-08-15" and t == "Bike":
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>4:36:23 (276 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(56,189,248,0.4);'>🚴 標準化功率 (NP)：<strong style='color:#0284C7;'>172 W</strong> (均瓦 134W, 最大 545W)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>148 bpm</strong> (最高 182 bpm)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 平均踏頻：<strong>80 rpm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>⚖️ 左右踩踏平衡：<strong style='color:#059669;'>50.5% / 49.5%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong>857 m</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>320.1 TSS</strong> (IF 0.84, VI 1.28)</div>")
            metrics_chips.append("<div class='metric-chip'>🩺 有氧解離 (Pw:HR)：<strong style='color:#D97706;'>21.39%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>🔥 熱量：<strong>2,526 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感：<strong>3/5</strong></div>")
            advice_p1 = "扎實完成 127.37 km 破百長騎！左右踩踏發力 50.5% / 49.5% 極為平衡，座艙設定與核心穩定度表現優異。"
            advice_p2 = "今日標準化功率 172W (IF 0.84，目標 0.70-0.75) 偏向 Tempo 競賽強度，造成後半程心率漂移 (Pw:HR) 達 21.39%。備賽 LSD 建議刻意將前 3 小時 NP 壓制在 145W-155W (68-75% FTP) 區間，避免過早耗盡肝醣，為後續轉換跑保留體力。"
            advice_p3 = "下車前最後 10–15km 請恪守降瓦至 123W-133W 並維持 85-90 rpm，有效降低心率與乳酸堆積。"

        elif ev_d_str == "2026-08-15" and t == "Run":
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>30:00 (30 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 平均配速：<strong style='color:#D97706;'>7:01 /km</strong></div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>161 bpm</strong> (最高 178 bpm)</div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>231 W</strong></div>")
            metrics_chips.append("<div class='metric-chip'>👣 步頻：<strong style='color:#059669;'>167 spm</strong> (前段 175 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>273.5 ms</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📐 垂直比：<strong style='color:#9333EA;'>9.0%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>17.7 rTSS</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "上午單車承受 320 TSS 高負荷且正午升溫，開跑心率即進入 160+ bpm。主動於 30 分鐘適度收操是極具水準的自我保護決策，既達到了神經肌肉轉換適應，又成功防範了中暑、深度力竭與拉傷風險！"
            advice_p2 = "前 3 公里步頻維持在 174-175 spm、垂直比 9.0%，動力傳遞效率優異。後續 90 分鐘轉換跑時，請專注於前 5 公里維持 175-180 spm 小步幅，平穩將心率巡航在 155-165 bpm。"
            advice_p3 = "今日總消耗高達 2,855 kcal，請持續補充電解質與每公斤 1.5-2.0g 優質蛋白質，明日建議完全休息或輕鬆排酸游。"

        elif ev_d_str == "2026-08-14" and t == "Swim":
            metrics_chips.append("<div class='metric-chip'>⏱️ 實際時間：<strong>1:08:46 (68.8 分)</strong></div>")
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(34,211,238,0.4);'>🏊 均速配速：<strong style='color:#0891B2;'>2:05 /100m</strong> (最快 1:45 /100m)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>140 bpm</strong> (最高 181 bpm, Z2-Z3 佔 63%)</div>")
            metrics_chips.append("<div class='metric-chip'>🔄 划水頻率：<strong style='color:#059669;'>27 spm</strong> (最高 30 spm)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>89.2 sTSS</strong> (IF 0.92)</div>")
            metrics_chips.append("<div class='metric-chip'>🔥 熱量：<strong>772 kcal</strong></div>")
            metrics_chips.append("<div class='metric-chip'>🩺 有氧解離 (Pa:HR)：<strong>4.12%</strong></div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感自覺：<strong style='color:#059669;'>5/5 (極佳)</strong></div>")
            advice_p1 = "順利吃下 3,300m 甜甜主課表（1小時08分）！划頻穩定維持在 27 spm，有氧解離率僅 4.12%（<5% 優秀標準），顯示在長距離游程中身體流線型與核心浮力維持得非常好，無明顯下沉或阻力增加現象。"
            advice_p2 = "今日主課混合了分解動作 (Drill) 與定速游，均速 2:05/100m，高峰衝刺游出 1:45/100m。進入賽前 Build/Peak 週期時，可逐步增加 100m/200m 巡航配速游比重，目標鎖定在 1:48–1:53/100m 節奏。"
            advice_p3 = "週五游完 3.3km 後隔日即順利銜接週六 127km 長騎與轉換跑，展現非常充沛的體能庫存。"

        elif ev_d_str == "2026-08-13" and t == "Bike":
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong style='color:#E11D48;'>105 bpm</strong> (Zone 1-2 佔 97.2%)</div>")
            metrics_chips.append("<div class='metric-chip'>⛰️ 總爬升：<strong style='color:#0284C7;'>1,135 m</strong> (最高海拔 811m)</div>")
            metrics_chips.append("<div class='metric-chip'>📊 訓練壓力：<strong>108.4 hrTSS</strong> (IF 0.54)</div>")
            metrics_chips.append("<div class='metric-chip'>😊 體感：<strong>5/5 (滿分)</strong></div>")
            advice_p1 = "在高達 1,135m 總爬升的山路陡坡騎乘中，平均心率控制在極低穩定的 105 bpm (Zone 1-2 涵蓋率達 97.2%)！展現高超的脂肪氧化能力與有氧耐力底子。"
            advice_p2 = "第 11-12 圈長陡坡出現瞬間心率 187 bpm。比賽日 (平路/微起伏賽道) 請恪守「陡坡降齒比、守住 174W (85% FTP) 上限」紀律，防止心率暴衝耗盡糖原。"
            advice_p3 = "下車前 10–15km 主動降瓦至 123W-133W 冷卻有氧，每小時補給 60-90g 碳水與 600-900ml 電解質。"

        elif ev_d_str == "2026-08-13" and t == "Run":
            metrics_chips.append("<div class='metric-chip' style='border-color:rgba(245,158,11,0.4);'>👟 均配速：<strong style='color:#D97706;'>5:39 /km</strong> (Sub-11 標竿 5:41)</div>")
            metrics_chips.append("<div class='metric-chip'>💓 均心率：<strong>167 bpm</strong></div>")
            metrics_chips.append("<div class='metric-chip'>⚡ 平均功率：<strong>275 W</strong></div>")
            metrics_chips.append("<div class='metric-chip'>👣 步頻：<strong style='color:#059669;'>170 spm</strong> (最高 184)</div>")
            metrics_chips.append("<div class='metric-chip'>⏱️ 觸地時間：<strong style='color:#0284C7;'>262 ms</strong></div>")
            metrics_chips.append("<div class='metric-chip'>📐 垂直比：<strong style='color:#9333EA;'>8.0%</strong> (極佳推進效率)</div>")
            advice_p1 = "單車 60.99km 下車後直接跑出 5:39/km 平均配速，精準擊中 Sub-11 全馬 4 小時完賽 (5:41/km) 目標線！分段配速 5:31 -> 5:18 -> 5:04/km 穩健漸進。"
            advice_p2 = "觸地時間僅 262 ms，垂直比 8.0% (<10% 最佳推進率)，證明單車有氧控心率得當，下車雙腿完全無麻痺僵硬感。"
            advice_p3 = "長距離轉換跑時請注意前 5 公里穩在 5:40-5:45/km，心率巡航在 155-165 bpm，為後續保留彈性。"

        else:
            # Smart Dynamic Triathlon Coach Evaluation Engine
            if t == "Bike":
                advice_p1 = f"實際完成 {ad:.2f} km (時間 {at/60.0:.2f} 小時)，課表執行節奏穩定。在有氧巡航中維持了良好發力基礎。"
                advice_p2 = "對標 FTP 205W 體系：基礎 LSD 巡航請嚴格守在 140W-150W (68-75% FTP)，爬坡上限防線 174W (85% FTP)，防止心率漂移與糖原過早耗損。"
                advice_p3 = "下車前最後 10–15 公里務必降瓦至 123W-133W 冷卻有氧，踏頻拉高至 85-90 rpm；騎乘中每小時補給 60-90g 碳水化合物與 600-900ml 電解質水。"
            elif t == "Run":
                pace_txt = f"平均配速 {pace}" if pace else f"完成 {ad:.2f} km"
                advice_p1 = f"跑步課表順利完成，{pace_txt} (耗時 {at:.0f} 分鐘)。著重步頻節奏與下肢落地剛性。"
                advice_p2 = "對標 Sub-11 全馬 4 小時 (5:41/km) 藍圖：巡航請維持步頻 175–180 spm，垂直比 <9%，觸地時間 <270ms，以最高效能減少關節衝擊。"
                advice_p3 = "跑後 30 分鐘黃金修復期，請即刻攝取 25g 優質蛋白質與足量碳水化合物，配合滾筒深度放鬆小腿腓腸肌與足底筋膜。"
            elif t == "Swim":
                advice_p1 = f"游泳訓練扎實完成 {ad:.2f} km (時間 {at:.0f} 分鐘)，水感與划幅保持良好。"
                advice_p2 = "對標 Sub-11 游泳標竿 (1h12m / 1:53/100m)：長距離持續游保持放鬆 Zone 1-2 低心率，強化核心流線型 (Streamline) 與高肘抱水抓水深度。"
                advice_p3 = "游後注意肩關節與闊背肌伸展放鬆，出水前練習抬頭定位 (Sighting) 節奏，將最佳腿力留給後續單車與全馬。"
            elif t == "Strength":
                advice_p1 = f"肌力訓練完成 (時間 {at:.0f} 分鐘)，強化下肢單側支撐與核心抗旋轉抗屈曲能力。"
                advice_p2 = "重點著重在臀推、單腳硬舉、登階與離心提踵動作品質，動作品質大於重量，保留 2–3 下 RIR 餘裕避免神經力竭。"
                advice_p3 = "肌力課表為自行車 140W-145W 巡航與路跑著地衝擊提供最強固的骨盆與關節底座。"
            else:
                advice_p1 = f"課表執行順利完成 (時間 {at:.0f} 分鐘)。"
                advice_p2 = "維持穩定心率與良好動作經濟性。"
                advice_p3 = "課後補充電解質與營養，確保充足睡眠以利身體超補償吸收。"
            
        metrics_chips_html = "".join(metrics_chips)
            
        card = f"""
        <div class="daily-workout-card" style="border-left-color: {color};">
            <div class="dw-header">
                <div class="dw-title">
                    <span class="dw-icon">{icon}</span>
                    <span style="color: {color}; font-weight:800;">{date_disp}</span>
                    <span>{summary}</span>
                </div>
                <div class="dw-badges">
                    {grade_chip}
                    {status_chip}
                </div>
            </div>

            <!-- COMPLETENESS VISUAL BARS -->
            <div class="dw-completeness-box">
                <div class="comp-row">
                    <div class="comp-label-wrap">
                        <span class="comp-label">⏱️ 時間完備度</span>
                        <span class="comp-val">{time_comp_str}</span>
                    </div>
                    <div class="progress-track">
                        <div class="progress-bar" style="width: {bar_time_w}%; background: {bar_time_color};"></div>
                    </div>
                </div>
                {dist_comp_html}
            </div>

            <!-- METRICS CHIPS -->
            <div class="dw-metrics-grid">
                {metrics_chips_html}
            </div>
        </div>
        """
        cards_html.append(card)
        
    return "\n".join(cards_html)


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
    estimator divides the 28-day total by 27/7 = 3.857 weeks, which
    inflates the means).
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
        prior_monday = date.fromisocalendar(review["year"], prior_weeks[0], 1)
        prior_sunday = date.fromisocalendar(review["year"], prior_weeks[-1], 7)
        for code in ("Swim", "Bike", "Run"):
            total_km = 0.0
            for ev in cache.values():
                if ev.get("type") != code:
                    continue
                try:
                    ev_date = date.fromisoformat(ev.get("date", ""))
                except (ValueError, TypeError):
                    continue
                if prior_monday <= ev_date <= prior_sunday and ev_date <= as_of:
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
        "12/10 單車尚未同步進快取（快取最後同步 "
        + escape(ov.get("cache_last_sync", "")) +
        "），時間／距離欄僅含快取已同步場次，TSS 欄含該筆實測。"
        if ov["tss_total"] is not None and ov.get("is_partial")
        else "TSS 僅列入實測中介檔有紀錄的場次；無紀錄的週顯示 —。")
    source_note = (
        "資料來源：時間／距離為 TrainingPeaks 行事曆快取（最後同步 "
        + escape(ov.get("cache_last_sync", "")) + "）；TSS 為 "
        + escape(ov.get("tss_source", "")) + "；"
        "近四週時數平均沿用 training_review 的 previous_four_mean_hours，"
        "距離均量為快取實算之前四週完整週均值（與 previous_four_mean_hours 同一週集合）。"
        "身體警訊與體能快照皆來自 2026-12-10 的分析快照，僅列於當週並標註日期。")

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


def generate_52_week_dashboard():
    today = date.today()
    current_year = today.year
    current_week_num = today.isocalendar().week

    cache = load_cache()
    measured = load_measured()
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
    for w in range(1, 53):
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
        exec_rate = (actual_time / planned_time * 100) if planned_time > 0 else 0.0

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
            else:
                phase = "Off-Season / Maintenance"

        # Read reports content if available
        art_md_file = WEEKLY_DIR / f"2026-W{w:02d}_當週鐵人新知與文章整理_中文版.md"
        if art_md_file.exists():
            art_html = parse_articles_md_to_body_html(art_md_file.read_text(encoding="utf-8"))
        else:
            art_html = "<p style='color:var(--text-muted);'>該週尚未產生鐵人新知報告</p>"

        # Read Strength Plan content if available
        str_md_file1 = WEEKLY_DIR / f"2026-W{w:02d}_第{w:02d}週肌力訓練計畫.md"
        str_md_file2 = WEEKLY_DIR / f"2026-W{w:02d}_當週肌力訓練計畫.md"
        if str_md_file1.exists():
            str_html = simple_md_to_html(str_md_file1.read_text(encoding="utf-8"))
        elif str_md_file2.exists():
            str_html = simple_md_to_html(str_md_file2.read_text(encoding="utf-8"))
        else:
            str_html = "<p style='color:var(--text-muted);'>該週尚未產生肌力訓練計畫與課表報告</p>"

        # Target execution review report for current week: '上週' for week w should be prev_w (w - 1)
        prev_w = w - 1 if w > 1 else 1
        prev_rev_file = WEEKLY_DIR / f"2026-W{prev_w:02d}_當週執行率回顧報告.md"
        curr_rev_file = WEEKLY_DIR / f"2026-W{w:02d}_當週執行率回顧報告.md"
        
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
        daily_feedback_html = build_daily_feedback_cards(events)
        coach_insights_box_html = build_weekly_coach_html(weekly_reviews[w], phase)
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
            "exec_rate": round(exec_rate, 1),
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
            "docx_strength": f"2026-W{w:02d}_第{w}週肌力訓練計畫.docx",
            "docx_articles": f"2026-W{w:02d}_當週鐵人新知與文章整理_中文版.docx",
            "docx_review": f"2026-W{w:02d}_當週執行率回顧報告.docx"
        }

    weeks_json_str = json.dumps(weeks_data, ensure_ascii=False)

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
        .art-meta {{ font-size: 0.8rem; color: var(--text-muted); margin-bottom: 10px; line-height: 1.5; }}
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

        /* DAILY WORKOUT ACCOMPLISHMENTS & COACH GRADE ADVICE */
        .daily-workout-card {{
            background: linear-gradient(135deg, rgba(241, 245, 249, 0.7), rgba(226, 232, 240, 0.85));
            border: 1px solid var(--border-color);
            border-left: 5px solid var(--accent-blue);
            border-radius: 12px;
            padding: 16px 20px;
            margin-bottom: 18px;
            box-shadow: 0 4px 20px rgba(15, 23, 42, 0.10);
            transition: all 0.2s ease;
        }}
        .daily-workout-card:hover {{
            border-color: rgba(56, 189, 248, 0.5);
            transform: translateY(-2px);
            box-shadow: 0 8px 26px rgba(15, 23, 42, 0.12);
        }}
        .dw-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 12px;
        }}
        .dw-title {{
            font-weight: 800;
            font-size: 1.05rem;
            color: #0F172A;
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .dw-icon {{ font-size: 1.2rem; }}
        .dw-badges {{
            display: flex;
            gap: 8px;
            align-items: center;
            flex-wrap: wrap;
        }}
        .badge-grade {{
            font-size: 0.78rem;
            padding: 3px 10px;
            border-radius: 20px;
            font-weight: 800;
            letter-spacing: 0.5px;
        }}
        .badge-grade-aplus {{ background: rgba(16, 185, 129, 0.2); color: #059669; border: 1px solid #059669; }}
        .badge-grade-a {{ background: rgba(56, 189, 248, 0.2); color: #0284C7; border: 1px solid #0284C7; }}
        .badge-grade-bplus {{ background: rgba(245, 158, 11, 0.2); color: #B45309; border: 1px solid #D97706; }}
        .badge-grade-b {{ background: rgba(245, 158, 11, 0.15); color: #B45309; border: 1px solid rgba(245, 158, 11, 0.4); }}
        .badge-grade-c {{ background: rgba(239, 68, 68, 0.2); color: #DC2626; border: 1px solid #DC2626; }}

        .badge-status-chip {{
            font-size: 0.78rem;
            padding: 3px 10px;
            border-radius: 6px;
            font-weight: 700;
        }}
        .chip-achieved {{ background: rgba(16, 185, 129, 0.15); color: #059669; border: 1px solid rgba(16, 185, 129, 0.4); }}
        .chip-extended {{ background: rgba(56, 189, 248, 0.18); color: #0284C7; border: 1px solid rgba(56, 189, 248, 0.4); }}
        .chip-partial {{ background: rgba(245, 158, 11, 0.15); color: #B45309; border: 1px solid rgba(245, 158, 11, 0.4); }}
        .chip-under {{ background: rgba(239, 68, 68, 0.15); color: #DC2626; border: 1px solid rgba(239, 68, 68, 0.4); }}
        .chip-recovery {{ background: rgba(168, 85, 247, 0.15); color: #9333EA; border: 1px solid rgba(168, 85, 247, 0.4); }}

        .dw-completeness-box {{
            background: rgba(226, 232, 240, 0.6);
            border: 1px solid rgba(15, 23, 42, 0.08);
            border-radius: 8px;
            padding: 10px 14px;
            margin-bottom: 12px;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}
        .comp-row {{
            display: flex;
            flex-direction: column;
            gap: 4px;
        }}
        .comp-label-wrap {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.82rem;
        }}
        .comp-label {{ color: var(--text-muted); font-weight: 600; }}
        .comp-val {{ color: #0F172A; font-weight: 700; }}
        .progress-track {{
            width: 100%;
            height: 7px;
            background: rgba(226, 232, 240, 0.6);
            border-radius: 4px;
            overflow: hidden;
        }}
        .progress-bar {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.4s ease;
        }}

        .dw-metrics-grid {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 0;
        }}
        .metric-chip {{
            background: rgba(226, 232, 240, 0.5);
            border: 1px solid rgba(15, 23, 42, 0.08);
            padding: 5px 10px;
            border-radius: 6px;
            font-size: 0.82rem;
            color: #475569;
            display: flex;
            align-items: center;
            gap: 4px;
        }}
        .metric-chip strong {{ color: #0F172A; }}

        .dw-coach-advice-box {{
            background: rgba(226, 232, 240, 0.75);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 10px;
            padding: 14px 16px;
            display: flex;
            flex-direction: column;
            gap: 10px;
        }}
        .coach-advice-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px;
            border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            padding-bottom: 6px;
            font-size: 0.88rem;
            font-weight: 700;
            color: #0284C7;
        }}
        .coach-tag {{
            font-size: 0.74rem;
            background: rgba(56, 189, 248, 0.15);
            color: #0284C7;
            border: 1px solid rgba(56, 189, 248, 0.3);
            padding: 2px 8px;
            border-radius: 4px;
            font-weight: 600;
        }}
        .coach-advice-body {{
            display: flex;
            flex-direction: column;
            gap: 8px;
            font-size: 0.86rem;
            color: #334155;
            line-height: 1.65;
        }}
        .coach-section {{
            background: rgba(241, 245, 249, 0.4);
            padding: 10px 12px;
            border-radius: 6px;
            border-left: 3px solid rgba(56, 189, 248, 0.5);
        }}
        .coach-sub-title {{
            font-weight: 700;
            font-size: 0.86rem;
            margin-bottom: 4px;
        }}
        .coach-sub-title-1 {{ color: #059669; }}
        .coach-sub-title-2 {{ color: #B45309; }}
        .coach-sub-title-3 {{ color: #0284C7; }}
        .coach-sub-content {{
            color: #475569;
            font-size: 0.85rem;
            line-height: 1.6;
        }}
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
                                <div style="font-weight: 700; color: #0891B2; margin-bottom: 6px;">🏊‍♂️ 游泳項目 (Sub-11 標竿：1h05m – 1h10m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-cyan);">${{est.rolling_4w_avg_swim_km}} km/週</strong> (達標率 100%，標竿 7.0–9.0km/週)<br>
                                    • 配速目標：維持 1:42 – 1:50 / 100m 定速划水，定位 (Sighting) 動作保持流暢。<br>
                                    • 比賽策略：保持輕鬆有氧游，勿急躁拼出水，保留核心體力予單車與全馬。
                                </div>
                            </div>
                            <div style="background: rgba(226, 232, 240, 0.6); padding: 14px 18px; border-radius: 10px; border: 1px solid var(--border-color);">
                                <div style="font-weight: 700; color: #0284C7; margin-bottom: 6px;">🚴‍♂️ 單車項目 (Sub-11 標竿：5h20m – 5h30m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-green);">${{est.rolling_4w_avg_bike_km}} km/週</strong> (達標率 100%，標竿 120–150km/週)<br>
                                    • 建議配速：FTP 205W 之 68%–70% Target Power (<strong>140W–145W</strong>)，丘陵/逆風爬坡嚴格上限 174W (85% FTP)。<br>
                                    • 下車前最後 10–15km 主動降瓦至 123W–133W 進行雙腿有氧冷卻。
                                </div>
                            </div>
                            <div style="background: rgba(226, 232, 240, 0.6); padding: 14px 18px; border-radius: 10px; border: 1px solid var(--border-color);">
                                <div style="font-weight: 700; color: #D97706; margin-bottom: 6px;">🏃‍♂️ 跑步項目 (Sub-11 標竿：3h45m – 4h00m)</div>
                                <div style="font-size: 0.88rem; color: #475569;">
                                    • 您目前 4 週滾動均量：<strong style="color:var(--accent-orange);">${{est.rolling_4w_avg_run_km}} km/週</strong> (達標率 82%，標竿 35–40km/週)<br>
                                    • 核心補強點：衝擊剛性與耐受力。建議週末 LSD 與 90 分鐘 Brick Run 務必穩健完成。<br>
                                    • 週跑量若穩定拉升至 35km 以上，全馬將有機會推進至 Sub-4 邊緣！
                                </div>
                            </div>
                        </div>
                        <div style="background: rgba(6, 182, 212, 0.1); border: 1px solid rgba(6, 182, 212, 0.3); border-radius: 10px; padding: 14px 18px; font-size: 0.9rem; color: #334155;">
                            💡 <strong>Sub-11 總教練策略總結</strong>：${{bench.sub11_coach_advice}}
                        </div>
                    </div>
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
                                <strong>賽事任務與官方地形特化</strong>：依據 IRONMAN 澎湖官方賽道地圖精算（蒔裡沙灘 3.8km 雙圈澳式出水海泳 ＋ 縣道203跨海大橋 3 圈折返 180km ＋ 觀音亭/媽祖神像 4 圈制 42.2km 全馬）。作為 2027 年度終極主要賽事 🏆，全面落實 <strong>IM226 Sub-11 完賽目標藍圖 (10:54:00)</strong>！以高抗風空力巡航（140W-145W）正面迎擊跨海大橋 8–10 級強烈東北季風，全馬路跑守住 5:41/km (4h00m)，達成歷史性 Sub-11 榮耀！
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
                                        <div style="font-size:0.77rem; color:#64748B;">由蒔裡出發走縣道 201/204，接縣道 203 一路北上通過「澎湖跨海大橋」，在折返點 A (白沙) 與折返點 B (西嶼西臺停車場，特需袋 Special Needs 站) 進行 3 圈高強度抗風折返，共經過 10 次補給站！戰術：FTP 205W 設定目標 140W–145W。大橋橫風段下沉重心防側風陣風晃動；北向逆風段踏頻拉高 85–90rpm、瓦數上限壓在 165W 內防乳酸堆積；南向順風段保持空力低風阻以 135W 高速滑行。下車前最後 10km 降瓦排酸。</div>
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
                            <div class="kpi-val" style="color: ${{data.exec_rate >= 80 ? 'var(--accent-green)' : 'var(--accent-orange)'}};">
                                ${{data.exec_rate}}%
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
                        <div class="section-title">📋 每日訓練成果與執行達成率 (對比 Sub-11 10:54 藍圖)</div>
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

    try:
        from generate_articles_page import generate_current_articles_page
        generate_current_articles_page()
    except Exception as e:
        print("Could not generate standalone articles page:", e)

if __name__ == "__main__":
    generate_52_week_dashboard()
