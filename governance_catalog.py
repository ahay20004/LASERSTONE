"""Read-only public governance catalogue; never scan private records."""
from pathlib import Path
from hashlib import sha256

DOCUMENTS = [
    "city/docs/CAMPUS_ARCHITECTURE.md",
    "city/docs/UNIVERSITY_MASTER_PLAN.md",
    "city/README_CITY.md",
    "governance/README.md",
    "governance/OWNER_COCKPIT_ISOLATION.md",
    "city/docs/BUILDING_STANDARDS.md",
    "BLOCKER_RESOLUTION_REGISTER.md",
    "RESOURCE_ACCEPTANCE_REPORT.md",
    "SESSION_CLOSURE_AUDIT.md",
    "AGENT_COUNCIL.md",
    "G24_CONSOLIDATION_REGISTER.md",
    "G24_SESSION5_CLOSURE_2026-11-27.md",
    "G24_SESSION6_ACCEPTANCE_CHECKPOINT.md",
    "INTEGRATION_STABILITY_GATE.md",
    "LASERSTONE_PR_CLOSURE_FINAL_2026-11-22.md",
    "LS_PRIME_01_CHARTER.md",
    "RESOURCE_AVAILABILITY_STANDARD.md",
    "SCIENTIFIC_EDUCATIONAL_CHARTER.md",
    "SCIENTIFIC_VISUALIZATION_STANDARD.md",

    "projects/paper2/CLOSURE_CHECKPOINT_2026-11-22.md",
    "projects/paper2/GOVERNANCE.md"
]

def read_document(root, identifier):
    if identifier not in DOCUMENTS:
        raise ValueError("Document is not in the public governance catalogue")
    root=Path(root).resolve()
    path=root / identifier
    if path.resolve() != path or not path.is_file():
        raise ValueError("Missing or redirected governance document")
    with path.open("rb") as stream:
        data=stream.read(1024*1024+1)
    if len(data)>1024*1024:
        raise ValueError("Document exceeds local viewer limit")
    if not data.strip():
        raise ValueError("Empty governance document; content required")
    return {"path":identifier,"sha256":sha256(data).hexdigest(),
            "approval_status":"NOT_VERIFIED","text":data.decode("utf-8")}
