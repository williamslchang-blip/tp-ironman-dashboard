from __future__ import annotations

import io
import re
import json
import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

# Repo root derived from this file's location: identical to the Windows
# workstation path when the repo lives there, and correct on the Linux
# GitHub Action runner (a hardcoded Windows path used to resolve to a
# bogus relative directory there).
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "weekly"
CACHE_FILE = ROOT / "data" / "raw" / "calendar_cache.json"

def font(run, size=11, bold=False, color="000000"):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.rFonts
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:ascii"), "Calibri")
    fonts.set(qn("w:hAnsi"), "Calibri")
    fonts.set(qn("w:eastAsia"), "Microsoft JhengHei")

def shade(cell, fill):
    node = OxmlElement("w:shd")
    node.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(node)

def table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tblpr = table._tbl.tblPr
    tblw = tblpr.first_child_found_in("w:tblW")
    tblw.set(qn("w:w"), str(sum(widths)))
    tblw.set(qn("w:type"), "dxa")
    ind = OxmlElement("w:tblInd")
    ind.set(qn("w:w"), "120")
    ind.set(qn("w:type"), "dxa")
    tblpr.append(ind)
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        node = OxmlElement("w:gridCol")
        node.set(qn("w:w"), str(width))
        grid.append(node)
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            tcpr = cell._tc.get_or_add_tcPr()
            tcw = tcpr.first_child_found_in("w:tcW")
            tcw.set(qn("w:w"), str(width))
            tcw.set(qn("w:type"), "dxa")
            margins = OxmlElement("w:tcMar")
            for name, value in (("top", 80), ("start", 120), ("bottom", 80), ("end", 120)):
                node = OxmlElement(f"w:{name}")
                node.set(qn("w:w"), str(value))
                node.set(qn("w:type"), "dxa")
                margins.append(node)
            tcpr.append(margins)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def _normalize_md_for_diff(text: str) -> str:
    return re.sub(
        r"\*\*生成時間\*\*：\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
        "**生成時間**：<TIMESTAMP>",
        text,
    )


def build_report(target_date: date):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Monday of the target week
    monday = target_date - timedelta(days=target_date.weekday())
    sunday = monday + timedelta(days=6)
    week_num = monday.isocalendar().week
    
    # Load cache (fail fast if missing or corrupt)
    if not CACHE_FILE.exists():
        raise FileNotFoundError(f"Calendar cache file not found: {CACHE_FILE}")
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)
    if not isinstance(cache, dict):
        raise ValueError(f"Invalid calendar cache format in {CACHE_FILE}: expected JSON object.")
            
    # Group cached events by date
    week_events = []
    for uid, ev in cache.items():
        ev_date = date.fromisoformat(ev["date"])
        if monday <= ev_date <= sunday:
            orig = ev.get("original_plan", {})
            planned_time = orig.get("planned_time", ev.get("planned_time", 0))
            planned_dist = orig.get("planned_dist", ev.get("planned_dist", 0))
            
            week_events.append({
                "date": ev_date,
                "summary": ev.get("summary", ""),
                "type": ev.get("type", "Other"),
                "planned_time": planned_time,
                "actual_time": ev.get("actual_time", 0),
                "planned_dist": planned_dist,
                "actual_dist": ev.get("actual_dist", 0)
            })
            
    df_week = pd.DataFrame(week_events) if week_events else pd.DataFrame(columns=["date", "summary", "type", "planned_time", "actual_time", "planned_dist", "actual_dist"])
    
    # Calculate stats
    stats_summary = {}
    total_planned_time = 0
    total_actual_time = 0
    
    for t in ["Swim", "Bike", "Run", "Strength"]:
        sub = df_week[df_week["type"] == t] if not df_week.empty else pd.DataFrame()
        pt = sub["planned_time"].sum() if not sub.empty else 0
        at = sub["actual_time"].sum() if not sub.empty else 0
        pd_sum = sub["planned_dist"].sum() if not sub.empty else 0
        ad_sum = sub["actual_dist"].sum() if not sub.empty else 0
        
        total_planned_time += pt
        total_actual_time += at
        
        stats_summary[t] = {
            "planned_time": pt / 60.0,
            "actual_time": at / 60.0,
            "pct_time": (at / pt * 100) if pt > 0 else 0,
            "planned_dist": pd_sum,
            "actual_dist": ad_sum,
            "pct_dist": (ad_sum / pd_sum * 100) if pd_sum > 0 else 0,
            "sessions": len(sub) if not sub.empty else 0
        }
        
    overall_completion = (total_actual_time / total_planned_time * 100) if total_planned_time > 0 else 0
    
    # --- 1. Build Markdown Report in memory ---
    md_path = OUT_DIR / f"{monday.year}-W{week_num:02d}_當週執行率回顧報告.md"
    docx_path = OUT_DIR / f"{monday.year}-W{week_num:02d}_當週執行率回顧報告.docx"
    with io.StringIO() as f:
        f.write(f"# 鐵人三項當週訓練執行率回顧報告 (W{week_num:02d})\n\n")
        f.write(f"本報告回顧了當週 (**{monday:%Y-%m-%d}** 至 **{sunday:%Y-%m-%d}**) 的 TrainingPeaks 計畫執行狀況。\n")
        f.write(f"**生成時間**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | **整體時間執行率**：{overall_completion:.1f}%\n\n")
        if target_date < sunday:
            f.write("⚠️ **本週進行中**：以下為截至生成時間的進度快照，週末結算後會更新。\n\n")
        
        f.write("## 一、 當週數據統計\n\n")
        f.write("| 運動項目 | 計劃時間 | 實際時間 | 時間執行率 | 計劃距離 | 實際距離 | 距離執行率 | 總堂數 |\n")
        f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        
        for t in ["Swim", "Bike", "Run", "Strength"]:
            s = stats_summary[t]
            t_name = "游泳 (Swim)" if t == "Swim" else "單車 (Bike)" if t == "Bike" else "跑步 (Run)" if t == "Run" else "肌力 (Strength)"
            dist_p_str = f"{s['planned_dist']:.2f} km" if t != "Strength" and s['planned_dist'] > 0 else "-"
            dist_a_str = f"{s['actual_dist']:.2f} km" if t != "Strength" else "-"
            dist_pct_str = f"{s['pct_dist']:.1f}%" if t != "Strength" and s['planned_dist'] > 0 else "-"
            f.write(f"| {t_name} | {s['planned_time']:.2f} hr | {s['actual_time']:.2f} hr | {s['pct_time']:.1f}% | {dist_p_str} | {dist_a_str} | {dist_pct_str} | {s['sessions']} |\n")
        f.write("\n---\n\n")
        
        f.write("## 二、 每日課表執行明細\n\n")
        f.write("| 日期 | 課表名稱 | 類型 | 計劃時間 | 實際時間 | 計劃距離 | 實際距離 | 狀態 |\n")
        f.write("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        
        # Sort events by date
        sorted_events = sorted(week_events, key=lambda x: x["date"])
        for ev in sorted_events:
            pt = ev["planned_time"]
            at = ev["actual_time"]
            if at > 0 or ev["actual_dist"] > 0:
                if pt == 0 and ev["planned_dist"] == 0:
                    status = "✨ 動態排酸 (Grade A)"
                elif pt > 0:
                    pct = (at / pt * 100)
                    if pct >= 95 and pct <= 105:
                        status = f"✅ 精準達標 ({pct:.0f}%, A+)"
                    elif pct > 105:
                        status = f"⚡ 超額完成 ({pct:.0f}%, A)"
                    elif pct >= 75:
                        status = f"🟢 良好達標 ({pct:.0f}%, A-)"
                    elif pct >= 50:
                        status = f"🟠 自覺調整 ({pct:.0f}%, B+)"
                    else:
                        status = f"🔴 提早中止 ({pct:.0f}%, C)"
                else:
                    status = "✅ 扎實完成 (Grade A)"
            elif ev["type"] == "Day Off":
                status = "⏸️ 完全休息日"
            else:
                status = "❌ 未執行/待排程"

            dist_p = f"{ev['planned_dist']:.2f} km" if ev["type"] not in ["Strength", "Day Off"] and ev["planned_dist"] > 0 else "-"
            dist_a = f"{ev['actual_dist']:.2f} km" if ev["type"] not in ["Strength", "Day Off"] else "-"
            wday = "一二三四五六日"[ev["date"].weekday()]
            f.write(f"| {ev['date']:%m/%d (週}{wday}) | {ev['summary']} | {ev['type']} | {ev['planned_time']} 分 | {ev['actual_time']} 分 | {dist_p} | {dist_a} | {status} |\n")
        f.write("\n---\n\n")
        f.write("## 三、 教練視角綜合解析與後續建議\n\n")
        f.write("（第 1 節為本週數據判讀；第 2、3 節為 Sub-11 通用指引，非由本週個別課表數據推導。）\n\n")
        
        bike_act_km = stats_summary["Bike"]["actual_dist"]
        run_act_km = stats_summary["Run"]["actual_dist"]
        swim_act_km = stats_summary["Swim"]["actual_dist"]
        
        f.write("### 1. 執行亮點與成效分析 (Execution Highlights & Milestone Analytics)\n")
        f.write(f"- **當週累積里程**：已累積自行車 **{bike_act_km:.2f} km**、跑步 **{run_act_km:.2f} km**、游泳 **{swim_act_km:.2f} km**，整體時間執行率達 **{overall_completion:.1f}%**。\n")
        if week_num == 39:
            f.write(f"- **Build 1-4 第一建構期減量調整週推進 (Deload & Supercompensation Phase)**：本週為第一建構期第四週，核心目標在於降低總訓練容量，促進神經系統深層修復與超量補償吸收。週一完全休息日充份修復後，週二 (9/22) 順利吃下 50m 長池「甜甜課表」3,400m，週三 (9/23) 接續以高質量吃下田徑場 5x1200m 漸進間歇跑 9.53km，今日 (9/24 週四) 再度高水準吃下 50m 長池「甜甜課表」3,250m！目前全週已累積游泳 **{swim_act_km:.2f} km**、自行車 **{bike_act_km:.2f} km**、跑步 **{run_act_km:.2f} km**，三項總時長達 **{(total_actual_time/60.0):.1f} 小時**，整體時間執行率達 **{overall_completion:.1f}%**，三項累積負荷斬獲 **268.7 TSS**。\n")
            f.write("- **週四晨間 50m 長池甜甜課表 3,250m (99.5 sTSS, IF 0.979) 頂尖長游**：9/24 清晨 06:05 耗時 1 小時 03 分 37 秒完成 3,250 m（原定 75 分鐘，實游距離達標，sTSS 達 99.52）。全趟划水均速 1:57.8 /100m (標準化速度 1:57.4 /100m，均時速 3.06 km/h)；均心率僅 117 bpm (最高 190 bpm，低心率 Recovery 與 Endurance 區間佔比高達 86.2%)；均划頻 27 spm (最高 36 spm)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -26.66%)！核心巡航亮點：400m 自由式巡航開出 1:40.0 /100m 整 (均心率僅 96 bpm！)、850m 長巡航游出 1:43.4 /100m (均心率僅 115 bpm！)，體感自覺給出良好的 3/5 與 RPE 5/10！在昨日 9.53km 高強度間歇跑後，成功善用長池水壓與浮力達成下肢深層動態排酸。\n")
            f.write("- **週三晨間田徑場 5x1200m 漸進速度間歇 9.53km (55.5 rTSS, IF 0.706) 頂尖跑步專項**：9/23 清晨 05:51 耗時 1 小時 00 分 16 秒完成 9.53 km（原定 60 分鐘 / 8.8 km，時間達成率 100.4% 精準達標，距離達成率 108.3% 超額完成，收穫 55.48 rTSS）。全趟標準化速度 5:40 /km (直擊 Sub-11 全馬 4 小時 5:41/km 目標配速線！)，均速 6:20 /km，均瓦 242W (3.58 W/kg，最大 420W)。全趟均心率 151 bpm (最高 183 bpm)；均步頻 146 spm (間歇跑動段 171~183 spm)；步態力學頂尖：觸地時間 251.2 ms，垂直比僅 8.0% (<9% 頂尖標竿，振幅 8.16cm、步幅 1.02m)，展現頂級能量轉換經濟性；核心 5 組 1200m 負分割間歇末圈開出 4:23/km (步頻 183 spm)！\n")
            f.write("- **週二晨間 50m 長池甜甜課表 3,400m (113.7 sTSS, IF 1.023) 頂尖長游**：9/22 清晨 06:06 耗時 1 小時 03 分 41 秒完成 3,400 m（sTSS 達 113.73，達成率 106.1%）。全趟划水均速 1:52.8 /100m (標準化速度 1:52.4 /100m，精準切中 Sub-11 游泳 1h12m 目標線！)。均心率僅 97 bpm，速度心率脫鉤率 Spd:HR -32.31%，流線型與抗疲勞水感卓越！\n")
            f.write("- **週一 Build 1-4 完全休息日 (Rest Day)**：9/21 嚴格恪守減量週完全休息紀律，促進生長激素分泌以修復前三週累積之神經肌肉疲勞。\n")
        elif week_num == 38:
            f.write(f"- **Build 1-3 第一建構期巔峰週圓滿結算 (Peak Build Phase)**：本週為第一建構期負荷最高峰，全週累積自行車 **{bike_act_km:.2f} km**、跑步 **{run_act_km:.2f} km**、游泳 **{swim_act_km:.2f} km**，三項總時長達 **{(total_actual_time/60.0):.1f} 小時 (~12.3 小時)**，整體時間執行率達 **{overall_completion:.1f}%**。目前體能狀況指標 (PMC) 邁入高峰期：Fitness (CTL) 達 **98** (即將破百！)、Fatigue (ATL) **128**、Form (TSB) **-22**，展現極佳的超補償承受力與高質量耐力底層！\n")
            f.write("- **週日清晨 15.8km 比賽配速跑 (81 rTSS) ＋ 50m長池 3,500m 比賽配速長游 (3.30km) 頂尖雙主課**：9/20 早晨 5:41 順利完成 1 小時 30 分 01 秒 15.8 km 跑步磚菜單 (原定 90 分鐘，時間達成率 100.0% 精準達標，斬獲 81 rTSS)。均速 5:43/km (最快 5:25/km，精準直擊 Sub-11 全馬 5:41/km 目標配速線！)，均速 10.51 km/h，消耗 1,035 kcal，爬升 6m。完美執行 Brick 90min 漸進配速：15min easy -> 30min 5:55-5:45/km -> 30min 5:45-5:35/km -> 15min 5:35-5:25/km。更打破 3 項近 90 天最佳紀錄 (Peak Performances x4)：5km 27:08 (05:26/km)、5mi 43:59 (05:28/km)、10km 55:17 (05:32/km)！體感自覺給出 4/5 良好微笑、RPE 3 Moderate (Conversational pace 說話配速，維持有氧巡航無早衰疲勞)；隨後接續 50m 長池 3,500m 比賽配速長游 (實游 3.30km, 63 分鐘, 時間達成率 90%)，水感流線型與長距離配速穩定發揮！\n")
            f.write("- **週六北海岸外騎大安～中角灣～大安 89.79km (216分)**：9/19 完成 3 小時 36 分外騎長課表，嚴守 IF 0.75~0.8 有氧耐力區間與補水防熱紀律。\n")
            f.write("- **週四單車 TEMPO 3x18' (38.32km) ＋ 轉換跑 EASY 30分 (5.03km)**：9/17 順利吃下 86 分鐘單車節奏間歇與 30 分鐘轉換跑，肌肉轉換適應無縫切換。\n")
            f.write("- **週三與週五 雙長池甜甜泳課 (合計 6.55km)**：9/16 游泳 64 分 (3.35km)、9/18 游泳 65 分 (3.20km)，持續強化 50m 長池核心流線型與動態排酸。\n")
            f.write("- **週二晨跑 12.05km 速度間歇 (80.4 rTSS) ＋ 下午室內單車 Threshold 5X3 (18.76km, 36.0 TSS)**：9/15 早晨 400m 間歇均速 3:45~3:55/km、步頻 180~188 spm；下午室內單車 5 組 3 分鐘閾值間歇均瓦 181.8W 極致穩定，單日合斬 116.4 TSS、30.81 km！\n")
        elif week_num == 37:
            f.write(f"- **Build 1-2 第一建構期第二週圓滿結算**：週一完全休息超補償後，週二晨跑超額達標 (12.5km)、週三長池甜甜長游高效巡航 (3.15km)、週四單車 TEMPO 3x18' 完美吃下 (42.8km)、週五長池甜甜長游高水準達標 (3.25km)、週六北海岸長騎 59.6km ＋ 轉換跑 9.73km (60分鐘) 關鍵雙課表，今日週日順利完成清晨 EASY 有氧跑 12.27km (90分鐘) 與下午 50m 長池 3,200m 比賽配速長游！全週圓滿結算自行車 **{bike_act_km:.2f} km (4.95 小時, 243.5 TSS)**、跑步 **{run_act_km:.2f} km (3.93 小時, 180.7 rTSS)**、游泳 **{swim_act_km:.2f} km (3.07 小時, 304.6 sTSS)**，三項總時長達 **{(total_actual_time/60.0):.1f} 小時 (~12.0 小時)** (整體時間執行率達 **{overall_completion:.1f}%**)，三項總負荷強勢衝破 **728.8 TSS (突破 725+ TSS)**！\n")
            f.write("- **週日清晨 EASY 跑 12.27km (50.3 rTSS) ＋ 下午 50m 長池 3,200m 比賽配速長游 (92.9 sTSS) 雙課表**：9/13 清晨跑步 1 小時 29 分 56 秒完成 12.27 km (均速 7:19/km, 8.19 km/h, 最快 4:48/km, 均心 134 bpm, 最高 161 bpm, 恢復區佔 94.7%, 均瓦 209W 3.07W/kg, 最大 396W, 做功 1,127.7 kJ, 均步頻 162 spm, IF 0.548, 50.31 rTSS, 消耗 815 kcal, 體感自覺滿分 5/5 ｜ RPE 3/10 輕鬆有氧)，昨日長騎與轉換跑後雙腿輕盈，心率零漂移達成超高水準動態排酸與有氧耐力堆疊；下午游泳 1 小時 04 分 20 秒完成 3,200 m (均速 2:00.8/100m, 標準化速度 2:00.6/100m, 均心 136 bpm, 最高 166 bpm, 均划頻 25 spm, 均划幅 1.99m/stroke, 脫鉤率 Spd:HR -4.97% 負脫鉤, 92.92 sTSS, IF 0.930, 消耗 621 kcal, 體感 3/3)，比賽配速游程穩定流暢，核心流線型與水下抓抱推水發揮出色，長池水壓與浮力深度排酸。單日合計 2 小時 34 分、15.47 km、143.2 TSS、燃燒 1,436 kcal！\n")
            f.write("- **週六單車北海岸 59.60km (122.3 TSS) ＋ 轉換跑 60分 9.73km (47.4 rTSS) 頂尖雙課表**：9/12 單日累積 3 小時 47 分、69.33 km、爬升 +733m、總負荷 169.7 TSS、燃燒 1,888 kcal！單車 2h47m (59.60km, 21.39 km/h, 均心 131 bpm, 最高 180 bpm, 爬升 +729m, 脫鉤率 Spd:HR -7.39% 負脫鉤)，面對山海起伏路段恪守有氧耐力紀律，Zone 1-2 佔比高達 82.0%；下車後僅休息 25 分鐘立即換鞋出發，精準完成 60 分鐘轉換跑 (9.73km, 6:10/km, 均心率僅 117 bpm, 均瓦 258W, 均步頻 173 spm, 脫鉤率 Pw:HR -43.90% / Spd:HR -42.34%)，時間達成率 100.0% 完美達標，下車雙腿毫無僵硬發木，體感給出滿分 5/5 ｜ RPE 5/10，極佳展現 226 下車轉換抗疲勞水準！\n")
            f.write("- **週五 50m長池甜甜泳課 3,250m 高效巡航 (106.8 sTSS)**：9/11 游泳 1 小時 01 分 24 秒完成 3,250m (均速 1:53.6/100m, 均時速 3.17 km/h, 標準化速度 1:53.3/100m, 均心率 131 bpm, 最高 183 bpm, 恢復與耐力區間佔比 63%, IF 1.014, 均划頻 28 spm, 最高 58 spm, 消耗 660 kcal, 體感自覺 3/5 ｜ RPE 3/10 輕鬆省力)，有氧速度脫鉤率 Spd:HR 達 -3.13% 優異負脫鉤，展現心肺抗疲勞超群與水感零漂移！均速 1:53.6/100m 再度精準切中 Sub-11 完賽目標配速線 (1h12m / 3.8km / 1:53/100m)，且均心率穩健維持在 131 bpm，在經歷前三日累積近 270 TSS 深度疲勞下，核心流線型與水下抱推水技術依然極佳，同時有效利用長池水壓與浮力促進昨日單車下肢肌肉之深層動態排酸！\n")
            f.write("- **週四室內單車 TEMPO 3x18' 42.84km (83.4 TSS)**：9/10 單車 1 小時 30 分 19 秒完成 42.84 km (均速 28.45 km/h, NP 153W, 均瓦 139W 2.06 W/kg, 最大 176W, VI 1.10, 均踏頻 84 rpm, 均心率 137 bpm, 最高 157 bpm, 爬升 +356m, 做功 755 kJ, 消耗 721 kcal, 體感自覺滿分 5/5 ｜ RPE 4/10)，有氧脫鉤率 Pw:HR 僅 4.81% 零漂移！課表精準執行 3 組 18 分鐘節奏間歇 (每組 3x6min @ 169W 搭配 1min 動態微調)，Zone 3 節奏區扎實累積 56.9 分鐘，均心率妥善維持在 Zone 1-2 (涵蓋率 97.7%)，完美奠定 Sub-11 自行車巡航 (約 148W) 之超額抗疲勞底層！\n")
            f.write("- **週三 50m長池甜甜泳課 3,150m 高效巡航 (104.9 sTSS)**：9/9 游泳 59 分 07 秒完成 3,150m (均速 1:53.0/100m, 均時速 3.19 km/h, 均心率 111 bpm, 最高 184 bpm, IF 1.02, 體感自覺滿分 5/5 ｜ RPE 3/10, 消耗 632 kcal)，有氧速度脫鉤率 Spd:HR 僅 0.34% 展現極高心肺效率與水感零漂移！均速 1:53/100m 完全契合 Sub-11 完賽目標配速線 (1h12m / 1:53/100m)，且均心率僅 111 bpm (恢復與耐力區間佔比高達 86%)，以極低心肺代價發揮出色的下肢動態排酸，同時高效累積超過 100 點負荷！\n")
            f.write("- **週二 12.48km 跑步專項高質量完成 (83.0 rTSS)**：9/8 跑步 1 小時 27 分 23 秒 (12.48km, 7:00/km, NGP 5:36/km, 均心 148 bpm, 均瓦 217W 3.18W/kg, 最大 457W, 脫鉤率 Pw:HR -2.69% / Spd:HR 0.07%)，距離達成率 107.6%、TSS 達成率 100.8%，間歇衝刺段步頻 182-187 spm、觸地時間 200-215ms、垂直比 6-7%，打破 5 項個人紀錄 (5 PRs)，負脫鉤展現極佳心肺抗疲勞力與著地經濟性！\n")
        elif week_num == 36:
            f.write(f"- **Build 1-1 第一建構期旗開得勝・全週圓滿高質量結算**：本週正式邁入專項建構期，全週圓滿完成自行車 **{bike_act_km:.2f} km**、跑步 **{run_act_km:.2f} km**、游泳 **{swim_act_km:.2f} km**，三項累積總時長達 **13.95 小時** (整體時間執行率 **{overall_completion:.1f}%**)，總 TSS 突破 **800+**，專項耐力、閾值衝擊、轉換適應與長距離水感全面大躍升！\n")
            f.write("- **週日單車 Endurance 2.5 (66.02km) ＋ 長游 3,450m 高質量雙課表**：9/6 單車 2h31m (107.1 TSS, 均速 26.28 km/h) 穩健 Zone 2 巡航並落實補給演練；隨後接續 3,450m 長游 (1h12m, 93.9 sTSS, 均速 2:04.5/100m)，單日累積 69.47 km、201.0 TSS，週游量正式跨越 10 公里大關 (10.05 km)！\n")
            f.write("- **週六單車 Threshold 12x3 (70.31km) ＋ 轉換跑 1.5h (11.74km) 頂尖雙課表**：9/5 單車 2h35m (NP 157W, 151.4 TSS, 均心 145 bpm, 均踏頻 86 rpm)，精準執行 3 組 95-105% FTP 閾值衝刺；下車後僅 7 分鐘無縫換鞋接續 90 分鐘長跑，嚴格遵循心率 150 bpm 以下紀律 (均心 145 bpm, 46.1 rTSS)，單日轉換合繳 197.5 TSS、82.05 km，極佳模擬 226 後段轉向抗疲勞能力！\n")
            f.write("- **週四單車 TEMPO 2x20 (32.10km) ＋ 轉換跑 4.96km**：9/3 順利吃下 65 分鐘單車 (均速 29.63 km/h) ＋ 40 分鐘轉換跑 (步頻 172 spm)，轉換神經肌肉適應極佳。\n")
            f.write("- **週三與週五 雙長池甜甜泳課 (合計 6,600m)**：9/2 游泳 70 分鐘 (均速 2:02.5/100m, 均心率 114 bpm, sTSS 97.8, 脫鉤率 -20.90% Spd:HR)；9/4 游泳 63 分鐘游出 3,150m，在低於乳酸閾值極省力狀態下維持流暢水感與核心流線型。\n")
            f.write("- **週二 12.04km 跑步間歇與 17.32km 單車階梯間歇**：9/1 跑步包含 6 組 400m 速度間歇（配速 3:57~4:09/km、均瓦 369-398W）與單車 3 組階梯推進 (171W -> 184W -> 204W 閾值衝刺)。\n")
        elif week_num == 35:
            f.write("- **Base 3-4 (Recovery) 減量與超量吸收週圓滿結算**：在控制總時數的同時，維持長距離耐力與關鍵轉換刺激，疲勞控制與體感維持極佳狀態。\n")
            f.write("- **週日跑游雙課表極佳有氧控制**：8/30 晨跑 75 分鐘 (10.67km, 7:02/km, 均心 131 bpm 完美控在 140 bpm 上限內, 均瓦 227W 3.32W/kg, 脫鉤率 3.12%, rTSS 45.6)；上午接續 50m 長池游泳 2,950m (含 20 組 Drill 與 2 組 800m @ 1:56~1:57/100m 均速, sTSS 65.5)，水感與核心流線型發揮出色！\n")
            f.write("- **週六長距離單車 89.55km ＋ 轉換跑 40 分鐘高質量完成**：8/29 長騎 3:49 (NP 171W, 均心 129 bpm, 243.5 TSS) 達成率 109%，心率 80% 穩健落在 Z1-Z2；下車後無縫換鞋執行 39:49 轉換跑 (5.98km, 6:39/km, 均心 158 bpm Z2, 均瓦 240W, 步頻 170 spm)，體感滿分 5/5，完美模擬鐵人下車轉向適應！\n")
            f.write("- **週四單車 TEMPO 56 (37.27km) 階梯漸進達標**：8/27 單車 75 分鐘 (NP 148W, 148 bpm, TSS 65.0, VI 1.03) 踏頻穩在 84 rpm，高質量刺激有氧引擎。\n")
            f.write("- **週二 Z2 有氧跑 9.79km 穩健巡航**：8/26 跑步 64 分鐘 (6:34/km, 145 bpm)，步頻 174 spm，粒線體有氧打底效果優異。\n")
            f.write("- **週三甜甜泳課 3.40km 水感延伸**：8/25 游泳 71 分鐘 (2:06/100m, 136 bpm)，核心流線型支撐與划幅穩定。\n")
        else:
            # Generic branch: only state what this week's data actually
            # shows. Past versions hardcoded another week's numbers
            # (127.37 km ride, 17.52 km run, 4,100 m swim, 50.5/49.5
            # balance) and described a transition run -- with an invented
            # Feeling 5/5 -- whenever a transition session was merely
            # scheduled. A transition run is only reported once it has
            # actually been completed.
            if bike_act_km >= 90:
                f.write("- **長距離單車扎實完成**：本週單車實騎 "
                        f"{bike_act_km:.2f} km。\n")
            if run_act_km >= 30:
                f.write("- **長跑順利完成**：本週跑步實跑 "
                        f"{run_act_km:.2f} km。\n")
            if swim_act_km >= 8:
                f.write("- **長游穩定巡航**：本週游泳實游 "
                        f"{swim_act_km:.2f} km。\n")
            done_brick = [
                ev for ev in sorted_events
                if "轉換" in ev["summary"]
                and (ev["actual_time"] > 0 or ev["actual_dist"] > 0)
            ]
            if done_brick:
                desc = "、".join(
                    f"{ev['date']:%m/%d} {ev['summary']}（"
                    f"{ev['actual_dist']:.2f} km、{ev['actual_time']} 分）"
                    for ev in done_brick
                )
                f.write("- **轉換跑已完成**："
                        f"{desc}；下車後前 5 公里務必守住配速紀律。\n")
        f.write("\n")
        
        f.write("### 2. 需注意的細節與配速/功率紀律 (Key Watchpoints & Power Pacing)\n")
        f.write("- **自行車功率控制與有氧冷卻**：對標 Sub-11 藍圖 (5h30m / 約 148W)，長距離 LSD 前段克制輸出在 140W-150W，TEMPO 課表守在 155W-165W，爬坡嚴守 約 183W (85% FTP) 上限；下車前最後 10–15 公里主動降瓦至 123W–133W 並維持 85–90 rpm 高踏頻冷卻。\n")
        f.write("- **下車轉換跑步頻與著地剛性**：下車後跑步前 5 公里維持 175–180 spm 小步幅高步頻，觸地時間控制在 <270ms，垂直比 <9%，心率巡航在 145-155 bpm，保護膝蓋與全馬關節剛性。\n")
        f.write("- **游泳長距離巡航手感定型**：保持放鬆 Zone 1-2 低心率划水與核心流線型，出水前練習抬頭定位 (Sighting) 節奏，目標直指 Sub-11 1:12:00 (1:53/100m) 配速線。\n\n")
        
        f.write("### 3. 恢復與能量補給指南 (Recovery & Fueling Protocol)\n")
        f.write("- **補水與電解質補充**：高溫與大消耗訓練後，持續每 1–2 小時補充含電解質飲品，直至尿液顏色恢復清澈淡黃。\n")
        f.write("- **醣類與蛋白質黃金窗口**：課表後 30 分鐘內充足補充碳水化合物與每公斤體重 1.5–2.0g 優質蛋白質，促進肌糖原快速回補與肌纖維修復。\n")
        f.write("- **睡眠管理與超補償**：維持每晚 8 小時優質深層睡眠，促進生長激素分泌以利神經系統吸收本週超補償效益。\n\n")
        md_content = f.getvalue()

    if md_path.exists() and docx_path.exists():
        existing_md = md_path.read_text(encoding="utf-8")
        if _normalize_md_for_diff(existing_md) == _normalize_md_for_diff(md_content):
            print(f"Execution report unchanged; skipping rewrite: {md_path}")
            return

    md_path.write_text(md_content, encoding="utf-8")
    print(f"Markdown report generated: {md_path}")
    
    # --- 2. Write DOCX Report ---
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    for attr in ("top_margin", "right_margin", "bottom_margin", "left_margin"):
        setattr(section, attr, Inches(1))
        
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(11)
    normal.paragraph_format.space_after, normal.paragraph_format.line_spacing = Pt(6), 1.25
    
    for name, size, before, after, color in (
        ("Heading 1", 16, 18, 10, "1F4D78"),
        ("Heading 2", 13, 14, 7, "2E74B5"),
    ):
        style = doc.styles[name]
        style.font.name, style.font.size = "Calibri", Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(before), Pt(after)
        
    header = section.header.paragraphs[0]
    header.text = "TrainingPeaks 當週訓練執行率回顧報告"
    font(header.runs[0], 9, False, "666666")
    
    footer = section.footer.paragraphs[0]
    footer.text = f"W{week_num:02d} 執行率報告 | {monday:%Y-%m-%d} ~ {sunday:%Y-%m-%d}"
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    font(footer.runs[0], 9, False, "777777")
    
    # Title
    p_title = doc.add_paragraph()
    font(p_title.add_run(f"當週訓練執行率回顧報告 (W{week_num:02d})"), 22, True, "1F4D78")
    
    p_meta = doc.add_paragraph()
    font(p_meta.add_run(f"週期：{monday:%Y/%m/%d}–{sunday:%Y/%m/%d}　｜　整體時間執行率：{overall_completion:.1f}%"), 10, False, "555555")
    if target_date < sunday:
        p_snap = doc.add_paragraph()
        font(p_snap.add_run("⚠️ 本週進行中：以下為截至生成時間的進度快照，週末結算後會更新。"), 10, False, "B45309")
    
    doc.add_paragraph("一、 當週數據統計", style="Heading 1")
    table1 = doc.add_table(rows=1, cols=8)
    table1.style = "Table Grid"
    headers1 = ["項目", "計劃時間", "實際時間", "時間執行率", "計劃距離", "實際距離", "距離執行率", "總堂數"]
    for idx, text in enumerate(headers1):
        table1.rows[0].cells[idx].text = text
        shade(table1.rows[0].cells[idx], "1F4D78")
        for p in table1.rows[0].cells[idx].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                font(run, 10, True, "FFFFFF")
                
    for t in ["Swim", "Bike", "Run", "Strength"]:
        s = stats_summary[t]
        cells = table1.add_row().cells
        cells[0].text = "游泳 (Swim)" if t == "Swim" else "單車 (Bike)" if t == "Bike" else "跑步 (Run)" if t == "Run" else "肌力 (Strength)"
        cells[1].text = f"{s['planned_time']:.2f} hr"
        cells[2].text = f"{s['actual_time']:.2f} hr"
        cells[3].text = f"{s['pct_time']:.1f}%"
        cells[4].text = f"{s['planned_dist']:.2f} km" if t != "Strength" and s['planned_dist'] > 0 else "-"
        cells[5].text = f"{s['actual_dist']:.2f} km" if t != "Strength" else "-"
        cells[6].text = f"{s['pct_dist']:.1f}%" if t != "Strength" and s['planned_dist'] > 0 else "-"
        cells[7].text = str(s['sessions'])
        
    table_geometry(table1, [1400, 1100, 1100, 1100, 1100, 1100, 1100, 1000])
    for row_idx, row in enumerate(table1.rows):
        if row_idx == 0: continue
        for col_idx, cell in enumerate(row.cells):
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    font(run, 9.5, False)
                    
    doc.add_paragraph("二、 每日課表執行明細", style="Heading 1")
    table2 = doc.add_table(rows=1, cols=6)
    table2.style = "Table Grid"
    headers2 = ["日期", "課表名稱", "類型", "計畫(時間/距離)", "實際(時間/距離)", "狀態"]
    for idx, text in enumerate(headers2):
        table2.rows[0].cells[idx].text = text
        shade(table2.rows[0].cells[idx], "595959")
        for p in table2.rows[0].cells[idx].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                font(run, 10, True, "FFFFFF")
                
    weekdays_zh = "一二三四五六日"
    for ev in sorted_events:
        cells = table2.add_row().cells
        wday = weekdays_zh[ev["date"].weekday()]
        cells[0].text = f"{ev['date']:%m/%d}\n週{wday}"
        cells[1].text = ev["summary"]
        cells[2].text = ev["type"]
        
        time_p_str = f"{ev['planned_time']}分"
        dist_p_str = f" / {ev['planned_dist']:.2f}km" if ev["type"] not in ["Strength", "Day Off"] and ev["planned_dist"] > 0 else ""
        cells[3].text = f"{time_p_str}{dist_p_str}"
        
        time_a_str = f"{ev['actual_time']}分"
        dist_a_str = f" / {ev['actual_dist']:.2f}km" if ev["type"] not in ["Strength", "Day Off"] and ev["actual_dist"] > 0 else ""
        cells[4].text = f"{time_a_str}{dist_a_str}"
        
        pt = ev["planned_time"]
        at = ev["actual_time"]
        if at > 0 or ev["actual_dist"] > 0:
            if pt == 0 and ev["planned_dist"] == 0:
                status = "✨ 動態排酸 (A)"
            elif pt > 0:
                pct = (at / pt * 100)
                if pct >= 95 and pct <= 105:
                    status = f"✅ 精準達標 ({pct:.0f}%, A+)"
                elif pct > 105:
                    status = f"⚡ 超額完成 ({pct:.0f}%, A)"
                elif pct >= 75:
                    status = f"🟢 良好達標 ({pct:.0f}%, A-)"
                elif pct >= 50:
                    status = f"🟠 自覺調整 ({pct:.0f}%, B+)"
                else:
                    status = f"🔴 提早中止 ({pct:.0f}%, C)"
            else:
                status = "✅ 扎實完成 (A)"
        elif ev["type"] == "Day Off":
            status = "⏸️ 完全休息日"
        else:
            status = "❌ 未執行/待排程"
        cells[5].text = status
        
    table_geometry(table2, [1050, 2750, 1050, 1500, 1500, 1810])
    for row_idx, row in enumerate(table2.rows):
        if row_idx == 0: continue
        for col_idx, cell in enumerate(row.cells):
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx != 1 else WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    font(run, 9.5, False)
                    
    # Section 3 in DOCX
    doc.add_paragraph("三、 教練視角綜合解析與後續建議", style="Heading 1")
    p3_note = doc.add_paragraph()
    font(p3_note.add_run("（第 1 節為本週數據判讀；第 2、3 節為 Sub-11 通用指引，非由本週個別課表數據推導。）"), 10, False, "555555")
    p1 = doc.add_paragraph()
    font(p1.add_run("1. 執行亮點與成效分析 (Execution Highlights & Milestone Analytics)"), 12, True, "2E74B5")
    p1_body = doc.add_paragraph()
    p1_body.add_run(f"• 當週累積自行車 {bike_act_km:.2f} km、跑步 {run_act_km:.2f} km、游泳 {swim_act_km:.2f} km，整體時間執行率達 {overall_completion:.1f}%。\n")
    if week_num == 39:
        p1_body.add_run(f"• Build 1-4 第一建構期減量調整週推進 (Deload & Supercompensation Phase)：本週為第一建構期第四週，核心目標在於降低總訓練容量，促進神經系統深層修復與超量補償吸收。週一完全休息日充份修復後，週二 (9/22) 順利吃下 50m 長池「甜甜課表」3,400m，週三 (9/23) 接續以高質量吃下田徑場 5x1200m 漸進間歇跑 9.53km，今日 (9/24 週四) 再度高水準吃下 50m 長池「甜甜課表」3,250m！目前全週已累積游泳 {swim_act_km:.2f} km、自行車 {bike_act_km:.2f} km、跑步 {run_act_km:.2f} km，三項總時長達 {(total_actual_time/60.0):.1f} 小時，整體時間執行率達 {overall_completion:.1f}%，三項累積負荷斬獲 268.7 TSS。\n")
        p1_body.add_run("• 週四晨間 50m 長池甜甜課表 3,250m (99.5 sTSS, IF 0.979) 頂尖長游：9/24 清晨 06:05 耗時 1 小時 03 分 37 秒完成 3,250 m（原定 75 分鐘，實游距離達標，sTSS 達 99.52）。全趟划水均速 1:57.8 /100m (標準化速度 1:57.4 /100m，均時速 3.06 km/h)；均心率僅 117 bpm (最高 190 bpm，低心率 Recovery 與 Endurance 區間佔比高達 86.2%)；均划頻 27 spm (最高 36 spm)；速度心率脫鉤率呈現極其驚人的負脫鉤 (Spd:HR -26.66%)！核心巡航亮點：400m 自由式巡航開出 1:40.0 /100m 整 (均心率僅 96 bpm！)、850m 長巡航游出 1:43.4 /100m (均心率僅 115 bpm！)，體感自覺給出良好的 3/5 與 RPE 5/10！在昨日 9.53km 高強度間歇跑後，成功善用長池水壓與浮力達成下肢深層動態排酸。\n")
        p1_body.add_run("• 週三晨間田徑場 5x1200m 漸進速度間歇 9.53km (55.5 rTSS, IF 0.706) 頂尖跑步專項：9/23 清晨 05:51 耗時 1 小時 00 分 16 秒完成 9.53 km（原定 60 分鐘 / 8.8 km，時間達成率 100.4% 精準達標，距離達成率 108.3% 超額完成，收穫 55.48 rTSS）。全趟標準化速度 5:40 /km (直擊 Sub-11 全馬 4 小時 5:41/km 目標配速線！)，均速 6:20 /km，均瓦 242W (3.58 W/kg，最大 420W)。全趟均心率 151 bpm (最高 183 bpm)；均步頻 146 spm (間歇跑動段 171~183 spm)；步態力學頂尖：觸地時間 251.2 ms，垂直比僅 8.0% (<9% 頂尖標竿，振幅 8.16cm、步幅 1.02m)，展現頂級能量轉換經濟性；核心 5 組 1200m 負分割間歇末圈開出 4:23/km (步頻 183 spm)！\n")
        p1_body.add_run("• 週二晨間 50m 長池甜甜課表 3,400m (113.7 sTSS, IF 1.023) 頂尖長游：9/22 清晨 06:06 耗時 1 小時 03 分 41 秒完成 3,400 m（sTSS 達 113.73，達成率 106.1%）。全趟划水均速 1:52.8 /100m (標準化速度 1:52.4 /100m，精準切中 Sub-11 游泳 1h12m 目標線！)。均心率僅 97 bpm，速度心率脫鉤率 Spd:HR -32.31%，流線型與抗疲勞水感卓越！\n")
        p1_body.add_run("• 週一 Build 1-4 完全休息日 (Rest Day)：9/21 嚴格恪守減量週完全休息紀律，促進生長激素分泌以修復前三週累積之神經肌肉疲勞。\n")
    elif week_num == 38:
        p1_body.add_run(f"• Build 1-3 第一建構期巔峰週圓滿結算 (Peak Build Phase)：本週為第一建構期負荷最高峰，全週累積自行車 {bike_act_km:.2f} km、跑步 {run_act_km:.2f} km、游泳 {swim_act_km:.2f} km，三項總時長達 {(total_actual_time/60.0):.1f} 小時 (~12.3 小時)，整體時間執行率達 {overall_completion:.1f}%。目前體能狀況指標 (PMC) 邁入高峰期：Fitness (CTL) 達 98 (即將破百！)、Fatigue (ATL) 128、Form (TSB) -22，展現極佳的超補償承受力與高質量耐力底層！\n")
        p1_body.add_run("• 週日清晨 15.8km 比賽配速跑 (81 rTSS) ＋ 50m長池 3,500m 比賽配速長游 (3.30km) 頂尖雙主課：9/20 早晨 5:41 順利完成 1 小時 30 分 01 秒 15.8 km 跑步磚菜單 (原定 90 分鐘，時間達成率 100.0% 精準達標，斬獲 81 rTSS)。均速 5:43/km (最快 5:25/km，精準直擊 Sub-11 全馬 5:41/km 目標配速線！)，均速 10.51 km/h，消耗 1,035 kcal，爬升 6m。完美執行 Brick 90min 漸進配速：15min easy -> 30min 5:55-5:45/km -> 30min 5:45-5:35/km -> 15min 5:35-5:25/km。更打破 3 項近 90 天最佳紀錄 (Peak Performances x4)：5km 27:08 (05:26/km)、5mi 43:59 (05:28/km)、10km 55:17 (05:32/km)！體感自覺給出 4/5 良好微笑、RPE 3 Moderate (Conversational pace 說話配速，維持有氧巡航無早衰疲勞)；隨後接續 50m 長池 3,500m 比賽配速長游 (實游 3.30km, 63 分鐘, 時間達成率 90%)，水感流線型與長距離配速穩定發揮！\n")
        p1_body.add_run("• 週六北海岸外騎大安～中角灣～大安 89.79km (216分)：9/19 完成 3 小時 36 分外騎長課表，嚴守 IF 0.75~0.8 有氧耐力區間與補水防熱紀律。\n")
        p1_body.add_run("• 週四單車 TEMPO 3x18' (38.32km) ＋ 轉換跑 EASY 30分 (5.03km)：9/17 順利吃下 86 分鐘單車節奏間歇與 30 分鐘轉換跑，肌肉轉換適應無縫切換。\n")
        p1_body.add_run("• 週三與週五 雙長池甜甜泳課 (合計 6.55km)：9/16 游泳 64 分 (3.35km)、9/18 游泳 65 分 (3.20km)，持續強化 50m 長池核心流線型與動態排酸。\n")
        p1_body.add_run("• 週二晨跑 12.05km 速度間歇 (80.4 rTSS) ＋ 下午室內單車 Threshold 5X3 (18.76km, 36.0 TSS)：9/15 早晨 400m 間歇均速 3:45~3:55/km、步頻 180~188 spm；下午室內單車 5 組 3 分鐘閾值間歇均瓦 181.8W 極致穩定，單日合斬 116.4 TSS、30.81 km！\n")
    elif week_num == 37:
        p1_body.add_run(f"• Build 1-2 第一建構期第二週圓滿結算：週一完全休息超補償後，週二晨跑超額達標 (12.5km)、週三長池甜甜長游高效巡航 (3.15km)、週四單車 TEMPO 3x18' 完美吃下 (42.8km)、週五長池甜甜長游高水準達標 (3.25km)、週六北海岸長騎 59.6km ＋ 轉換跑 9.73km (60分鐘) 關鍵雙課表，今日週日順利完成清晨 EASY 有氧跑 12.27km (90分鐘) 與下午 50m 長池 3,200m 比賽配速長游！全週圓滿結算自行車 {bike_act_km:.2f} km (4.95 小時, 243.5 TSS)、跑步 {run_act_km:.2f} km (3.93 小時, 180.7 rTSS)、游泳 {swim_act_km:.2f} km (3.07 小時, 304.6 sTSS)，三項總時長達 {(total_actual_time/60.0):.1f} 小時 (~12.0 小時) (整體時間執行率達 {overall_completion:.1f}%)，三項總負荷強勢衝破 728.8 TSS (突破 725+ TSS)！\n")
        p1_body.add_run("• 週日清晨 EASY 跑 12.27km (50.3 rTSS) ＋ 下午 50m 長池 3,200m 比賽配速長游 (92.9 sTSS) 雙課表：9/13 清晨跑步 1 小時 29 分 56 秒完成 12.27 km (均速 7:19/km, 8.19 km/h, 最快 4:48/km, 均心 134 bpm, 最高 161 bpm, 恢復區佔 94.7%, 均瓦 209W 3.07W/kg, 最大 396W, 做功 1,127.7 kJ, 均步頻 162 spm, IF 0.548, 50.31 rTSS, 消耗 815 kcal, 體感自覺滿分 5/5 ｜ RPE 3/10 輕鬆有氧)，昨日長騎與轉換跑後雙腿輕盈，心率零漂移達成超高水準動態排酸與有氧耐力堆疊；下午游泳 1 小時 04 分 20 秒完成 3,200 m (均速 2:00.8/100m, 標準化速度 2:00.6/100m, 均心 136 bpm, 最高 166 bpm, 均划頻 25 spm, 均划幅 1.99m/stroke, 脫鉤率 Spd:HR -4.97% 負脫鉤, 92.92 sTSS, IF 0.930, 消耗 621 kcal, 體感 3/3)，比賽配速游程穩定流暢，核心流線型與水下抓抱推水發揮出色，長池水壓與浮力深度排酸。單日合計 2 小時 34 分、15.47 km、143.2 TSS、燃燒 1,436 kcal！\n")
        p1_body.add_run("• 週六單車北海岸 59.60km (122.3 TSS) ＋ 轉換跑 60分 9.73km (47.4 rTSS) 頂尖雙課表：9/12 單日累積 3 小時 47 分、69.33 km、爬升 +733m、總負荷 169.7 TSS、燃燒 1,888 kcal！單車 2h47m (59.60km, 21.39 km/h, 均心 131 bpm, 最高 180 bpm, 爬升 +729m, 脫鉤率 Spd:HR -7.39% 負脫鉤)，面對山海起伏路段恪守有氧耐力紀律，Zone 1-2 佔比高達 82.0%；下車後僅休息 25 分鐘立即換鞋出發，精準完成 60 分鐘轉換跑 (9.73km, 6:10/km, 均心率僅 117 bpm, 均瓦 258W, 均步頻 173 spm, 脫鉤率 Pw:HR -43.90% / Spd:HR -42.34%)，時間達成率 100.0% 完美達標，下車雙腿毫無僵硬發木，體感給出滿分 5/5 ｜ RPE 5/10，極佳展現 226 下車轉換抗疲勞水準！\n")
        p1_body.add_run("• 週五 50m長池甜甜泳課 3,250m 高效巡航 (106.8 sTSS)：9/11 游泳 1 小時 01 分 24 秒完成 3,250m (均速 1:53.6/100m, 均時速 3.17 km/h, 標準化速度 1:53.3/100m, 均心率 131 bpm, 最高 183 bpm, 恢復與耐力區間佔比 63%, IF 1.014, 均划頻 28 spm, 最高 58 spm, 消耗 660 kcal, 體感自覺 3/5 ｜ RPE 3/10 輕鬆省力)，有氧速度脫鉤率 Spd:HR 達 -3.13% 優異負脫鉤，展現心肺抗疲勞超群與水感零漂移！均速 1:53.6/100m 再度精準切中 Sub-11 完賽目標配速線 (1h12m / 3.8km / 1:53/100m)，且均心率穩健維持在 131 bpm，在經歷前三日累積近 270 TSS 深度疲勞下，核心流線型與水下抱推水技術依然極佳，同時有效利用長池水壓與浮力促進昨日單車下肢肌肉之深層動態排酸！\n")
        p1_body.add_run("• 週四室內單車 TEMPO 3x18' 42.84km (83.4 TSS)：9/10 單車 1 小時 30 分 19 秒完成 42.84 km (均速 28.45 km/h, NP 153W, 均瓦 139W 2.06 W/kg, 最大 176W, VI 1.10, 均踏頻 84 rpm, 均心率 137 bpm, 最高 157 bpm, 爬升 +356m, 做功 755 kJ, 消耗 721 kcal, 體感自覺滿分 5/5 ｜ RPE 4/10)，有氧脫鉤率 Pw:HR 僅 4.81% 零漂移！課表精準執行 3 組 18 分鐘節奏間歇 (每組 3x6min @ 169W 搭配 1min 動態微調)，Zone 3 節奏區扎實累積 56.9 分鐘，均心率妥善維持在 Zone 1-2 (涵蓋率 97.7%)，完美奠定 Sub-11 自行車巡航 (約 148W) 之超額抗疲勞底層！\n")
        p1_body.add_run("• 週三 50m長池甜甜泳課 3,150m 高效巡航 (104.9 sTSS)：9/9 游泳 59 分 07 秒完成 3,150m (均速 1:53.0/100m, 均時速 3.19 km/h, 均心率 111 bpm, 最高 184 bpm, IF 1.02, 體感自覺滿分 5/5 ｜ RPE 3/10, 消耗 632 kcal)，有氧速度脫鉤率 Spd:HR 僅 0.34% 展現極高心肺效率與水感零漂移！均速 1:53/100m 完全契合 Sub-11 完賽目標配速線 (1h12m / 1:53/100m)，且均心率僅 111 bpm (恢復與耐力區間佔比高達 86%)，以極低心肺代價發揮出色的下肢動態排酸，同時高效累積超過 100 點負荷！\n")
        p1_body.add_run("• 週二 12.48km 跑步專項高質量完成 (83.0 rTSS)：9/8 跑步 1 小時 27 分 23 秒 (12.48km, 7:00/km, NGP 5:36/km, 均心 148 bpm, 均瓦 217W 3.18W/kg, 最大 457W, 脫鉤率 Pw:HR -2.69% / Spd:HR 0.07%)，距離達成率 107.6%、TSS 達成率 100.8%，間歇衝刺段步頻 182-187 spm、觸地時間 200-215ms、垂直比 6-7%，打破 5 項個人紀錄 (5 PRs)，負脫鉤展現極佳心肺抗疲勞力與著地經濟性！\n")
    elif week_num == 36:
        p1_body.add_run(f"• Build 1-1 第一建構期旗開得勝・全週圓滿高質量結算：本週正式邁入專項建構期，全週圓滿完成自行車 {bike_act_km:.2f} km、跑步 {run_act_km:.2f} km、游泳 {swim_act_km:.2f} km，三項累積總時長達 13.95 小時 (整體時間執行率 {overall_completion:.1f}%)，總 TSS 突破 800+，專項耐力、閾值衝擊、轉換適應與長距離水感全面大躍升！\n")
        p1_body.add_run("• 週日單車 Endurance 2.5 (66.02km) ＋ 長游 3,450m 高質量雙課表：9/6 單車 2h31m (107.1 TSS, 均速 26.28 km/h) 穩健 Zone 2 巡航並落實補給演練；隨後接續 3,450m 長游 (1h12m, 93.9 sTSS, 均速 2:04.5/100m)，單日累積 69.47 km、201.0 TSS，週游量正式跨越 10 公里大關 (10.05 km)！\n")
        p1_body.add_run("• 週六單車 Threshold 12x3 (70.31km) ＋ 轉換跑 1.5h (11.74km) 頂尖雙課表：9/5 單車 2h35m (NP 157W, 151.4 TSS, 均心 145 bpm, 均踏頻 86 rpm)，精準執行 3 組 95-105% FTP 閾值衝刺；下車後僅 7 分鐘無縫換鞋接續 90 分鐘長跑，嚴格遵循心率 150 bpm 以下紀律 (均心 145 bpm, 46.1 rTSS)，單日轉換合繳 197.5 TSS、82.05 km，極佳模擬 226 後段轉向抗疲勞能力！\n")
        p1_body.add_run("• 週四單車 TEMPO 2x20 (32.10km) ＋ 轉換跑 4.96km：9/3 順利吃下 65 分鐘單車 (均速 29.63 km/h) ＋ 40 分鐘轉換跑 (步頻 172 spm)，轉換神經肌肉適應極佳。\n")
        p1_body.add_run("• 週三與週五 雙長池甜甜泳課 (合計 6,600m)：9/2 游泳 70 分鐘 (均速 2:02.5/100m, 均心率 114 bpm, sTSS 97.8, 脫鉤率 -20.90% Spd:HR)；9/4 游泳 63 分鐘游出 3,150m，在低於乳酸閾值極省力狀態下維持流暢水感與核心流線型。\n")
        p1_body.add_run("• 週二 12.04km 跑步間歇與 17.32km 單車階梯間歇：9/1 跑步包含 6 組 400m 速度間歇（配速 3:57~4:09/km、均瓦 369-398W）與單車 3 組階梯推進 (171W -> 184W -> 204W 閾值衝刺)。\n")
    elif week_num == 35:
        p1_body.add_run("• Base 3-4 (Recovery) 減量與超量吸收週圓滿結算：在控制總時數的同時，維持長距離耐力與關鍵轉換刺激，疲勞控制與體感維持極佳狀態。\n")
        p1_body.add_run("• 週日跑游雙課表極佳有氧控制：8/30 晨跑 75 分鐘 (10.67km, 7:02/km, 均心 131 bpm 完美控在 140 bpm 上限內, 均瓦 227W 3.32W/kg, 脫鉤率 3.12%, rTSS 45.6)；上午接續 50m 長池游泳 2,950m (含 20 組 Drill 與 2 組 800m @ 1:56~1:57/100m 均速, sTSS 65.5)，水感與核心流線型發揮出色！\n")
        p1_body.add_run("• 週六長距離單車 89.55km ＋ 轉換跑 40 分鐘高質量完成：8/29 長騎 3:49 (NP 171W, 均心 129 bpm, 243.5 TSS) 達成率 109%，心率 80% 穩健落在 Z1-Z2；下車後無縫換鞋執行 39:49 轉換跑 (5.98km, 6:39/km, 均心 158 bpm Z2, 均瓦 240W, 步頻 170 spm)，體感滿分 5/5，完美模擬鐵人下車轉向適應！\n")
        p1_body.add_run("• 週四單車 TEMPO 56 (37.27km) 階梯漸進達標：8/27 單車 75 分鐘 (NP 148W, 148 bpm, TSS 65.0, VI 1.03) 踏頻穩在 84 rpm，高質量刺激有氧引擎。\n")
        p1_body.add_run("• 週二 Z2 有氧跑 9.79km 穩健巡航：8/26 跑步 64 分鐘 (6:34/km, 145 bpm)，步頻 174 spm，粒線體有氧打底效果優異。\n")
        p1_body.add_run("• 週三甜甜泳課 3.40km 水感延伸：8/25 游泳 71 分鐘 (2:06/100m, 136 bpm)，核心流線型支撐與划幅穩定。\n")
    else:
        # Same rule as the Markdown branch: only state what this week's
        # data actually shows; no hardcoded numbers from another week,
        # and a transition run is only reported once actually completed.
        if bike_act_km >= 90:
            p1_body.add_run(
                f"• 長距離單車扎實完成：本週單車實騎 {bike_act_km:.2f} km。\n")
        if run_act_km >= 30:
            p1_body.add_run(
                f"• 長跑順利完成：本週跑步實跑 {run_act_km:.2f} km。\n")
        if swim_act_km >= 8:
            p1_body.add_run(
                f"• 長游穩定巡航：本週游泳實游 {swim_act_km:.2f} km。\n")
        done_brick = [
            ev for ev in sorted_events
            if "轉換" in ev["summary"]
            and (ev["actual_time"] > 0 or ev["actual_dist"] > 0)
        ]
        if done_brick:
            desc = "、".join(
                f"{ev['date']:%m/%d} {ev['summary']}（"
                f"{ev['actual_dist']:.2f} km、{ev['actual_time']} 分）"
                for ev in done_brick
            )
            p1_body.add_run(
                f"• 轉換跑已完成：{desc}；下車後前 5 公里務必守住配速紀律。\n")
    
    p2 = doc.add_paragraph()
    font(p2.add_run("2. 需注意的細節與配速/功率紀律 (Key Watchpoints & Power Pacing)"), 12, True, "2E74B5")
    p2_body = doc.add_paragraph()
    p2_body.add_run("• 自行車功率控制與有氧冷卻：對標 Sub-11 藍圖 (5h30m / 約 148W)，長距離 LSD 前段克制輸出在 140W-150W，TEMPO 課表守在 155W-165W，爬坡嚴守 約 183W (85% FTP) 上限；下車前最後 10–15 公里主動降瓦至 123W–133W 並維持 85–90 rpm 高踏頻冷卻。\n")
    p2_body.add_run("• 下車轉換跑步頻與著地剛性：下車後跑步前 5 公里維持 175–180 spm 小步幅高步頻，觸地時間控制在 <270ms，垂直比 <9%，心率巡航在 145-155 bpm，保護膝蓋與全馬關節剛性。\n")
    p2_body.add_run("• 游泳長距離巡航手感定型：保持放鬆 Zone 1-2 低心率划水與核心流線型，出水前練習抬頭定位 (Sighting) 節奏，目標直指 Sub-11 1:12:00 (1:53/100m) 配速線。\n")
    
    p3 = doc.add_paragraph()
    font(p3.add_run("3. 恢復與能量補給指南 (Recovery & Fueling Protocol)"), 12, True, "2E74B5")
    p3_body = doc.add_paragraph()
    p3_body.add_run("• 補水與電解質補充：高溫與大消耗訓練後，持續每 1–2 小時補充含電解質飲品，直至尿液顏色恢復清澈淡黃。\n")
    p3_body.add_run("• 醣類與蛋白質黃金窗口：課表後 30 分鐘內充足補充碳水化合物與每公斤體重 1.5–2.0g 優質蛋白質，促進肌糖原快速回補與肌纖維修復。\n")
    p3_body.add_run("• 睡眠管理與超補償：維持每晚 8 小時優質深層睡眠，促進生長激素分泌以利神經系統吸收本週超補償效益。\n")

    doc.save(docx_path)
    print(f"DOCX report generated: {docx_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="指定日期 YYYY-MM-DD，預設為今日")
    parser.add_argument("--current-week", action="store_true", help="強制以今日所在的當週計算執行率")
    parser.add_argument("--no-sync", action="store_true", help="略過內建 calendar sync（由上游流程已完成同步時使用）")
    args = parser.parse_args()
    
    if args.current_week:
        anchor = date.today()
    elif args.date:
        anchor = date.fromisoformat(args.date)
    else:
        anchor = date.today()
        if anchor.weekday() in (0, 1, 2):  # Mon, Tue, Wed
            anchor = anchor - timedelta(days=anchor.weekday() + 1)  # Target last Sunday

    # Automatically sync first unless caller already synced
    if not args.no_sync:
        from sync_calendar import sync
        print("Syncing calendar before generating report...")
        sync()
        
    build_report(anchor)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: Execution report generation failed: {exc}", file=sys.stderr)
        sys.exit(1)
