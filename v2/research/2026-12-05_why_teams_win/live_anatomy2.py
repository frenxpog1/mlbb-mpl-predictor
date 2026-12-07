"""Round 199: live map model error anatomy 2 (beyond R110 upsets / R132 league-map-draft audit). Rolling 2023-26
predictions of the adopted live map model (stomp_robust.roll(True)), seen from the pre-series favourite's side.
Cells: series state (favourite leading / level / trailing) x favourite size (map-chance terciles) x decider map.
Per cell: n, predicted vs actual favourite map wins, z; split 2023-24 vs 2025-26 for stability; BH over cells.
Then one candidate correction (score diff x map logit interaction) tested rolling."""
import collections, json, math
import numpy as np
import stomp_robust as S
from common import ll
from live_calibration import fit
P = S.roll(True, range(2023, 2027))
rows = []
for x, p in P:
    mp = x['z'][0]; f = 1 if mp >= 0 else -1
    pf = p if f == 1 else 1 - p; yf = x['y'] if f == 1 else 1 - x['y']
    lead = (x['sa'] - x['sb']) * f
    dec = x['sa'] == x['sb'] == x['need'] - 1
    rows.append(dict(pf=pf, yf=yf, absmp=abs(mp), state='lead' if lead > 0 else 'level' if lead == 0 else 'trail', dec=dec, late=x['year'] >= 2025, year=x['year']))
q = np.quantile([r['absmp'] for r in rows], [1 / 3, 2 / 3])
for r in rows: r['size'] = 'small' if r['absmp'] < q[0] else 'mid' if r['absmp'] < q[1] else 'big'
def cell(rs):
    if len(rs) < 20: return None
    a = np.array([r['yf'] for r in rs]); b = np.array([r['pf'] for r in rs]); se = math.sqrt(float(np.sum(b * (1 - b)))) / len(rs)
    return dict(n=len(rs), pred=round(float(b.mean()), 3), act=round(float(a.mean()), 3), ex=round(100 * float(a.mean() - b.mean()), 1), z=round(float((a.mean() - b.mean()) / se), 2))
out = {'n_maps': len(rows), 'cells': {}}
zs = []
for st in ('lead', 'level', 'trail'):
    for sz in ('small', 'mid', 'big'):
        for dec in (False, True):
            rs = [r for r in rows if r['state'] == st and r['size'] == sz and r['dec'] == dec]
            c = cell(rs)
            if not c: continue
            c['early_23_24'] = (cell([r for r in rs if not r['late']]) or {}).get('ex'); c['late_25_26'] = (cell([r for r in rs if r['late']]) or {}).get('ex')
            key = f'{st}/{sz}/{"decider" if dec else "other"}'; out['cells'][key] = c; zs.append((key, c['z']))
# BH at 10%
ps = sorted(((k, math.erfc(abs(z) / math.sqrt(2))) for k, z in zs), key=lambda t: t[1]); m = len(ps)
out['bh_10pct_significant'] = [k for i, (k, p) in enumerate(ps) if p <= .10 * (i + 1) / m and all(pp <= .10 * (j + 1) / m for j, (kk, pp) in enumerate(ps[:i + 1]))]
out['smallest_p'] = [(k, round(p, 4)) for k, p in ps[:4]]
# candidate: score diff x map logit
A = P
Zc = lambda x: S.Z(x, True) + [(x['sa'] - x['sb']) * x['z'][0]]
B = []
for yr in range(2023, 2027):
    tr = [x for x in S.X if x['year'] < yr]; b = fit(np.array([Zc(x) for x in tr]), np.array([x['y'] for x in tr]))
    B += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Zc(x)))))) for x in S.X if x['year'] == yr]
out['score_x_strength_term'] = S.cmp(A, B)
(S.HERE / 'out_live_anatomy2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
