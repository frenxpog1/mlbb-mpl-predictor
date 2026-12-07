"""Round 9d: do favourites lose their edge right after game patches? (2026-12-05)
Patch dates and hero changes from csv_data/patches.csv (v1 data, 109 patches 2019-26; release dates, pro servers may
lag). Rolling-origin ensemble predictions (out_rolling_predictions.csv). For each series: days since the latest patch
and that patch's size (number of hero adjustments; big = 10+). Excess = favourite's actual win rate - expected.
If patches reshuffle team strength, favourites should underperform in the 2 weeks after big patches.
"""
import csv, json, math, collections, datetime as dt
from common import HERE, events

ev = {e['sid']: e for e in events()}
P = []
for r in csv.DictReader(open(HERE.parents[2] / 'csv_data/patches.csv')):
    d = dt.date.fromisoformat(r['release_timestamp'][:10]); n = len(json.loads(r['hero_adjustments'] or '{}'))
    P.append((d, n, r['patch_version']))
P.sort()
R = [dict(r, y=int(r['y']), p=float(r['ensemble'])) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
cells = collections.defaultdict(lambda: [0, 0., 0, 0.])
for r in R:
    day = dt.date.fromisoformat(ev[r['sid']]['day'])
    prev = [x for x in P if x[0] <= day]
    if not prev: continue
    d, n, v = prev[-1]; since = (day - d).days
    big = [x for x in P if x[0] <= day and x[1] >= 10]
    since_big = (day - big[-1][0]).days if big else 999
    for k in (('since patch', '0-13 d' if since < 14 else '14-27 d' if since < 28 else '28+ d'),
              ('since big patch (10+ heroes)', '0-13 d' if since_big < 14 else '14-27 d' if since_big < 28 else '28+ d')):
        pf = max(r['p'], 1 - r['p']); fw = (r['y'] == 1) == (r['p'] >= .5)
        c = cells[' | '.join(k)]; c[0] += 1; c[1] += pf; c[2] += fw; c[3] += pf * (1 - pf)
out = {k: dict(n=c[0], expected=round(c[1] / c[0], 3), won=round(c[2] / c[0], 3), excess_pts=round(100 * (c[2] - c[1]) / c[0], 1),
               z=round((c[2] - c[1]) / math.sqrt(c[3]), 2)) for k, c in sorted(cells.items())}
(HERE / 'out_patches.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
