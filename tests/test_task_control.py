"""Synthetic fixtures only; tests never open an agent or connect a service."""
import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_tasks", REPO / "tools/check_tasks.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
NOW = datetime.fromisoformat("2026-01-02T12:00:00+08:00")


class TaskCards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tasks = self.root / "workspace/tasks"
        self.tasks.mkdir(parents=True)
        self.output = self.root / "workspace/demo.txt"
        self.output.write_text("6/8=75%; 9/10=90%\n", encoding="utf-8")
        self.hash = hashlib.sha256(self.output.read_bytes()).hexdigest()
        self.card = json.loads((REPO / "workspace/templates/task.json").read_text(encoding="utf-8"))
        self.card.update(task_id="demo-report", project_id="demo-project", owner="writer",
                         goal="核對兩週完成率", deliverable="workspace/demo.txt",
                         state="closed", revision="demo-v1", verification_stage="verified",
                         independent_review_required=True, quality="met", next_step="無")
        self.card["acceptance"] = [{"criterion": "兩個分母與結果一致", "result": "pass",
                                    "detail": "6/8=75%,9/10=90%"}]
        self.card["evidence"] = [
            {"kind": "artifact", "revision": "demo-v1", "actor": "writer",
             "at": "2026-01-01T09:00:00+08:00", "detail": "同版摘要",
             "path": "workspace/demo.txt", "sha256": self.hash},
            {"kind": "verified", "revision": "demo-v1", "actor": "reader",
             "at": "2026-01-01T09:02:00+08:00", "detail": "獨立重算和讀回"}
        ]

    def run_card(self):
        return check.check_card(self.card, self.root, "demo-report.json", NOW)

    def add_observed(self):
        self.card["evidence"].append({"kind": "observed", "revision": "demo-v1", "actor": "worker",
                                      "at": "2026-01-01T09:03:00+08:00", "detail": "虛構自然班次",
                                      "run_id": "demo-001"})
        self.card["verification_stage"] = "observed"

    def add_consumed(self):
        self.card["evidence"].append({"kind": "consumed", "revision": "demo-v1", "actor": "consumer",
                                      "at": "2026-01-01T09:04:00+08:00", "detail": "虛構接收測試",
                                      "receipt_id": "demo-002"})
        self.card["verification_stage"] = "consumed"

    def test_clean_no_tasks(self):
        self.assertEqual(check.check_directory(self.root, NOW), ({}, []))
        self.tasks.rmdir()
        self.assertEqual(check.check_directory(self.root, NOW), ({}, []))

    def test_planned_template_valid(self):
        t = json.loads((REPO / "workspace/templates/task.json").read_text(encoding="utf-8"))
        self.assertEqual(check.check_card(t, self.root, "replace-me.json", NOW)["state"], "planned")

    def test_synthetic_one_off_closed(self):
        p = self.tasks / "demo-report.json"
        p.write_text(json.dumps(self.card), encoding="utf-8")
        records, errors = check.check_directory(self.root, NOW)
        self.assertEqual(errors, [])
        self.assertEqual(records[p.name]["verification_stage"], "verified")

    def test_file_existence_not_enough(self):
        self.card.update(verification_stage="artifact", evidence=self.card["evidence"][:1])
        with self.assertRaisesRegex(ValueError, "最低驗收階梯"):
            self.run_card()

    def test_failure_not_closed_as_success(self):
        self.card["acceptance"][0]["result"] = "fail"
        with self.assertRaisesRegex(ValueError, "未通過驗收清單"):
            self.run_card()

    def test_negative_research_conclusion_allowed(self):
        self.card["quality"] = "not_met"
        self.assertEqual(self.run_card()["quality"], "not_met")
        self.card["deployment"] = "deployed"
        self.assertTrue(self.run_card()["warnings"])

    def test_wrong_version_fails(self):
        self.card["evidence"][1]["revision"] = "demo-v0"
        with self.assertRaisesRegex(ValueError, "版本不一致"):
            self.run_card()

    def test_reviewer_independent(self):
        self.card["evidence"][1]["actor"] = " Writer "
        with self.assertRaisesRegex(ValueError, "非主責"):
            self.run_card()

    def test_runtime_observed_and_handoff_gate(self):
        self.card["mode"] = "runtime_handoff"
        with self.assertRaisesRegex(ValueError, "最低驗收階梯"):
            self.run_card()
        self.add_observed()
        with self.assertRaisesRegex(ValueError, "最低驗收階梯"):
            self.run_card()
        self.add_consumed()
        self.assertEqual(self.run_card()["verification_stage"], "consumed")
        self.card["evidence"] = [e for e in self.card["evidence"] if e["kind"] != "observed"]
        with self.assertRaisesRegex(ValueError, "自然執行"):
            self.run_card()

    def test_handoff_not_runtime(self):
        self.card["mode"] = "handoff"
        self.add_consumed()
        self.assertEqual(self.run_card()["verification_stage"], "consumed")
        self.card["evidence"][-1]["actor"] = "writer"
        with self.assertRaisesRegex(ValueError, "實際接收方"):
            self.run_card()

    def test_missing_run_id(self):
        self.card["mode"] = "runtime"
        self.add_observed()
        del self.card["evidence"][-1]["run_id"]
        with self.assertRaisesRegex(ValueError, "run_id"):
            self.run_card()

    def test_modified_artifact_rejected(self):
        self.output.write_text("10%", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "雜湊不一致"):
            self.run_card()

    def test_path_traversal_rejected(self):
        for path in ("../private.txt", "workspace/../private.txt", "/private.txt", "C:/private.txt",
                     "workspace/.env", "workspace/conflicts/x", "workspace/api.key"):
            self.card["evidence"][0]["path"] = path
            with self.assertRaises(ValueError):
                self.run_card()

    def test_symlink_rejected(self):
        symlink = self.root / "workspace/symbolic"
        try:
            symlink.symlink_to(self.output)
        except OSError:
            self.skipTest("此平台沒有建立 symlink 權限")
        self.card["evidence"][0]["path"] = "workspace/symbolic"
        with self.assertRaisesRegex(ValueError, "符號連結"):
            self.run_card()

    def test_fresh_at_acceptance_not_a_day_later(self):
        self.card.update(source_policy="required", sources=[
            {"source_id": "demo", "data_as_of": "2026-01-01T08:00:00+08:00",
             "checked_at": "2026-01-01T08:30:00+08:00", "max_age_hours": 2}])
        self.assertEqual(self.run_card()["warnings"], [])
        self.card["sources"][0]["max_age_hours"] = 1
        with self.assertRaisesRegex(ValueError, "來源已過期"):
            self.run_card()

    def test_in_progress_source_checked_after_artifact(self):
        self.card.update(state="in_progress", verification_stage="artifact",
                         evidence=self.card["evidence"][:1], source_policy="required",
                         sources=[{"source_id": "demo", "data_as_of": "2026-01-02T08:00:00+08:00",
                                   "checked_at": "2026-01-02T08:30:00+08:00", "max_age_hours": 24}])
        self.assertEqual(self.run_card()["warnings"], [])

    def test_missing_required_source(self):
        self.card["source_policy"] = "required"
        with self.assertRaisesRegex(ValueError, "缺必要來源"):
            self.run_card()

    def test_invalid_source_clock(self):
        self.card.update(source_policy="required", sources=[
            {"source_id": "demo", "data_as_of": "2026-01-01T08:00:00+08:00",
             "checked_at": "2026-01-01T10:00:00+08:00", "max_age_hours": 24}])
        with self.assertRaisesRegex(ValueError, "順序"):
            self.run_card()

    def test_timestamp_needs_zone_and_cannot_be_future(self):
        for t in ("2026-01-01T09:01:00", "2026-01-03T12:00:00+08:00"):
            self.card["evidence"][1]["at"] = t
            with self.assertRaises(ValueError):
                self.run_card()

    def test_complete_metrics(self):
        m = {"assigned": 100, "accepted": 90, "autonomous_accepted": 70, "attempts": 105,
             "cost_total": 30, "cost_currency": "TWD", "cost_scope": "complete",
             "wall_hours": 2, "tokens": 50_000, "gpu_hours": None}
        self.card["metrics"] = m
        actual = self.run_card()["metrics"]
        self.assertEqual(actual["acceptance_rate"], .9)
        self.assertEqual(actual["autonomous_rate"], .7)
        self.assertAlmostEqual(actual["cost_per_accepted"], 30/90)
        self.assertEqual(actual["accepted_per_wall_hour"], 45)
        self.assertIsNone(actual["gpu_hours_per_accepted"])

    def test_partial_or_zero_unknown_not_fabricated(self):
        m = {"assigned": 100, "accepted": 10, "cost_total": 5, "cost_currency": "TWD",
             "cost_scope": "partial", "wall_hours": 0}
        self.assertIsNone(check.calculate_metrics(m)["cost_per_accepted"])
        self.assertIsNone(check.calculate_metrics(m)["accepted_per_wall_hour"])
        m.update(cost_scope="complete", accepted=0)
        self.assertIsNone(check.calculate_metrics(m)["cost_per_accepted"])

    def test_metrics_validation(self):
        for m in ({"assigned": 1, "accepted": 2}, {"accepted": 1, "autonomous_accepted": 2},
                  {"assigned": True}, {"cost_total": float("nan")}, {"cost_scope": "complete"}):
            with self.assertRaises(ValueError):
                check.calculate_metrics(m)

    def test_duplicates_and_malformed_card_reported(self):
        p = self.tasks / "demo-report.json"
        p.write_text('{"task_id":"first","task_id":"second"}', encoding="utf-8")
        records, errors = check.check_directory(self.root, NOW)
        self.assertEqual(records, {})
        self.assertEqual(errors, [(p.name, "JSON 欄位重複")])
        p.write_text("{", encoding="utf-8")
        self.assertEqual(check.check_directory(self.root, NOW)[1], [(p.name, "JSONDecodeError")])

    def test_filename_id_must_match(self):
        with self.assertRaisesRegex(ValueError, "檔名"):
            check.check_card(self.card, self.root, "other.json", NOW)


if __name__ == "__main__":
    unittest.main()
