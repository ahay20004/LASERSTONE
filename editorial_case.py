"""Local editorial case intake; no network, submission or scientific approval."""
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from hashlib import sha256

WORKFLOWS = ("peer_review", "author_revision", "editorial_admin")
CLASSIFICATIONS = ("PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED")

@dataclass(frozen=True)
class Case:
    case_id: str
    workflow: str
    classification: str
    source: Path
    source_sha256: str
    external_processing_authorized: bool = False
    submission_authorized: bool = False

def intake(source, workflow, classification="CONFIDENTIAL"):
    if workflow not in WORKFLOWS or classification not in CLASSIFICATIONS:
        raise ValueError("Invalid workflow or confidentiality classification")
    if workflow == "peer_review" and classification not in ("CONFIDENTIAL", "RESTRICTED"):
        raise ValueError("Peer review requires confidential local intake")
    source = Path(source).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in (".docx", ".pdf", ".txt"):
        raise ValueError("Expected a local manuscript or editorial document")
    digest = sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return Case("LS-PRIME-"+uuid4().hex, workflow, classification, source, digest.hexdigest())
