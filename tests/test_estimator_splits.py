"""分項和＝總數：226 / 70.3 / 澎湖三情境（2026-12-10 新增，稽核 B3）.

以格式化後的分項（HH:MM）加總，與格式化後的中位數比較；因各分項
四捨五入到分鐘，允許誤差 2 分鐘。
"""
import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.estimator_226 import calculate_dynamic_226_estimate


def _to_mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _splits_sum(splits):
    return sum(_to_mins(v) for v in splits.values())


class TestSplitsSumToTotal(unittest.TestCase):
    def test_20261207_window(self):
        res = calculate_dynamic_226_estimate(date(2026, 12, 7))
        cases = [
            ("226 opt", res["opt_splits"], res["optimistic_mid"]),
            ("226 neu", res["neu_splits"], res["neutral_mid"]),
            ("226 con", res["con_splits"], res["conservative_mid"]),
            ("703 opt", res["opt_splits_703"], res["optimistic_mid_703"]),
            ("703 neu", res["neu_splits_703"], res["neutral_mid_703"]),
            ("703 con", res["con_splits_703"], res["conservative_mid_703"]),
        ]
        penghu = res["penghu_226_estimate"]
        for label, text in [
            ("penghu opt", penghu["optimistic"]),
            ("penghu neu", penghu["neutral"]),
            ("penghu con", penghu["conservative"]),
        ]:
            mid = text.split("中位: ")[1].rstrip(")")
            key = {"penghu opt": "opt_splits", "penghu neu": "neu_splits",
                   "penghu con": "con_splits"}[label]
            cases.append((label, penghu[key], mid))
        for label, splits, mid in cases:
            with self.subTest(label=label):
                self.assertLessEqual(
                    abs(_splits_sum(splits) - _to_mins(mid)), 2,
                    f"{label}: splits sum {_splits_sum(splits)} vs mid {_to_mins(mid)}")


if __name__ == "__main__":
    unittest.main()
