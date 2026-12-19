"""Search prefix expressions over observations, then equality-guarded residuals."""
import itertools
import numpy as np
from reader import OPS, value, features, gates, predict


def terms():
    levels = {1:list('XYC')}
    for n in (3,5):
        levels[n] = [op+a+b for op in OPS for k in range(1,n,2)
                     for a in levels[k] for b in levels[n-1-k]
                     if op == '-' or a<b]
    return sorted({p for items in levels.values() for p in items}, key=lambda p:(len(p),p))


def learn(x,y,i,j,target):
    # Evaluate the finite arithmetic pool on calibration positions only.
    w,h = len(x),len(y)
    a,b,c = x[i].astype('i4'),y[j].astype('i4'),int(x[w//2])
    codes = terms()
    def values(p, hit):
        return np.broadcast_to(value(p,a[hit],b[hit],c),a[hit].shape).astype('u1')
    allrows = slice(None)
    def rank(p):
        return np.count_nonzero(values(p,allrows)!=target),len(p),p
    p = min(codes,key=rank)
    current = values(p,allrows).copy()
    log = [(p,int((current!=target).sum()))]
    if log[0][1] == 0:
        return log
    d = features(i,j,w,h)
    g = gates(i,j,w,h)
    tests = {}
    for u,v in itertools.combinations(d,2):
        same = d[u]==d[v]
        for gate,cond in g.items():
            hit = np.flatnonzero(same & cond)
            if len(hit) >= 4:
                tests[u+v+gate] = hit
    # At each step use only the rule removing most mistakes. Ties favor
    # short expressions. Require at least four net corrections per step.
    for _ in range(6):
        best = (0,0,'')
        for prefix,hit in tests.items():
            old = int((target[hit]!=current[hit]).sum())
            if old < max(4,-best[0]):
                continue
            for q in codes:
                diff = int((target[hit]!=values(q,hit)).sum())-old
                best = min(best,(diff,len(q),prefix+q))
                if diff == -old:
                    break
        if best[0] > -4:
            break
        case = best[2]
        hit = tests[case[:3]]
        current[hit] = values(case[3:], hit)
        p += '.'+case
        log.append((p,int((current!=target).sum())))
        if log[-1][1]==0:
            break
    if not np.array_equal(current,predict(p,x,y,i,j)):
        raise ArithmeticError('search and reader disagree')
    return log


def calibrate(a, sparse):
    h,w = a.shape
    x,y = a[h//2].copy(), a[:,w//2].copy()
    anchors = np.zeros_like(a, dtype=bool)
    anchors[h//2] = anchors[:,w//2] = True
    if sparse:
        rng = np.random.default_rng(422613)
        take = (rng.integers(16,size=a.shape)==0) & ~anchors
    else:
        take = ~anchors
    j,i = np.where(take)
    return learn(x,y,i,j,a[j,i]), take, anchors
