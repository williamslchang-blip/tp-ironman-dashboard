#!/usr/bin/env python3
"""單車速度 <-> FTP 指數回代驗證。

驗證 docs/predictor/engine.js 的平路速度公式

    estFlatKmh = 32.7 * (targetWatts / 141.5) ** alpha * (68 / 體重) ** 0.06 * aeroFactor

中的指數 alpha（現行值 0.175，理論平路空力值約 0.33）是否符合使用者的
戶外長騎實測數據。

數據來源：
  - data/processed/validated_long_rides.json：已驗證的戶外長騎資料庫
    （tp-new-activity-watch 排程在新戶外長騎出現時追加）。
  - data/processed/measured_sessions_*.json：逐場實測檔，掃描其中符合
    長騎定義的單車場次（須有功率與均速欄位才採計）。

長騎定義：戶外單車，距離 >= 50 km 且時間 >= 90 分鐘，須有功率
（NP 優先，均瓦亦可）與均速。虛擬騎乘（Zwift 模擬速度）一律排除；
低胎壓等已知干擾標註於 flags，仍進主估計（樣本少時先標註、不直接
剔除），由決策門檻處理不確定性。

決策規則（保守門檻，全部滿足才建議修改，否則一律維持現行值）：
  1. 有效戶外長騎至少 4 場（MIN_VALID_RIDES）。
  2. 隱含指數穩定：成對隱含指數（NP 法）的四分位距 IQR <= 0.15。
  3. 誤差範圍明確排除現行值：均速 ±0.4 km/h 敏感度區間完全不含現行指數。
  4. 中位數與現行值差距至少 0.05。
  建議的新指數 = 成對隱含指數中位數（NP 法），四捨五入至 3 位小數，
  夾在 [0.10, 0.40] 區間內。絕對不要憑理論改指數。

用法：
  python3 scripts/validate_bike_exponent.py [--json]

輸出人類可讀摘要與 JSON 結果；成功執行一律 exit 0（建議寫在
recommendation 欄位），執行錯誤（讀不到引擎公式或數據檔）exit 1。
"""

import json
import math
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ENGINE_JS = REPO / "docs" / "predictor" / "engine.js"
RIDES_JSON = REPO / "data" / "processed" / "validated_long_rides.json"

# --- 決策門檻（見模組 docstring；改動門檻需經使用者同意）---
SPEED_ERROR_KMH = 0.4   # 均速量測／路況誤差，敏感度分析用
MIN_VALID_RIDES = 4     # 建議修改所需的最少有效戶外長騎場次
MAX_IQR = 0.15          # 成對隱含指數 IQR 上限（穩定性）
MIN_DELTA = 0.05        # 中位數與現行值差距下限
CANDIDATE_THEORY = 0.33  # 理論平路空力指數，僅供對照，不作為修改目標
CLAMP = (0.10, 0.40)    # 建議新指數的合理區間
DEFAULT_EXPONENT = 0.175
MIN_LONG_RIDE_KM = 50.0
MIN_LONG_RIDE_MIN = 90.0


def parse_engine():
    """從 engine.js 讀出現行指數與錨點（32.7 km/h @ 141.5W）。"""
    text = ENGINE_JS.read_text(encoding="utf-8")
    m = re.search(r"Math\.pow\(targetWatts / 141\.5,\s*([0-9.]+)\)", text)
    if not m:
        raise RuntimeError(f"無法從 {ENGINE_JS} 解析出現行指數")
    return float(m.group(1)), 32.7, 141.5


def load_rides():
    """讀取有效長騎與排除清單。回傳 (rides, excluded, scanned_counts)。"""
    store = json.loads(RIDES_JSON.read_text(encoding="utf-8"))
    rides = list(store.get("rides", []))
    excluded = list(store.get("excluded", []))
    scanned = {"measured_files": 0, "bike_sessions": 0, "qualified": 0}
    seen = {(r.get("date"), r.get("route") or r.get("title")) for r in rides}

    for path in sorted((REPO / "data" / "processed").glob("measured_sessions_*.json")):
        scanned["measured_files"] += 1
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        for s in data.get("sessions", []):
            if s.get("sport") != "Bike":
                continue
            scanned["bike_sessions"] += 1
            speed = s.get("avg_speed_kmh") or s.get("avg_speed")
            np_w = s.get("np_w")
            avg_w = s.get("avg_power_w")
            dist = s.get("actual_km") or 0
            mins = s.get("actual_minutes") or 0
            if not speed or (not np_w and not avg_w):
                continue  # 無功率或無速度，不採計
            if dist < MIN_LONG_RIDE_KM or mins < MIN_LONG_RIDE_MIN:
                continue  # 不符長騎定義
            if s.get("virtual"):
                excluded.append({"date": s.get("date"), "title": s.get("title"),
                                 "reason": "虛擬騎乘，measured_sessions 標註"})
                continue
            key = (s.get("date"), s.get("title"))
            if key in seen:
                continue
            seen.add(key)
            rides.append({
                "date": s.get("date"),
                "route": s.get("title"),
                "distance_km": dist,
                "duration_min": mins,
                "avg_power_w": avg_w,
                "np_w": np_w,
                "avg_speed_kmh": speed,
                "ftp_w": s.get("ftp_w", 205),
                "flags": s.get("flags", []),
                "source": f"{path.name}",
            })
            scanned["qualified"] += 1
    return rides, excluded, scanned


def implied_alpha(p1, v1, p2, v2):
    """兩場數據的隱含指數 alpha = ln(v2/v1) / ln(p2/p1)。"""
    if p1 <= 0 or p2 <= 0 or v1 <= 0 or v2 <= 0 or p1 == p2:
        return None
    return math.log(v2 / v1) / math.log(p2 / p1)


def pairwise_alphas(rides, power_key):
    """所有場次配對的隱含指數（指定功率欄位）。"""
    out = []
    for i in range(len(rides)):
        for j in range(i + 1, len(rides)):
            p1, p2 = rides[i].get(power_key), rides[j].get(power_key)
            v1, v2 = rides[i]["avg_speed_kmh"], rides[j]["avg_speed_kmh"]
            if p1 is None or p2 is None:
                continue
            a = implied_alpha(p1, v1, p2, v2)
            if a is not None:
                out.append(a)
    return out


def median_alpha(rides, power_key, speed_override=None):
    """中位數成對隱含指數；speed_override 為 {index: speed} 時以該速度計算。"""
    use = []
    for idx, r in enumerate(rides):
        c = dict(r)
        if speed_override and idx in speed_override:
            c["avg_speed_kmh"] = speed_override[idx]
        use.append(c)
    alphas = pairwise_alphas(use, power_key)
    return statistics.median(alphas) if alphas else None


def sensitivity_range(rides, power_key):
    """逐場均速 ±0.4 km/h 的敏感度區間（中位數隱含指數的擺動範圍）。"""
    base = median_alpha(rides, power_key)
    if base is None:
        return None
    vals = [base]
    for idx in range(len(rides)):
        for delta in (+SPEED_ERROR_KMH, -SPEED_ERROR_KMH):
            v = rides[idx]["avg_speed_kmh"] + delta
            if v <= 0:
                continue
            m = median_alpha(rides, power_key, {idx: v})
            if m is not None:
                vals.append(m)
    return min(vals), max(vals)


def iqr(values):
    """四分位距（inclusive 四分位）。"""
    if len(values) < 2:
        return None
    q = statistics.quantiles(values, n=4, method="inclusive")
    return q[2] - q[0]


def anchor_check(rides, exponent, anchor_speed=32.7, anchor_watts=141.5):
    """錨點診斷（僅供參考，不進決策）：模型在每場均瓦下的平路預測速度 vs 實測均速。

    差距反映錨點（藍圖 141.5W -> 32.7 km/h）與路線條件（起伏、紅綠燈、
    跟騎、風向），不是指數問題；在錨點處任何指數都給出相同速度。
    """
    out = []
    for r in rides:
        p = r.get("avg_power_w")
        if not p:
            continue
        pred = anchor_speed * (p / anchor_watts) ** exponent
        out.append({
            "date": r["date"],
            "avg_power_w": p,
            "predicted_flat_kmh": round(pred, 2),
            "actual_kmh": r["avg_speed_kmh"],
            "gap_kmh": round(r["avg_speed_kmh"] - pred, 2),
        })
    return out


def main(argv):
    as_json = "--json" in argv
    try:
        current, anchor_speed, anchor_watts = parse_engine()
    except (OSError, RuntimeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    rides, excluded, scanned = load_rides()
    n = len(rides)
    flagged = [r["date"] for r in rides if r.get("flags")]

    np_alphas = pairwise_alphas(rides, "np_w")
    avg_alphas = pairwise_alphas(rides, "avg_power_w")
    np_median = statistics.median(np_alphas) if np_alphas else None
    avg_median = statistics.median(avg_alphas) if avg_alphas else None
    np_iqr = iqr(np_alphas)
    sens = sensitivity_range(rides, "np_w")

    # --- 保守決策：四項門檻全滿足才建議修改 ---
    reasons = []
    if n < MIN_VALID_RIDES:
        reasons.append(f"有效長騎僅 {n} 場，未達至少 {MIN_VALID_RIDES} 場門檻")
    if np_iqr is None:
        reasons.append("成對隱含指數不足，無法評估穩定性")
    elif np_iqr > MAX_IQR:
        reasons.append(f"隱含指數不穩定（IQR {np_iqr:.3f} > {MAX_IQR}）")
    if sens is None:
        reasons.append("無法計算敏感度區間")
    elif sens[0] <= current <= sens[1]:
        reasons.append(f"敏感度區間 [{sens[0]:.3f}, {sens[1]:.3f}] 涵蓋現行值 {current}")
    if np_median is None:
        reasons.append("無 NP 法隱含指數中位數")
    elif abs(np_median - current) < MIN_DELTA:
        reasons.append(f"中位數 {np_median:.3f} 與現行值差距 < {MIN_DELTA}")

    if reasons:
        recommendation = "KEEP"
        new_value = current
    else:
        recommendation = "CHANGE"
        new_value = round(min(max(np_median, CLAMP[0]), CLAMP[1]), 3)

    result = {
        "current_exponent": current,
        "theory_exponent": CANDIDATE_THEORY,
        "anchor": {"speed_kmh": anchor_speed, "watts": anchor_watts},
        "n_valid_rides": n,
        "flagged_rides": flagged,
        "excluded_count": len(excluded),
        "scanned": scanned,
        "implied_alpha_np_median": round(np_median, 3) if np_median is not None else None,
        "implied_alpha_np_all": [round(a, 3) for a in np_alphas],
        "implied_alpha_np_iqr": round(np_iqr, 3) if np_iqr is not None else None,
        "implied_alpha_avg_median": round(avg_median, 3) if avg_median is not None else None,
        "implied_alpha_avg_all": [round(a, 3) for a in avg_alphas],
        "sensitivity_range_np": [round(sens[0], 3), round(sens[1], 3)] if sens else None,
        "sensitivity_speed_error_kmh": SPEED_ERROR_KMH,
        "anchor_check": anchor_check(rides, current, anchor_speed, anchor_watts),
        "recommendation": recommendation,
        "recommended_exponent": new_value,
        "keep_reasons": reasons,
        "rides": [
            {k: r.get(k) for k in ("date", "route", "distance_km", "duration_min",
                                    "avg_power_w", "np_w", "avg_speed_kmh", "flags")}
            for r in rides
        ],
    }

    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("=== 單車速度↔FTP 指數回代驗證 ===")
    print(f"現行指數：{current}（理論平路空力值約 {CANDIDATE_THEORY}，僅供對照）")
    print(f"錨點：{anchor_watts}W -> {anchor_speed} km/h")
    print(f"有效戶外長騎：{n} 場" + (f"（含干擾標註：{', '.join(flagged)}）" if flagged else ""))
    print(f"排除：{len(excluded)} 筆（虛擬騎乘等）；掃描實測檔 {scanned['measured_files']} 個、"
          f"單車場次 {scanned['bike_sessions']} 筆、新採計 {scanned['qualified']} 筆")
    print(f"隱含指數中位數：NP 法 {result['implied_alpha_np_median']}，"
          f"均瓦法 {result['implied_alpha_avg_median']}")
    print(f"NP 法成對值：{result['implied_alpha_np_all']}，IQR {result['implied_alpha_np_iqr']}")
    print(f"敏感度區間（均速 ±{SPEED_ERROR_KMH} km/h）：{result['sensitivity_range_np']}")
    for a in result["anchor_check"]:
        print(f"錨點診斷 {a['date']}：均瓦 {a['avg_power_w']}W 模型預測平路 "
              f"{a['predicted_flat_kmh']} km/h，實測 {a['actual_kmh']} km/h（差距 {a['gap_kmh']}）")
    print(f"建議：{recommendation}（指數 {new_value}）")
    for r in reasons:
        print(f"  - 維持理由：{r}")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
