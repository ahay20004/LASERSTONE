"""Verified read-only adapters used by the local LS-SSI worker."""
import json
from pathlib import Path
import sys

from projects.paper2 import gate_g1, gate_g3
from research_workflow import inside, json_bytes, outputs, read, sha
import research_workflow_check
from scientific_sensory import TOOLS

MAX_REQUEST = 80_000


def inspect_task(task, request):
    folder = Path(request["folder"]).resolve(strict=True)
    snapshot = inside(folder,request["import"]["directory"])
    source = inside(snapshot,"source")
    raw = read(inside(source,"retrieval.json"))
    if sha(raw) != request["reviewed_source_manifest"]:
        raise ValueError("Source manifest no longer matches the run")
    manifest = json.loads(raw)
    if task == "source_integrity":
        files = [{"path":name,"sha256":item["sha256"],"source_id":name,"rights_status":"unknown"}
                 for name,item in manifest.items()]
        attested = gate_g1.verify({"files":files},source)
        if attested["status"] != "PASS":
            raise ValueError("Local source integrity failed")
        retrieval = request["public_sources"]
        copies = inside(folder,retrieval["directory"])
        for entry in retrieval["receipts"]:
            name = entry["file"]
            if (entry["sha256"] != manifest[name]["sha256"]
                    or sha(read(inside(copies,name))) != entry["sha256"]):
                raise ValueError("The public reference copy differs")
        return gate_g1, {"status":"PASS","source_files":attested["checked"],
                         "verified_public_copies":len(retrieval["receipts"])}
    run = request["run"]
    numerical = inside(folder,run["directory"])
    if outputs(numerical) != run["outputs"]:
        raise ValueError("The registered analysis artifacts changed")
    report = json.loads(read(inside(numerical,"analysis.json")))
    if task == "numerical_check":
        result = research_workflow_check.check(numerical,source)
        mismatched = [record["id"] for record in report["records"]
                      if record.get("absolute_screen_eligible") is False]
        result["recorded_inconsistency"] = {
            "amplitude_records_excluded":len(mismatched),
            "archived_duplicate_detected":report["archive_audit"]["archive_c2_equals_c3_rows"] > 0,
        }
        return research_workflow_check, result
    if set(request["dependencies"]) != set(TOOLS["claim_review"].dependencies):
        raise ValueError("Claim review requires both independent receipts")
    evidence = report["claims_gate"]["evidence_types"]
    if evidence != ["absorption"]:
        raise ValueError("This scientific review is limited to absorption evidence")
    reassessed = gate_g3.evaluate(evidence)
    if reassessed["claims"] != report["claims_gate"]["claims"]:
        raise ValueError("The independent claims gate differs from the archived report")
    return gate_g3, {"status":"PASS","eligible_claims":[name for name,c in reassessed["claims"].items()
                        if c["status"]=="ELIGIBLE_FOR_REVIEW"],
                    "unsupported_claims":[name for name,c in reassessed["claims"].items()
                        if c["status"]=="NOT_SUPPORTED"],
                    "independent_physical_validation":False,"independent_human_review":False}


if __name__ == "__main__":
    task = sys.argv[1]
    if task not in TOOLS:
        raise ValueError("Unknown fixed local capability")
    raw = sys.stdin.buffer.read(MAX_REQUEST+1)
    if len(raw) > MAX_REQUEST:
        raise ValueError("Local worker request exceeds the resource limit")
    module, evidence = inspect_task(task,json.loads(raw))
    if evidence.get("status") != "PASS":
        raise ValueError("The selected scientific gate did not pass")
    sys.stdout.buffer.write(json_bytes({"type":TOOLS[task].result,"evidence":evidence,
                                       "module_sha256":sha(read(Path(module.__file__)))}))
