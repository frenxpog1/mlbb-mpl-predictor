"""Round 9c: do top teams ease off once their seed is safe? (2026-12-05)
Rolling-origin ensemble predictions (out_rolling_predictions.csv). Regular-season table = series wins so far in the
tournament (from the test series themselves; complete tournaments). For every regular-season series, favourite's
rank before the series (top-2 or not) x weeks before the end of the regular season (last week, second-last, earlier).
Excess = actual favourite win rate - model's expected rate, with a z score (binomial variance of the predictions).
If top favourites ease off when safe, 'top2, last week' should be clearly negative and earlier weeks not.
"""
import csv, re, collections, math, json
from common import HERE, events

ev = {e['sid']: e for e in events()}
R = [dict(r, y=int(r['y']), p=float(r['ensemble'])) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
wk = {r['sid']: int(m.group(1)) for r in R if (m := re.search(r'(?:W|MD|DA)(\d+)-m', r['sid']))}
mx = collections.defaultdict(int); byt = collections.defaultdict(list)
for r in R:
    if r['sid'] in wk: mx[r['tournament']] = max(mx[r['tournament']], wk[r['sid']]); byt[r['tournament']].append(r)
cells = collections.defaultdict(lambda: [0, 0., 0, 0.])
for t, S in byt.items():
    S.sort(key=lambda r: (ev[r['sid']]['day'], r['sid']))
    wins = collections.Counter(); played = collections.Counter()
    for r in S:
        a, b = ev[r['sid']]['teams']; back = mx[t] - wk[r['sid']]
        if back <= 3 and played:
            fav = a if r['p'] >= .5 else b; pf = max(r['p'], 1 - r['p']); fw = (r['y'] == 1) == (r['p'] >= .5)
            rank = 1 + sum(wins[y] > wins[fav] for y in played)
            k = ('fav top2' if rank <= 2 else 'fav rank3+') + ' | ' + ('last week' if back == 0 else 'second last' if back == 1 else '3-4 weeks before')
            c = cells[k]; c[0] += 1; c[1] += pf; c[2] += fw; c[3] += pf * (1 - pf)
        wins[a] += r['y'] == 1; wins[b] += r['y'] == 0; played[a] += 1; played[b] += 1
out = {k: dict(n=c[0], expected=round(c[1] / c[0], 3), won=round(c[2] / c[0], 3), excess_pts=round(100 * (c[2] - c[1]) / c[0], 1),
               z=round((c[2] - c[1]) / math.sqrt(c[3]), 2)) for k, c in sorted(cells.items())}
(HERE / 'out_dead_rubber.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
