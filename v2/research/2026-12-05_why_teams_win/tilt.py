"""Round 101: tilt after a stomp (LoL momentum paper arXiv 2001.11274 found +0.1 pt only). Domestic Bo3+ maps from
pressure.py rows; previous map's duration (core maps.csv) as margin proxy: 'stomp' = previous map shorter than the
season-agnostic 25th percentile of durations. Terms: s = +1 if team A lost the previous map by a stomp, -1 if B did;
c = +1 if A lost previous map in a long game (>= 75th pct), -1 if B did. Rolling by year, test 2022-26, series bootstrap."""
import collections, csv, json, math
import numpy as np
from draft_features import SNAP
import pressure as P
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try:
        mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
X = P.rows()
# reconstruct map index within series
cnt = collections.Counter(); prev = {}
for x in X:
    s = x['sid'][0]; cnt[s] += 1; x['g'] = cnt[s]
q = np.percentile([v for v in dur.values() if v > 0], [25, 75]); lo, hi = q
last = {}
for x in X:
    s = x['sid'][0]; x['s'] = x['c'] = 0
    if x['g'] > 1:
        d = dur.get((s, x['g'] - 1)); pw = last[s]
        if d:
            loser = -1 if pw == 1 else 1   # +1 means A lost previous map
            if d <= lo: x['s'] = loser
            if d >= hi: x['c'] = loser
    last[s] = x['y']
base, _ = P.roll(X, [])
out = dict(q25=lo, q75=hi, n_with_prev_dur=sum(1 for x in X if x['g'] > 1 and dur.get((x['sid'][0], x['g'] - 1))))
for k, f in (('stomp', [lambda x: x['s']]), ('long_loss', [lambda x: x['c']]), ('both', [lambda x: x['s'], lambda x: x['c']])):
    Pp, c = P.roll(X, f); out[k] = dict(coefs_full=c, **P.cmp(base, Pp))
# descriptive: next-map win rate of the previous-map loser vs model base prob
def desc(sel):
    S = [(x, p) for x, (_, p, y) in zip([x for x in X if x['year'] >= 2022], base) if sel(x)]
    exp = sum(p if x[k_] > 0 else 1 - p for x, p in S for k_ in [kk]) if False else None
    return len(S)
for kk in ('s', 'c'):
    T = [x for x in X if x['year'] >= 2022]; S = [(x, p) for x, (_, p, y) in zip(T, base) if x[kk] != 0]
    exp = sum(p if x[kk] > 0 else 1 - p for x, p in S); won = sum(x['y'] if x[kk] > 0 else 1 - x['y'] for x, p in S)
    out['desc_' + kk] = dict(n=len(S), loser_expected=round(exp / max(1, len(S)), 3), loser_won=round(won / max(1, len(S)), 3))
(P.HERE / 'out_tilt.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# by-year and continuous-margin variants
from common import ll
Ps, _ = P.roll(X, [lambda x: x['s']])
by = collections.defaultdict(list)
for (s, pa, y), (_, pb, _) in zip(base, Ps): by[s[1]].append(ll(pb, y) - ll(pa, y))
out['stomp_by_year'] = {k: round(sum(v) / len(v), 5) for k, v in sorted(by.items())}
last_y = {(x['sid'][0], x['g']): x['y'] for x in X}
for x in X:
    x['dm'] = 0.
    if x['g'] > 1:
        d = dur.get((x['sid'][0], x['g'] - 1))
        if d: x['dm'] = (-1 if last_y[(x['sid'][0], x['g'] - 1)] == 1 else 1) * max(0., (16 - d) / 4)
Pm, cm = P.roll(X, [lambda x: x['dm']]); out['short_margin_continuous'] = dict(coefs_full=cm, **P.cmp(base, Pm))
(P.HERE / 'out_tilt.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ('stomp_by_year', 'short_margin_continuous')}, indent=1))
