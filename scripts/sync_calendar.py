import os
import sys
import urllib.request
import re
import json
from datetime import datetime, date, timedelta
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "trainingpeaks_calendar_url.txt"
CACHE_FILE = ROOT / "data" / "raw" / "calendar_cache.json"

SEMANTIC_FIELDS = (
    "date",
    "summary",
    "uid",
    "tp_uid",
    "type",
    "planned_time",
    "actual_time",
    "planned_dist",
    "actual_dist",
    "speed",
    "pace",
    "original_plan",
)

def unfold(text):
    result = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith((" ", "\t")) and result:
            result[-1] += line[1:]
        else:
            result.append(line)
    return result

def clean(value):
    return value.replace(r"\n", "\n").replace(r"\,", ",").replace(r"\;", ";").replace(r"\\", "\\")

def parse_time_str(time_str):
    if not time_str:
        return 0
    parts = time_str.strip().split(":")
    if len(parts) == 3:
        return int(parts[0]) * 60 + int(parts[1]) + int(parts[2].split(".")[0]) / 60.0
    elif len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    else:
        try:
            return float(time_str)
        except:
            return 0

def _semantic_equal(a: dict, b: dict) -> bool:
    return all(a.get(k) == b.get(k) for k in SEMANTIC_FIELDS)


def _load_calendar_url() -> str:
    env_url = os.environ.get("TRAININGPEAKS_CALENDAR_URL", "").strip()
    if env_url:
        return re.sub(r"^webcal://", "https://", env_url, flags=re.I)
    if not CONFIG.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG}")
    url = CONFIG.read_text(encoding="utf-8").strip()
    if not url:
        raise ValueError(f"Config file is empty: {CONFIG}")
    return re.sub(r"^webcal://", "https://", url, flags=re.I)


def sync():
    url = _load_calendar_url()

    # Load existing cache (fail fast if corrupt so historical data is never wiped)
    cache = {}
    if CACHE_FILE.exists():
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        if not isinstance(cache, dict):
            raise ValueError(f"Invalid calendar cache format in {CACHE_FILE}: expected JSON object.")

    # Fetch calendar
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        text = response.read().decode("utf-8")

    if "BEGIN:VCALENDAR" not in text:
        raise ValueError("Fetched calendar payload is missing BEGIN:VCALENDAR header.")

    events = []
    current = None
    for line in unfold(text):
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT" and current is not None:
            events.append(current)
            current = None
        elif current is not None and ":" in line:
            key = line.split(":", 1)[0].split(";", 1)[0]
            if key in {"DTSTART", "SUMMARY", "DESCRIPTION", "UID"}:
                current[key] = clean(line.split(":", 1)[1])

    if not events:
        raise ValueError("Fetched TP live feed returned 0 VEVENT entries; aborting to protect existing cache.")

    print(f"Fetched {len(events)} events from TP live feed.")
    
    # Parse live events
    live_events_by_slot = defaultdict(list)
    min_live_date = None
    max_live_date = None
    
    for ev in events:
        raw_start = ev.get("DTSTART", "")
        if len(raw_start) < 8:
            continue
        dt_str = raw_start[:8]
        dt = datetime.strptime(dt_str, "%Y%m%d").date()
        if min_live_date is None or dt < min_live_date:
            min_live_date = dt
        if max_live_date is None or dt > max_live_date:
            max_live_date = dt

        summary = ev.get("SUMMARY", "")
        desc = ev.get("DESCRIPTION", "")
        tp_uid = ev.get("UID", "").strip()
        
        planned_time = 0
        actual_time = 0
        planned_dist = 0
        actual_dist = 0
        
        pt_match = re.search(r"Planned Time:\s*([\d:]+)", desc, re.I)
        at_match = re.search(r"Actual Time:\s*([\d:]+)", desc, re.I)
        pd_match = re.search(r"Distance Planned:\s*([\d\.]+)\s*(km|m)?", desc, re.I)
        ad_match = re.search(r"Actual Distance:\s*([\d\.]+)\s*(km|m)?", desc, re.I)
        
        if pt_match:
            planned_time = parse_time_str(pt_match.group(1))
        if at_match:
            actual_time = parse_time_str(at_match.group(1))
            
        if pd_match:
            planned_dist = float(pd_match.group(1))
            unit = pd_match.group(2)
            if unit == "m" or (not unit and "Swim" in summary):
                planned_dist /= 1000.0
        if ad_match:
            actual_dist = float(ad_match.group(1))
            unit = ad_match.group(2)
            if unit == "m" or (not unit and "Swim" in summary):
                actual_dist /= 1000.0
                
        speed = 0.0
        pace = ""
        speed_match = re.search(r"Speed:\s*([\d\.]+)\s*(km/h|mph)?", desc, re.I)
        pace_match = re.search(r"Pace:\s*([\d\.]+)\s*(min/km|min/mi)?", desc, re.I)
        if speed_match:
            speed = float(speed_match.group(1))
        if pace_match:
            pace_val = float(pace_match.group(1))
            mins = int(pace_val)
            secs = int(round((pace_val - mins) * 60))
            if secs == 60:
                mins += 1
                secs = 0
            pace = f"{mins}:{secs:02d} /km"

        w_type = "Other"
        if "Swim" in summary:
            w_type = "Swim"
        elif "Bike" in summary:
            w_type = "Bike"
        elif "Run" in summary:
            w_type = "Run"
        elif "Strength" in summary:
            w_type = "Strength"
        elif "Day Off" in summary:
            w_type = "Day Off"
            
        if speed > 0 and w_type == "Swim" and not pace:
            swim_pace_mins = 6.0 / speed
            sm = int(swim_pace_mins)
            ss = int(round((swim_pace_mins - sm) * 60))
            if ss == 60:
                sm += 1
                ss = 0
            pace = f"{sm}:{ss:02d} /100m"

        if "\ufffd" in summary or "Ҫ" in summary or "" in summary:
            if "3200" in summary:
                summary = "Swim: 3200 主課表：比賽配速"
            elif "3500" in summary:
                summary = "Swim: 3500 主課表：比賽配速"
            elif "Swim" in summary:
                summary = "Swim: 甜甜課表"
            elif "Day Off" in summary:
                summary = "Day Off: Build 1-4 Day Off 減量週"
            elif "Run" in summary and "30" in summary:
                summary = "Run: 轉換跑 EASY 30分鐘"
            elif "Run" in summary and ("比賽" in summary or "t" in summary):
                summary = "Run: 比賽配速 (本日重點)"
            elif "Bike" in summary and ("0.75" in summary or "IF" in summary):
                summary = "Bike: 大齒盤中上大齒 IF 0.75~0.8 (本日重點)"

        live_events_by_slot[(str(dt), w_type)].append({
            "date": str(dt),
            "summary": summary,
            "tp_uid": tp_uid,
            "type": w_type,
            "planned_time": planned_time,
            "actual_time": actual_time,
            "planned_dist": planned_dist,
            "actual_dist": actual_dist,
            "speed": speed,
            "pace": pace
        })

    # Reconstruct cache into new_cache with stable keys: YYYY-MM-DD_{type}_{idx}
    new_cache = {}
    processed_live_slots = set()
    
    # 1. Process Live Events
    for (dt_s, w_type), ev_list in sorted(live_events_by_slot.items()):
        processed_live_slots.add((dt_s, w_type))
        # Sort events deterministically (by summary, planned_time, actual_time)
        ev_list.sort(key=lambda x: (x["summary"], x["planned_time"], x["actual_time"]))
        
        for idx, ev in enumerate(ev_list):
            stable_key = f"{dt_s}_{w_type}_{idx}"
            
            # Find existing candidate in old cache to preserve original_plan and completed actual metrics
            orig_pt = ev["planned_time"]
            orig_pd = ev["planned_dist"]
            act_time = ev["actual_time"]
            act_dist = ev["actual_dist"]
            act_speed = ev.get("speed", 0.0)
            act_pace = ev.get("pace", "")
            
            # Find matching candidate in old cache
            candidate = None
            if ev.get("tp_uid"):
                for old_k, old_v in cache.items():
                    if old_v.get("tp_uid") == ev["tp_uid"]:
                        candidate = old_v
                        break
            if candidate is None:
                # Match by date, type, AND summary to prevent cross-workout contamination
                for old_k, old_v in cache.items():
                    if old_v.get("date") == dt_s and old_v.get("type") == w_type and old_v.get("summary") == ev["summary"]:
                        candidate = old_v
                        break

            if candidate:
                # Only fallback to cached planned values if live feed does not specify them
                if orig_pt == 0:
                    orig_pt = candidate.get("original_plan", {}).get("planned_time", candidate.get("planned_time", 0))
                if orig_pd == 0:
                    orig_pd = candidate.get("original_plan", {}).get("planned_dist", candidate.get("planned_dist", 0))
                # Preserve actual execution metrics if live feed hasn't populated yet
                if act_time == 0 and candidate.get("actual_time", 0) > 0:
                    act_time = candidate.get("actual_time", 0)
                if act_dist == 0 and candidate.get("actual_dist", 0) > 0:
                    act_dist = candidate.get("actual_dist", 0)
                if act_speed == 0.0 and candidate.get("speed", 0.0) > 0.0:
                    act_speed = candidate.get("speed", 0.0)
                if not act_pace and candidate.get("pace"):
                    act_pace = candidate.get("pace")
                    
            event_data = {
                "date": dt_s,
                "summary": ev["summary"],
                "uid": stable_key,
                "tp_uid": ev["tp_uid"],
                "type": w_type,
                "planned_time": ev["planned_time"],
                "actual_time": act_time,
                "planned_dist": ev["planned_dist"],
                "actual_dist": act_dist,
                "speed": act_speed,
                "pace": act_pace,
                "last_synced": datetime.now().isoformat(),
                "original_plan": {
                    "planned_time": orig_pt,
                    "planned_dist": orig_pd
                }
            }
            existing_slot = cache.get(stable_key)
            prev_match = existing_slot if isinstance(existing_slot, dict) else candidate
            if isinstance(prev_match, dict) and prev_match.get("last_synced") and _semantic_equal(event_data, prev_match):
                event_data["last_synced"] = prev_match["last_synced"]
            new_cache[stable_key] = event_data

    # 2. Process non-live historical/future events from old cache
    old_by_slot = defaultdict(list)
    for old_k, old_v in cache.items():
        dt_s = old_v.get("date")
        w_type = old_v.get("type", "Other")
        if not dt_s:
            continue
        ev_date = date.fromisoformat(dt_s)
        
        # Skip events within live date range that were NOT in live feed (unless completed)
        if min_live_date and min_live_date <= ev_date <= max_live_date:
            if (dt_s, w_type) not in processed_live_slots:
                # Unexecuted planned event deleted from TP -> omit
                if old_v.get("actual_time", 0) == 0 and old_v.get("actual_dist", 0) == 0:
                    continue
                    
        old_by_slot[(dt_s, w_type)].append(old_v)

    for (dt_s, w_type), ev_list in sorted(old_by_slot.items()):
        if (dt_s, w_type) in processed_live_slots:
            continue  # Already updated from live feed
            
        # Deduplicate multiple legacy entries for the same slot
        unique_events = {}
        for ev in ev_list:
            key_sig = (ev.get("summary"), ev.get("actual_time", 0), ev.get("actual_dist", 0), ev.get("planned_time", 0), ev.get("planned_dist", 0))
            if key_sig not in unique_events or ev.get("last_synced", "") > unique_events[key_sig].get("last_synced", ""):
                unique_events[key_sig] = ev
                
        sorted_evs = sorted(unique_events.values(), key=lambda x: (x.get("summary", ""), x.get("planned_time", 0)))
        for idx, ev in enumerate(sorted_evs):
            stable_key = f"{dt_s}_{w_type}_{idx}"
            ev["uid"] = stable_key
            new_cache[stable_key] = ev

    # Save cache atomically only if content actually changed
    if new_cache == cache:
        print(f"Sync complete. No changes detected in cache ({len(new_cache)} events).")
        return

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = CACHE_FILE.with_suffix(".json.tmp")
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(new_cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, CACHE_FILE)

    print(f"Sync complete. Total clean events in cache: {len(new_cache)}.")

if __name__ == "__main__":
    try:
        sync()
    except Exception as exc:
        print(f"ERROR: Calendar sync failed: {exc}", file=sys.stderr)
        sys.exit(1)


