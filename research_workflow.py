"""Owner-only orchestration for a persistent, local research project."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from csv import DictReader
from io import StringIO
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from secrets import token_hex
import sqlite3
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZIP_DEFLATED, ZipFile

from council_workspace import CouncilWorkspace
from scientific_intelligence_workspace import PROVIDERS, PROVIDER_POLICY, bounded_text
from research_studio_v8.docx_input import read_docx_snapshot
from scientific_sensory import ScientificSensory, change as ssi_change, observe as ssi_observe, emit as ssi_emit
import scientific_foresight
import scientific_discovery

SIZE_LIMIT = 25_000_000
HEX = re.compile(r"[a-f0-9]{64}")
PROJECT_ID = re.compile(r"research-[a-f0-9]{24}")
FILE_NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,135}")
ENGINE_ID = "pigment_absorption"
ENGINE_MODULE = "projects.paper2.pigment_screening"

# Fixed public downloads. Requests do not include research context or owner credentials.
PHOTOCHEMCAD_URL = "https://www.photochemcad.com/downloads/databases/natural-chlorophylls"
PUBLISHER_URL = "https://ars.els-cdn.com/content/image/1-s2.0-S2352340919302264"
PUBLIC_SOURCES = {
    **{f"{record}.absorption.txt": f"{PHOTOCHEMCAD_URL}/{record}/{record}.absorption.txt"
       for record in ("NCHL001", "NCHL002", "NCHL008")},
    "mmc2.txt": f"{PUBLISHER_URL}-mmc2.txt",
    "publisher-mmc3.txt": f"{PUBLISHER_URL}-mmc3.txt",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Public source redirects require a source review")


def get_public_bytes(url):
    request = Request(url, headers={"User-Agent": "LASERSTONE public-source verification"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            data = response.read(SIZE_LIMIT + 1)
            if not 0 < len(data) <= SIZE_LIMIT:
                raise ValueError("Public source has an invalid size")
            return data
    except (URLError, TimeoutError) as error:
        raise ValueError("The approved public source is unavailable") from error


def sha(data):
    return sha256(data).hexdigest()


def inside(parent, name):
    if not isinstance(name, str) or not FILE_NAME.fullmatch(name):
        raise ValueError("Select a local package or project name")
    path = parent / name
    if path.resolve() != path:
        raise PermissionError("Redirected research storage")
    return path


def read(path):
    with path.open("rb") as stream:
        data = stream.read(SIZE_LIMIT + 1)
    if not 0 < len(data) <= SIZE_LIMIT:
        raise ValueError("Local research artifact exceeds limits")
    return data


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2).encode("utf-8")


def put(path, data):
    with path.open("xb") as stream:
        stream.write(data)


def outputs(folder):
    return {path.name:sha(read(path)) for path in sorted(folder.iterdir())
            if path.suffix in {".csv",".json"}}


def inspect_editable_master(master):
    from lxml import etree
    from research_studio_v8.workflow import inspect

    master = read_docx_snapshot(master)
    with ZipFile(BytesIO(master)) as docx:
        if "word/settings.xml" in docx.namelist():
            settings = etree.fromstring(docx.read("word/settings.xml"))
            if settings.xpath('//*[local-name()="documentProtection" or local-name()="writeProtection"]'):
                raise ValueError("The local master has editing restrictions")
    return inspect(master)


class ResearchWorkflow:
    def __init__(self, root, revision):
        self.root = Path(root).resolve()
        self.revision = revision
        self.sensory = ScientificSensory(self)

    @contextmanager
    def transaction(self):
        storage = inside(self.root, "managed-projects")
        storage.mkdir(parents=True, exist_ok=True)
        db_path = inside(storage, "projects.sqlite3")
        with closing(sqlite3.connect(db_path, timeout=30)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
            yield db, storage

    @contextmanager
    def project(self, identifier):
        if not isinstance(identifier,str) or not PROJECT_ID.fullmatch(identifier):
            raise ValueError("Select a managed project")
        with self.transaction() as (db, storage):
            row = db.execute("SELECT state FROM projects WHERE id=?", (identifier,)).fetchone()
            if row is None:
                raise ValueError("Unknown managed project")
            yield db, inside(storage,identifier), json.loads(row[0])

    def dispatch(self, action, data):
        if action in {"list","create"}:
            with self.transaction() as (db, _):
                if action == "list":
                    return {"projects":[{"id":pid,"title":json.loads(state)["title"]}
                                        for pid,state in db.execute("SELECT id,state FROM projects ORDER BY rowid")]}
                project = "research-" + token_hex(12)
                state = {"id":project,"title":bounded_text(data["title"],120),"events":[],
                         "publication":"HOLD","owner_acceptance":"PENDING"}
                self.save(db,state,"PROJECT_CREATED")
                return state
        identifier = data.get("project")
        if action == "ssi_run":
            previous = self.sensory.run(identifier)
            if not any(job["status"]=="VERIFIED" for job in previous["ssi"]["jobs"].values()):
                return previous
            with self.project(identifier) as (db, folder, state):
                if self.refresh_foresight(state,folder):
                    self.save(db,state,"SFI_EVIDENCE_UPDATED")
                return state
        with self.project(identifier) as (db,folder,state):
            if action == "read":
                if ("sfi" in state or any(job["status"]=="VERIFIED"
                        for job in state.get("ssi",{}).get("jobs",{}).values())):
                    if self.refresh_foresight(state,folder):
                        self.save(db,state,"SFI_EVIDENCE_UPDATED")
                return state
            if action in {"sfi_refresh","sfi_review"}:
                revised = self.refresh_foresight(state,folder)
                if action == "sfi_review":
                    reviewed = scientific_foresight.review(state,data["signal"],data["decision"],
                                                           bounded_text(data["reason"]))
                    if reviewed and "ssi" in state:
                        ssi_emit(state["ssi"],"TASK_SENSOR","SFI_SIGNAL_REVIEWED",
                                 detail={"decision":data["decision"]})
                    revised = reviewed or revised
                if revised:
                    self.save(db,state,action.upper())
                return state
            if action.startswith("ssi_"):
                if ssi_change(state,action,data):
                    self.save(db,state,action.upper())
                if action == "ssi_cancel":
                    self.sensory.signal_cancel(identifier,data["task"])
                return state
            if action == "sdp_register":
                if self.register_discovery(state,folder,data):
                    self.save(db,state,"SDP_REGISTERED")
                return state
            folder.mkdir(exist_ok=True)
            if action == "import":
                self.import_package(state,folder,data)
            elif action == "source":
                self.retrieve(state,folder,data)
            elif action == "route":
                self.route(state,data)
            elif action == "provider":
                self.provider(state,data)
            elif action == "run":
                self.run(state,folder,data)
                ssi_observe(state)
            elif action == "verify":
                self.verify(state,folder)
            elif action == "package":
                self.package(state,folder)
            elif action == "review":
                self.owner_review(state,folder,data)
            else:
                raise ValueError("Unsupported research action")
            self.save(db,state,action.upper())
            return state

    @staticmethod
    def refresh_foresight(state,folder):
        run = state.get("run",{})
        intake = state.get("import",{})
        context = {"status":"UNAVAILABLE"}
        if "directory" in run and "directory" in intake:
            try:
                source = inside(inside(folder,intake["directory"]),"source")
                numerical = inside(folder,run["directory"])
                expected = run["outputs"]
                manifest_bytes = read(inside(source,"retrieval.json"))
                manifest = sha(manifest_bytes)
                changed_sources = []
                if manifest == run["source_manifest_sha256"]:
                    changed_sources = sorted(name for name,entry in json.loads(manifest_bytes).items()
                                             if sha(read(inside(source,name))) != entry["sha256"])
                observed = outputs(numerical)
                if manifest != run["source_manifest_sha256"] or changed_sources or observed != expected:
                    context = {"status":"MISMATCH","observed_manifest":manifest,"expected_manifest":run["source_manifest_sha256"],
                               "changed_sources":changed_sources,
                               "changed_outputs":sorted(name for name in observed.keys()|expected.keys()
                                                        if observed.get(name)!=expected.get(name))}
                else:
                    analysis = read(inside(numerical,"analysis.json"))
                    table = read(inside(numerical,"screening_scores.csv"))
                    if sha(analysis) != expected["analysis.json"] or sha(table) != expected["screening_scores.csv"]:
                        context = {"status":"MISMATCH","reason":"Evidence changed during inspection."}
                    else:
                        context = {"status":"MATCHED","shape_cases":len(json.loads(analysis)["pcad_comparisons"]),
                                   "weighted_rows":sum(1 for _ in DictReader(StringIO(table.decode("utf-8"))))}
            except (OSError,ValueError,KeyError,TypeError):
                context = {"status":"UNAVAILABLE"}
        changed = scientific_foresight.refresh(state,context)
        if changed and "ssi" in state:
            ssi_emit(state["ssi"],"TASK_SENSOR","SFI_SIGNALS_UPDATED",
                     detail={"policy":scientific_foresight.POLICY,"artifact_status":context["status"]})
        return changed

    @staticmethod
    def save(db,state,event):
        state["events"].append({"stage":event,"utc":datetime.now(timezone.utc).isoformat(timespec="seconds")})
        db.execute("INSERT INTO projects VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
                   (state["id"],json_bytes(state).decode()))

    @staticmethod
    def new_folder(parent,prefix):
        directory = inside(parent,prefix+"-"+token_hex(8))
        directory.mkdir()
        return directory

    def import_package(self,state,folder,data):
        if "import" in state or data.get("consent") is not True:
            raise PermissionError("Explicit consent is required to import one package")
        package = inside(self.root,data["package"])
        if package.name in {"managed-projects","receipts"} or not package.is_dir():
            raise ValueError("Select a staged package in local research storage")
        delivery = json.loads(read(inside(package,"delivery_verification.json")))
        manifest = json.loads(read(inside(package,"owner_package_manifest.json")))["sha256"]
        source = inside(package,"source")
        source_manifest = read(inside(source,"retrieval.json"))
        sources = json.loads(source_manifest)
        if not isinstance(sources,dict) or not 1 <= len(sources) <= 40:
            raise ValueError("Invalid source manifest")
        if sha(source_manifest) != manifest["source/retrieval.json"]:
            raise ValueError("Source manifest differs from the staged package receipt")
        documents = [path.name for path in package.glob("*.docx") if not path.name.startswith("~$")]
        if not 1 <= len(documents) <= 8:
            raise ValueError("Expected a bounded set containing the research master")
        masters = []
        for name in documents:
            candidate = read(inside(package,name))
            if sha(candidate) == delivery["master_sha256"]:
                masters.append(candidate)
        if len(masters) != 1:
            raise ValueError("Expected one document matching the staged master receipt")
        master = read_docx_snapshot(masters[0])
        target = self.new_folder(folder,"input")
        snapshot = target / "source"
        snapshot.mkdir()
        put(snapshot / "retrieval.json", source_manifest)
        total = len(master)
        for name, entry in sources.items():
            expected = entry["sha256"]
            data_bytes = read(inside(source,name))
            total += len(data_bytes)
            if total > 60_000_000 or not HEX.fullmatch(expected) or sha(data_bytes) != expected:
                raise ValueError("A source exceeds intake limits or differs from its receipt")
            put(inside(snapshot,name),data_bytes)
        put(target / "master.docx",master)
        state["import"] = {"directory":target.name,"master_sha256":sha(master),
                           "source_manifest_sha256":sha(source_manifest),
                           "source_files":len(sources),"scope":"PRIVATE_OWNER_LOCAL"}

    @staticmethod
    def route(state,data):
        if "import" not in state or "council" in state:
            raise ValueError("Import a package and route one task first")
        council = CouncilWorkspace()
        state["council"] = council.convene({"id":state["id"],
            "summary":bounded_text(data["purpose"]), "specialties":["evidence","numerical","physics","research"]})
        state["routing"] = {"mode":"LOCAL_ADVISORY","external_agent_run":False}

    @staticmethod
    def provider(state,data):
        if "council" not in state or data.get("provider") not in PROVIDERS:
            raise ValueError("Select a supported provider for the routed task")
        state["provider_preflight"] = {"provider":data["provider"],"mode":"OFFLINE_PREFLIGHT",
            "provider_account_verified":False,"budget_authorized":False,"retention_verified":False,
            "disclosure_authorized":False,"status":"BLOCKED","external_agent_run":False,**PROVIDER_POLICY}
        if data["provider"] == "chatgpt_plan":
            from siwc_readiness import offline_preflight

            state["provider_preflight"]["oauth"] = offline_preflight()

    def retrieve(self,state,folder,data):
        if "import" not in state or data.get("consent") is not True or "public_sources" in state:
            raise PermissionError("An explicit, unused public source authorization is required")
        target = inside(folder,state["import"]["directory"])
        source = inside(target,"source")
        raw_manifest = read(inside(source,"retrieval.json"))
        if sha(raw_manifest) != state["import"]["source_manifest_sha256"]:
            raise ValueError("Input manifest was changed")
        manifest = json.loads(raw_manifest)
        if any(manifest.get(name,{}).get("url") != url for name,url in PUBLIC_SOURCES.items()):
            raise PermissionError("A public source is missing from the imported manifest")
        directory = self.new_folder(folder,"retrieval")
        receipts = []
        with ThreadPoolExecutor(max_workers=len(PUBLIC_SOURCES)) as executor:
            downloads = executor.map(get_public_bytes,PUBLIC_SOURCES.values())
            for (filename,url),downloaded in zip(PUBLIC_SOURCES.items(),downloads):
                digest = sha(downloaded)
                if digest != manifest[filename]["sha256"] or downloaded != read(inside(source,filename)):
                    raise ValueError("Public source bytes differ from the imported evidence")
                put(inside(directory,filename),downloaded)
                receipts.append({"file":filename,"url":url,"sha256":digest})
        state["public_sources"] = {"directory":directory.name,"receipts":receipts,
                                   "matched_original":True,"request":"PUBLIC_GET_ONLY"}

    def run(self,state,folder,data):
        if ("council" not in state or "public_sources" not in state or "run" in state
                or data.get("consent") is not True or data.get("engine") != ENGINE_ID):
            raise PermissionError("The registered engine requires source verification and explicit local approval")
        from projects.paper2 import pigment_screening

        if CouncilWorkspace().restore_record(state["council"]) != state["council"]:
            raise ValueError("Council task replay failed")
        source = inside(folder,state["import"]["directory"]) / "source"
        input_manifest = read(inside(source,"retrieval.json"))
        if sha(input_manifest) != state["import"]["source_manifest_sha256"]:
            raise ValueError("Input manifest was changed")
        target = self.new_folder(folder,"run")
        analysis = pigment_screening.run(source,target)
        state["run"] = {"engine":ENGINE_ID,"module":ENGINE_MODULE,"revision":self.revision,
            "engine_sha256":sha(read(Path(pigment_screening.__file__))),"directory":target.name,
            "source_manifest_sha256":sha(input_manifest),"outputs":outputs(target),
            "scope":"SECONDARY_ANALYSIS_OF_PUBLISHED_ABSORPTION",
            "records":len(analysis["records"]),"matched_pairs":analysis["matched_solvent_pairs"],
            "scenarios":len(analysis["screening_scenarios"]),"independent_physical_validation":False}

    @staticmethod
    def verify(state,folder):
        if "run" not in state or "verification" in state:
            raise ValueError("A fresh registered result is required")
        from research_workflow_check import check

        run = state["run"]
        directory = inside(folder,run["directory"])
        if outputs(directory) != run["outputs"]:
            raise ValueError("A run artifact was changed")
        source = inside(folder,state["import"]["directory"]) / "source"
        state["verification"] = check(directory,source)

    def register_discovery(self,state,folder,data):
        if data.get("consent") is not True or "deliverable" not in state:
            raise PermissionError("Explicit approval and a staged research deliverable are required")
        if state["owner_acceptance"] != "PENDING":
            raise PermissionError("An already reviewed local deliverable cannot be superseded here")
        package = inside(self.root,data["package"])
        if package.name in {"managed-projects","receipts"}:
            raise PermissionError("Select a staged discovery package")
        content = {name:read(inside(package,name)) for name in scientific_discovery.FILES}
        hashes = {name:sha(raw) for name,raw in content.items()}
        if "sdp" in state:
            if state["sdp"]["inputs"] != hashes:
                raise ValueError("Another discovery version is already awaiting review")
            return False
        self.refresh_foresight(state,folder)
        if state["sfi"]["current_metrics"]["dataset"]["artifact_integrity"] != "MATCHED":
            raise ValueError("Discovery registration requires the accepted source and run bytes")
        dossier = json.loads(content["traceability.json"])
        if (dossier["baseline_master_sha256"] != state["deliverable"]["master_sha256"]
                or dossier["master_sha256"] != hashes["master.docx"]):
            raise ValueError("The discovery manuscript is not bound to the preserved baseline")
        metrics = scientific_discovery.validate(dossier,state,json.loads(content["plan.json"]),
                                               json.loads(content["results.json"]),hashes)
        audit = inspect_editable_master(content["master.docx"])
        target = self.new_folder(folder,"discovery")
        put(target/"master.docx",content["master.docx"])
        with ZipFile(target/"evidence.zip","x",ZIP_DEFLATED) as archive:
            for name in content:
                if name != "master.docx":
                    archive.writestr(name,content[name])
            archive.writestr("verification.json",json_bytes({"metrics":metrics,"hashes":hashes,
                "studio_audit":audit,"revision":self.revision,"publication":"HOLD"}))
        state["sdp"] = {"inputs":hashes,"metrics":metrics,"protocol":scientific_discovery.POLICY,
            "traceability_nodes":dossier["nodes"], "contradictions":dossier["contradictions"],
            "deliverable":{"directory":target.name,"master_sha256":hashes["master.docx"],
                "evidence_sha256":sha(read(target/"evidence.zip")),"editable":True,
                "master_path":str(target/"master.docx"),"evidence_path":str(target/"evidence.zip"),
                "studio_decision":audit["decision"],"release_authorized":False}}
        state["sfi"]["conditional_discovery"] = [
            {"signal_id":node["signal_id"],"future":node["future"],"condition":node["condition"],
             "assessment":node["assessment"],"traceability_sha256":hashes["traceability.json"]}
            for node in dossier["nodes"] if node["kind"]=="foresight"]
        ssi_emit(state["ssi"],"TASK_SENSOR","SDP_DISCOVERY_BOUND_TO_FORESIGHT",
                 detail={"protocol":scientific_discovery.POLICY,"traceability_sha256":hashes["traceability.json"]})
        return True

    def package(self,state,folder):
        if state.get("verification",{}).get("status") != "PASS" or "deliverable" in state:
            raise ValueError("An independently checked numerical result is required")
        target = self.new_folder(folder,"deliverable")
        master = read_docx_snapshot(read(inside(folder,state["import"]["directory"])/"master.docx"))
        run = inside(folder,state["run"]["directory"])
        if sha(master) != state["import"]["master_sha256"] or outputs(run) != state["run"]["outputs"]:
            raise ValueError("The checked artifacts changed")
        audit = inspect_editable_master(master)
        put(target/"master.docx",master)
        with ZipFile(target/"evidence.zip","x",ZIP_DEFLATED) as archive:
            for name in state["run"]["outputs"]:
                archive.writestr(name,read(run/name))
            archive.writestr("acceptance-evidence.json", json_bytes({
                "intake":state["import"],"council":state["council"],"public_sources":state["public_sources"],
                "provider_preflight":state.get("provider_preflight"),"run":state["run"],
                "verification":state["verification"],"studio_audit":audit,"publication":"HOLD",
                "owner_acceptance":"PENDING"}))
        state["deliverable"] = {"directory":target.name,"master_sha256":sha(master),
            "evidence_sha256":sha(read(target/"evidence.zip")),"editable":True,
            "master_path":str(target/"master.docx"),"evidence_path":str(target/"evidence.zip"),
            "studio_decision":audit["decision"],"release_authorized":False}

    @staticmethod
    def owner_review(state,folder,data):
        if "deliverable" not in state or state["owner_acceptance"] != "PENDING":
            raise ValueError("Select an unreviewed deliverable")
        decision = data.get("decision")
        if decision not in {"ACCEPT_LOCAL_WORKFLOW","RETURN_FOR_REVISION"}:
            raise ValueError("Select an explicit owner review outcome")
        deliverable = state.get("sdp",{}).get("deliverable",state["deliverable"])
        target = inside(folder,deliverable["directory"])
        if (sha(read(inside(target,"master.docx"))) != deliverable["master_sha256"]
                or sha(read(inside(target,"evidence.zip"))) != deliverable["evidence_sha256"]):
            raise ValueError("Deliverable no longer matches the verified review copy")
        state["owner_review"] = {"decision":decision,"reason":bounded_text(data["reason"]),
            "master_sha256":deliverable["master_sha256"],
            "evidence_sha256":deliverable["evidence_sha256"],"release_authorized":False}
        state["owner_acceptance"] = decision
