"""Round 181 (Frenx-style): Pythagorean luck. Within a domestic season, a team's luck-to-date = series wins minus
series wins expected from its map win share so far (Bo3 conversion q^2(3-2q), Bo5/7 analogues via binomial).
Teams that win many close series have positive luck. Questions: (a) does luck-to-date predict the rest-of-season
residual vs the rolling ensemble (term: (luck_a/(n_a+5)) - (luck_b/(n_b+5)))? (b) does full-season luck correlate
with the next season's residual (org-matched)? Rolling 2023-26, series bootstrap; tuning 2021-22."""
import collections, csv, json, math
from math import comb
import numpy as np
from common import HERE, events
from rivalry import org, fit1, cmp
EV = events(); E = {e['sid']: e for e in EV}
def sp(q, bo):
    n = bo // 2 + 1; return sum(comb(n - 1 + k, k) * q ** n * (1 - q) ** k for k in range(n))
P = {}
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    P[r['sid']] = (float(r['ensemble']), int(r['y']), int(r['year']), r['tournament'])
st = collections.defaultdict(lambda: [0, 0, 0, 0., 0])   # map w, map l, series w, expected series w (from map share), n
season_luck = collections.defaultdict(float); season_resid = collections.defaultdict(float); season_n = collections.Counter()
R = []
for e in EV:
    if e['kind'] != 'domestic' or e['s1'] == e['s2'] or e['bo'] not in (3, 5, 7): continue
    t = e['tournament']; a, b = e['teams']
    def luck(k):
        s = st[(t, k)]; return (s[2] - s[3]) / (s[4] + 5)
    if e['sid'] in P:
        p, y, yr, _ = P[e['sid']]; p = min(max(p, 1e-4), 1 - 1e-4)
        R.append(dict(sid=e['sid'], y=y, year=yr, p=p, o=math.log(p / (1 - p)), f=luck(a) - luck(b)))
        for k, res in ((a, y - p), (b, (1 - y) - (1 - p))): season_resid[(t, k)] += res; season_n[(t, k)] += 1
    for k, mw, ml, sw in ((a, e['s1'], e['s2'], e['s1'] > e['s2']), (b, e['s2'], e['s1'], e['s2'] > e['s1'])):
        s = st[(t, k)]; s[0] += mw; s[1] += ml; s[2] += sw; s[4] += 1
        q = (s[0] + 1) / (s[0] + s[1] + 2); s[3] += sp(q, e['bo'])
# recompute expected wins at season end with final map share (cleaner for the season-level question)
first = {}
for e in EV:
    if e['kind'] == 'domestic': first.setdefault(e['tournament'], (e['day'], e['league']))
byl = collections.defaultdict(list)
for t, (d, l) in first.items(): byl[l].append((d, t))
pairs = []
for l, L in byl.items():
    L.sort()
    for (d0, t0), (d1, t1) in zip(L, L[1:]):
        prev = {org(k): (s[2] - s[4] * sp(s[0] / max(1, s[0] + s[1]), 3)) / max(1, s[4]) for (t, k), s in st.items() if t == t0 and s[4] >= 5}
        for (t, k), n in season_n.items():
            if t == t1 and org(k) in prev and n >= 5: pairs.append((prev[org(k)], season_resid[(t, k)] / n))
A = np.array(pairs)
out = {'series': len(R), 'season_pairs': len(A), 'corr_prev_luck_next_residual': round(float(np.corrcoef(A[:, 0], A[:, 1])[0, 1]), 3),
       'sd_prev_luck_per_series': round(float(A[:, 0].std()), 3)}
from rivalry import ll  # noqa
def roll(years):
    o = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: x['f'])
        o += [(x, 1 / (1 + math.exp(-(x['o'] + b * x['f'])))) for x in R if x['year'] == yr]
    return o
out['tune_2021_22'] = cmp(roll(range(2021, 2023)))['dLL']; out['rolling_2023_26'] = cmp(roll(range(2023, 2027)))
out['full_coef'] = round(fit1(R, lambda x: x['f']), 3)
(HERE / 'out_pyth_luck.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
