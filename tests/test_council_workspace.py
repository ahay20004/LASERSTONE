import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from council_workspace import CouncilWorkspace, QUESTIONS

class WorkspaceTests(unittest.TestCase):
    def test_local_dialogue_keeps_reviews_and_project_gates_separate(self):
        workspace = CouncilWorkspace()
        engines, memory, reviews, raman = QUESTIONS
        self.assertEqual(workspace.answer(reviews)["result"]["review_status"], "NO_SESSION")
        before = workspace.convene({"id": "T1", "summary": "Local science review", "specialties": ["physics"]})
        batch = dict(registered_count=7, analyzed_count=7, complete=True, status="HOLD", private="unlisted")
        with patch("local_scientific_bridge.evaluate_registered_records", return_value=batch):
            answer = workspace.answer(engines)
        self.assertEqual(answer["result"]["analyzed_count"], 7)
        self.assertNotIn("private", answer["result"])
        self.assertFalse(answer["external_agent_run"])
        self.assertFalse(answer["execution_authorized"])
        receipts = [{"project_id": None}, {"project_id": "LS-RAMAN-01"}]
        with patch("local_research_workbench.list_memory", return_value=receipts):
            self.assertEqual(workspace.answer(memory)["result"]["receipts"], receipts[1:])
        self.assertEqual(workspace.answer(raman)["result"]["gates"]["publication"], "HOLD")
        with self.assertRaises(ValueError):
            workspace.answer("unlisted request")
        self.assertEqual(workspace.snapshot(), before)

    def test_lifecycle(self):
        w = CouncilWorkspace()
        s = w.convene({"id":"T1","summary":"Physics review","specialties":["physics"]})
        s["execution_authorized"] = True
        self.assertFalse(w.snapshot()["execution_authorized"])
        with self.assertRaises(ValueError):
            w.human_decision("approve","premature")
        w.submit_review({"reviewer":"physics","position":"approve","reason":"checked","evidence":["test"]})
        s = w.human_decision("approve","review recorded")
        self.assertEqual(s["human_decision"],"APPROVE")
        self.assertFalse(s["execution_authorized"])
        with self.assertRaises(ValueError):
            w.convene({"id":"T2","summary":"new"})

    def test_no_task(self):
        w = CouncilWorkspace()
        with self.assertRaises(ValueError):
            w.submit_review({})
        with self.assertRaises(ValueError):
            w.human_decision("approve","none")

    def test_session_replay(self):
        w = CouncilWorkspace()
        w.convene({"id":"T1","summary":"Physics","specialties":["physics"]})
        w.submit_review({"reviewer":"physics","position":"approve","reason":"checked","evidence":["test"]})
        w.human_decision("approve","reviewed")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "session.json"
            w.export(p)
            with self.assertRaises(FileExistsError):
                w.export(p)
            self.assertEqual(CouncilWorkspace().restore(p), w.snapshot())
            forged = json.loads(p.read_text(encoding="utf-8"))
            forged["execution_authorized"] = True
            p.write_text(json.dumps(forged), encoding="utf-8")
            empty = CouncilWorkspace()
            with self.assertRaises(ValueError):
                empty.restore(p)
            self.assertIsNone(empty.snapshot())

    def test_integrated_safeguards(self):
        w = CouncilWorkspace()
        w.convene({"id":"T1","summary":"Physics","specialties":["physics"]})
        before = w.snapshot()
        with self.assertRaises(PermissionError):
            w.prepare_consultation("external", classification="PUBLIC", approved_fields=["objective"])
        self.assertEqual(w.audit_review_receipt({"task_id":"T1","reviewer":"physics","position":"approve","reason":"checked","evidence":["test"],"run_id":"claimed"})["status"], "UNVERIFIED")
        repair = {"task_id":"T1","change_ref":"abc","tests":[{"name":"test","result":"PASS","evidence_ref":"claimed"}],"human_approval":True,"trusted_runner_verified":True}
        result = w.audit_repair(repair)
        self.assertEqual(result["status"], "EVIDENCE_UNVERIFIED")
        self.assertFalse(result["execution_authorized"])
        with self.assertRaises(ValueError):
            w.audit_repair(dict(repair, task_id="T2"))
        with self.assertRaises(ValueError):
            w.audit_review_receipt({"task_id":"T2"})
        self.assertEqual(w.snapshot(), before)
