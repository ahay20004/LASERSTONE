"""Isolated evidence workflow; no production registry or laser claims."""
from photochemcad_evidence_adapter import normalize_photochemcad_record
from g23_evidence_registry import EvidenceRegistry
from g23_engine_compatibility_audit import audit_engine_compatibility
from g23_evidence_decision_gate import assess_evidence_decision_gate
from g23_evidence_trace_engine import generate_evidence_trace
from g23_evidence_interpretation_engine import generate_evidence_interpretation
from g23_evidence_output_engine import generate_evidence_output

def analyze_record(raw, registry=None):
    normalized = normalize_photochemcad_record(raw)
    if registry is None:
        registry = EvidenceRegistry()
    result = {
        "compatibility": audit_engine_compatibility(normalized),
        "decision": assess_evidence_decision_gate(normalized),
        "trace": generate_evidence_trace(normalized),
        "interpretation": generate_evidence_interpretation(normalized),
        "output": generate_evidence_output(normalized),
        "validation_scope": "SPECTRAL_EVIDENCE_ONLY",
    }
    result["evidence"] = registry.add(normalized)
    return result
