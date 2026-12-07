"""Round 251: live series odds at Bo5/Bo7 score states, 2023-26 (4 MPLs + internationals in out_rolling_predictions).
Pre-series p = rolling ensemble; map chance by inverting the Bo formula; series chance from each state with
independent maps (the live tool's Bo5/Bo7 rule, no draft). Per state (from the trailing/leading team's view):
predicted vs actual series wins, calibration slope (logistic of outcome on logit p), log loss vs a score-only rule
(state win rate fitted on 2019-22). Report only (2026-12-07)."""
import collections, csv, json, math
import numpy as np
from common import HERE, events, ll
from live_states import win_from, map_p
lg = lambda p: math.log(p / (1 - p))
ev = {e['sid']: e for e in events()}
rows = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev.get(r['sid'])
    if not e or e['bo'] not in (5, 7): continue
    p = float(r['ensemble']); bo = e['bo']; need = bo // 2 + 1; m = map_p(p, bo); sa = sb = 0
    won = int(sum(w == 1 for w in e['maps']) >= need)
    for w in e['maps']:
        if sa >= need or sb >= need: break
        if sa + sb > 0:
            q = win_from(m, need - sa, need - sb)
            rows.append(dict(year=e['day'][:4], bo=bo, st=f'{sa}-{sb}', q=q, y=won))
        sa += w == 1; sb += w != 1
def fold(st):  # view from the team that is behind (or team1 when level)
    a, b = map(int, st.split('-')); return (f'{min(a,b)}-{max(a,b)}', a < b or a == b)
base = collections.defaultdict(lambda: [0, 0])
for x in rows:
    if x['year'] < '2023':
        k, flip = fold(x['st']); y = x['y'] if flip else 1 - x['y']; base[(x['bo'], k)][0] += y; base[(x['bo'], k)][1] += 1
test = [x for x in rows if x['year'] >= '2023']
out = dict(n_states=len(test), by_state={})
agg = collections.defaultdict(list)
for x in test:
    k, flip = fold(x['st']); q = x['q'] if flip else 1 - x['q']; y = x['y'] if flip else 1 - x['y']
    b = base[(x['bo'], k)]; s = (b[0] + 1) / (b[1] + 2)
    agg[(x['bo'], k)].append((q, y, s))
for (bo, k), v in sorted(agg.items()):
    out['by_state'][f'Bo{bo} {k}'] = dict(n=len(v), pred=round(sum(a for a, _, _ in v) / len(v), 3), actual=round(sum(y for _, y, _ in v) / len(v), 3),
                                          ll_model=round(sum(ll(min(max(a, 1e-4), 1 - 1e-4), y) for a, y, _ in v) / len(v), 4),
                                          ll_score_only=round(sum(ll(s, y) for _, y, s in v) / len(v), 4))
q = np.array([x['q'] for x in test]); y = np.array([x['y'] for x in test]); X = np.log(np.clip(q, 1e-4, 1 - 1e-4) / (1 - np.clip(q, 1e-4, 1 - 1e-4)))
a, b = 0., 1.
for _ in range(50):  # Newton logistic y ~ a + b*X
    p = 1 / (1 + np.exp(-(a + b * X))); W = p * (1 - p); g = np.array([np.sum(y - p), np.sum((y - p) * X)])
    H = np.array([[W.sum(), (W * X).sum()], [(W * X).sum(), (W * X * X).sum()]]); a, b = np.array([a, b]) + np.linalg.solve(H, g)
out['calibration'] = dict(intercept=round(float(a), 3), slope=round(float(b), 3))
tot = [(a, y, s) for v in agg.values() for a, y, s in v]
out['ll_model'] = round(sum(ll(min(max(a, 1e-4), 1 - 1e-4), y) for a, y, _ in tot) / len(tot), 4)
out['ll_score_only'] = round(sum(ll(s, y) for _, y, s in tot) / len(tot), 4)
out['acc_model'] = round(sum((a > .5) == y for a, y, _ in tot if a != .5) / sum(a != .5 for a, _, _ in tot), 4)
(HERE / 'out_bo57_live.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
