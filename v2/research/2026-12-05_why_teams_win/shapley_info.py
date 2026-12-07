"""Round 143: where does the live map model's skill come from? Shapley decomposition of the log-loss gain over a coin
flip (0.6931) across five feature groups of the adopted live map model: strength (pre-series map logit), score
difference, side, draft (hero form + counters), stomp (previous-map length term). All 32 subsets refitted, rolling
2023-26 (train on earlier years), same rows as side_meta.py; internationals 2022-26 scored with full-data fits of each
subset (as in earlier rounds). Shares reported pooled, by league and for internationals, next to the hindsight-oracle
headroom from upper_bound.py (round 125)."""
import runpy, io, contextlib, itertools, json, math, collections
import numpy as np
from common import HERE, ll
from live_calibration import fit
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(HERE / 'side_meta.py'))   # rebuilds rows; rewrites out_side_meta.json with identical content
X, I, E = g['X'], g['I'], g['E']
GROUPS = {'strength': [0], 'score': [1], 'side': [2], 'draft': [3, 4], 'stomp': [5]}
names = list(GROUPS)
def cols(S): return sorted(c for n in S for c in GROUPS[n])
def predict(b, x, cs): return 1 / (1 + math.exp(-(b[0] + (np.array([x['z'][c] for c in cs]) @ b[1:] if cs else 0.))))
def roll(S):
    cs = cols(S); P = []
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; y = np.array([x['y'] for x in tr])
        b = fit(np.array([[x['z'][c] for c in cs] for x in tr]).reshape(len(tr), len(cs)), y)
        P += [(x, predict(b, x, cs)) for x in X if x['year'] == yr]
    return P
def full(S):
    cs = cols(S); b = fit(np.array([[x['z'][c] for c in cs] for x in X]).reshape(len(X), len(cs)), np.array([x['y'] for x in X]))
    return [(x, predict(b, x, cs)) for x in I]
league = lambda x: E[x['sid']]['league']
def shapley(V):
    phi = {}
    for n in names:
        rest = [m for m in names if m != n]; s = 0.
        for k in range(len(rest) + 1):
            for S in itertools.combinations(rest, k):
                w = math.factorial(k) * math.factorial(len(names) - k - 1) / math.factorial(len(names))
                s += w * (V[frozenset(S) | {n}] - V[frozenset(S)])
        phi[n] = s
    return phi
subsets = [frozenset(S) for k in range(6) for S in itertools.combinations(names, k)]
R = {S: roll(S) for S in subsets}; F = {S: full(S) for S in subsets}
def report(sel, src):
    V = {}
    for S in subsets:
        pr = [(x, p) for x, p in src[S] if sel(x)]; V[S] = math.log(2) - sum(ll(p, x['y']) for x, p in pr) / len(pr)
    phi = shapley(V); tot = V[frozenset(names)]
    return dict(n=sum(1 for x, _ in src[subsets[0]] if sel(x)), ll_full=round(math.log(2) - tot, 4), gain_vs_coin=round(tot, 4),
                shapley={k: round(v, 4) for k, v in phi.items()}, share={k: round(v / tot, 3) for k, v in phi.items()},
                alone={n: round(V[frozenset([n])], 4) for n in names})
out = {'pooled_2023_26': report(lambda x: True, R)}
for lgn in sorted({league(x) for x in X}):
    out[lgn] = report(lambda x, l=lgn: league(x) == l, R)
out['internationals_2022_26'] = report(lambda x: True, F)
ub = json.load(open(HERE / 'out_upper_bound.json'))
out['oracle_headroom_LL'] = {k: round(ub['live_model']['map_ll'] - ub[k]['map_ll'], 4) for k in ('oracle_strength', 'oracle_heroes', 'oracle_both')}
(HERE / 'out_shapley_info.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
