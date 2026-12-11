import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from council_browser import BrowserCouncil
from research_workflow import ResearchWorkflow


class ResearchWorkflowControls(TestCase):
    def call(self,council,session,action,**data):
        return council.dispatch({"session":session,"action":action,"data":data})

    def test_owner_isolation_restart_and_default_deny(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ,{"LASERSTONE_RESEARCH_OWNER_TOKEN":"a"*40}):
            root=Path(folder).resolve()
            council=BrowserCouncil(synthetic=False,research_root=root)
            first=self.call(council,None,"connect")["session"]
            second=self.call(council,None,"connect")["session"]
            with self.assertRaises(PermissionError):
                self.call(council,first,"research_create",title="Fixture")
            with self.assertRaises(PermissionError):
                self.call(council,first,"research_auth",token="b"*40)
            self.call(council,first,"research_auth",token="a"*40)
            project=self.call(council,first,"research_create",title="Fixture")["result"]["id"]
            with self.assertRaises(PermissionError):
                self.call(council,second,"research_read",project=project)
            with self.assertRaises(PermissionError):
                self.call(council,first,"research_run",project=project,consent=True,engine="pigment_absorption")
            with self.assertRaises(ValueError):
                self.call(council,first,"research_import",project=project,consent=True,package="../outside")
            restarted=BrowserCouncil(synthetic=False,research_root=root)
            with self.assertRaises(PermissionError):
                self.call(restarted,first,"research_read",project=project)
            session=self.call(restarted,None,"connect")["session"]
            self.call(restarted,session,"research_auth",token="a"*40)
            state=self.call(restarted,session,"research_read",project=project)["result"]
            self.assertEqual(state["owner_acceptance"],"PENDING")
            self.assertEqual(state["publication"],"HOLD")
            self.call(restarted,session,"research_lock")
            with self.assertRaises(PermissionError):
                self.call(restarted,session,"research_read",project=project)
            synthetic=BrowserCouncil(synthetic=True,research_root=root)
            session=self.call(synthetic,None,"connect")["session"]
            with self.assertRaises(PermissionError):
                self.call(synthetic,session,"research_auth",token="a"*40)

    def test_provider_cannot_use_browser_supplied_grants(self):
        state={"council":{}}
        for provider in ("responses", "codex_sdk", "codex_app_server", "chatgpt_plan"):
            with self.subTest(provider=provider):
                ResearchWorkflow.provider(state, {"provider": provider, "budget_authorized": True,
                    "retention_verified": True, "disclosure_authorized": True, "max_additional_usd_cents": 500,
                    "included_entitlement_verified": True, "paid_fallback": True,
                    "automatic_top_up": True, "paid_retry": True})
                record = state["provider_preflight"]
                self.assertEqual(record["status"], "BLOCKED")
                self.assertEqual(record["gate"], "BLOCKED_ZERO_COST")
                self.assertEqual(record["max_additional_usd_cents"], 0)
                for flag in ("external_agent_run", "budget_authorized", "included_entitlement_verified",
                             "paid_fallback", "automatic_top_up", "paid_retry"):
                    self.assertFalse(record[flag], flag)
                if provider == "chatgpt_plan":
                    self.assertEqual(record["oauth"]["authorization_contract"], "LOCAL_SYNTHETIC_PREFLIGHT")
                    self.assertFalse(record["oauth"]["owner_consent_verified"])
                    self.assertFalse(record["oauth"]["token_exchange_attempted"])
