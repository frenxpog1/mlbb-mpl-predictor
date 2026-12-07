"""Round 51: selective picking at internationals (2026-12-06).
MSC / M-series series, walk-forward pooled Elo with league offsets (k32, regress 0.9, k_off 16: the frozen M8 model).
Curve of accuracy and coverage by confidence threshold; no-hindsight rule per event (lowest threshold reaching 75%
on all earlier international events, >= 50 earlier picks). Split: cross-region (homes differ) vs same-region/unknown.
"""
import collections, itertools, json
from common import HERE, events
import backtest as bt
ev = events(); eng = bt.Engine(k=32, regress=0.9, k_off=16, scope='pooled'); rows = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['s1'] != e['s2']:
            p = bt.series_p(eng.predict(e), e['bo'])
            cross = e['homes'][0] != e['homes'][1] and 'unknown' not in e['homes']
            rows.append(dict(t=e['tournament'], day=e['day'], p=p, y=int(e['s1'] > e['s2']), cross=cross))
    for e in g: eng.update(e)
T = [.5, .55, .6, .65, .7, .75, .8]
conf = lambda r: max(r['p'], 1 - r['p']); right = lambda r: (r['p'] > .5) == r['y']
def curve(V):
    return {str(t): dict(coverage=round(sum(conf(r) >= t for r in V) / len(V), 3),
                         acc=round(sum(right(r) for r in V if conf(r) >= t) / max(1, sum(conf(r) >= t for r in V)), 3),
                         n=sum(conf(r) >= t for r in V)) for t in T}
first = {}
for r in rows: first.setdefault(r['t'], r['day'])
order = sorted(first, key=first.get); picks = []; chosen = {}; tested = []
for i, t in enumerate(order):
    past = [r for r in rows if r['t'] in order[:i]]
    th = next((x for x in T if sum(conf(r) >= x for r in past) >= 50 and
               sum(right(r) for r in past if conf(r) >= x) / sum(conf(r) >= x for r in past) >= .75), None)
    chosen[t] = th
    if th is None: continue
    cur = [r for r in rows if r['t'] == t]; tested += cur; picks += [r for r in cur if conf(r) >= th]
past = rows
m8 = next((x for x in T if sum(conf(r) >= x for r in past) >= 50 and sum(right(r) for r in past if conf(r) >= x) / sum(conf(r) >= x for r in past) >= .75), None)
out = dict(n=len(rows), curve=curve(rows), cross_region=curve([r for r in rows if r['cross']]), same_or_unknown=curve([r for r in rows if not r['cross']]),
           rule=dict(threshold_by_event=chosen, test_acc=round(sum(map(right, picks)) / max(1, len(picks)), 3),
                     coverage=round(len(picks) / max(1, len(tested)), 3), n=len(picks)), m8_threshold=m8)
(HERE / 'out_selective_intl.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'same_or_unknown'}, indent=1))
