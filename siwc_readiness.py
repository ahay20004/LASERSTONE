"""Offline Sign in with ChatGPT registration contract for the owner preflight."""

from base64 import urlsafe_b64encode
from dataclasses import dataclass, field
from hashlib import sha256
import re
from secrets import compare_digest, token_urlsafe
from time import monotonic
from urllib.parse import parse_qs, urlencode
from uuid import uuid4


AUTHORIZATION_ENDPOINT = "https://auth.openai.com/api/accounts/authorize"
RESOURCE = "https://api.openai.com/v1"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
SCOPES = ("openid", "profile", "email", "offline_access", "resource.invoke", PLAN_SCOPE)
CLIENT_ID = re.compile(r"oaiapp_[A-Za-z0-9_-]{1,256}")
HOST_ID = re.compile(r"urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")


@dataclass
class AuthorizationDraft:
    host_id: str = field(repr=False)
    callback_port: int
    client_id: str | None = field(default=None, repr=False)
    state: str = field(default_factory=lambda: token_urlsafe(32), init=False, repr=False)
    nonce: str = field(default_factory=lambda: token_urlsafe(32), init=False, repr=False)
    verifier: str = field(default_factory=lambda: token_urlsafe(48), init=False, repr=False)
    expires_at: float = field(default_factory=lambda: monotonic() + 300, init=False, repr=False)
    consumed: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        if (not HOST_ID.fullmatch(self.host_id) or type(self.callback_port) is not int
                or not 1 <= self.callback_port <= 65535
                or (self.client_id is not None and not CLIENT_ID.fullmatch(self.client_id))):
            raise ValueError("Invalid local OAuth configuration")

    @property
    def redirect_uri(self):
        return f"http://127.0.0.1:{self.callback_port}/auth/callback"

    def authorization_url(self):
        challenge = urlsafe_b64encode(sha256(self.verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
        params = {
            "client_id": self.client_id or "dynamic_agent_client",
            "ext_agent_host_id": self.host_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "resource": RESOURCE,
            "scope": " ".join(SCOPES),
            "state": self.state,
            "nonce": self.nonce,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        }
        if self.client_id is None:
            params["agent_name_hint"] = "laserstone"
        return AUTHORIZATION_ENDPOINT + "?" + urlencode(params)

    def validate_callback(self, query):
        """Check a single callback; a callback alone never establishes granted OAuth scopes."""
        if self.consumed or monotonic() >= self.expires_at or not 0 < len(query) <= 16384:
            raise ValueError("Invalid or expired OAuth attempt")
        params = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=12)
        if any(len(values) != 1 for values in params.values()):
            raise ValueError("Ambiguous OAuth callback")
        values = {key: value[0] for key, value in params.items()}
        returned_state = values.get("state", "")
        if not returned_state.isascii() or not compare_digest(returned_state, self.state):
            raise ValueError("Invalid OAuth state")
        self.consumed = True
        if "error" in values:
            raise PermissionError("OAuth consent unavailable")
        client_id = values.get("client_id", self.client_id)
        if (not client_id or not CLIENT_ID.fullmatch(client_id)
                or (self.client_id and client_id != self.client_id) or not values.get("code")):
            raise ValueError("Incomplete or mismatched OAuth callback")
        return client_id, values["code"]


def offline_preflight():
    """Exercise only a synthetic authorization draft; expose no URLs, codes or secrets."""
    draft = AuthorizationDraft(f"urn:uuid:{uuid4()}", 1455)
    url, separator, query = draft.authorization_url().partition("?")
    request = parse_qs(query)
    if (not separator or url != AUTHORIZATION_ENDPOINT or PLAN_SCOPE not in request["scope"][0].split()
            or request["code_challenge_method"] != ["S256"] or request["redirect_uri"] != [draft.redirect_uri]):
        raise ValueError("Local OAuth contract validation failed")
    if draft.validate_callback(urlencode({
        "client_id": "oaiapp_synthetic_fixture", "state": draft.state, "code": "synthetic-fixture",
    })) != ("oaiapp_synthetic_fixture", "synthetic-fixture"):
        raise ValueError("Synthetic OAuth callback validation failed")
    return {
        "flow": "SIGN_IN_WITH_CHATGPT",
        "authorization_contract": "LOCAL_SYNTHETIC_PREFLIGHT",
        "required_grant": PLAN_SCOPE,
        "owner_consent_verified": False,
        "registration_verified": False,
        "model_eligibility_verified": False,
        "token_exchange_attempted": False,
    }
