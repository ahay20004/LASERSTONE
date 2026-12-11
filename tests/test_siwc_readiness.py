from base64 import urlsafe_b64encode
from hashlib import sha256
from urllib.parse import parse_qs, urlencode, urlsplit
from unittest import TestCase
from uuid import uuid4

from siwc_readiness import AuthorizationDraft, PLAN_SCOPE, offline_preflight


class SiwcReadinessTests(TestCase):
    def setUp(self):
        self.host = f"urn:uuid:{uuid4()}"
        self.draft = AuthorizationDraft(self.host, 1455)

    def callback(self, **updates):
        return urlencode({"state": self.draft.state, "code": "synthetic", "client_id": "oaiapp_test", **updates})

    def test_authorization_draft_is_a_local_pkce_contract(self):
        url = urlsplit(self.draft.authorization_url())
        query = parse_qs(url.query)
        expected = urlsafe_b64encode(sha256(self.draft.verifier.encode("ascii")).digest()).rstrip(b"=").decode()
        self.assertEqual((url.scheme, url.hostname, url.path), ("https", "auth.openai.com", "/api/accounts/authorize"))
        self.assertEqual(query["client_id"], ["dynamic_agent_client"])
        self.assertEqual(query["ext_agent_host_id"], [self.host])
        self.assertEqual(query["redirect_uri"], ["http://127.0.0.1:1455/auth/callback"])
        self.assertEqual(query["code_challenge"], [expected])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertNotEqual(query["state"], query["nonce"])
        self.assertIn(PLAN_SCOPE, query["scope"][0].split())
        self.assertNotIn(self.draft.verifier, self.draft.authorization_url())

    def test_callback_rejects_forged_duplicate_expired_or_replayed_states(self):
        for bad in (self.callback(state="wrong"), self.callback() + "&state=duplicate"):
            with self.assertRaises(ValueError):
                self.draft.validate_callback(bad)
        self.assertEqual(self.draft.validate_callback(self.callback()), ("oaiapp_test", "synthetic"))
        with self.assertRaises(ValueError):
            self.draft.validate_callback(self.callback())
        self.draft = AuthorizationDraft(self.host, 1455)
        self.draft.expires_at = 0
        with self.assertRaises(ValueError):
            self.draft.validate_callback(self.callback())

    def test_declined_consent_and_account_switch_never_exchange_codes(self):
        with self.assertRaises(PermissionError):
            self.draft.validate_callback(self.callback(error="access_denied"))
        self.draft = AuthorizationDraft(self.host, 1455, client_id="oaiapp_saved")
        self.assertNotIn("agent_name_hint", parse_qs(urlsplit(self.draft.authorization_url()).query))
        with self.assertRaises(ValueError):
            self.draft.validate_callback(self.callback())
        result = offline_preflight()
        self.assertFalse(result["owner_consent_verified"])
        self.assertFalse(result["token_exchange_attempted"])
