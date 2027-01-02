import copy
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from film_director.continuity import shot_rows, timecode, validate

ROOT = Path(__file__).resolve().parents[1]

def sample():
    return json.loads((ROOT / "examples/doorway.json").read_text(encoding="utf-8"))

class ContinuityTests(unittest.TestCase):
    def test_clean_example(self):
        self.assertEqual(validate(sample()), [])

    def test_broken_example(self):
        plan = json.loads((ROOT / "examples/doorway_broken.json").read_text(encoding="utf-8"))
        codes = [issue.code for issue in validate(plan)]
        self.assertIn("GAP", codes)
        self.assertEqual(codes.count("CONTINUITY"), 2)
        self.assertIn("UNKNOWN_STATE", codes)

    def test_overlap(self):
        plan = sample()
        plan["shots"][1]["start_frame"] -= 3
        self.assertIn("OVERLAP", [i.code for i in validate(plan)])

    def test_target(self):
        plan = sample()
        plan["target_frames"] += 1
        self.assertIn("TARGET_MISMATCH", [i.code for i in validate(plan)])

    def test_exception(self):
        plan = sample()
        plan["shots"][1]["entry"]["screen_direction"] = "right to left"
        plan["shots"][1]["transition"]["exceptions"] = {"screen_direction": "Intentional reverse."}
        issues = validate(plan)
        self.assertEqual([i.code for i in issues], ["INTENTIONAL_CHANGE"])

    def test_unknown_state(self):
        plan = sample()
        plan["shots"][1]["entry"]["prop"] = None
        self.assertEqual([i.code for i in validate(plan)], ["UNKNOWN_STATE"])

    def test_time_jump_requires_reason(self):
        plan = sample()
        plan["shots"][1]["transition"] = {"type":"time_jump"}
        self.assertIn("TRANSITION_REASON", [i.code for i in validate(plan)])
        plan["shots"][1]["transition"]["reason"] = "Later that day"
        plan["shots"][1]["entry"]["prop"] = "key in drawer"
        self.assertEqual(validate(plan), [])

    def test_duplicate_id(self):
        plan = sample()
        plan["shots"][1]["id"] = plan["shots"][0]["id"]
        self.assertIn("DUPLICATE_ID", [i.code for i in validate(plan)])

    def test_invalid_frames(self):
        plan = sample()
        plan["shots"][0]["end_frame"] = True
        self.assertIn("FRAME_RANGE", [i.code for i in validate(plan)])

    def test_malformed_plan(self):
        for value in (None, [], {}, {"shots":[None]}, {"shots":[{"transition":{"type":[]}}]}):
            with self.subTest(value=value):
                self.assertTrue(any(i.severity == "ERROR" for i in validate(value)))

    def test_timecode_and_export_rows(self):
        self.assertEqual(timecode(192,24), "00:00:08:00")
        self.assertEqual(timecode(61*24+3,24), "00:01:01:03")
        self.assertEqual(sum(row["frames"] for row in shot_rows(sample())), 192)

    def test_failed_export(self):
        plan = sample()
        plan["shots"][1]["start_frame"] += 1
        with self.assertRaises(ValueError):
            shot_rows(plan)

    def test_formula_escape(self):
        from film_director.__main__ import spreadsheet_safe
        self.assertEqual(spreadsheet_safe("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(spreadsheet_safe("  @value"), "'  @value")
        self.assertEqual(spreadsheet_safe("Normal shot"), "Normal shot")
        self.assertEqual(spreadsheet_safe(192), 192)

    def test_cli(self):
        command = [sys.executable, "-m", "film_director"]
        result = subprocess.run(command + ["check", "examples/doorway.json", "--json"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["errors"],0)
        result = subprocess.run(command + ["check", "examples/doorway_broken.json"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"shots.csv"
            result = subprocess.run(command + ["export", "examples/doorway.json", str(path)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode,0)
            with path.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))),3)
        result = subprocess.run(command + ["check", "templates/shot_plan.json", "--strict"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)

if __name__ == "__main__":
    unittest.main()
