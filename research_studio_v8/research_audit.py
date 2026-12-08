"""Structural evidence only; never certifies mathematical or bibliographic validity."""
import re
from docx import Document
from io import BytesIO
from .docx_input import read_docx_snapshot

def audit_details(path):
 d=Document(BytesIO(read_docx_snapshot(path))); equations=[]
 for i,t in enumerate(d.tables):
  for j,r in enumerate(t.rows):
   if len(r.cells)==2:
    a,b=(c.text.strip() for c in r.cells)
    m=re.fullmatch(r'\((\d+)\)',b)
    if m and a and re.search(r'[=<>≤≥≈∝]',a):
     equations.append({'table':i,'row':j,'number':int(m[1]),'text':a})
 numbers=[e['number'] for e in equations]
 paragraphs=[p.text.strip() for p in d.paragraphs]
 start=next((i for i,p in enumerate(paragraphs) if re.fullmatch(r'(?:\d+\.?\s+)?References',p,re.I)),None)
 refs=[p for p in paragraphs[start+1:] if p] if start is not None else []
 doi_pattern=r'10\.\d{4,9}/[^\s<>]+'
 return {'table_equation_candidates':equations,'numbering_contiguous_in_tables':numbers==list(range(1,len(numbers)+1)) if numbers else None,'native_math_objects':len(d.element.xpath('.//m:oMath')),'reference_section_found':start is not None,'reference_paragraph_candidates':len(refs),'doi_candidates':list(dict.fromkeys(x.rstrip('.,;)') for p in refs for x in re.findall(doi_pattern,p,re.I))),'reference_placeholders':[p for p in refs if re.search(r'insert version|access date|to be confirmed|\[insert',p,re.I)],'mathematical_validity':'NOT_ASSESSED','reference_accuracy':'NOT_VERIFIED'}
