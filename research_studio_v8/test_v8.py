import io, zipfile, tempfile, json
import unittest
from pathlib import Path
from docx import Document
from .integration import run, reference_gate
from . import test_http

def test_adapter_contract():
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'source.docx'; d=Document();d.add_paragraph('Original');d.save(p); original=p.read_bytes()
        assert run(p)['decision']=='REVIEW_REQUIRED'
        z=zipfile.ZipFile(io.BytesIO(run(p,edits=[dict(index=0,original='Original',replacement='Revised',approved=True)])))
        assert Document(io.BytesIO(z.read('manuscript.docx'))).paragraphs[0].text=='Revised'
        assert p.read_bytes()==original

def test_reference_fail_closed():
    assert reference_gate('10.1000/test')['status']=='EXTERNAL_LOOKUP_REQUIRED'
    assert reference_gate('10.1000/test',{'DOI':'10.1000/other'})['status']=='MISMATCH'
    assert reference_gate('10.1000/test',{'DOI':'10.1000/test'})=={'status':'IDENTIFIER_MATCH_ONLY','external_verification':False}

def test_local_operational_cycle():
    h=test_http.HTTPTests();h.setUp()
    try:
        h.test_get();h.test_audit();h.test_export();h.test_unapproved();h.test_cross_origin()
    finally: h.tearDown()


def load_tests(loader, tests, pattern):
    for check in (test_adapter_contract, test_reference_fail_closed, test_local_operational_cycle):
        tests.addTest(unittest.FunctionTestCase(check))
    return tests
