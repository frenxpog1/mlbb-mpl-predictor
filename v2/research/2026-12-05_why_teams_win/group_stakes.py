"""Round 66: low-stakes group games at internationals. Group = (tournament, sid stem) for non-knockout series.
For each series: is it the favourite's last series in its group (schedule known in advance); favourite's group record
before it (wins - losses); Swiss decider (both teams with equal wins and losses >= 2). Favourite calibration by
category, all years (descriptive) and 2022-26."""
import collections, json, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16)
    grp = lambda e: (e['tournament'], e['sid'].split('-')[1])
    total = collections.Counter()
    for e in ev:
        if e['kind'] == 'international' and not any(k in e['sid'] for k in KO) and e['maps']:
            for t in e['teams']: total[(grp(e), t)] += 1
    seen = collections.Counter(); rec = collections.defaultdict(lambda: [0, 0]); rows = []
    for e in ev:
        if e['kind'] == 'international' and not any(k in e['sid'] for k in KO) and e['maps'] and e['s1'] != e['s2']:
            g = grp(e); p = bt.series_p(eng.predict(e), max(e['bo'], 1)); f = 0 if p >= .5 else 1; u = 1 - f
            ft, ut = e['teams'][f], e['teams'][u]
            last_f = seen[(g, ft)] + 1 == total[(g, ft)]; last_u = seen[(g, ut)] + 1 == total[(g, ut)]
            rf, ru = rec[(g, ft)], rec[(g, ut)]
            dec = rf[0] == rf[1] == ru[0] == ru[1] and rf[0] >= 2
            rows.append(dict(year=e['day'][:4], p=max(p, 1 - p), won=int((e['s1'] > e['s2']) == (f == 0)), last_f=last_f, last_u=last_u,
                             margin_f=rf[0] - rf[1], decider=dec, nprior=seen[(g, ft)]))
            w = 0 if e['s1'] > e['s2'] else 1
            for i, t in enumerate(e['teams']):
                seen[(g, t)] += 1; rec[(g, t)][0 if i == w else 1] += 1
        eng.update(e)
    def cal(R): return dict(n=len(R), fav_p=round(sum(r['p'] for r in R) / len(R), 3), fav_win=round(sum(r['won'] for r in R) / len(R), 3), gap=round(sum(r['won'] - r['p'] for r in R) / len(R), 3)) if R else None
    out = {}
    for name, R in (('all_years', rows), ('2022_26', [r for r in rows if r['year'] >= '2022'])):
        out[name] = dict(all=cal(R), first_series=cal([r for r in R if r['nprior'] == 0]), middle=cal([r for r in R if r['nprior'] > 0 and not r['last_f']]),
                         fav_last=cal([r for r in R if r['last_f']]), fav_last_ahead=cal([r for r in R if r['last_f'] and r['margin_f'] >= 2]),
                         fav_last_not_ahead=cal([r for r in R if r['last_f'] and r['margin_f'] < 2]),
                         fav_ahead_2plus=cal([r for r in R if r['margin_f'] >= 2]), fav_behind=cal([r for r in R if r['margin_f'] < 0]),
                         decider=cal([r for r in R if r['decider']]))
    (H / 'out_group_stakes.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
