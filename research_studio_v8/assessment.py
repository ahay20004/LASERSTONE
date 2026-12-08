"""Conservative structural screening, not scientific peer review."""
import re
from docx import Document
from .research_audit import audit_details
from io import BytesIO
from .docx_input import read_docx_snapshot

def assess(path):
    d=Document(BytesIO(read_docx_snapshot(path)))
    paragraphs=[p.text.strip() for p in d.paragraphs if p.text.strip()]
    headings=[p.text for p in d.paragraphs if p.style.name.startswith('Heading')]
    sections={k:any(re.match(r'^(?:\d+(?:\.\d+)*\.?\s+)?'+pattern+r'\b',p,re.I) for p in paragraphs) for k,pattern in {'abstract':'abstract','introduction':'introduction','methods':'(?:materials and methods|methods|methodology)','results':'results','discussion':'discussion','conclusion':'conclusions?','references':'references'}.items()}
    return {'detailed_audit':audit_details(path),'sections_detected':sections,'headings':headings,'native_math_objects':len(d.element.xpath('.//m:oMath')),'equation_detection_complete':False,'manual_review_required':['scientific novelty','physical validity','reference accuracy','journal compliance','reviewer response adequacy'],'decision':'REVIEW_REQUIRED'}
