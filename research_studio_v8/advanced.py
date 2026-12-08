"""Conservative author-year and evidence screening; no external verification."""
import re, unicodedata, hashlib, json
from collections import Counter
from docx import Document
from io import BytesIO
from .docx_input import read_docx_snapshot
NAME=r'[^\W\d_]+(?:[-’\'][^\W\d_]+)*'
YEAR=r'(?:19|20)\d{2}[a-z]?'
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
def key(a,y): return norm(a),y.lower()
def author_year(text, refs):
 keys=[]; unparsed=[]
 for r in refs:
  m=re.match(r'^\s*('+NAME+r'),.*?\(('+YEAR+r')\)',r)
  if m: keys.append(key(*m.groups()))
  else: unparsed.append(r)
 cited=set()
 for group in re.findall(r'\(([^()]*)\)',text):
  for part in group.split(';'):
   m=re.match(r'\s*('+NAME+r')(?:\s+et al\.|\s+(?:&|and)\s+'+NAME+r')?,\s*('+YEAR+r')\b',part)
   if m: cited.add(key(*m.groups()))
 for m in re.finditer(r'\b('+NAME+r')(?:\s+et al\.|\s+(?:&|and)\s+'+NAME+r')?\s*\(('+YEAR+r')\)',text): cited.add(key(*m.groups()))
 return {'matched':sorted(cited&set(keys)),'missing_candidates':sorted(cited-set(keys)),'uncited_candidates':sorted(set(keys)-cited),'ambiguous_keys':sorted(k for k,v in Counter(keys).items() if v>1),'unparsed_count':len(unparsed),'external_verification':False,'scope':'first-author/year heuristic; manual review required'}
def metadata(refs):
 dois=[x.rstrip('.,;)').lower() for r in refs for x in re.findall(r'10\.\d{4,9}/[^\s<>]+',r)]
 return {'doi_candidates':len(dois),'duplicate_dois':sorted(k for k,v in Counter(dois).items() if v>1),'placeholder_count':sum(bool(re.search(r'insert version|access date|\[insert|to be confirmed',r,re.I)) for r in refs),'external_verification':False}
def evidence_gate(domain, evidence):
 required={'LIBS':('raw_spectra','calibration','units','provenance'),'photovoltaics':('illumination','iv_data','temperature','provenance')}.get(domain)
 if required is None: return {'decision':'UNSUPPORTED_DOMAIN','physical_validation':False}
 missing=[k for k in required if evidence.get(k) is not True]
 return {'decision':'BLOCKED_PHYSICAL_CLAIM' if missing else 'EXPERT_REVIEW_REQUIRED','missing':missing,'physical_validation':False}
def trace(claim, sources, decision):
 if not claim.strip() or not sources or any(not isinstance(s,str) or not s.strip() for s in sources): raise ValueError('claim and sources required')
 if decision not in ('REVIEW_REQUIRED','BLOCKED','CALCULATION_ONLY'): raise ValueError('unsupported decision')
 record={'claim':claim,'sources':list(sources),'decision':decision}; record['sha256']=hashlib.sha256(json.dumps(record,sort_keys=True,ensure_ascii=False).encode()).hexdigest(); return record
def inspect_advanced(path):
 d=Document(BytesIO(read_docx_snapshot(path))); p=[x.text.strip() for x in d.paragraphs]; i=next((i for i,x in enumerate(p) if re.fullmatch(r'(?:\d+\.?\s+)?References',x,re.I)),len(p)); refs=[x for x in p[i+1:] if x]; return {'author_year':author_year(' '.join(p[:i]),refs),'metadata':metadata(refs),'decision':'REVIEW_REQUIRED'}
