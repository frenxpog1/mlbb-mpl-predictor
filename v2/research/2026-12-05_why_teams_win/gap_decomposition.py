"""R341: where is the remaining error? For every OOS series in out_rolling_predictions.csv (ensemble, 2019-26), the
hindsight probability = leave-one-series-out Bradley-Terry on all other maps of the same tournament (hindsight.py),
turned into a series probability. Gap = LL(ensemble) - LL(hindsight). Report the gap total and share by phase,
league, year, and hindsight closeness (|q-0.5|), so effort targets the biggest cells. Out: out_gap_decomposition.json."""
import collections, csv, json, math
from common import HERE, events, ll
from hindsight import bt_fit
import backtest as bt
ev = events(); E = {e['sid']: e for e in ev}
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
by_t = collections.defaultdict(list)
for e in ev: by_t[e['tournament']].append(e)
rows = []
for r in R:
    e = E[r['sid']]; ss = by_t[e['tournament']]; teams = sorted({x for o in ss for x in o['teams']})
    pairs = [(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']]
    th = bt_fit(pairs, teams); q = 1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]])))
    h = min(max(bt.series_p(q, e['bo']), 1e-4), 1 - 1e-4); p = float(r['ensemble']); y = int(r['y'])
    rows.append(dict(pc=None, league=r['league'], year=r['year'], phase=r['phase'], close=('<55' if abs(h - .5) < .05 else '55-65' if abs(h - .5) < .15 else '65-80' if abs(h - .5) < .3 else '80+'),
                     gap=ll(p, y) - ll(h, y), m=ll(p, y), hh=ll(h, y), acc_m=(p > .5) == y, acc_h=(h > .5) == y))
for x in rows: x['pc'] = x['phase'] + '|' + x['close']
tot = sum(x['gap'] for x in rows); n = len(rows)
def cut(key):
    g = collections.defaultdict(list)
    for x in rows: g[x[key]].append(x)
    return {k: dict(n=len(v), model_ll=round(sum(x['m'] for x in v) / len(v), 4), hind_ll=round(sum(x['hh'] for x in v) / len(v), 4),
                    gap_per_series=round(sum(x['gap'] for x in v) / len(v), 4), share_of_gap=round(sum(x['gap'] for x in v) / tot, 3),
                    acc_model=round(sum(x['acc_m'] for x in v) / len(v), 3), acc_hind=round(sum(x['acc_h'] for x in v) / len(v), 3)) for k, v in sorted(g.items())}
out = dict(n=n, model_ll=round(sum(x['m'] for x in rows) / n, 4), hindsight_ll=round(sum(x['hh'] for x in rows) / n, 4), gap=round(tot / n, 4),
           by_phase=cut('phase'), by_phase_x_close=cut('pc'), by_league=cut('league'), by_year=cut('year'), by_closeness=cut('close'),
           note='hindsight uses future maps of the same tournament (leave-one-series-out): an upper bound for any season-strength model, not reachable')
(HERE / 'out_gap_decomposition.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'by_year'}, indent=1)); print({k: (v['gap_per_series'], v['share_of_gap']) for k, v in out['by_year'].items()})
