"""Local research workflow; human-approved edits only."""
from pathlib import Path
from .studio import audit, export
from .assessment import assess
from .ls_sei import audit as spectral_audit
from docx import Document
import json, zipfile, io
from .gates import citation_gate, requirement_gate, journal_gate
from .advanced import inspect_advanced

def screening(source, requirements=None, responses=None, limits=None):
    d=Document(source)
    import re
    paragraphs=[p.text for p in d.paragraphs]
    start=next((i for i,p in enumerate(paragraphs) if re.fullmatch(r"(?:\d+\.?\s+)?References",p.strip(),re.I)),len(paragraphs))
    refs = [
        int(match[1] or match[2])
        for paragraph in paragraphs[start + 1:]
        if (match := re.match(r"^\s*(?:\[(\d+)\]|(\d+)\.)", paragraph))
    ]
    return {"citations":citation_gate(" ".join(paragraphs[:start]),refs) if refs else {"status":"REFERENCE_NUMBERING_UNRESOLVED"},"requirements":requirement_gate(requirements or [],responses or {}),"journal":journal_gate({"words":len(" ".join(paragraphs[:start]).split()),"figures":len(d.inline_shapes)},limits or {}),"decision":"REVIEW_REQUIRED"}

def inspect(source, reviewer=None, evidence=None):
    result={'manuscript':audit(source),'assessment':assess(source),'reviewer':audit(reviewer) if reviewer else None,'spectral':{},'decision':'REVIEW_REQUIRED','screening':screening(source),'advanced':inspect_advanced(source)}
    for element, row in (evidence or {}).items():
        result['spectral'][element]=spectral_audit(row['peel'],row['pulp'],compatibility=row.get('compatibility','unknown'))
    return result

def produce(source, destination, edits, reviewer=None, evidence=None):
    report=inspect(source,reviewer,evidence)
    report['output']=export(source,destination,edits)
    return report

def package(source,destination,edits,reviewer=None,evidence=None):
    report=produce(source,destination,edits,reviewer,evidence)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(destination,'manuscript.docx')
        z.writestr('audit.json',json.dumps(report,ensure_ascii=False,indent=2))
    return out.getvalue()
