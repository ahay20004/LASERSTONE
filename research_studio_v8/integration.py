"""Private host adapter; no network or automatic scientific approval."""
from .workflow import inspect, package
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib

def run(source, reviewer=None, evidence=None, edits=None):
    source=Path(source)
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    with TemporaryDirectory() as tmp:
        result=inspect(source, reviewer, evidence) if edits is None else package(source,Path(tmp)/'output.docx',edits,reviewer,evidence)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:
        raise RuntimeError('source integrity violation')
    return result

def reference_gate(doi, record=None):
    """Compare supplied registry record; never infer that it was fetched externally."""
    if not record: return {'status':'EXTERNAL_LOOKUP_REQUIRED','external_verification':False}
    match=doi.strip().casefold()==str(record.get('DOI','')).strip().casefold()
    return {'status':'IDENTIFIER_MATCH_ONLY' if match else 'MISMATCH','external_verification':False}
