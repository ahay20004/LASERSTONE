"""Explainable, local evidence signals over the verified LS-SSI project context."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import re

POLICY = "LS-SFI/1"
REVIEW_WINDOW = timedelta(days=7)
SHA = re.compile(r"[a-f0-9]{64}")
RULES = {
    "conceptual": ("Shared lineage", "numerical_check",
        "Treat a publisher file and its mirrors as one measurement lineage.",
        "Record lineage before counting independent evidence."),
    "opportunity": ("Independent replication opportunity", "claim_review",
        "The absorption-only review leaves repeatability and device behavior unresolved.",
        "Design a blinded, matched-solvent study with a separately acquired endpoint."),
    "awareness": ("Provider and review availability", None,
        "External review has no verified connection or project disclosure authority.",
        "Keep the case in local review and request independently authenticated evidence when needed."),
    "guidance": ("Constrain the interpretation", "claim_review",
        "The physical claims gate separates absorption observations from unsupported device claims.",
        "Report the absorption result and withhold claims that require further measurements."),
    "early_warning": ("Source-version and eligibility warning", "numerical_check",
        "The verified comparison detected an archived duplicate or a table-to-curve inconsistency.",
        "Before candidate screening or submission, verify the canonical source hashes and retain flagged alternatives."),
    "foresight": ("Future screening performance", None,
        "A labeled temporal holdout and independently observed outcomes are absent.",
        "Define an outcome and holdout before issuing a predictive forecast."),
}
UNAVAILABLE_METRICS = {
    "independent_evidence_concordance": "No independently authenticated study group with a comparable endpoint.",
    "forecast_accuracy": "No validated forecasts and labeled temporal holdout.",
    "brier_score": "No calibrated probabilities paired with observed outcomes.",
    "calibration": "No probability/outcome pairs.",
    "warning_lead_time": "No prospective alert-to-outcome timestamps.",
    "false_alarms": "No labeled negative outcomes.",
    "missed_events": "No labeled positive outcomes.",
    "opportunity_precision": "No independently adjudicated opportunity outcomes.",
}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",",":"),
                             ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def utc(value):
    return value.isoformat(timespec="seconds")


def receipt_set(state, artifacts):
    if artifacts != "MATCHED" or not state.get("run"):
        return {},{}
    run = state["run"]
    sources, verified = {},{}
    for task,job in state.get("ssi",{}).get("jobs",{}).items():
        item = job.get("receipt",{})
        bind = item.get("inputs",{})
        module = item.get("module_sha256","")
        if (job.get("status") != "VERIFIED" or item.get("evidence",{}).get("status") != "PASS"
                or not isinstance(module,str) or not SHA.fullmatch(module)
                or bind.get("source_manifest") != run.get("source_manifest_sha256")
                or bind.get("engine_outputs") != run.get("outputs")):
            continue
        if task not in {"source_integrity","numerical_check","claim_review"}:
            continue
        sources[task] = {"kind":"VERIFIED_LS_SSI_RECEIPT","task":task,
                         "receipt_sha256":digest(item),"module_sha256":module,
                         "source_manifest_sha256":bind["source_manifest"],
                         "analysis_sha256":bind["engine_outputs"].get("analysis.json"),
                         "source_group":"published_absorption_inputs","revision":item.get("revision"),
                         "evidence_type":"DERIVED_LOCAL_AUDIT"}
        verified[task] = item["evidence"]
    return sources,verified


def make_signals(state, context, now):
    artifacts = context["status"]
    refs,verified = receipt_set(state,artifacts)
    jobs = state.get("ssi",{}).get("jobs",{})
    capabilities = state.get("ssi",{}).get("capabilities",{})
    external = capabilities.get("external_review",{}).get("health","UNVERIFIED")
    numerical = verified.get("numerical_check",{})
    conflicts = numerical.get("recorded_inconsistency",{})
    counterevidence = []
    if conflicts.get("archived_duplicate_detected") is True:
        counterevidence.append({"observation":"Archive pigment column duplicated; publisher columns are distinct.",
                                "evidence":refs["numerical_check"],"resolution":"Use verified publisher bytes and retain archive."})
    if conflicts.get("amplitude_records_excluded",0) > 0:
        counterevidence.append({"observation":"A source-table consistency check excluded at least one amplitude record.",
                                "evidence":refs["numerical_check"],"resolution":"Keep flagged records in sensitivity, outside primary magnitude ranking."})
    integrity_warning = artifacts in {"MISMATCH","UNAVAILABLE"} and bool(state.get("run",{}).get("outputs"))
    if integrity_warning:
        counterevidence.append({"observation":"Current input or output bytes cannot be verified against the accepted run.",
                                "evidence":context,"resolution":"Hold downstream use until an owner verifies the exact bytes."})
    signals = {}
    for kind,(title,task,reason,action) in RULES.items():
        evidence = [refs[task]] if task in refs else []
        if kind in {"conceptual","early_warning"} and "source_integrity" in refs:
            evidence.append(refs["source_integrity"])
        if kind == "awareness":
            evidence = [refs["claim_review"]] if "claim_review" in refs else []
            evidence.append({"kind":"PROVIDER_STATE_OBSERVATION",
                             "status":external,"source_group":"local_access_policy",
                             "receipt_sha256":digest(capabilities.get("external_review",{}))})
        issued = kind == "awareness" or (kind not in {"awareness","foresight"} and task in refs)
        if kind == "early_warning":
            issued = bool(counterevidence)
            if integrity_warning:
                evidence.append({"kind":"ARTIFACT_INTEGRITY_OBSERVATION","status":artifacts,
                                 "source_group":"local_integrity_check","receipt_sha256":digest(context)})
                reason = "Source or output integrity could not be established for the stored research artifacts."
                action = "Hold downstream use and reconcile the original bytes with the accepted manifest."

        kind_conflicts = counterevidence if kind in {"conceptual","early_warning","guidance"} else []
        if not issued:
            reason = (reason if kind=="foresight" else
                      "Insufficient verified evidence for this signal. " + (
                          "A specific inconsistency has not been established." if kind=="early_warning"
                          else "A matching current receipt is required."))
            if kind != "foresight":
                action = "Check the accepted artifacts and complete the relevant local review before acting."
        elif kind == "awareness" and external != "OFFLINE":
            reason = "No authenticated external reviewer is established for this project scope."
        classification = ("HYPOTHESIS" if kind=="opportunity" else
                          "SCENARIO" if kind=="foresight" else "OBSERVATION")
        entry = {
            "project":state["id"],"kind":kind,"title":title,"classification":classification,
            "status":"ISSUED" if issued else "ABSTAINED",
            "reason":reason,"evidence":evidence,"counterevidence":kind_conflicts,
            "independent_source_groups_verified":[],
            "dependence":"Publisher files, mirrors and derived checks do not establish independent replication.",
            "evidence_quality":"CHECKED_RECEIPTS" if issued and task in refs else "LIMITED",
            "assumptions":["Existing package, accepted run and scope remain fixed during review."],
            "applicability":"This local project and its published absorption evidence; no device outcome inference.",
            "uncertainty":"UNQUANTIFIED_INDEPENDENT_EXPERIMENTAL_UNCERTAINTY",
            "confidence_probability":None,
            "forecast_horizon":("BEFORE_NEXT_SCREENING_OR_RELEASE_REVIEW" if issued and kind=="early_warning" else None),
            "action":action,"responsible_reviewer":"OWNER_VIA_LOCAL_COUNCIL",
            "review_status":"PENDING","timestamp":utc(now),"review_due":utc(now+REVIEW_WINDOW),
            "expires":utc(now+REVIEW_WINDOW),"release_authorized":False,
        }
        binding = {k:v for k,v in entry.items() if k not in {"timestamp","review_due","expires"}}
        entry["signal_id"] = kind+"-"+digest({"policy":POLICY,"basis":binding})[:24]
        signals[kind] = entry
    return signals,refs,verified


def ratio(n, d, definition):
    return {"status":"MEASURED" if d else "NOT_EVALUATED","numerator":n,"denominator":d,
            "value":n/d if d else None,"definition":definition}


def baseline(state, signals, refs, verified, context, now):
    issued = [item for item in signals.values() if item["status"]=="ISSUED"]
    actionable = [item for item in issued if item["kind"] in {"early_warning","guidance","opportunity"}]
    numerical = verified.get("numerical_check",{})
    memory = state.get("ssi",{})
    complete_numerical = numerical.get("status") == "PASS"
    related = {event["task"] for event in memory.get("events",[])
               if event["kind"]=="SUPPORT_PROPOSED"}
    waves = memory.get("waves",[])
    metrics = {
        "evidence_traceability":ratio(sum(any(x.get("analysis_sha256") for x in i["evidence"])
                                           for i in issued),len(issued),
                                           "Issued signals bound to a verified research artifact / issued signals."),
        "physical_consistency":ratio(int("claim_review" in refs),1 if state.get("run") else 0,
                                     "Matching absorption claim-gate checks / planned checks; software scope only."),
        "reproducible_shape_cases":ratio(numerical.get("shape_cases",0),
                                         context.get("shape_cases",0) if complete_numerical else 0,
                                         "Independent matching shape checks / archived chlorophyll comparisons."),
        "reproducible_weighted_integrals":ratio(numerical.get("weighted_integrals",0),
                                               context.get("weighted_rows",0) if complete_numerical else 0,
                                               "Independently matching integrals / rows in the accepted screening table."),
        "tool_relevance":ratio(len(set(refs) & related),len(related),
                                "Proposed tools returning bound evidence / unique proposed tools; operational proxy."),
        "integration_efficiency":ratio(len(refs),len(waves),
                                      "Evidence-returning tasks per executed wave; includes local workflow only."),
        "decision_explainability":ratio(sum(bool(i["reason"] and i["action"] and i["evidence"] and i["uncertainty"])
                                           for i in actionable),len(actionable),
                                        "Actionable signals with a reason, action, evidence and uncertainty / actionable signals."),
    }
    metrics.update({key:{"status":"NOT_EVALUATED","reason":reason} for key,reason in UNAVAILABLE_METRICS.items()})
    return {"policy":POLICY,"timestamp":utc(now),
            "dataset":{"project_cases":1,"scope":"SINGLE_LOCAL_RESEARCH_CASE","artifact_integrity":context["status"],
                       "source_manifest_sha256":state.get("run",{}).get("source_manifest_sha256"),
                       "analysis_sha256":state.get("run",{}).get("outputs",{}).get("analysis.json")},
            "independent_physical_validation":False,"performance_claim_authorized":False,
            "performance_thresholds":"OWNER_APPROVAL_PENDING","metrics":metrics}


def refresh(state, context, now=None):
    now = now or datetime.now(timezone.utc)
    signals,refs,verified = make_signals(state,context,now)
    proposed = baseline(state,signals,refs,verified,context,now)
    fingerprint = digest({k:v for k,v in proposed.items() if k!="timestamp"})
    sfi = state.setdefault("sfi",{"schema":1,"signals":{},"history":[],"reviews":[]})
    changed = False
    if "baseline" not in sfi:
        sfi["baseline"] = proposed
        changed = True
    if sfi.get("metrics_fingerprint") != fingerprint:
        sfi["metrics_fingerprint"] = fingerprint
        sfi["current_metrics"] = proposed
        changed = True
    for kind,new in signals.items():
        old = sfi["signals"].get(kind)
        if old and old["signal_id"] == new["signal_id"]:
            if old["status"]=="ISSUED" and datetime.fromisoformat(old["expires"]) <= now:
                old["status"]="EXPIRED"
                old["expired_at"]=utc(now)
                changed = True
            continue
        if old:
            sfi["history"].append({"signal":old,"event":"SUPERSEDED","timestamp":utc(now),
                                   "replacement":new["signal_id"]})
        sfi["signals"][kind] = new
        changed = True
    return changed


def review(state, identifier, decision, reason, now=None):
    now = now or datetime.now(timezone.utc)
    if decision not in {"ACKNOWLEDGE","REQUEST_EVIDENCE","RETRACT"}:
        raise ValueError("Select an authorized signal review outcome")
    root = state["sfi"]
    signal = next((item for item in root["signals"].values() if item["signal_id"]==identifier),None)
    if (not signal or signal["status"] in {"RETRACTED","EXPIRED"}
            or datetime.fromisoformat(signal["expires"]) <= now):
        raise ValueError("Select a current, reviewable signal")
    if signal.get("last_review")=={"decision":decision,"reason":reason}:
        return False
    signal["last_review"] = {"decision":decision,"reason":reason}
    signal["review_status"] = decision
    if decision == "RETRACT":
        signal["status"] = "RETRACTED"
    root["reviews"].append({"signal_id":identifier,"decision":decision,"reason":reason,
                            "reviewed_at":utc(now),"role":"AUTHENTICATED_LOCAL_OWNER",
                            "release_authorized":False})
    return True
