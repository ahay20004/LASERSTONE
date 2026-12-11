"""LS-SDP traceability and acceptance framing over existing scientific receipts."""
from collections import Counter
from hashlib import sha256
import json
import re

from projects.paper2 import gate_g6, theory_incubator

POLICY = "LS-SDP/1"
HEX = re.compile(r"[a-f0-9]{64}")
KINDS = ("source","foundation","gap","hypothesis","test","result","partial","integrated","foresight")
LINKS = {
    "source":(), "foundation":("source",), "gap":("foundation",),
    "hypothesis":("gap",), "test":("hypothesis",), "result":("test",),
    "partial":("gap","result"), "integrated":("partial",), "foresight":("integrated",),
}
GAPS = {"theoretical","experimental","mathematical","methodological","explanatory","application",
        "integration","predictive","reproducibility","evidence"}
FILES = ("traceability.json","plan.json","results.json","replay.py","source-review.md","master.docx")


def fingerprint(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                             ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def rate(n, d, meaning):
    return {"status":"MEASURED" if d else "NOT_EVALUATED","numerator":n,
            "denominator":d,"definition":meaning,"value":n/d if d else None}


def validate(dossier, state, plan, result, data_hashes):
    if dossier.get("protocol") != POLICY or dossier.get("project") != state["id"]:
        raise ValueError("The discovery dossier belongs to another project or protocol")
    run = state["run"]
    ssi = state["ssi"]
    signals = state["sfi"]["signals"]
    if dossier["source_manifest_sha256"] != run["source_manifest_sha256"]:
        raise ValueError("The discovery dossier is not tied to the accepted run")
    receipts = {name:fingerprint(job["receipt"]) for name,job in ssi["jobs"].items()
                if job["status"]=="VERIFIED"}
    if len(receipts)<3 or dossier["ssi_receipts"] != receipts:
        raise ValueError("Verify the current source, numerical and claim receipts first")
    if (result["source_manifest_sha256"] != run["source_manifest_sha256"]
            or result["plan_sha256"] != data_hashes["plan.json"]
            or result["status"] != "PASS" or result["scope"] != "COMPUTATIONAL_ONLY"
            or result["independent_physical_validation"] is not False):
        raise ValueError("The held-out test is missing its plan or computational verification")
    counts = result["counts"]
    expected = {band:len(plan["new_settings"][band+"_nm"])*len(plan["new_settings"]["fwhm_nm"])
                for band in ("blue","red")}
    comparisons = result["outcomes"]
    if len(comparisons) != sum(expected.values()) or result["rank_agreements"] != 2*len(comparisons):
        raise ValueError("The reported number of rankings does not match the registered settings")
    for band,n in expected.items():
        items = [row for row in comparisons if row["band"]==band]
        planned = {(x,b) for x in plan["new_settings"][band+"_nm"]
                   for b in plan["new_settings"]["fwhm_nm"]}
        if ({(row["center_nm"],row["fwhm_nm"]) for row in items} != planned
                or len(items)!=n
                or counts[band] != {"settings":n,"changed":sum(row["first_choices"]["publisher"] !=
                   row["first_choices"]["substitution"] for row in items)}):
            raise ValueError("The expected configurations or outcome denominators do not match")
    values = dossier["nodes"]
    if not isinstance(values,list) or not 1 <= len(values) <= 100:
        raise ValueError("Discovery dossiers require a bounded traceability matrix")
    index = {}
    for node in values:
        key = node["id"]
        if not re.fullmatch(r"[A-Z][A-Z0-9-]{0,24}",key) or key in index or node["kind"] not in LINKS:
            raise ValueError("A discovery trace identifier is invalid or duplicated")
        if not isinstance(node["statement"],str) or not node["statement"].strip():
            raise ValueError("Each discovery trace entry needs a scientific statement")
        index[key] = node
    counts_by_kind = Counter(node["kind"] for node in values)
    if set(counts_by_kind)!=set(KINDS):
        raise ValueError("The dossier must cover every scientific discovery stage")
    competing = []
    for node in values:
        kind = node["kind"]
        allowed = LINKS[kind]
        linked = node["links"]
        if (not isinstance(linked,list) or len(set(linked))!=len(linked)
                or any(item not in index for item in linked)
                or set(index[item]["kind"] for item in linked) != set(allowed)):
            raise ValueError("Missing, invalid or cyclic stage links in the discovery matrix")
        if kind == "source" and (not node["url"].startswith("https://")
                                or node["review_status"] not in {"PRIMARY_REVIEWED","STANDARD_REVIEWED","CANDIDATE"}):
            raise ValueError("Source review must identify an HTTPS primary reference or candidate")
        if kind == "gap" and (node["category"] not in GAPS or node["assessment"] not in
                              {"VERIFIED_WITHIN_CASE","CANDIDATE_OPEN","VERIFIED_BUT_UNRESOLVED"}):
            raise ValueError("Each gap needs a supported classification and review state")
        if kind == "hypothesis":
            theory_incubator.register(node["proposal"])
            for key in ("disconfirmation","scope"):
                if not node[key].strip():
                    raise ValueError("A falsifiable hypothesis needs a scope and disconfirmation criterion")
            for competitor in node["competitors"]:
                if (competitor==node["id"] or index[competitor]["kind"]!="hypothesis"
                        or node["id"] not in index[competitor]["competitors"]):
                    raise ValueError("A competing explanation must be a distinct, reciprocal hypothesis")
                competing.append((node["id"],competitor))
        if kind == "test" and (node["status"] not in {"EXECUTED","PLANNED"}
                               or not node["acceptance_criteria"].strip()):
            raise ValueError("A test requires a declared status and criteria")
        if kind == "result":
            if (node["evidence_sha256"] != data_hashes["results.json"]
                    or node["scope"] != "COMPUTATIONAL_ONLY"
                    or any(index[key]["status"]!="EXECUTED" for key in linked)):
                raise ValueError("A computational result must point to the registered evidence")
        if kind in {"partial","integrated"} and any(not node[k].strip()
            for k in ("criterion","compatibility","tradeoff","uncertainty","verification")):
            raise ValueError("A solution requires physical compatibility, uncertainty and verification details")
        if kind == "foresight":
            if (node["future"] not in {"POSSIBLE","PROBABLE","DESIRABLE"}
                or node["signal_id"] not in {item["signal_id"] for item in signals.values()
                                             if item["status"] in {"ISSUED","ABSTAINED"}}
                or (node["future"]=="PROBABLE" and node["assessment"]!="ABSTAINED")):
                raise ValueError("Foresight requires a current SFI signal and calibrated support for probability")
    if not competing:
        raise ValueError("At least one pair of competing explanations is required")
    checked_claims = gate_g6.validate(dossier["claims"])
    if checked_claims["status"]!="PASS" or any(claim["source_sha256"]!=data_hashes["results.json"]
                                               for claim in dossier["claims"]):
        raise ValueError("The manuscript claims do not match the computational result")
    gaps = {key for key,node in index.items() if node["kind"]=="gap"}
    hypotheses = {key for node in values if node["kind"]=="test" for key in node["links"]}
    mapped = {key for name in hypotheses for key in index[name]["links"]}
    sources = [node for node in values if node["kind"]=="source"]
    findings = [node for node in values if node["kind"]=="result"]
    decisions = [node for node in values if node["kind"] in {"integrated","foresight"}]
    contradictions = dossier["contradictions"]
    if any(item["status"] not in {"OPEN","CONTROLLED_LOCALLY"} or not item["reason"].strip()
           for item in contradictions):
        raise ValueError("Contradictions require a reason and explicit scope")
    metrics = {
        "source_coverage":rate(sum(s["review_status"]=="PRIMARY_REVIEWED" for s in sources),len(sources),
                                 "Primary-checked references / registered scoped references."),
        "gap_to_test_traceability":rate(len(gaps&mapped),len(gaps),
                                        "Gaps linked through a hypothesis to an executed or planned test / registered gaps."),
        "reproducibility":rate(result["rank_agreements"],2*len(comparisons),
                              "Matching independently calculated rankings / all settings in both source versions."),
        "unresolved_contradictions":rate(sum(c["status"]=="OPEN" for c in contradictions),
                                         len(contradictions),"Open contradictions / recorded contradictions."),
        "decision_explainability":rate(sum(bool(node["statement"] and node["links"] and
            (node.get("uncertainty") or node.get("condition"))) for node in decisions),len(decisions),
            "Decisions with trace and limitations / integrated and foresight decisions."),
        "experimental_replication":{"status":"NOT_EVALUATED","reason":"No independently acquired outcomes."},
        "forecast_calibration":{"status":"NOT_EVALUATED","reason":"No labeled prospective holdout or outcome probabilities."},
    }
    return {"protocol":POLICY,"baseline":"ONE_LOCAL_DISCOVERY_CASE",
            "nodes_by_kind":dict(counts_by_kind),"metrics":metrics,"claims_gate":checked_claims["status"],
            "findings":len(findings),"independent_physical_validation":False,"owner_acceptance":"PENDING",
            "release_authorized":False}
