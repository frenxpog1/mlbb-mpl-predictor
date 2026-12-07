"""Round 131: tournament-format effects on favourites (domestic MPL 2019-26, rolling ensemble). Segments from
series.csv: stage (regular season / playoffs), league size (teams in the regular season), regular-season leg (first vs
second+ meeting of a pair), playoff elimination series (the loser plays no later series in that tournament = lower
bracket / single elimination / final) vs non-elimination (upper bracket), playoff round order (first vs later),
season week (first third / middle / last third). Favourite actual minus expected win rate, tournament-clustered z,
Benjamini-Hochberg across all segments. Surviving segments get an offset (favourite logit scale) fitted <=2022,
tested 2023-26."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events
from draft_features import lg
V = HERE.parents[1]; SER = V / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05/series.csv'
S = {s['series_id']: s for s in csv.DictReader(open(SER, newline='', encoding='utf-8'))}
E = {e['sid']: e for e in events()}
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')) if r['sid'] in S and E[r['sid']]['s1'] != E[r['sid']]['s2']]
by_t = collections.defaultdict(list)
for r in R: by_t[r['tournament']].append(r)
rows = []
for t, rs in by_t.items():
    rs.sort(key=lambda r: (E[r['sid']]['day'], E[r['sid']]['order']))
    reg = [r for r in rs if 'Regular' in S[r['sid']]['stage']]; po = [r for r in rs if 'Playoff' in S[r['sid']]['stage']]
    teams = {x for r in reg for x in E[r['sid']]['teams']}; size = len(teams)
    met = collections.Counter(); n = len(reg)
    for i, r in enumerate(reg):
        e = E[r['sid']]; k = frozenset(e['teams']); met[k] += 1
        rows.append(dict(r=r, seg={'stage': 'regular', 'size': str(size) if size in (6, 7, 8, 9, 10) else 'other', 'leg': 'first' if met[k] == 1 else 'second+',
                                   'week': ('early', 'mid', 'late')[min(2, 3 * i // max(n, 1))]}))
    for i, r in enumerate(po):
        e = E[r['sid']]; w = 0 if e['s1'] > e['s2'] else 1; loser = e['teams'][1 - w]
        later = any(loser in E[q['sid']]['teams'] for q in po[i + 1:])
        rnd = S[r['sid']]['slot'][:2]
        rows.append(dict(r=r, seg={'stage': 'playoffs', 'elim': 'elimination' if not later else 'non-elimination', 'po_round': 'r1' if rnd == 'r1' else 'later',
                                   'size': str(size) if size in (6, 7, 8, 9, 10) else 'other'}))
for x in rows:
    p = float(x['r']['ensemble']); f = p >= .5; x['pf'] = p if f else 1 - p; x['yf'] = int(x['r']['y']) if f else 1 - int(x['r']['y'])
    x['t'] = x['r']['tournament']; x['year'] = int(x['r']['year']); x['bo'] = E[x['r']['sid']]['bo']
def stat(Sx):
    if len(Sx) < 40: return None
    by = collections.defaultdict(float); bn = collections.Counter()
    for x in Sx: by[x['t']] += x['yf'] - x['pf']; bn[x['t']] += 1
    n = len(Sx); m = sum(by.values()) / n; v = np.array([by[t] - m * bn[t] for t in by])
    se = math.sqrt((v ** 2).sum() * len(v) / max(len(v) - 1, 1)) / n; z = m / se if se > 0 else 0
    from scipy.stats import norm
    return dict(n=n, tournaments=len(by), fav_expected=round(float(np.mean([x['pf'] for x in Sx])), 3), fav_won=round(float(np.mean([x['yf'] for x in Sx])), 3),
                diff_pts=round(100 * m, 1), z=round(z, 2), p=round(float(2 * norm.sf(abs(z))), 4))
res = {}
for key in ('stage', 'size', 'leg', 'week', 'elim', 'po_round'):
    for val in sorted({x['seg'].get(key) for x in rows if key in x['seg']}):
        for bo in ('all', 'bo3', 'bo5+'):
            Sx = [x for x in rows if x['seg'].get(key) == val and (bo == 'all' or (bo == 'bo3' and x['bo'] == 3) or (bo == 'bo5+' and x['bo'] >= 5))]
            st = stat(Sx)
            if st: res[f'{key}={val}|{bo}'] = st
ps = sorted(res.items(), key=lambda kv: kv[1]['p']); m = len(ps)
for i, (k, v) in enumerate(ps): v['bh_pass'] = bool(v['p'] <= 0.05 * (i + 1) / m)
# BH step-up: everything up to the largest passing rank passes
last = max([i for i, (k, v) in enumerate(ps) if v['p'] <= 0.05 * (i + 1) / m], default=-1)
for i, (k, v) in enumerate(ps): v['bh_pass'] = i <= last
out = dict(n_rows=len(rows), n_tests=m, segments=dict(ps))
# offset test for the strongest segment(s), fit <=2022 test 2023-26 (logit scale on favourite)
def scale_test(sel):
    tr = [x for x in rows if sel(x) and x['year'] <= 2022]; te = [x for x in rows if sel(x) and x['year'] >= 2023]
    nll = lambda x, a: -math.log((lambda q: q if x['yf'] else 1 - q)(1 / (1 + math.exp(-a * lg(x['pf'])))))
    A = [i / 20 for i in range(10, 31)]; a = min(A, key=lambda a: sum(nll(x, a) for x in tr))
    by = collections.defaultdict(list)
    for x in te: by[x['t']].append(nll(x, a) - nll(x, 1.))
    n = sum(map(len, by.values())); T = list(by); rnd = random.Random(131)
    bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000))])
    return dict(scale=a, n_train=len(tr), n_test=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)])
top = [k for k, v in ps[:3]]
out['offset_tests_top3_by_p'] = {}
for k in top:
    key, rest = k.split('=', 1); val, bo = rest.split('|')
    sel = lambda x, key=key, val=val, bo=bo: x['seg'].get(key) == val and (bo == 'all' or (bo == 'bo3' and x['bo'] == 3) or (bo == 'bo5+' and x['bo'] >= 5))
    out['offset_tests_top3_by_p'][k] = scale_test(sel)
(HERE / 'out_formats.json').write_text(json.dumps(out, indent=1))
for k, v in ps[:12]: print(k, v)
print(out['offset_tests_top3_by_p'])
