"""把使用者提供的歷年比賽成績 Excel 結構化為 data/processed/race_history.json。

來源：使用者 2026-12-12 提供之 Excel（鐵人賽／跑步／騎車／游泳四分頁），
本機副本 ~/workspace/training-analysis/race-history-2013-2026.xlsx。
用法：python3 scripts/build_race_history.py [xlsx 路徑]
預設輸出 data/processed/race_history.json。

異常標註（校準時排除或降權，見 estimator_226.py）：
- swim_shortened_suspected：2025 澎湖游泳 35:49，其他 226 游泳皆 1:19 以上，
  疑似縮短，不可當完整 3.8km 游泳數據。
- mountain_course：尼斯（騎 7:12:55）、蘭卡威（騎 6:38:30）山路，
  與平路賽道不可直接比。
- heat：蘭卡威炎熱，跑步 6:14:30 不代表一般水準。
- run_blowup：2022 Challenge Taiwan 跑 6:17:28、2022 墾丁 113 跑 3:30:47
  （該場騎車亦異常慢），屬爆掉場次。
- swim_time_corrected：2014 大臺北游泳欄原值「40:06:06.38」為輸入錯誤，
  以分項和對總時間驗證應為 40:06（40:06+2:06:45+1:17:56=4:04:47＝總時間）。
- transitions_not_recorded：蘭卡威未記錄 T1/T2（分項和與總時間差約 12.5 分）。
"""
from __future__ import annotations

import json
import sys
from datetime import time as dtime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "data" / "processed" / "race_history.json"
DEFAULT_XLSX = Path.home() / "workspace" / "training-analysis" / "race-history-2013-2026.xlsx"


def parse_time(value):
    """回傳 (顯示字串 H:MM:SS, 分鐘 float)；無法判讀回 (None, None)。"""
    if value is None:
        return None, None
    if isinstance(value, dtime):
        secs = value.hour * 3600 + value.minute * 60 + value.second
    else:
        text = str(value).strip()
        if not text:
            return None, None
        parts = text.split(":")
        try:
            nums = [float(p) for p in parts]
        except ValueError:
            return None, None
        if len(nums) == 3:
            secs = nums[0] * 3600 + nums[1] * 60 + nums[2]
        elif len(nums) == 2:
            secs = nums[0] * 60 + nums[1]
        else:
            return None, None
    secs = int(round(secs))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}", round(secs / 60.0, 2)


def parse_date(value):
    """8 位數 → YYYY-MM-DD；4 位數年份 → YYYY（precision=year）。"""
    if value is None:
        return None, None
    text = str(int(value)) if isinstance(value, (int, float)) else str(value).strip()
    if len(text) == 8 and text.isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:]}", "day"
    if len(text) == 4 and text.isdigit():
        return text, "year"
    return text, "unknown"


def category(distance_km, name):
    if "二鐵" in name or "兩項" in name or "二項" in name:
        return "duathlon"
    if distance_km is None:
        return "unknown"
    if distance_km >= 200:
        return "226"
    if distance_km >= 100:
        return "113"
    if distance_km >= 45:
        return "olympic"
    return "sprint"


# 以 (日期, 賽事名關鍵字) 對應異常標註；Excel 原值不動，僅加 flags/note。
FLAG_RULES = [
    ("2025-04-13", "PengHu", ["swim_shortened_suspected"],
     "游泳 35:49，其他 226 游泳皆 1:19 以上，疑似縮短；校準游泳時排除，總時間不可直接與完整 226 比較"),
    ("2025-09-14", "Nice", ["mountain_course"],
     "尼斯世錦賽山路，騎車 7:12:55 與平路賽道不可直接比；游泳 1:11:50 為 226 最快"),
    ("2023", "Langkawi", ["mountain_course", "heat", "transitions_not_recorded"],
     "蘭卡威炎熱山路，騎 6:38:30／跑 6:14:30 不代表一般水準；T1/T2 未記錄"),
    ("2022", "Challenge Taiwan", ["run_blowup"],
     "跑步 6:17:28 為爆掉場次，校準跑步時排除"),
    ("2022-10-02", "Kenting", ["run_blowup"],
     "騎 3:30:38／跑 3:30:47 全場異常慢，屬爆掉場次，校準時排除"),
    ("2014-03-15", "大臺北", ["swim_time_corrected"],
     "游泳欄原值「40:06:06.38」為輸入錯誤，修正為 40:06（分項和＝總時間驗證）"),
]


def apply_flags(entry):
    for date_key, name_key, flags, note in FLAG_RULES:
        if entry["date"] == date_key and name_key in entry["name"]:
            entry["flags"] = flags
            entry["note"] = note
            return
    entry["flags"] = []
    entry["note"] = ""


def build(xlsx_path: Path) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    data = {
        "source": "使用者 2026-12-12 提供之歷年比賽成績 Excel（鐵人賽／跑步／騎車／游泳）",
        "generated_by": "scripts/build_race_history.py",
        "triathlon": [],
        "running": [],
        "cycling": [],
        "swimming": [],
    }

    ws = wb["鐵人賽"]
    for row in list(ws.iter_rows(values_only=True))[1:]:
        date_raw, name, dist = row[0], row[1], row[2]
        if not name or str(name).startswith("http"):
            continue
        date_str, precision = parse_date(date_raw)
        entry = {
            "date": date_str,
            "date_precision": precision,
            "name": str(name).strip(),
            "distance_km": dist,
            "category": category(dist, str(name)),
        }
        for key, idx in [("swim", 4), ("t1", 5), ("bike", 6), ("t2", 7),
                         ("run", 8), ("total", 10)]:
            disp, mins = parse_time(row[idx])
            entry[key] = disp
            entry[f"{key}_mins"] = mins
        # 2014 大臺北游泳欄修正（見檔頭說明）
        if entry["date"] == "2014-03-15" and "大臺北" in entry["name"]:
            entry["swim"], entry["swim_mins"] = "0:40:06", round(2406 / 60.0, 2)
        apply_flags(entry)
        data["triathlon"].append(entry)

    for sheet, key in [("跑步", "running"), ("騎車", "cycling"), ("游泳", "swimming")]:
        ws = wb[sheet]
        for row in list(ws.iter_rows(values_only=True))[1:]:
            date_raw, name, dist, tval = row[0], row[1], row[2], row[4]
            if not name:
                continue
            date_str, precision = parse_date(date_raw)
            disp, mins = parse_time(tval)
            data[key].append({
                "date": date_str,
                "date_precision": precision,
                "name": str(name).strip(),
                "distance_km": dist,
                "time": disp,
                "time_mins": mins,
            })

    for key in ("triathlon", "running", "cycling", "swimming"):
        data[key].sort(key=lambda e: e["date"] or "")
    return data


if __name__ == "__main__":
    xlsx = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX
    result = build(xlsx)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"written {OUT_FILE}: triathlon={len(result['triathlon'])} "
          f"running={len(result['running'])} cycling={len(result['cycling'])} "
          f"swimming={len(result['swimming'])}")
