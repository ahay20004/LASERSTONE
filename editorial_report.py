"""Local draft reports; never send or imply editorial acceptance."""
from pathlib import Path

def response_report(case, ledger):
    if case.workflow != "author_revision":
        raise ValueError("Author revision case required")
    lines=["POINT-BY-POINT RESPONSE — DRAFT", "Case: "+case.case_id,
           "Source SHA-256: "+case.source_sha256,
           "Human verification complete: "+str(ledger.ready_for_human_review()), ""]
    for item in ledger.snapshot():
        lines.extend([item.identifier+" | "+item.origin, "Original comment:",item.original,
            "Response:",item.response or "[Pending]", "Evidence:",item.evidence or "[Pending]",
            "Manuscript location:",item.location or "[Pending]",
            "Disposition: "+item.disposition, "Human verified: "+str(item.verified),""])
    lines.append("Draft only. No submission or publication authorization.")
    return "\n".join(lines)+"\n"

def export_draft(case, ledger, destination):
    path=Path(destination)
    if path.suffix.lower() != ".txt":
        raise ValueError("Plain text draft required")
    with path.open("x",encoding="utf-8") as stream:
        stream.write(response_report(case,ledger))
    return path
