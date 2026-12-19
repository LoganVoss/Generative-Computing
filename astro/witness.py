"""Post-hoc numerical audit of eight fields documented in data/CATALOG.md.

Positive monomials become linear inequalities in log coordinates. Decimal
arithmetic locates candidate triples, then exact rational inequalities check
the witness, including a two-sided bound on pi. No solver tolerance enters
the verification. A compatible triple need not be the original triple.
"""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import math
import sys

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT/'data', ROOT/'results'
CAT = 'm31_bubble_catalog_final_yes_118.tab'
PROFILE = 'merged_sampling_profile_muH_2p34.tsv'


def atan_bounds(x, pairs=22):
    # Alternating series at 1/x. Even partial sum is a lower bound.
    s = sum(F((-1)**i,(2*i+1)*x**(2*i+1)) for i in range(2*pairs))
    return s, s+F(1,(4*pairs+1)*x**(4*pairs+1))


def pi_bounds():
    # For a = atan(1/5), b = atan(1/239), doubling twice and
    # subtracting gives tan(4a-b) = 1 with 0 < 4a-b < 4/5.
    t = F(1,5)
    for _ in range(2):
        t = 2*t/(1-t*t)
    u = F(1,239)
    assert (t-u)/(1+t*u)==1
    a, A = atan_bounds(5)
    b, B = atan_bounds(239)
    assert 0 < 4*a-B < 4*A-b < F(4,5)
    return (16*a-4*B,16*A-4*b)


# Exact decimal coefficients from supplied CATALOG.md.
PC = F('3.0e18')
MYR = F('1e6')*F('3.154e7')
KMS = F('1e5')
MU = F('2.34e-24')
TIME = F('0.6')*PC/(KMS*MYR)
ENERGY = F('0.5')*MU*KMS**2/MYR/F('1e-28')
WEAVER = F('1.2')/(10**2*100**3)
MOMENTUM = F(4,3)*PC**3*MU*KMS
PI_LO, PI_HI = pi_bounds()

# Header, coefficient lower/upper, exponents of radius, velocity, density.
RULES = [
    ('radius_pc', 1,1,(1,0,0)),
    ('expansion_vel', 1,1,(0,1,0)),
    ('n_HI_ring_cm-3', 1,1,(0,0,1)),
    ('t_exp_paper_Myr', TIME,TIME,(1,-1,0)),
    ('dot_e_paper_1e-28', ENERGY/TIME, ENERGY/TIME,(-1,3,1)),
    ('SN_weaver', WEAVER,WEAVER,(3,2,1)),
    ('SN_num', WEAVER/2,WEAVER/2,(3,2,1)),
    ('p_rad_cgs', MOMENTUM*PI_LO,MOMENTUM*PI_HI,(3,1,1))
]


def window(text):
    # Half of one last printed place, including any scientific exponent.
    v = D(text)
    step = F(10)**v.as_tuple().exponent
    return F(v)-step/2,F(v)+step/2


def decimal(x):
    return D(x.numerator)/D(x.denominator)


def bands(row):
    constraints = []
    for name, lo, hi, powers in RULES:
        a, b = window(row[name])
        assert a>0
        constraints.append((powers,decimal(b/hi).ln()))
        constraints.append((tuple(-i for i in powers),-decimal(a/lo).ln()))
    return constraints


def eliminate(ineq, count):
    # Fourier-Motzkin with integer normal vectors and decimal offsets.
    if count == 0:
        return [] if all(b >= 0 for a,b in ineq) else None
    less, more, flat = [], [], []
    for a,b in ineq:
        if a[-1]>0:
            less.append((a,b))
        elif a[-1]<0:
            more.append((a,b))
        else:
            flat.append((a[:-1],b))
    for a,b in less:
        for c,d in more:
            v = tuple(a[-1]*y-c[-1]*x for x,y in zip(a[:-1],c[:-1]))
            flat.append((v,a[-1]*d-c[-1]*b))
    compact = {}
    for v,f in flat:
        g = math.gcd(*v) or 1
        v = tuple(i//g for i in v)
        compact[v] = min(compact.get(v,D('Infinity')),f/g)
    prev = eliminate(list(compact.items()),count-1)
    if prev is None:
        return None
    def value(a,b):
        return (b-sum(x*y for x,y in zip(a[:-1],prev)))/a[-1]
    upper = min(value(a,b) for a,b in less)
    lower = max(value(a,b) for a,b in more)
    if upper <= lower:
        return None
    return prev+[(lower+upper)/2]


def witness(row):
    with localcontext() as context:
        context.prec = 64
        p = eliminate(bands(row),3)
        if p is None:
            return None
        return [format(log_value.exp(),'.36g') for log_value in p]


def verify(row, xyz):
    values = list(map(F,xyz))
    assert len(values)==3 and min(values)>0
    margins = []
    for name, lo, hi, powers in RULES:
        a,b = window(row[name])
        monomial = math.prod(x**k for x,k in zip(values,powers))
        assert a < lo*monomial <= hi*monomial < b, name
        margins.append(min(lo*monomial-a,b-hi*monomial)/(b-a))
    return min(margins)


def source():
    rows = (DATA/CAT).read_text().splitlines()
    header = rows[0].split()
    assert all(len(r.split())==len(header) for r in rows[1:])
    return [dict(zip(header,r.split())) for r in rows[1:]]


FORMATS = ['.3f','.4f','.6f','.6f','.6f','.6f','.6f','.6e']


def render(xyz):
    # The proof uses verify() above. This additional check prints each token
    # directly, without copying any source digits or applying a residual.
    values = list(map(F,xyz))
    out = []
    with localcontext() as ctx:
        ctx.prec = 64
        for (_,lo,hi,powers),fmt in zip(RULES,FORMATS):
            mon = math.prod(v**k for v,k in zip(values,powers))
            a = format(decimal(lo*mon),fmt)
            b = format(decimal(hi*mon),fmt)
            assert a == b
            out.append(a)
    return out


def box(row,inputs,powers,lo,hi):
    assert len(inputs)==len(powers)
    for field,k in zip(inputs,powers):
        l,h = window(row[field])
        assert l>0
        lo *= (l if k>=0 else h)**k
        hi *= (h if k>=0 else l)**k
    return lo,hi


def pair(rows,inputs,rule):
    # A conditional identification test only. The unordered multiset of
    # target strings is supplied, so its values are not recovered for free.
    name,lo,hi,powers = rule
    bag = sorted(r[name] for r in rows)
    intervals = [window(y) for y in bag]
    matches, edges, rejected, degree = 0,0,[],[]
    for row in rows:
        l,h = box(row,inputs,powers,lo,hi)
        accepted = []
        for y,(a,b) in zip(bag,intervals):
            gap = max(l-b,a-h)
            if gap<=0:
                accepted.append(y)
            else:
                rejected.append(gap/(b-a))
        assert row[name] in accepted
        matches += accepted==[row[name]]
        edges += len(accepted)
        degree.append(len(accepted))
    n = len(rows)
    return {'n':n, 'comparisons':n*n, 'admitted':edges,'diagonal':n,
            'off_diagonal':edges-n, 'unique_correct':matches, 'max_candidates':max(degree),
            'distinct_tokens':len(set(bag)), 'minimum_rejection_gap_in_printed_units':float(min(rejected)),
            'permutation_index_bits_if_distinct':(math.factorial(n)-1).bit_length() if len(set(bag))==n else None}


def coeffs(plans):
    out = {}
    profile_header,*table = (DATA/PROFILE).read_text().splitlines()
    for name,targets in [(CAT,{34:float(TIME),35:float(ENERGY),22:float(MOMENTUM/WEAVER)*math.pi}),
                         (PROFILE,{j:2.34/1.67 for j in (8,9,10)})]:
        fields = (DATA/name).read_text().splitlines()[0].split()
        for j,fmt,expr in plans[name]:
            if j in targets:
                fit = expr[-2]
                assert isinstance(fit,float) and expr[-1]=='*'
                ref = targets[j]
                entry = {'learned':fit,'documented_after_units':ref,
                         'absolute_relative_gap':abs(fit/ref-1)}
                if name==PROFILE:
                    assert fit==ref
                    entry['profile_exact'] = sum(str(float(r.split()[expr[0]])*ref)==r.split()[j]
                                                 for r in table)
                out[fields[j]] = entry
    return out


def sort_controls(rows, multiplier):
    # All methods get the same multiset of candidate output strings. No
    # pairing labels are used to place them. Score only after assignment.
    v = [float(r['expansion_vel']) for r in rows]
    n = [float(r['n_HI_ring_cm-3']) for r in rows]
    t = [float(r['t_exp_paper_Myr']) for r in rows]
    truth = [r['dot_e_paper_1e-28'] for r in rows]
    bag = sorted(truth, key=F)
    score = [a*a*b/c for a,b,c in zip(v,n,t)]
    predictions = [x*multiplier for x in score]
    def place(values):
        perm = sorted(range(len(rows)), key=values.__getitem__)
        return sum(truth[j]==y for j,y in zip(perm,bag))
    return {'n':len(rows),'point_exact_strings':sum(format(p,'.6f')==y
                    for p,y in zip(predictions,truth)),
            'rank_by_predicted_value':place(predictions),
            'rank_by_v_squared_n_over_t_without_coefficient':place(score),
            'rank_by_velocity_only':place(v),'rank_by_density_only':place(n),
            'rank_by_reciprocal_time_only':place([1/x for x in t]),
            'rank_by_velocity_squared_times_density':place([a*a*b for a,b in zip(v,n)]),
            'rank_by_density_over_time':place([b/c for b,c in zip(n,t)]),
            'rank_by_velocity_squared_over_time':place([a*a/c for a,c in zip(v,t)]),
            'distinct_predictions':len(set(predictions)),
            'nearest_point_from_bag':sum(min(bag,key=lambda x:abs(float(x)-p))==y
                     for p,y in zip(predictions,truth))}



def report():
    rows = source()
    freeze = json.loads((OUT/'freeze.json').read_text())
    plans = {k:v['plans']['composed'] for k,v in freeze['tables'].items()}
    start = freeze['tables'][CAT]['train_rows']
    j,fmt,expr = next(x for x in plans[CAT] if x[0]==35)
    assert expr[:-2]==[20,20,'*',27,'*',34,'/'] and expr[-1]=='*' and fmt=='.6f'
    # The real-valued extension uses the exact dyadic value of the frozen
    # binary64 multiplier. No interval expansion for float noise is needed.
    fit = F.from_float(expr[-2])
    learned = ('dot_e_paper_1e-28',fit,fit,(2,1,-1))
    inputs = ['expansion_vel','n_HI_ring_cm-3','t_exp_paper_Myr']
    columns = [s[0] for s in RULES]
    triples = []
    margins = []
    for r in rows:
        estimate = witness(r)
        assert estimate is not None
        xyz = [format(D(v),'.10g') for v in estimate]
        margins.append(verify(r,xyz))
        assert render(xyz)==[r[f] for f in columns]
        triples.append(xyz)
    return {
        'scope':'Post-hoc checks using published table metadata and supplied output bags',
        'sha256':{f:sha256((DATA/f).read_bytes()).hexdigest() for f in (CAT,PROFILE,'CATALOG.md')},
        'model_sha256':sha256((OUT/'freeze.json').read_bytes()).hexdigest(),
        'coefficient_agreement':coeffs(plans),
        'fields':columns,
        'row_count':len(triples),
        'joint_verified_cells':len(rows)*len(columns), 'min_slack_in_printed_units':float(min(margins)),
        'catalogue_unordered_targets_from_first_three':{r[0]:pair(rows,columns[:3],r) for r in RULES[3:]},
        'sort_controls':{'full':sort_controls(rows,expr[-2]), 'suffix':sort_controls(rows[start:],expr[-2])},
        'learned_energy_unordered_target':{'inputs':inputs,
            'full':pair(rows,inputs,learned), 'suffix':pair(rows[start:],inputs,learned)},
        'ten_significant_digit_triples_in_input_order':triples
    }


def audit():
    path = OUT/'witness.json'
    if sys.argv[1:]==['record'] and not path.exists():
        path.write_text(json.dumps(report(),indent=2)+'\n')
    result = json.loads(path.read_text())
    # Check the saved rational certificates independently of the optimizer.
    rows = source()
    triples = result['ten_significant_digit_triples_in_input_order']
    assert len(rows)==len(triples)
    for row,xyz in zip(rows,triples):
        verify(row,xyz)
        assert render(xyz)==[row[f] for f,_,_,_ in RULES]
    assert result == report()
    print(result['joint_verified_cells'],'tokens certified, minimum slack',
          result['min_slack_in_printed_units'])
    print(result['learned_energy_unordered_target'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    audit()
