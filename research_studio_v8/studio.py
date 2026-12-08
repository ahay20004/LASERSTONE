"""Local manuscript intake, structural audit and approved edits; no network."""
from pathlib import Path
from io import BytesIO
from hashlib import sha256
from docx import Document
from docx.shared import RGBColor
import json
from .docx_input import read_docx_snapshot

def audit(path):
    data = read_docx_snapshot(path)
    d=Document(BytesIO(data))
    return {'sha256':sha256(data).hexdigest(),'paragraphs':len(d.paragraphs),'tables':len(d.tables),'images':len(d.inline_shapes),'equations':len(d.element.xpath('.//m:oMath')),'flags':[{'index':i,'text':p.text} for i,p in enumerate(d.paragraphs) if any(s in p.text.lower() for s in ('to be confirmed','authors to complete','insert version','to be completed'))], 'scientific_validation':'NOT_ESTABLISHED'}

def revise(source, edits):
    d=Document(BytesIO(read_docx_snapshot(source)))
    seen=set()
    for e in edits:
        i=e['index']
        if type(i) is not int or not 0 <= i < len(d.paragraphs): raise ValueError('invalid paragraph index')
        p=d.paragraphs[i]
        if i in seen or e.get('approved') is not True or p.text!=e['original']: raise ValueError('unapproved, duplicate or stale edit')
        if len(p.runs)!=1 or p._p.xpath('.//m:oMath|.//w:drawing|.//w:hyperlink|.//w:fldChar|.//w:instrText'): raise ValueError('complex paragraph requires manual review')
        p.runs[0].text=e['replacement']; p.runs[0].font.color.rgb=RGBColor(0,128,0);seen.add(i)
    buffer = BytesIO()
    d.save(buffer)
    return buffer.getvalue()


def write_draft(source, destination, data):
    if not isinstance(source, bytes) and Path(source).resolve() == Path(destination).resolve():
        raise ValueError('source must be preserved')
    with Path(destination).open('xb') as stream:
        stream.write(data)


def export(source, destination, edits):
    data = revise(source, edits)
    report = audit(data)
    write_draft(source, destination, data)
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--output');p.add_argument('--edits');a=p.parse_args()
    print(json.dumps(export(a.source,a.output,json.loads(Path(a.edits).read_text())) if a.output and a.edits else audit(a.source),ensure_ascii=False,indent=2))
