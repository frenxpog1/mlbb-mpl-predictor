"""Round 110: error anatomy of the rolling ensemble, domestic 2022-26. Oriented to the favourite: residual = favourite
won - favourite p. Clusters: favourite size, league, phase, best-of, new team (either side within its first 5 series),
rematch (second+ meeting in the tournament; did the earlier loser win?), post-international (favourite or underdog
played an international event in the previous 30 days), favourite on a losing streak (lost last 2 series), underdog on
a winning streak (won last 3). z with tournament-clustered SE; Benjamini-Hochberg across all clusters. Plus the 25
biggest-log-loss series."""
import collections, csv, json, math, datetime as dt
import numpy as np
from scipy.stats import norm
from common import HERE, events
ev = events(); E = {e['sid']: e for e in ev}; D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
cnt = collections.Counter(); hist = collections.defaultdict(list); intl = collections.defaultdict(list); meet = collections.defaultdict(list)
org = lambda t: t.split('|', 1)[1]
for e in ev:
    if e['kind'] == 'international':
        for t in e['teams']: intl[org(t)].append(D(e['day']))
rows = []; Rm = {r['sid']: r for r in R}
for e in ev:
    if e['sid'] not in Rm or e['s1'] == e['s2']:
        for i, t in enumerate(e['teams']): cnt[t] += 1
        continue
    r = Rm[e['sid']]; p = float(r['ensemble']); y = int(r['y']); f = 0 if p >= .5 else 1
    pf = p if f == 0 else 1 - p; yf = y if f == 0 else 1 - y; fav, dog = e['teams'][f], e['teams'][1 - f]; d = D(e['day'])
    key = (e['tournament'], frozenset(e['teams'])); prev = meet[key]
    row = dict(sid=e['sid'], t=e['tournament'], year=r['year'], league=r['league'], phase=r['phase'], bo=e['bo'], pf=pf, yf=yf,
               fav=fav, dog=dog, new=int(cnt[fav] < 5 or cnt[dog] < 5),
               rematch_dog_won_before=int(bool(prev) and prev[-1] == dog), rematch_fav_won_before=int(bool(prev) and prev[-1] == fav),
               fav_post_intl=int(any(0 < d - x <= 30 for x in intl[org(fav)])), dog_post_intl=int(any(0 < d - x <= 30 for x in intl[org(dog)])),
               fav_lost2=int(hist[fav][-2:] == [0, 0]), dog_won3=int(len(hist[dog]) >= 3 and hist[dog][-3:] == [1, 1, 1]))
    if r['year'] >= '2022': rows.append(row)
    for i, t in enumerate(e['teams']): cnt[t] += 1
    w = e['teams'][0] if e['s1'] > e['s2'] else e['teams'][1]
    hist[fav].append(int(w == fav)); hist[dog].append(int(w == dog)); meet[key].append(w)
def stat(S):
    if len(S) < 20: return None
    by = collections.defaultdict(float); bn = collections.Counter()
    for x in S: by[x['t']] += x['yf'] - x['pf']; bn[x['t']] += 1
    n = len(S); m = sum(by.values()) / n; v = np.array([by[t] - m * bn[t] for t in by])
    se = math.sqrt((v ** 2).sum() * len(v) / max(len(v) - 1, 1)) / n
    return dict(n=n, fav_p=round(sum(x['pf'] for x in S) / n, 3), fav_won=round(sum(x['yf'] for x in S) / n, 3), resid_pts=round(m * 100, 1), z=round(m / se, 2) if se else 0.)
C = {}
for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)): C[f'fav_{lo:.1f}-{hi:.1f}'] = stat([x for x in rows if lo <= x['pf'] < hi])
for k in ('league', 'phase', 'bo', 'year'):
    for v in sorted({str(x[k]) for x in rows}): C[f'{k}={v}'] = stat([x for x in rows if str(x[k]) == v])
for k in ('new', 'rematch_dog_won_before', 'rematch_fav_won_before', 'fav_post_intl', 'dog_post_intl', 'fav_lost2', 'dog_won3'):
    C[k] = stat([x for x in rows if x[k]])
C = {k: v for k, v in C.items() if v}
ps = sorted((2 * norm.sf(abs(v['z'])), k) for k, v in C.items()); m = len(ps); passed = set()
for i, (p, k) in enumerate(ps):
    if p <= 0.05 * (i + 1) / m: passed = {kk for _, kk in ps[:i + 1]}
for k, v in C.items(): v['p'] = float(f"{2 * norm.sf(abs(v['z'])):.2g}"); v['bh_pass'] = k in passed
big = sorted(rows, key=lambda x: -(-math.log(x['pf'] if x['yf'] else 1 - x['pf'])))[:25]
out = dict(n=len(rows), clusters=C, n_clusters=m,
           upsets_overall=dict(fav_p=round(sum(x['pf'] for x in rows) / len(rows), 3), fav_won=round(sum(x['yf'] for x in rows) / len(rows), 3)),
           share_of_logloss_from_upsets=round(sum(-math.log(1 - x['pf']) for x in rows if not x['yf']) / sum(-math.log(x['pf'] if x['yf'] else 1 - x['pf']) for x in rows), 3),
           biggest=[dict(t=x['t'].split('/', 1)[1], fav=org(x['fav']), dog=org(x['dog']), fav_p=round(x['pf'], 2), new=x['new'], fav_lost2=x['fav_lost2'], dog_post_intl=x['dog_post_intl'], fav_post_intl=x['fav_post_intl']) for x in big])
(HERE / 'out_error_anatomy.json').write_text(json.dumps(out, indent=1))
for k, v in C.items(): print(k, v)
print(out['upsets_overall'], out['share_of_logloss_from_upsets']); [print(b) for b in out['biggest'][:12]]
