"""Audit of the 'after game 1' series accuracy (2026-12-06, Frenx's questions).
Rolling-origin pre-series ensemble (out_rolling_predictions.csv: settings per league/year tuned on the two previous
years, ratings updated walk-forward by day, so every prediction uses only earlier days). After G1 the series chance
is win_from(map p, wins still needed) with map p implied by the pre-series chance (independent later maps).
Compared with the naive rule 'pick the G1 winner'. Bo1 excluded (decided by G1). Also with the round-17 live
model (score + side + draft, rolling fit) for 2023-26. Calibration bins pooled.
"""
import collections, csv, json, math
from common import HERE, events, ll
from live_states import map_p, win_from
ev = {e['sid']: e for e in events()}; rows = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7) or not e['maps']: continue
    pm = map_p(float(r['ensemble']), e['bo']); need = e['bo'] // 2 + 1; g1 = e['maps'][0]
    p = win_from(pm, need - 1, need) if g1 == 1 else win_from(pm, need, need - 1)
    y = int(r['y']); rows.append(dict(L=r['league'], yr=int(r['year']), bo=e['bo'], y=y, p=p, naive=int(g1 == 1), pre=float(r['ensemble'])))
def summ(V):
    n = len(V)
    return dict(series=n, model_after_g1=round(sum((r['p'] > .5) == r['y'] for r in V) / n, 4),
                pick_g1_winner=round(sum(r['naive'] == r['y'] for r in V) / n, 4),
                model_disagrees_with_g1_rule=sum((r['p'] > .5) != bool(r['naive']) for r in V),
                pre_match=round(sum((r['pre'] > .5) == r['y'] for r in V) / n, 4), log_loss_after_g1=round(sum(ll(r['p'], r['y']) for r in V) / n, 4))
out = dict(pooled_2019_26=summ(rows), by_league={L: summ([r for r in rows if r['L'] == L]) for L in sorted({r['L'] for r in rows})},
           by_format={str(b): summ([r for r in rows if r['bo'] == b]) for b in (3, 5, 7)},
           pooled_2023_26=summ([r for r in rows if r['yr'] >= 2023]), ph_s12_17_note='earlier figure 79.7% was PH S12-17 only (384 series)')
bins = []
for lo in [i / 10 for i in range(10)]:
    V = [r for r in rows if lo <= r['p'] < lo + .1]
    if len(V) >= 20: bins.append(dict(bin=f'{lo:.1f}-{lo + .1:.1f}', n=len(V), predicted=round(sum(r['p'] for r in V) / len(V), 3), actual=round(sum(r['y'] for r in V) / len(V), 3)))
out['calibration'] = bins
(HERE / 'out_after_g1_audit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
