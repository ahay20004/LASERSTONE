from copy import deepcopy
from datetime import datetime, timedelta, timezone
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from research_workflow import ResearchWorkflow, json_bytes, sha

import scientific_foresight as sfi


class ScientificForesightTests(unittest.TestCase):
    def setUp(self):
        self.time = datetime(2026,12,11,8,tzinfo=timezone.utc)
        self.context = {"status":"MATCHED","shape_cases":3,"weighted_rows":9}
        binding = {"source_manifest":"a"*64,"engine_outputs":{"analysis.json":"b"*64}}
        entries = {
            "source_integrity":{"status":"PASS","verified_public_copies":5},
            "numerical_check":{"status":"PASS","shape_cases":3,"weighted_integrals":9,
                "recorded_inconsistency":{"archived_duplicate_detected":True,"amplitude_records_excluded":1}},
            "claim_review":{"status":"PASS","independent_physical_validation":False,
                "unsupported_claims":["optical_gain"]},
        }
        self.project = {"id":"fixture","owner_acceptance":"PENDING","publication":"HOLD",
            "run":{"source_manifest_sha256":"a"*64,"outputs":{"analysis.json":"b"*64}},
            "ssi":{"jobs":{task:{"status":"VERIFIED","receipt":{"module_sha256":"c"*64,
                "evidence":item,"inputs":binding,"revision":"fixture"}} for task,item in entries.items()},
                "capabilities":{"external_review":{"health":"OFFLINE"}},
                "events":[{"kind":"SUPPORT_PROPOSED","task":task} for task in entries],
                "waves":[["source_integrity","numerical_check"],["claim_review"]]}}

    def test_real_contract_shape_and_case_metrics(self):
        self.assertTrue(sfi.refresh(self.project,self.context,self.time))
        memory = self.project["sfi"]
        self.assertEqual(set(memory["signals"]),{"conceptual","opportunity","awareness","guidance","early_warning","foresight"})
        warning = memory["signals"]["early_warning"]
        self.assertEqual(warning["status"],"ISSUED")
        self.assertEqual(warning["classification"],"OBSERVATION")
        self.assertEqual(len(warning["counterevidence"]),2)
        self.assertTrue(warning["evidence"][0]["analysis_sha256"])
        self.assertEqual(warning["independent_source_groups_verified"],[])
        self.assertIsNone(warning["confidence_probability"])
        self.assertEqual(warning["forecast_horizon"],"BEFORE_NEXT_SCREENING_OR_RELEASE_REVIEW")
        self.assertEqual(memory["signals"]["foresight"]["status"],"ABSTAINED")
        metrics = memory["baseline"]["metrics"]
        self.assertEqual(metrics["reproducible_weighted_integrals"]["denominator"],9)
        self.assertEqual(metrics["brier_score"]["status"],"NOT_EVALUATED")
        self.assertEqual(metrics["tool_relevance"]["value"],1)
        self.assertFalse(memory["baseline"]["performance_claim_authorized"])

    def test_insufficient_evidence_and_conflict_do_not_grant_inference(self):
        self.project["ssi"]["jobs"]["claim_review"]["receipt"]["inputs"] = {}
        del self.project["ssi"]["jobs"]["numerical_check"]
        sfi.refresh(self.project,self.context,self.time)
        memory = self.project["sfi"]
        for kind in ("conceptual","opportunity","guidance","early_warning","foresight"):
            self.assertEqual(memory["signals"][kind]["status"],"ABSTAINED")
        self.assertEqual(memory["signals"]["awareness"]["status"],"ISSUED")
        self.assertEqual(memory["current_metrics"]["metrics"]["independent_evidence_concordance"]["status"],"NOT_EVALUATED")

    def test_deduplication_expiry_and_retraction(self):
        sfi.refresh(self.project,self.context,self.time)
        memory = deepcopy(self.project["sfi"])
        self.assertFalse(sfi.refresh(self.project,self.context,self.time+timedelta(days=1)))
        self.assertEqual(memory,self.project["sfi"])
        identifier = memory["signals"]["early_warning"]["signal_id"]
        self.assertTrue(sfi.review(self.project,identifier,"RETRACT","Fixture decision",self.time))
        self.assertFalse(sfi.refresh(self.project,self.context,self.time+timedelta(days=1)))
        self.assertEqual(self.project["sfi"]["signals"]["early_warning"]["status"],"RETRACTED")
        self.assertTrue(sfi.refresh(self.project,self.context,self.time+timedelta(days=8)))
        self.assertEqual(self.project["sfi"]["signals"]["guidance"]["status"],"EXPIRED")
        self.assertFalse(sfi.refresh(self.project,self.context,self.time+timedelta(days=9)))
        with self.assertRaises(ValueError):
            sfi.review(self.project,memory["signals"]["guidance"]["signal_id"],"ACKNOWLEDGE","late",self.time+timedelta(days=9))
        self.assertEqual(self.project["publication"],"HOLD")
        self.assertEqual(self.project["owner_acceptance"],"PENDING")

    def test_integrity_drift_replaces_warning_without_losing_counterevidence(self):
        sfi.refresh(self.project,self.context,self.time)
        baseline = deepcopy(self.project["sfi"]["baseline"])
        changed = {"status":"MISMATCH","changed_outputs":["analysis.json"]}
        self.assertTrue(sfi.refresh(self.project,changed,self.time+timedelta(hours=2)))
        memory = self.project["sfi"]
        self.assertEqual(memory["baseline"],baseline)
        self.assertEqual(memory["signals"]["guidance"]["status"],"ABSTAINED")
        self.assertEqual(memory["signals"]["early_warning"]["status"],"ISSUED")
        self.assertIn("Hold downstream",memory["signals"]["early_warning"]["action"])
        self.assertTrue(any(h["signal"]["counterevidence"] for h in memory["history"]))

    def test_source_bytes_are_rechecked_even_if_manifest_is_unchanged(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory).resolve()
            source = folder/"input"/"source"
            run = folder/"run"
            source.mkdir(parents=True)
            run.mkdir()
            sample = source/"sample.txt"
            sample.write_bytes(b"accepted content")
            manifest = json_bytes({"sample.txt":{"sha256":sha(sample.read_bytes())}})
            (source/"retrieval.json").write_bytes(manifest)
            analysis = json_bytes({"pcad_comparisons":[]})
            table = b"a,b\n1,2\n"
            (run/"analysis.json").write_bytes(analysis)
            (run/"screening_scores.csv").write_bytes(table)
            state = {"id":"temporary","import":{"directory":"input"},"run":{
                 "directory":"run","source_manifest_sha256":sha(manifest),
                 "outputs":{"analysis.json":sha(analysis),"screening_scores.csv":sha(table)}}}
            self.assertTrue(ResearchWorkflow.refresh_foresight(state,folder))
            self.assertEqual(state["sfi"]["current_metrics"]["dataset"]["artifact_integrity"],"MATCHED")
            sample.write_bytes(b"altered content")
            self.assertTrue(ResearchWorkflow.refresh_foresight(state,folder))
            warning = state["sfi"]["signals"]["early_warning"]
            self.assertEqual(warning["status"],"ISSUED")
            self.assertEqual(warning["counterevidence"][0]["evidence"]["changed_sources"],["sample.txt"])
