"""Round 151: reliability audit of the shipped tools, 2023-26, out of sample (rolling). (1) Pre-match series ensemble
(out_rolling_predictions.csv): favourite win rate by 5-pt band, per league and regular season vs playoffs (sid code
PL); ECE and calibration slope (logit refit) with tournament-bootstrap CIs. (2) Live map model (rows from side_meta.py,
base model, rolling): by band, by game number and by score state (level / favourite ahead / favourite behind).
(3) Bo3 exact scores (Beta urn kappa 10 from the pre-series map chance): predicted vs actual 2-0 share by band.
Writes notes/RELIABILITY_2026-12.md (plain table) and out_reliability_audit.json."""
import collections, csv, io, contextlib, json, math, random, runpy, sys
import numpy as np
from common import HERE, events
from live_states import map_p
sys.path.insert(0, str(HERE.parents[1] / 'picks'))
from live_model import exact_scores
lg = lambda p: math.log(p / (1 - p))
E = {e['sid']: e for e in events()}
def fav(p, y): return (p, y) if p >= .5 else (1 - p, 1 - y)
def bands(P, width=.05):
    b = collections.defaultdict(list)
    for p, y in P:
        fp, fy = fav(p, y); k = min(int((fp - .5) / width), int(.5 / width) - 1); b[k].append((fp, fy))
    return {f'{50 + int(k * width * 100)}-{50 + int((k + 1) * width * 100)}%': dict(n=len(v), said=round(100 * np.mean([a for a, _ in v]), 1),
            won=round(100 * np.mean([c for _, c in v]), 1)) for k, v in sorted(b.items())}
def ece(P):
    b = collections.defaultdict(list)
    for p, y in P:
        fp, fy = fav(p, y); b[min(int((fp - .5) / .05), 9)].append((fp, fy))
    n = len(P); return sum(len(v) / n * abs(np.mean([a for a, _ in v]) - np.mean([c for _, c in v])) for v in b.values())
def slope(P):
    x = np.array([lg(min(max(p, 1e-4), 1 - 1e-4)) for p, _ in P]); y = np.array([y for _, y in P]); b = np.zeros(2)
    Z = np.vstack([np.ones_like(x), x]).T
    for _ in range(30):
        q = 1 / (1 + np.exp(-Z @ b)); H = (Z * (q * (1 - q))[:, None]).T @ Z + 1e-6 * np.eye(2); b += np.linalg.solve(H, Z.T @ (y - q))
    return b[1]
def ci(groups, f, B=1000, seed=151):
    rng = random.Random(seed); ks = list(groups); v = []
    for _ in range(B):
        s = [x for k in (rng.choice(ks) for _ in ks) for x in groups[k]]; v.append(f(s))
    v.sort(); return [round(float(v[int(.025 * B)]), 3), round(float(v[int(.975 * B) - 1]), 3)]
def summary(P, groups):
    return dict(n=len(P), acc=round(100 * np.mean([(p > .5) == y for p, y in P]), 1), ece=round(ece(P), 4), ece_ci=ci(groups, ece),
                slope=round(float(slope(P)), 3), slope_ci=ci(groups, slope), bands=bands(P))
out = {}
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')) if r['year'] >= '2023']
def pre(sel):
    rows = [r for r in R if sel(r)]; g = collections.defaultdict(list)
    for r in rows: g[r['tournament']].append((float(r['ensemble']), int(r['y'])))
    return summary([x for v in g.values() for x in v], g)
po = lambda r: r['sid'].split('-')[1].endswith('PL')
out['prematch_all'] = pre(lambda r: True)
for L in sorted({r['league'] for r in R}): out[f'prematch_{L}'] = pre(lambda r, L=L: r['league'] == L)
out['prematch_regular'] = pre(lambda r: not po(r)); out['prematch_playoffs'] = pre(po)
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(HERE / 'side_meta.py'))
LP = g['roll']('base'); gnum = collections.Counter(); live = collections.defaultdict(list); lgroups = collections.defaultdict(list)
for x, p in LP:
    gnum[x['sid']] += 1; gn = gnum[x['sid']]; mp = x['z'][0]; d = x['z'][1]
    fside = 1 if mp >= 0 else -1; state = 'level' if d == 0 else ('pre-series favourite ahead' if d * fside > 0 else 'pre-series favourite behind')
    for key in ('all', f'game {min(gn, 4)}' + ('+' if gn >= 4 else ''), state): live[key].append((p, x['y']))
    lgroups[x['sid']].append((p, x['y']))
out['live_map'] = {k: dict(n=len(v), acc=round(100 * np.mean([(p > .5) == y for p, y in v]), 1), ece=round(ece(v), 4), bands=bands(v, .1)) for k, v in live.items()}
out['live_map']['all']['slope'] = round(float(slope(live['all'])), 3); out['live_map']['all']['slope_ci'] = ci(lgroups, slope, B=300)
ex = collections.defaultdict(list)
for r in R:
    e = E[r['sid']]
    if e['bo'] != 3 or e['s1'] == e['s2']: continue
    q = map_p(float(r['ensemble']), 3); fq = q if q >= .5 else 1 - q
    sc = exact_scores(fq, fq, 0, 0, 2, kappa=10); pred = sc.get((2, 0), 0) + sc.get((0, 2), 0)
    act = int(max(e['s1'], e['s2']) == 2 and min(e['s1'], e['s2']) == 0)
    k = '50-60%' if fq < .6 else '60-70%' if fq < .7 else '70%+'
    ex[k].append((pred, act)); ex['all'].append((pred, act))
out['bo3_sweeps'] = {k: dict(n=len(v), predicted_sweep=round(100 * np.mean([a for a, _ in v]), 1), actual_sweep=round(100 * np.mean([b for _, b in v]), 1)) for k, v in sorted(ex.items())}
(HERE / 'out_reliability_audit.json').write_text(json.dumps(out, indent=1))
# one-page notes
L = ['# How trustworthy are the model\'s percentages? (round 151, 2023-26, out of sample)', '',
     'Each table: when the model gave the favourite a chance in this band, how often the favourite actually won.', '']
def tab(title, d):
    L.append(f'## {title}'); L.append(f"{d['n']} predictions, {d['acc']}% picked right. ECE {d['ece']:.3f}" + (f", slope {d['slope']} (1 = perfect; CI {d['slope_ci']})" if 'slope' in d else '') + '.'); L.append('')
    L.append('| model said | n | favourite won |'); L.append('|---|---|---|')
    for b, v in d['bands'].items(): L.append(f"| {b} (avg {v['said']}%) | {v['n']} | {v['won']}% |")
    L.append('')
tab('Pre-match series odds, all leagues', out['prematch_all'])
L.append('By league: ' + '; '.join(f"{k[9:]} acc {v['acc']}%, slope {v['slope']} {v['slope_ci']}" for k, v in out.items() if k.startswith('prematch_MPL')) + '.'); L.append('')
L.append(f"Regular season slope {out['prematch_regular']['slope']} {out['prematch_regular']['slope_ci']}; playoffs slope {out['prematch_playoffs']['slope']} {out['prematch_playoffs']['slope_ci']}."); L.append('')
tab('Live map odds (after the draft), all maps', out['live_map']['all'])
L.append('By situation: ' + '; '.join(f"{k} n={v['n']} acc {v['acc']}% ECE {v['ece']:.3f}" for k, v in out['live_map'].items() if k != 'all') + '.'); L.append('')
L.append('## Bo3 sweeps (2-0) predicted vs actual'); L.append('| favourite map chance | n | predicted 2-0 | actual 2-0 |'); L.append('|---|---|---|---|')
for k, v in out['bo3_sweeps'].items(): L.append(f"| {k} | {v['n']} | {v['predicted_sweep']}% | {v['actual_sweep']}% |")
(HERE.parents[1] / 'notes/RELIABILITY_2026-12.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
