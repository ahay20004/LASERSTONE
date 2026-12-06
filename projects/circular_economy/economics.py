"""LS-CEI foundation: monetary values in SAR per common decision unit."""
from math import isfinite, isclose

def number(x, nonnegative=False):
    if isinstance(x, bool) or not isinstance(x, (int,float)) or not isfinite(x) or (nonnegative and x<0):
        raise ValueError('Invalid numeric input')
    return float(x)

def probability(x):
    x=number(x,True)
    if x>1: raise ValueError('Probability exceeds one')
    return x

def profit(streams, costs, avoided=0):
    revenue=sum(number(m,True)*probability(y)*number(p,True) for m,y,p in streams)
    return revenue+number(avoided,True)-sum(number(c,True) for c in costs)

def information_value(prior, payoff, likelihood, cost=0):
    """Rows: actions in payoff; states in likelihood. Columns: states / signals.
    Payoff excludes incremental measurement cost. All monetary inputs share units.
    """
    p=[probability(x) for x in prior]; n=len(p)
    if not n or not isclose(sum(p),1,abs_tol=1e-10): raise ValueError('Invalid prior')
    u=[[number(x) for x in row] for row in payoff]
    l=[[probability(x) for x in row] for row in likelihood]
    if not u or any(len(row)!=n for row in u) or len(l)!=n or not l[0]: raise ValueError('Invalid shape')
    k=len(l[0])
    if any(len(row)!=k or not isclose(sum(row),1,abs_tol=1e-10) for row in l): raise ValueError('Invalid likelihood')
    c=number(cost,True)
    baseline=max(sum(p[i]*row[i] for i in range(n)) for row in u)
    informed=0; decisions=[]
    for j in range(k):
        weights=[p[i]*l[i][j] for i in range(n)]
        prob=sum(weights)
        if prob==0: continue
        values=[sum(weights[i]*row[i] for i in range(n)) for row in u]
        a=max(range(len(u)),key=values.__getitem__)
        informed+=values[a]
        decisions.append({'signal':j,'probability':prob,'action':a})
    evpi=sum(p[i]*max(row[i] for row in u) for i in range(n))-baseline
    evsi=max(0,informed-baseline)
    return dict(baseline=baseline,informed=informed,evsi=evsi,evpi=max(0,evpi),nmv=evsi-c,break_even_cost=evsi,decisions=decisions,scientific_validation=False)
