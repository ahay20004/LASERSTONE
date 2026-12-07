"""Evidence-state reconstruction; no inference of physical calibration."""
from fractions import Fraction
from dataclasses import dataclass
@dataclass(frozen=True)
class Evidence:
    state: str
    value: Fraction | None

def parse(raw):
    s=raw.strip()
    if s.lower()=='uncertain': return Evidence('uncertain',None)
    state={'<':'upper','>':'lower'}.get(s[:1],'exact')
    v=Fraction(s[1:] if state!='exact' else s)
    if v<0 or (state!='exact' and v==0): raise ValueError('invalid nonnegative evidence')
    return Evidence(state,v)

def bound(a,b,compatibility='unknown'):
    if compatibility not in ('unknown','verified','incompatible'): raise ValueError('compatibility')
    if compatibility=='incompatible' or a.state not in ('lower','exact') or b.state not in ('upper','exact') or b.value<=0: return None
    q=a.value/b.value
    n=q*100; floor=n.numerator//n.denominator
    return {'bound':f'{floor//100}.{floor%100:02d}', 'strict':a.state=='lower' or b.state=='upper','status':'conditional' if compatibility=='unknown' else 'reporting_scale','requires_positive_denominator':b.state=='upper','physical_validation':False}

def audit(peel,pulp,concordance='unresolved',compatibility='unknown'):
    p=list(map(parse,peel)); f=list(map(parse,pulp))
    pairs=[bound(a,b,compatibility) for a in p for b in f]
    complete=bool(p and f) and all(x is not None for x in pairs)
    minimum=min(pairs,key=lambda x:Fraction(x['bound'])) if complete else None
    return {'DAC':{'E':{'peel':peel,'pulp':pulp},'Q':minimum,'A':'peel/pulp','G':'unresolved','M':'unresolved','Uc':[x.state for x in p+f]},'ECI':{'P':'low','Mmet':'low','C':concordance,'V':'absent'},'physical_claim_allowed':False,'pairs':pairs}
