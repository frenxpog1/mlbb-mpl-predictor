"""Round 10b: calibrated live series probabilities for every score state (all four leagues, 2026-12-05).
Pre-series probability = round-3 rolling ensemble (out_rolling_predictions.csv, made with no knowledge of the series).
Three ways to give P(team1 wins series) at score a-b:
  indep : map probability implied by the pre-series p (inverted through the Bo formula), maps independent, no update
  kalman: same, but the map probability is nudged after each map by one fixed logit step per map won/lost (tuned)
  state : logistic per (Bo, score) state on logit(pre-series p), fitted on years before the test year (rolling)
Scored on every state reached in 2023-26 series (log loss, accuracy). Writes out_live_states.json, including the
lookup table used by the M8 pick log (live_table: Bo, score -> intercept, slope).
"""
import collections, json, math
import numpy as np
from common import HERE, events, ll
import backtest as bt
import csv

lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))


def win_from(p, na, nb):
    if na == 0: return 1.
    if nb == 0: return 0.
    return p * win_from(p, na - 1, nb) + (1 - p) * win_from(p, na, nb - 1)


def map_p(ps, bo):
    lo, hi = 1e-4, 1 - 1e-4
    for _ in range(60):
        mid = (lo + hi) / 2
        if bt.series_p(mid, bo) < ps: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def main():
    ev = {e['sid']: e for e in events()}
    R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
    states = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7) or not e['maps'] or not e.get('maps_known', True): continue  # audit fix R476
        need = e['bo'] // 2 + 1; a = b = 0; pre = float(r['ensemble']); y = int(r['y'])
        for w in e['maps'][:-1]:
            a += w == 1; b += w == 2
            if a == need or b == need: break
            states.append(dict(year=int(r['year']), bo=e['bo'], a=a, b=b, pre=pre, y=y, need=need, t=r['tournament']))
    years = sorted({s['year'] for s in states}); test = [s for s in states if s['year'] >= 2023]
    # indep
    for s in states: s['indep'] = win_from(map_p(s['pre'], s['bo']), s['need'] - s['a'], s['need'] - s['b'])
    # kalman-like fixed step, tuned on years < 2023
    def step_p(s, k):
        pm = sg(lg(map_p(s['pre'], s['bo'])) + k * (s['a'] - s['b'])); return win_from(pm, s['need'] - s['a'], s['need'] - s['b'])
    tune = [s for s in states if s['year'] < 2023]
    kbest = min((0, .1, .2, .3, .4, .6), key=lambda k: sum(ll(step_p(s, k), s['y']) for s in tune))
    for s in states: s['kalman'] = step_p(s, kbest)
    # state logistic, rolling by year
    def fit(rows):
        Z = np.array([[1, lg(min(max(r['indep'], 1e-4), 1 - 1e-4))] for r in rows]); y = np.array([r['y'] for r in rows]); bb = np.array([0., 1.])
        for _ in range(40):
            p = 1 / (1 + np.exp(-Z @ bb)); g = Z.T @ (y - p) - 1e-2 * (bb - [0, 1]); H = (Z * (p * (1 - p))[:, None]).T @ Z + 1e-2 * np.eye(2)
            bb += np.linalg.solve(H, g)
        return bb
    key = lambda s: (s['bo'], s['a'], s['b'])
    for yr in years:
        if yr < 2023: continue
        prev = collections.defaultdict(list)
        for s in states:
            if s['year'] < yr: prev[key(s)].append(s)
        co = {k: fit(v) for k, v in prev.items() if len(v) >= 30}
        for s in states:
            if s['year'] != yr: continue
            c = co.get(key(s))
            s['state'] = sg(c[0] + c[1] * lg(min(max(s['indep'], 1e-4), 1 - 1e-4))) if c is not None else s['kalman']
    out = dict(states_test=len(test), step=kbest, models={})
    for m in ('indep', 'kalman', 'state'):
        out['models'][m] = dict(ll=round(float(np.mean([ll(s[m], s['y']) for s in test])), 4),
                                acc=round(float(np.mean([(s[m] > .5) == s['y'] for s in test])), 4))
    byst = collections.defaultdict(list)
    for s in test: byst[f"Bo{s['bo']} {s['a']}-{s['b']}"].append(s)
    out['by_state'] = {k: dict(n=len(v), actual=round(float(np.mean([s['y'] for s in v])), 3),
                               indep=round(float(np.mean([s['indep'] for s in v])), 3), kalman=round(float(np.mean([s['kalman'] for s in v])), 3))
                       for k, v in sorted(byst.items()) if len(v) >= 20}
    full = collections.defaultdict(list)
    for s in states: full[key(s)].append(s)
    out['live_table'] = {f'Bo{k[0]} {k[1]}-{k[2]}': [round(float(x), 3) for x in fit(v)] for k, v in sorted(full.items()) if len(v) >= 30}
    (HERE / 'out_live_states.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('states_test', 'step', 'models', 'by_state')}, indent=1))


if __name__ == '__main__':
    main()
