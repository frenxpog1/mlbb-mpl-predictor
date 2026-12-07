"""Round 102: fit live_model.json prev-map coefficient sets the same way the tool builds features (raw hero names,
core+extra stats, shrink 40/10), all domestic years. Also rolling 2023-26 check of the no-draft + dm variant."""
import json, math, sys
import numpy as np
import stomp_robust as S  # reuses X (canon) only for no-draft sets
from draft_features import load_maps, walk
from live_calibration import fit
raw = walk(sorted(S.core + load_maps(S.EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])), shrink=(40, 10, 3))[0]
R = []
for x in S.X:
    sid, g = x['sid'][0], x['g']
    if (sid, g) in raw: R.append(dict(y=x['y'], b=x['z'][:3], f=list(raw[(sid, g)][:2]), d=x['d'], year=x['year'], sid=x['sid']))
y = np.array([r['y'] for r in R]); out = {}
for k, Z in (('nod', lambda r: r['b']), ('nod_dm', lambda r: r['b'] + [r['d']]), ('draft', lambda r: r['b'] + r['f']), ('draft_dm', lambda r: r['b'] + r['f'] + [r['d']])):
    out[k] = [round(float(v), 4) for v in fit(np.array([Z(r) for r in R]), y)]
    P = []
    for yr in range(2023, 2027):
        tr = [r for r in R if r['year'] < yr]; b = fit(np.array([Z(r) for r in tr]), np.array([r['y'] for r in tr]))
        P += [(r, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(r)))))) for r in R if r['year'] == yr]
    out[k + '_test'] = [(r, p) for r, p in P]
res = {k: v for k, v in out.items() if not k.endswith('_test')}
for a, b in (('nod', 'nod_dm'), ('draft', 'draft_dm')):
    res[f'{b}_vs_{a}_2023_26'] = S.cmp([(dict(sid=r['sid'], y=r['y']), p) for r, p in out[a + '_test']], [(dict(sid=r['sid'], y=r['y']), p) for r, p in out[b + '_test']])
res['n'] = len(R); print(json.dumps(res, indent=1)); (S.HERE / 'out_stomp_coefs.json').write_text(json.dumps(res, indent=1))
