"""Private host adapter; no network or automatic scientific approval."""
from .workflow import inspect, package
from .docx_input import read_docx_snapshot

def run(source, reviewer=None, evidence=None, edits=None):
    snapshot = read_docx_snapshot(source)
    result = (inspect(snapshot, reviewer, evidence) if edits is None
              else package(snapshot, None, edits, reviewer, evidence))
    if read_docx_snapshot(source) != snapshot:
        raise RuntimeError('source integrity violation')
    return result

def reference_gate(doi, record=None):
    """Compare supplied registry record; never infer that it was fetched externally."""
    if not record: return {'status':'EXTERNAL_LOOKUP_REQUIRED','external_verification':False}
    match=doi.strip().casefold()==str(record.get('DOI','')).strip().casefold()
    return {'status':'IDENTIFIER_MATCH_ONLY' if match else 'MISMATCH','external_verification':False}
