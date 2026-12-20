from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, date, timedelta
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
CACHE_FILE = ROOT / "data" / "raw" / "calendar_cache.json"

def run_step(cmd_args: list[str], desc: str) -> bool:
    print(f"=== {desc} ===")
    res = subprocess.run(cmd_args, cwd=ROOT)
    if res.returncode != 0:
        print(f"ERROR: {desc} exited with code {res.returncode}", file=sys.stderr)
        return False
    return True

def verify_cache_integrity() -> bool:
    print("=== 1.5 Verifying Data Integrity & Checking Anomalies ===")
    if not CACHE_FILE.exists():
        print("ERROR: Cache file does not exist!", file=sys.stderr)
        return False

    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
    except Exception as exc:
        print(f"ERROR: Failed to parse cache file: {exc}", file=sys.stderr)
        return False

    if not isinstance(cache, dict) or not cache:
        print("ERROR: Cache file is empty or malformed!", file=sys.stderr)
        return False
        
    print(f"[Verification] Total active events in cache: {len(cache)}")
    
    # Check for duplicates by (date, type, summary, actual_time, actual_dist)
    groups = defaultdict(list)
    for uid, ev in cache.items():
        key = (ev.get("date"), ev.get("type"), ev.get("summary"), ev.get("actual_time"), ev.get("actual_dist"))
        groups[key].append(uid)
        
    dups = {k: v for k, v in groups.items() if len(v) > 1}
    if dups:
        print(f"[WARNING] Found {len(dups)} duplicate event groups in cache!")
        for (d, t, summary, at, ad), uids in dups.items():
            print(f"  - Date: {d} | Type: {t} | Summary: {summary} | ActTime: {at}m | ActDist: {ad}km ({len(uids)} entries)")
        return False
    else:
        print("[Verification] [OK] No duplicate entries found in cache.")

    # Calculate and log current week stats (Monday to Sunday)
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    
    w_events = [ev for ev in cache.values() if monday <= date.fromisoformat(ev.get("date", "1970-01-01")) <= sunday]
    run_dist = sum(ev.get("actual_dist", 0) for ev in w_events if ev.get("type") == "Run")
    bike_dist = sum(ev.get("actual_dist", 0) for ev in w_events if ev.get("type") == "Bike")
    swim_dist = sum(ev.get("actual_dist", 0) for ev in w_events if ev.get("type") == "Swim")
    
    print(f"[Verification] Current Week ({monday} ~ {sunday}) Summary:")
    print(f"  - Swim: {swim_dist:.2f} km | Bike: {bike_dist:.2f} km | Run: {run_dist:.2f} km")
    return True

def ensure_weekly_articles() -> bool:
    """當週鐵人新知檔缺失時自動抓取（2026-12-20 修：W51 因週一本機排程未產出而空白，
    每日更新原本不含抓文章步驟，導致整週空白無人發現）。抓取失敗只警告、不中斷儀表板更新。"""
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    iso_year, iso_week, _ = monday.isocalendar()
    target = ROOT / "outputs" / "weekly" / f"{iso_year}-W{iso_week:02d}_當週鐵人新知與文章整理_中文版.md"
    if target.exists():
        print(f"[WeeklyArticles] {target.name} already exists, skip fetch.")
        return True
    print(f"[WeeklyArticles] {target.name} missing, fetching weekly articles...")
    ok = run_step([sys.executable, "scripts/fetch_weekly_articles.py", "--week", today.isoformat()],
                  "2.5 Fetching Weekly Articles (missing current week)")
    if not ok or not target.exists():
        print("[WARNING] Weekly articles fetch failed; dashboard will show placeholder for this week.",
              file=sys.stderr)
    return True

def ensure_weekly_strength() -> bool:
    """當週肌力計畫缺失時自動產生（2026-12-20 修：與鐵人新知同一週一本機排程，
    W51 兩者同時缺檔；比照 ensure_weekly_articles，每日更新自動補上）。
    產生失敗只警告、不中斷儀表板更新。"""
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    iso_year, iso_week, _ = monday.isocalendar()
    target = ROOT / "outputs" / "weekly" / f"{iso_year}-W{iso_week:02d}_當週肌力訓練計畫.md"
    if target.exists():
        print(f"[WeeklyStrength] {target.name} already exists, skip generate.")
        return True
    print(f"[WeeklyStrength] {target.name} missing, generating weekly strength plan...")
    ok = run_step([sys.executable, "scripts/tp_weekly_strength.py", "--week", today.isoformat()],
                  "2.6 Generating Weekly Strength Plan (missing current week)")
    if not ok or not target.exists():
        print("[WARNING] Weekly strength generation failed; dashboard will show placeholder for this week.",
              file=sys.stderr)
    return True

def main():
    print(f"Starting Daily 8:00 PM Automation Update: {datetime.now().isoformat()}")

    steps = [
        ("1. Syncing TrainingPeaks Calendar", lambda: run_step([sys.executable, "scripts/sync_calendar.py"], "1. Syncing TrainingPeaks Calendar")),
        ("1.5 Verifying Data Integrity", verify_cache_integrity),
        ("2. Updating Current Week Execution Rate Report", lambda: run_step([sys.executable, "scripts/generate_execution_report.py", "--current-week", "--no-sync"], "2. Updating Current Week Execution Rate Report")),
        ("2.5 Ensuring Weekly Articles", ensure_weekly_articles),
        ("2.6 Ensuring Weekly Strength Plan", ensure_weekly_strength),
        ("3. Regenerating Web Dashboard & Articles", lambda: run_step([sys.executable, "scripts/generate_web_dashboard.py"], "3. Regenerating Web Dashboard & Articles")),
        ("4. Packaging to docs/ Deployment Directory", lambda: run_step([sys.executable, "scripts/package_for_web.py"], "4. Packaging to docs/ Deployment Directory")),
    ]

    for desc, fn in steps:
        if not fn():
            print(f"ABORTED: Daily Update failed at step: {desc}", file=sys.stderr)
            sys.exit(1)

    print("Daily Update Finished Successfully!")

if __name__ == "__main__":
    main()

