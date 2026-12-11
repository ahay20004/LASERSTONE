"""Project-scoped task and tool awareness for the existing Research Workflow."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
from secrets import token_hex
import subprocess
from subprocess import PIPE, Popen, TimeoutExpired
import sys
from threading import BoundedSemaphore, Event, Lock
from time import monotonic, time


@dataclass(frozen=True)
class Capability:
    module: str
    event: str
    result: str
    reason: str
    limitation: str
    dependencies: tuple[str, ...] = ()


TOOLS = {
    "source_integrity": Capability(
        "projects.paper2.gate_g1", "SOURCE_CUSTODY_REQUIRED", "SOURCE_INTEGRITY",
        "Recheck the original and retrieved source bytes in the current project.",
        "Integrity does not establish redistribution rights or measurement accuracy."),
    "numerical_check": Capability(
        "research_workflow_check", "NUMERICAL_REVIEW_REQUIRED", "NUMERICAL_CROSS_CHECK",
        "Recalculate the registered numerical outputs using the existing independent implementation.",
        "Numerical agreement is separate from repeatability and physical validation."),
    "claim_review": Capability(
        "projects.paper2.gate_g3", "PHYSICAL_EVIDENCE_GAP", "CLAIM_BOUNDARY",
        "Use the local physical-claims gate when an independently connected reviewer is unavailable.",
        "Flags unsupported claims. An independent experiment or authorized human review is still needed.",
        ("source_integrity", "numerical_check")),
}
MAX_ATTEMPTS = 2
MAX_PARALLEL = 2
TIMEOUT = 25
LEASE_SECONDS = 40
EVENT_LIMIT = 64


def ordered_waves(graph):
    if any(dep not in graph for deps in graph.values() for dep in deps):
        raise ValueError("A scientific task dependency is missing")
    remaining = dict(graph)
    waves = []
    while remaining:
        wave = [name for name,deps in remaining.items() if not any(dep in remaining for dep in deps)]
        if not wave:
            raise ValueError("A scientific task dependency cycle was detected")
        waves.append(wave)
        for name in wave:
            del remaining[name]
    return waves


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def emit(memory, source, event, task=None, detail=None):
    events = memory["events"]
    sequence = events[-1]["sequence"] + 1 if events else 1
    events.append({"sequence":sequence,"time":now(),"correlation_id":memory["correlation_id"],
                   "origin":source,"kind":event,"task":task,"detail":detail})
    if len(events) > EVENT_LIMIT:
        del events[:-EVENT_LIMIT]


def available(capability):
    try:
        return importlib.util.find_spec(capability.module) is not None
    except (ImportError, ValueError):
        return False


def observe(state):
    if "ssi" in state or "run" not in state or "public_sources" not in state:
        return False
    ordered_waves({key:value.dependencies for key,value in TOOLS.items()})
    memory = {"schema":1,"correlation_id":"ssi-"+token_hex(12),
              "council_task":state["council"]["task_id"],"events":[],"jobs":{},"waves":[],
              "capabilities":{"external_review":{"health":"OFFLINE","connectivity":"UNVERIFIED",
                  "reason":"Provider account, spend, retention and disclosure are not authorized."}},
              "independent_physical_validation":False,"release_authorized":False}
    state["ssi"] = memory
    for tool, spec in TOOLS.items():
        memory["capabilities"][tool] = {"health":"AVAILABLE" if available(spec) else "OFFLINE",
            "connectivity":"LOCAL_ONLY","module":spec.module,"subscribes_to":spec.event}
        memory["jobs"][tool] = {"status":"PROPOSED","attempts":0,
            "input_type":spec.event,"output_type":spec.result,
            "dependencies":list(spec.dependencies),"reason":spec.reason,"limitation":spec.limitation}
        emit(memory,"TASK_SENSOR",spec.event,tool,{"study_scope":state["run"]["scope"]})
        emit(memory,"TOOL_SENSOR","SUPPORT_PROPOSED",tool,{"reason":spec.reason})
    emit(memory,"TOOL_SENSOR","LOCAL_FALLBACK_PROPOSED","claim_review",
         {"unavailable":"external_review","limitation":TOOLS["claim_review"].limitation})
    return True


def expire(memory):
    changed = False
    for name,job in memory["jobs"].items():
        if job["status"] == "RUNNING" and job["lease_until"] < time():
            job["status"] = "INTERRUPTED"
            emit(memory,"TASK_SENSOR","WORKER_LEASE_EXPIRED",name)
            changed = True
    return changed


def change(state, action, data):
    if action == "ssi_scan":
        changed = observe(state)
        if "ssi" not in state:
            raise ValueError("Complete the registered research run before checking its evidence")
        return expire(state["ssi"]) or changed
    memory = state["ssi"]
    if action == "ssi_allow":
        if data.get("consent") is not True:
            raise PermissionError("Explicit approval is required for the proposed local work")
        jobs = [name for name,job in memory["jobs"].items() if job["status"] == "PROPOSED"]
        for name in jobs:
            memory["jobs"][name]["status"] = "AUTHORIZED"
            emit(memory,"TASK_SENSOR","LOCAL_READ_ONLY_AUTHORIZED",name)
        return bool(jobs)
    name = data["task"]
    job = memory["jobs"][name]
    if action == "ssi_retry":
        if (job["status"] not in {"FAILED","INTERRUPTED"} or job["attempts"] >= MAX_ATTEMPTS
                or data.get("consent") is not True):
            raise PermissionError("Select a retryable task and approve a bounded retry")
        job["status"] = "AUTHORIZED"
        emit(memory,"TASK_SENSOR","RETRY_AUTHORIZED",name)
        return True
    if action == "ssi_cancel":
        if job["status"] in {"PROPOSED","AUTHORIZED","RUNNING"}:
            job["status"] = "CANCELLED"
            emit(memory,"TASK_SENSOR","TASK_CANCELLED",name)
            return True
        raise ValueError("This task can no longer be cancelled")
    raise ValueError("Unsupported scientific awareness action")


def run_worker(task, payload, stop):
    from research_workflow import json_bytes
    root = Path(__file__).resolve().parent
    args = [sys.executable,"-B","-m","scientific_sensory_worker",task]
    flags = getattr(subprocess,"CREATE_NO_WINDOW",0)
    started = monotonic()
    with Popen(args,stdin=PIPE,stdout=PIPE,stderr=PIPE,cwd=root,creationflags=flags) as proc:
        request = json_bytes(payload)
        deadline = monotonic() + TIMEOUT
        while not stop.is_set() and monotonic() < deadline:
            try:
                stdout, _ = proc.communicate(request,timeout=.2)
            except TimeoutExpired:
                request = None
                continue
            if proc.returncode or len(stdout) > 32768:
                raise ValueError("The local worker did not produce a verified receipt")
            result = json.loads(stdout)
            if (not isinstance(result,dict) or set(result) != {"type","evidence","module_sha256"} or result["type"] != TOOLS[task].result
                    or not isinstance(result["evidence"],dict)
                    or not isinstance(result["module_sha256"],str)
                    or result["evidence"].get("status") != "PASS"
                    or len(result["module_sha256"]) != 64
                    or any(c not in "0123456789abcdef" for c in result["module_sha256"])):
                raise ValueError("The local worker returned an unsupported result")
            return {**result,"worker_timing":{"started":started,"finished":monotonic()}}
        proc.kill()
        proc.communicate()
    raise TimeoutError("The local task was cancelled or reached its deadline")


class ScientificSensory:
    def __init__(self, workflow):
        self.workflow = workflow
        self.capacity = BoundedSemaphore(1)
        self.running = {}
        self.lock = Lock()

    def signal_cancel(self, identifier, task):
        with self.lock:
            stop = self.running.get((identifier,task))
            if stop:
                stop.set()

    def run(self, identifier):
        if not self.capacity.acquire(blocking=False):
            raise ValueError("A local scientific batch is already running")
        try:
            with self.workflow.project(identifier) as (db,folder,state):
                memory = state["ssi"]
                expired = expire(memory)
                selected = [
                    name for name,job in memory["jobs"].items() if job["status"] == "AUTHORIZED"
                    and all(memory["jobs"][dep]["status"] == "VERIFIED" for dep in job["dependencies"])
                ][:MAX_PARALLEL]
                runnable = []
                for name in selected:
                    job = memory["jobs"][name]
                    if not available(TOOLS[name]):
                        memory["capabilities"][name]["health"] = "OFFLINE"
                        job["status"] = "FAILED"
                        job["attempts"] += 1
                        emit(memory,"TOOL_SENSOR","TOOL_UNAVAILABLE",name,
                             {"fallback":"Preserve the evidence for qualified review."})
                        continue
                    memory["capabilities"][name]["health"] = "AVAILABLE"
                    job.update(status="RUNNING",attempts=job["attempts"]+1,lease_until=time()+LEASE_SECONDS,
                               lease=token_hex(12))
                    emit(memory,"TOOL_SENSOR","WORK_STARTED",name,{"attempt":job["attempts"]})
                    runnable.append((name,job["lease"]))
                if selected or expired:
                    if runnable:
                        memory["waves"].append([name for name,_ in runnable])
                    self.workflow.save(db,state,"SSI_WAVE_PREPARED")
                if not runnable:
                    return state
                request = {"folder":str(folder),"import":state["import"],"run":state["run"],
                           "public_sources":state["public_sources"],
                           "reviewed_source_manifest":state["run"]["source_manifest_sha256"],
                           "dependencies":{name:memory["jobs"][name]["receipt"]["module_sha256"]
                               for name in TOOLS if memory["jobs"][name]["status"] == "VERIFIED"}}
                with self.lock:
                    for name,_ in runnable:
                        self.running[(identifier,name)] = Event()
            try:
                with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as executor:
                    futures = {name:executor.submit(run_worker,name,request,self.running[(identifier,name)])
                               for name,_ in runnable}
                    for name,lease in runnable:
                        try:
                            result = futures[name].result()
                        except (OSError, RuntimeError, ValueError, TimeoutError):
                            result = None
                        with self.workflow.project(identifier) as (db,_,state):
                            memory = state["ssi"]
                            job = memory["jobs"][name]
                            if job["status"] != "RUNNING" or job["lease"] != lease:
                                continue
                            job["status"] = "VERIFIED" if result is not None else "FAILED"
                            if result is not None:
                                job["receipt"] = {**result,"revision":self.workflow.revision,
                                                  "inputs":{"source_manifest":request["reviewed_source_manifest"],
                                                            "engine_outputs":request["run"]["outputs"],
                                                            "dependencies":{dep:request["dependencies"][dep]
                                                                for dep in job["dependencies"]}},
                                                  "limitations":TOOLS[name].limitation}
                                memory["capabilities"][name]["last_run"] = "VERIFIED"
                                emit(memory,"TOOL_SENSOR","EVIDENCE_RETURNED",name,
                                     {"type":result["type"],"module_sha256":result["module_sha256"]})
                                emit(memory,"TASK_SENSOR","DEPENDENCY_UPDATED",name)
                                inconsistencies = result["evidence"].get("recorded_inconsistency")
                                if inconsistencies and any(inconsistencies.values()):
                                    emit(memory,"TASK_SENSOR","EVIDENCE_INCONSISTENCY",name,inconsistencies)
                                if name == "claim_review":
                                    emit(memory,"TASK_SENSOR","EVIDENCE_GAP_REMAINS",name,
                                         {"requires":"Independent scientific evidence and review."})
                            else:
                                memory["capabilities"][name]["last_run"] = "FAILED"
                                emit(memory,"TOOL_SENSOR","WORK_FAILED",name,
                                     {"retry_remaining":job["attempts"] < MAX_ATTEMPTS})
                            self.workflow.save(db,state,"SSI_WORK_RECORDED")
            finally:
                with self.lock:
                    for name,_ in runnable:
                        self.running.pop((identifier,name),None)
            with self.workflow.project(identifier) as (_,_,state):
                return state
        finally:
            self.capacity.release()
