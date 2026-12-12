"""Persistent, local dialogue and human-approved scientific operations."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from os import environ
from pathlib import Path
import re
from secrets import token_hex
from shutil import which
import sqlite3
import subprocess

from council_workspace import QUESTIONS
from local_research_workbench import PROJECT_IDS
from local_scientific_bridge import evaluate_registered_records, evaluate_synthetic_case


LOCAL_OPERATIONS = {
    "optical_fixture": "Synthetic optics consistency | الاتساق البصري الاصطناعي",
    "registered_batch": "Run registered scientific batch | شغّل الدفعة العلمية المسجلة",
    "raman_evidence": "LS-RAMAN-01 evidence review | تدقيق أدلة رامان",
}
PROVIDERS = {"responses": "APPROVAL_REQUIRED", "codex_sdk": "APPROVAL_REQUIRED",
             "codex_app_server": "APPROVAL_REQUIRED", "chatgpt_plan": "APPROVAL_REQUIRED"}
PROVIDER_POLICY = {
    "gate": "BLOCKED_ZERO_COST",
    "max_additional_usd_cents": 0,
    "included_entitlement_verified": False,
    "paid_fallback": False,
    "automatic_top_up": False,
    "paid_retry": False,
}
ISSUE_URL = "https://github.com/ahay20004/LASERSTONE/issues/53"
ISSUE_TOKEN = "LASERSTONE_GITHUB_ISSUES_READ_TOKEN"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def bounded_text(value, maximum=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError("Enter bounded, nonempty text")
    return value.strip()


class IntelligenceWorkspace:
    def __init__(self, *, synthetic, root, revision, persistent_fixture=False):
        self.synthetic = synthetic
        self.root = Path(root)
        self.revision = revision
        self.persistent_fixture = persistent_fixture
        self.transient = {"events": [], "jobs": {}}

    @contextmanager
    def edit(self, project):
        if self.synthetic and project != "general":
            raise PermissionError("Private project access is disabled")
        if self.synthetic and not self.persistent_fixture:
            yield self.transient
            return
        if not isinstance(project, str):
            raise ValueError("Select a registered workspace")
        if project not in ("general", *PROJECT_IDS) and not project.startswith("research-"):
            raise ValueError("Select a registered workspace")
        path = self.root / "intelligence-workspace.sqlite3"
        if path.resolve() != path:
            raise ValueError("Redirected workspace storage")
        self.root.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=5)) as database, database:
            database.execute("BEGIN IMMEDIATE")
            database.execute("CREATE TABLE IF NOT EXISTS workspace (project TEXT PRIMARY KEY, state TEXT NOT NULL)")
            row = database.execute("SELECT state FROM workspace WHERE project=?", (project,)).fetchone()
            state = json.loads(row[0]) if row else {"events": [], "jobs": {}}
            before = encode(state)
            yield state
            after = encode(state)
            if before != after:
                database.execute(
                    "INSERT INTO workspace VALUES (?, ?) ON CONFLICT(project) DO UPDATE SET state=excluded.state",
                    (project, after),
                )

    @staticmethod
    def event(state, kind, data):
        state["events"].append({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "kind": kind, "data": data})

    def dispatch(self, action, data, council):
        project = data.get("project")
        if action == "intelligence_run":
            return self.run(project, data["job"])
        if action == "intelligence_issue":
            if self.synthetic or set(data) != {"project", "consent"} or data.get("consent") is not True:
                raise PermissionError("Confirm the read-only GitHub request")
            issue = self.read_issue()
            with self.edit(project) as state:
                self.event(state, "GITHUB_ISSUE_READ", issue)
            return issue
        with self.edit(project) as state:
            if action == "intelligence_read":
                return {"project": project, **state, "providers": PROVIDERS, "provider_status": "OFFLINE",
                        "provider_policy": PROVIDER_POLICY, "execution_adapter": "LOCAL_SCIENTIFIC",
                        "streaming_available": False}
            if action == "intelligence_note":
                self.event(state, "OWNER_NOTE", {"text": bounded_text(data["text"])})
            elif action == "intelligence_ask":
                question = data["question"]
                if question not in QUESTIONS:
                    raise ValueError("Select a supported Council question")
                topic = QUESTIONS[question]
                if self.synthetic and topic not in {"engines", "reviews"}:
                    raise PermissionError("Private context is disabled")
                reply = ({"source": "LOCAL_DETERMINISTIC", "external_agent_run": False,
                          "result": evaluate_synthetic_case()}
                         if self.synthetic and topic == "engines" else council.answer(question))
                self.event(state, "COUNCIL_ANSWER", {"question": question, "answer": reply})
                return {"recorded": True, "answer": reply}
            elif action == "intelligence_import":
                if self.synthetic:
                    raise PermissionError("Context import is disabled in synthetic mode")
                self.import_context(state, data)
            elif action == "intelligence_decision":
                record = council.snapshot()
                if self.synthetic or not record or record["human_decision"] == "PENDING":
                    raise PermissionError("A completed local decision is required")
                decision = {key: record[key] for key in ("task_id", "human_decision", "execution_authorized")}
                self.event(state, "COUNCIL_DECISION", {**decision, "sha256": self.digest(record)})
            elif action == "intelligence_provider_preview":
                if self.synthetic or data.get("consent") is not True:
                    raise PermissionError("Explicit desktop review permission is required")
                from codex_approval_preview import preview_request

                preview = preview_request(data["request"])
                self.event(state, "CODEX_OFFLINE_APPROVAL_PREVIEW",
                           {"method": preview["method"], "provenance": preview["provenance"],
                            "request_sha256": self.digest(data["request"]), "forwarded": False})
                return preview
            elif action in {"intelligence_request", "intelligence_chat_task"}:
                from_chat = action == "intelligence_chat_task"
                operation = "optical_fixture" if from_chat else data["operation"]
                if operation not in LOCAL_OPERATIONS or (self.synthetic and operation != "optical_fixture"):
                    raise PermissionError("Operation is outside local approval scope")
                if operation == "raman_evidence" and project != "LS-RAMAN-01":
                    raise PermissionError("Select the registered Raman project first")
                identifier = token_hex(8)
                purpose = bounded_text(data["text"] if from_chat else data["purpose"])
                state["jobs"][identifier] = {"operation": operation, "status": "AWAITING_APPROVAL",
                                             "purpose": purpose}
                if from_chat:
                    state["jobs"][identifier]["origin"] = "CHAT"
                    self.event(state, "OWNER_NOTE", {"text": purpose, "job": identifier})
                request = {"job": identifier, "operation": operation}
                record = council.snapshot()
                if record is not None:
                    request["council_task"] = record["task_id"]
                    request["council_sha256"] = self.digest(record)
                self.event(state, "APPROVAL_REQUEST", request)
            elif action == "intelligence_approve":
                identifier = data["job"]
                job = state["jobs"][identifier]
                decision = data["decision"]
                if job["status"] != "AWAITING_APPROVAL" or decision not in {"approve", "deny"}:
                    raise ValueError("This request is no longer awaiting approval")
                rationale = bounded_text(data["rationale"])
                job["status"] = "APPROVED" if decision == "approve" else "DENIED"
                self.event(state, "LOCAL_APPROVAL", {"job": identifier, "decision": decision,
                                                     "rationale": rationale})
            elif action == "intelligence_cancel":
                identifier = data["job"]
                job = state["jobs"][identifier]
                if job["status"] not in {"AWAITING_APPROVAL", "APPROVED"}:
                    raise ValueError("Only tasks that have not started can be cancelled")
                job["status"] = "CANCELLED"
                self.event(state, "LOCAL_RUN_CANCELLED", {"job": identifier})
            else:
                raise ValueError("Unsupported workspace action")
        return {"recorded": True}

    @staticmethod
    def read_issue():
        # Dedicated fine-grained credential only. The owner configures repository/Issues read scope.
        token = environ.get(ISSUE_TOKEN, "")
        if not re.fullmatch(r"(?:github_pat_|ghs_)[A-Za-z0-9_]{20,300}", token):
            return {"status": "UNAVAILABLE", "reason": "SCOPED_GITHUB_CREDENTIAL_REQUIRED", "url": ISSUE_URL}
        executable = which("gh")
        if executable is None:
            return {"status": "UNAVAILABLE", "reason": "GITHUB_CLI_MISSING", "url": ISSUE_URL}
        try:
            completed = subprocess.run(
                [executable, "api", "--hostname", "github.com", "--method", "GET",
                 "repos/ahay20004/LASERSTONE/issues/53",
                 "--jq", "{number,html_url,state,updated_at}"],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=6, check=True,
                env={**{key: value for key, value in environ.items()
                        if key.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "TMP", "TEMP",
                                           "SSL_CERT_FILE", "SSL_CERT_DIR"}},
                     "GH_PROMPT_DISABLED": "1", "GH_TOKEN": token})
            issue = json.loads(completed.stdout)
            if (issue["number"] != 53 or issue["html_url"] != ISSUE_URL
                    or issue["state"] not in {"open", "closed"} or not isinstance(issue["updated_at"], str)):
                raise ValueError("Unexpected GitHub issue")
            return {"status": "VERIFIED", "url": ISSUE_URL, "state": issue["state"],
                    "updated_at": issue["updated_at"], "method": "GET"}
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
            return {"status": "UNAVAILABLE", "reason": "GITHUB_READ_FAILED", "url": ISSUE_URL}

    def import_context(self, state, data):
        context = data["context"]
        if (data.get("consent") is not True or not isinstance(context, dict)
                or set(context) != {"schema", "items"} or context["schema"] != 1
                or not isinstance(context["items"], list) or not 1 <= len(context["items"]) <= 25):
            raise ValueError("Confirm and select a supported local context file")
        items = []
        for item in context["items"]:
            if not isinstance(item, dict) or set(item) != {"role", "text"} or item["role"] not in {"user", "assistant"}:
                raise ValueError("Only imported text turns are supported")
            items.append({"role": item["role"], "text": bounded_text(item["text"])})
        self.event(state, "IMPORTED_CONTEXT", {"items": items, "sha256": self.digest(context),
                                              "provenance": "OWNER_SELECTED_UNVERIFIED"})

    def run(self, project, identifier):
        with self.edit(project) as state:
            job = state["jobs"][identifier]
            if job["status"] != "APPROVED":
                raise PermissionError("This operation requires unused local approval")
            operation = job["operation"]
            if operation not in LOCAL_OPERATIONS or (self.synthetic and operation != "optical_fixture"):
                raise PermissionError("Operation is outside local approval scope")
            job["status"] = "RUNNING"
            self.event(state, "LOCAL_RUN_STARTED", {"job": identifier, "revision": self.revision})
        try:
            if operation == "raman_evidence":
                if project != "LS-RAMAN-01":
                    raise PermissionError("Select the registered Raman project first")
                from projects.raman.evidence_review import review_project

                result = review_project(self.root / project)
            else:
                result = self.execute(operation)
            receipt = {"job": identifier, "operation": operation, "revision": self.revision,
                       "result_sha256": self.digest(result), "result": result,
                       "independent_physical_validation": False}
        except Exception as error:
            with self.edit(project) as state:
                state["jobs"][identifier]["status"] = "FAILED"
                self.event(state, "LOCAL_RUN_FAILED", {"job": identifier, "revision": self.revision,
                                                       "reason": "EXECUTION_FAILED"})
            raise ValueError("Local operation failed and requires review") from error
        with self.edit(project) as state:
            state["jobs"][identifier]["status"] = "VERIFIED" if result["verified"] else "REVIEW_REQUIRED"
            self.event(state, "LOCAL_RUN_EVIDENCE", receipt)
            if job.get("origin") == "CHAT":
                self.event(state, "AGENT_REPLY", {"job": identifier, "source": "LOCAL_SCIENTIFIC",
                                                  "status": state["jobs"][identifier]["status"],
                                                  "evidence": "sha256:" + receipt["result_sha256"]})
        return receipt

    @staticmethod
    def execute(operation):
        if operation == "optical_fixture":
            report = evaluate_synthetic_case()
            return {"source": report["source_engine"], "input_kind": report["input_kind"],
                    "result": report["output"], "verified": report["output"]["consistency_score"] == 100}
        report = evaluate_registered_records()
        return {"source": "local_scientific_bridge", "analyzed_count": report["analyzed_count"],
                "registered_count": report["registered_count"], "scientific_status": report["status"],
                "verified": report["complete"] and report["analyzed_count"] == report["registered_count"]}

    @staticmethod
    def digest(value):
        return sha256(encode(value).encode("utf-8")).hexdigest()
