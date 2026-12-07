"""Explicit evidence gates. No automatic scientific approval or network claims."""
from fractions import Fraction
import re

def ratio_check(numerator, denominator, claimed, strict=False):
    n,d,c=map(lambda x: Fraction(str(x)),(numerator,denominator,claimed))
    if n<0 or d<=0 or c<0: raise ValueError('invalid ratio inputs')
    return {'pass': n/d>c if strict else n/d>=c,'exact_ratio':str(n/d),'physical_validation':False}

def unit_gate(a,b):
    if not a or not b: return 'REVIEW_REQUIRED'
    return 'MATCH_ONLY' if a==b else 'BLOCKED'

def citation_gate(text, references):
    cited=set()
    for group in re.findall(r'\[([\d,\s–-]+)\]',text):
        for item in group.split(','):
            parts=re.split(r'[-–]',item.strip())
            if len(parts)==1 and parts[0].isdigit(): cited.add(int(parts[0]))
            elif len(parts)==2 and all(p.strip().isdigit() for p in parts):
                a,b=map(int,parts)
                if 0<a<=b and b-a<=1000: cited.update(range(a,b+1))
    refs=set(references)
    return {'missing':sorted(cited-refs),'uncited':sorted(refs-cited),'scope':'numeric bracket citations only','external_verification':False}

def requirement_gate(requirements, responses):
    if len(set(requirements))!=len(requirements): raise ValueError('duplicate requirement')
    return {r: 'REVIEW_REQUIRED' if isinstance(responses.get(r),str) and responses[r].strip() else 'MISSING' for r in requirements}

def journal_gate(actual, limits):
    result={}
    for k,v in limits.items():
        if type(v) is not int or v<0: raise ValueError('invalid limit')
        a=actual.get(k)
        result[k]='UNKNOWN' if type(a) is not int or a<0 else ('PASS' if a<=v else 'BLOCKED')
    return result
