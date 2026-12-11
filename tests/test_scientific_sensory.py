import tempfile
from pathlib import Path
from threading import Event, Thread
import unittest
from unittest.mock import patch

from research_workflow import ResearchWorkflow
from scientific_sensory import MAX_ATTEMPTS, TOOLS, ordered_waves


class ScientificSensoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workflow = ResearchWorkflow(Path(temporary.name), "test-revision")
        self.project_id = self.workflow.dispatch("create",{"title":"Fixture"})["id"]
        with self.workflow.project(self.project_id) as (db, _, state):
            state.update({"council":{"task_id":"fixture"},"import":{},"public_sources":{},
                          "run":{"scope":"ABSORPTION","source_manifest_sha256":"0"*64,"outputs":{}}})
            self.workflow.save(db,state,"FIXTURE")

    def call(self,action,**data):
        return self.workflow.dispatch(action,{"project":self.project_id,**data})

    def worker(self,task,payload,stop):
        return {"type":TOOLS[task].result,"evidence":{"status":"PASS"},"module_sha256":"a"*64}

    def test_idempotent_observation_approval_and_dependent_work(self):
        first = self.call("ssi_scan")
        self.assertEqual(first,self.call("ssi_scan"))
        with patch("scientific_sensory.run_worker",side_effect=self.worker):
            self.assertEqual(self.call("ssi_run"),first)
            with self.assertRaises(PermissionError):
                self.call("ssi_allow",consent="true")
            self.call("ssi_allow",consent=True)
            state = self.call("ssi_run")
            self.assertEqual(set(state["ssi"]["waves"][0]),{"source_integrity","numerical_check"})
            self.assertEqual(state["ssi"]["jobs"]["claim_review"]["status"],"AUTHORIZED")
            state = self.call("ssi_run")
            self.assertEqual(state["ssi"]["waves"][1],["claim_review"])
            self.assertEqual(state["ssi"]["jobs"]["claim_review"]["status"],"VERIFIED")
            self.assertEqual(state,self.call("ssi_run"))
        self.assertEqual(state["ssi"]["capabilities"]["external_review"]["health"],"OFFLINE")
        self.assertEqual(state["publication"],"HOLD")
        reopened = ResearchWorkflow(self.workflow.root,"test-revision")
        self.assertEqual(state,reopened.dispatch("read",{"project":self.project_id}))

    def test_cycle_and_missing_dependency_are_rejected(self):
        with self.assertRaisesRegex(ValueError,"cycle"):
            ordered_waves({"a":("b",),"b":("a",)})
        with self.assertRaisesRegex(ValueError,"missing"):
            ordered_waves({"a":("outside",)})

    def test_recovery_retry_cap_and_cancellation(self):
        self.call("ssi_scan")
        self.call("ssi_allow",consent=True)
        with self.workflow.project(self.project_id) as (db, _, state):
            state["ssi"]["jobs"]["source_integrity"].update(status="RUNNING",lease_until=0,attempts=1)
            self.workflow.save(db,state,"INTERRUPTED_FIXTURE")
        state = self.call("ssi_scan")
        self.assertEqual(state["ssi"]["jobs"]["source_integrity"]["status"],"INTERRUPTED")
        self.call("ssi_retry",task="source_integrity",consent=True)
        self.call("ssi_cancel",task="numerical_check")
        with patch("scientific_sensory.run_worker",side_effect=ValueError("staged issue")):
            state = self.call("ssi_run")
        self.assertEqual(state["ssi"]["jobs"]["source_integrity"]["attempts"],MAX_ATTEMPTS)
        with self.assertRaises(PermissionError):
            self.call("ssi_retry",task="source_integrity",consent=True)
        self.assertEqual(state["ssi"]["jobs"]["numerical_check"]["status"],"CANCELLED")

    def test_running_cancellation_cannot_commit_late_result(self):
        self.call("ssi_scan")
        self.call("ssi_allow",consent=True)
        self.call("ssi_cancel", task="numerical_check")
        started = Event()

        def waiting(task,payload,stop):
            started.set()
            self.assertTrue(stop.wait(4))
            return self.worker(task,payload,stop)

        with patch("scientific_sensory.run_worker",side_effect=waiting):
            reports = []
            task = Thread(target=lambda: reports.append(self.call("ssi_run")),daemon=True)
            task.start()
            self.assertTrue(started.wait(4))
            self.call("ssi_cancel",task="source_integrity")
            task.join(5)
        self.assertFalse(task.is_alive())
        self.assertEqual(len(reports),1)
        job = reports[0]["ssi"]["jobs"]["source_integrity"]
        self.assertEqual(job["status"],"CANCELLED")
        self.assertNotIn("receipt",job)
