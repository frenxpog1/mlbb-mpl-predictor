"""Round 422: winner's-curse correction for S4. Each part (S1 transfer priors, S2 two-season memory, R384 feedback) was
kept because it looked good on the same 2022-26 data; its early-series gain is therefore biased upward. Correction:
conditional (truncated-normal) MLE of the true z given selection z > c (Zhong & Prentice style), for c = 1.0, 1.5, 2.0,
applied to each part's early-series gain (SE from its tournament-bootstrap CI in out_season_start_stack.json); the
corrected stack = sum of corrected parts (parts are additive, R411/R417). Power for the corrected early effect via the
same pseudo-year resampling as season_start_stack.py (per-tournament early dLL re-centred to the target mean)."""
import collections, json, math
import numpy as np
from scipy.stats import norm
from common import HERE, ll

S = json.loads((HERE / 'out_season_start_stack.json').read_text())['early']
parts = {'s1': S['s1'], 's2': S['s2'], 'r384': S['ens+r384']}
def cond_mle(z, c):
    grid = np.linspace(-1, max(z, 0) + 1, 4001)
    lik = norm.logpdf(z - grid) - norm.logsf(c - grid)
    return float(grid[np.argmax(lik)])
out = dict(parts={}, corrected={})
for k, v in parts.items():
    se = (v['ci'][1] - v['ci'][0]) / (2 * 1.96); z = -v['d_ll'] / se
    out['parts'][k] = dict(d_ll=v['d_ll'], se=round(se, 5), z=round(z, 2), **{f'mu_c{c}': round(-cond_mle(z, c) * se, 5) for c in (1.0, 1.5, 2.0)})
for c in (1.0, 1.5, 2.0):
    out['corrected'][f'c{c}'] = round(sum(out['parts'][k][f'mu_c{c}'] for k in parts), 5)
out['raw_stack_early'] = S['s12+r384']['d_ll']
# power for the corrected early stack effect (same scheme as season_start_stack.py power block)
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'wc'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']
D = collections.defaultdict(list); TL = {}
for s, r in rows.items():
    if r['early']: D[r['t']].append(ll(sg(r['s12+r384']), r['y']) - ll(sg(r['ens']), r['y'])); TL[r['t']] = B[s]['league']
obs = np.mean(np.concatenate([np.array(v) for v in D.values()])); byl = collections.defaultdict(list)
for t in D: byl[TL[t]].append(t)
def power(E, years, sims=1000):
    rng = np.random.default_rng(422); arr = {t: np.array(v) - obs + E for t, v in D.items()}; hits = 0
    for _ in range(sims):
        G = [arr[byl[L][rng.integers(len(byl[L]))]] for L in byl for _ in range(2 * years)]
        su = np.array([x.sum() for x in G]); n = np.array([len(x) for x in G])
        if su.sum() < 0:
            i = rng.integers(0, len(G), size=(400, len(G))); hits += ((su[i].sum(1) / n[i].sum(1)) >= 0).mean() < .05
    return round(hits / sims, 3)
out['power'] = {name: {f'{y}y': power(E, y) for y in (1, 2, 3)} for name, E in
                (('raw', obs), ('c1.0', out['corrected']['c1.0']), ('c1.5', out['corrected']['c1.5']), ('c2.0', out['corrected']['c2.0']))}
(HERE / 'out_winners_curse.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
