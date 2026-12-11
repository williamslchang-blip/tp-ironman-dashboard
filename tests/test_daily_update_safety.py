import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import package_for_web
import sync_calendar


class TestDailyUpdateSafety(unittest.TestCase):
    def test_sync_calendar_uses_dynamic_repo_root(self):
        self.assertEqual(sync_calendar.ROOT, ROOT)
        self.assertEqual(sync_calendar.CONFIG, ROOT / "config" / "trainingpeaks_calendar_url.txt")
        self.assertEqual(sync_calendar.CACHE_FILE, ROOT / "data" / "raw" / "calendar_cache.json")

    def test_sync_calendar_fails_fast_when_config_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_cfg = Path(tmp) / "missing.txt"
            with mock.patch.object(sync_calendar, "CONFIG", missing_cfg), \
                 mock.patch.dict("os.environ", {}, clear=False):
                with mock.patch.dict("os.environ", {"TRAININGPEAKS_CALENDAR_URL": ""}):
                    with self.assertRaises(FileNotFoundError):
                        sync_calendar.sync()

    def test_sync_calendar_fails_fast_on_empty_feed_and_preserves_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = tmp_path / "url.txt"
            cfg.write_text("https://example.com/cal.ics", encoding="utf-8")
            cache_file = tmp_path / "calendar_cache.json"
            original = {"2026-12-10_Run_0": {"date": "2026-12-10", "type": "Run", "summary": "Run: Easy"}}
            cache_file.write_text(json.dumps(original), encoding="utf-8")

            fake_resp = mock.MagicMock()
            fake_resp.__enter__.return_value.read.return_value = b"BEGIN:VCALENDAR\nEND:VCALENDAR\n"

            with mock.patch.object(sync_calendar, "CONFIG", cfg), \
                 mock.patch.object(sync_calendar, "CACHE_FILE", cache_file), \
                 mock.patch.dict("os.environ", {"TRAININGPEAKS_CALENDAR_URL": ""}), \
                 mock.patch("urllib.request.urlopen", return_value=fake_resp):
                with self.assertRaises(ValueError):
                    sync_calendar.sync()

            self.assertEqual(json.loads(cache_file.read_text(encoding="utf-8")), original)

    def test_sync_calendar_preserves_last_synced_when_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = tmp_path / "url.txt"
            cfg.write_text("https://example.com/cal.ics", encoding="utf-8")
            cache_file = tmp_path / "calendar_cache.json"
            original = {
                "2026-12-10_Run_0": {
                    "date": "2026-12-10",
                    "summary": "Run: Easy",
                    "uid": "2026-12-10_Run_0",
                    "tp_uid": "tp-123",
                    "type": "Run",
                    "planned_time": 60,
                    "actual_time": 60,
                    "planned_dist": 10.0,
                    "actual_dist": 10.0,
                    "speed": 10.0,
                    "pace": "6:00 /km",
                    "last_synced": "2026-12-10T20:00:00",
                    "original_plan": {"planned_time": 60, "planned_dist": 10.0},
                }
            }
            cache_file.write_text(json.dumps(original, ensure_ascii=False, indent=2), encoding="utf-8")

            ics = (
                "BEGIN:VCALENDAR\n"
                "BEGIN:VEVENT\n"
                "DTSTART:20261210\n"
                "UID:tp-123\n"
                "SUMMARY:Run: Easy\n"
                "DESCRIPTION:Planned Time: 1:00\\nActual Time: 1:00\\n"
                "Distance Planned: 10.0 km\\nActual Distance: 10.0 km\\n"
                "Speed: 10.0 km/h\\nPace: 6.0 min/km\n"
                "END:VEVENT\n"
                "END:VCALENDAR\n"
            ).encode("utf-8")
            fake_resp = mock.MagicMock()
            fake_resp.__enter__.return_value.read.return_value = ics

            with mock.patch.object(sync_calendar, "CONFIG", cfg), \
                 mock.patch.object(sync_calendar, "CACHE_FILE", cache_file), \
                 mock.patch.dict("os.environ", {"TRAININGPEAKS_CALENDAR_URL": ""}), \
                 mock.patch("urllib.request.urlopen", return_value=fake_resp):
                sync_calendar.sync()

            after = json.loads(cache_file.read_text(encoding="utf-8"))
            self.assertEqual(after["2026-12-10_Run_0"]["last_synced"], "2026-12-10T20:00:00")

    def test_package_for_web_requires_core_outputs_and_mirrors_docs_predictor(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outputs = tmp_path / "outputs"
            docs = tmp_path / "docs"
            outputs.mkdir()
            (docs / "predictor").mkdir(parents=True)
            (docs / "predictor" / "engine.js").write_text("// canonical", encoding="utf-8")

            with mock.patch.object(package_for_web, "OUTPUTS", outputs), \
                 mock.patch.object(package_for_web, "DOCS", docs):
                with self.assertRaises(FileNotFoundError):
                    package_for_web.package_web()

                (outputs / "index.html").write_text("<html></html>", encoding="utf-8")
                (outputs / "weekly_articles.html").write_text("<html></html>", encoding="utf-8")
                (outputs / "weekly-review.js").write_text("// js", encoding="utf-8")
                package_for_web.package_web()

                self.assertEqual((outputs / "predictor" / "engine.js").read_text(encoding="utf-8"), "// canonical")
                self.assertEqual((docs / "index.html").read_text(encoding="utf-8"), "<html></html>")


if __name__ == "__main__":
    unittest.main()
