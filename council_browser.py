"""Local browser access to the existing Council workspace."""

from pathlib import Path
import re
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from council_workspace import CouncilWorkspace, QUESTIONS
from governance_catalog import DOCUMENTS, read_document
from local_research_workbench import PROJECT_IDS
from scientific_intelligence_workspace import IntelligenceWorkspace


ROOT = Path(__file__).resolve().parent
REQUEST_LIMIT = 1_100_000
SESSION_NAME = re.compile(r"council-[a-z0-9-]{1,100}\.json")
PRIVATE_ACTIONS = frozenset({"open_project", "resume", "restore", "save_project", "model"})
SYNTHETIC_DOCUMENTS = ("AGENT_COUNCIL.md",)
SESSION_IDLE_SECONDS = 1800


class BrowserCouncil:
    def __init__(self, *, synthetic, research_root=None, revision="UNKNOWN"):
        self.synthetic = synthetic
        self.research_root = ROOT / "research_workbench" if research_root is None else Path(research_root)
        self.sessions = {}
        self.intelligence_sessions = {}
        self.intelligence = IntelligenceWorkspace(synthetic=synthetic, root=self.research_root, revision=revision)
        self.lock = Lock()

    def dispatch(self, payload):
        if not isinstance(payload, dict) or set(payload) != {"session", "action", "data"}:
            raise ValueError("Invalid Council request")
        session_id, action, data = (payload[key] for key in ("session", "action", "data"))
        if (session_id is not None and not isinstance(session_id, str)
                or not isinstance(action, str) or not isinstance(data, dict)):
            raise ValueError("Invalid Council request")
        with self.lock:
            now = monotonic()
            for key, (_, last_used) in tuple(self.sessions.items()):
                if now - last_used > SESSION_IDLE_SECONDS:
                    del self.sessions[key]
                    self.intelligence_sessions.pop(key, None)
            if action == "connect":
                if session_id not in self.sessions:
                    if len(self.sessions) >= 32:
                        raise ValueError("Too many open Council sessions")
                    session_id = token_urlsafe(24)
                    self.sessions[session_id] = CouncilWorkspace(), now
                workspace, _ = self.sessions[session_id]
                self.sessions[session_id] = workspace, now
                return {"session": session_id, "record": workspace.snapshot()}
            if session_id not in self.sessions:
                raise ValueError("Connect to the Council first")
            if self.synthetic and action in PRIVATE_ACTIONS:
                raise PermissionError("Private project functions are disabled in synthetic mode")
            workspace, _ = self.sessions[session_id]
            self.sessions[session_id] = workspace, now
            if action.startswith("intelligence_"):
                intelligence = self.intelligence
                if self.synthetic:
                    if session_id not in self.intelligence_sessions:
                        self.intelligence_sessions[session_id] = IntelligenceWorkspace(
                            synthetic=True, root=self.research_root, revision=intelligence.revision)
                    intelligence = self.intelligence_sessions[session_id]
                return {"result": intelligence.dispatch(action, data, workspace), "record": workspace.snapshot()}
            if action in {"reset", "resume", "restore"}:
                candidate = CouncilWorkspace()
                if action == "resume":
                    project = self.project_dir(data["project"])
                    name = data["file"]
                    if name not in self.session_files(project):
                        raise ValueError("Select a recorded project session")
                    candidate.restore(project / name)
                elif action == "restore":
                    candidate.restore_record(data["record"])
                self.sessions[session_id] = candidate, now
                return {"record": candidate.snapshot()}
            result = self.use_workspace(workspace, action, data)
            return {"result": result, "record": workspace.snapshot()}

    def use_workspace(self, workspace, action, data):
        if action == "ask":
            question = data["question"]
            if question not in QUESTIONS:
                raise ValueError("Select a supported Council question")
            if self.synthetic and QUESTIONS[question] != "reviews":
                if QUESTIONS[question] != "engines":
                    raise PermissionError("Private scientific memory is disabled in synthetic mode")
                from local_scientific_bridge import evaluate_synthetic_case

                return {"source": "LOCAL_DETERMINISTIC", "external_agent_run": False,
                        "execution_authorized": False, "result": evaluate_synthetic_case()}
            return workspace.answer(question)
        if action == "convene":
            return workspace.convene({key: data[key] for key in ("id", "summary", "specialties")})
        if action == "review":
            evidence = data["evidence"]
            if not isinstance(evidence, list) or any(not isinstance(item, str) for item in evidence):
                raise ValueError("Evidence references must be text")
            if self.synthetic and any(item.startswith("local-evidence:") for item in evidence):
                raise PermissionError("Private evidence references are disabled in synthetic mode")
            return workspace.submit_review({key: data[key] for key in ("reviewer", "position", "reason", "evidence")})
        if action == "decide":
            return workspace.human_decision(data["decision"], data["rationale"])
        if action == "document":
            identifier = data["document"]
            if self.synthetic and identifier not in SYNTHETIC_DOCUMENTS:
                raise PermissionError("Document is unavailable in synthetic mode")
            return read_document(ROOT, identifier)
        if action == "consultation":
            return workspace.prepare_consultation(data["recipient"], classification="PUBLIC",
                                                  approved_fields=["task_id"])
        if action == "receipt":
            return workspace.audit_review_receipt(data["receipt"])
        if action == "repair":
            return workspace.audit_repair(data["repair"])
        if action in {"open_project", "save_project"}:
            identifier = data["project"]
            project = self.project_dir(identifier)
            if action == "save_project":
                project.mkdir(parents=True, exist_ok=True)
                name = f"council-browser-{token_urlsafe(12).lower().replace('_', '-')}.json"
                workspace.export(project / name)
                return {"saved": name}
            gates = next(question for question, topic in QUESTIONS.items() if topic == "raman")
            memory = next(question for question, topic in QUESTIONS.items() if topic == "memory")
            return {"case": workspace.answer(gates)["result"], "memory": workspace.answer(memory)["result"],
                    "sessions": self.session_files(project)}
        if action == "model":
            return workspace.test_local_model(data["model"])
        raise ValueError("Unsupported Council action")

    def project_dir(self, identifier):
        if identifier not in PROJECT_IDS:
            raise ValueError("Unknown registered project")
        path = self.research_root / identifier
        if path.resolve() != path:
            raise ValueError("Redirected project storage")
        return path

    @staticmethod
    def session_files(project):
        if not project.is_dir():
            return []
        return sorted(file.name for file in project.glob("council-*.json")
                      if SESSION_NAME.fullmatch(file.name) and file.resolve() == file and file.is_file())
