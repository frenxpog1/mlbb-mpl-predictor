"""Round 33: map MVP awards as a player-quality signal (2026-12-05).
Liquipedia lists a per-map MVP (series.csv 'mvp'). Walk-forward by day, decayed (365-day half-life) per player:
maps played and MVPs. Features, team1 minus team2:
  mvp_rate : roster mean of shrunk MVP rate (mvp + 0.2*5)/(maps + 5)  (prior 0.2 = one of five players)
  star     : roster max share of the roster's MVPs (dependence on one carry), 0 if the roster has < 5 MVPs
Offset logistic on the ensemble logit, fitted on earlier years (rolling 2019-26), all + each team's first 5 series.
"""
import collections, csv, json, math, random, itertools, re
from draft_features import SNAP, rd, Dec, HERE
from common import events, ll
import datetime as dt
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
norm = lambda s: re.sub(r'\s*\(.*\)$', '', s).strip().casefold()
G, M = Dec(365), Dec(365)
def feat(ps, d):
    if not ps: return None
    rates = [(M.get(p, d)[1] + 1) / (G.get(p, d)[1] + 5) for p in ps]
    mv = [M.get(p, d)[1] for p in ps]
    return sum(rates) / len(rates), (max(mv) / sum(mv) if sum(mv) >= 5 else 0.)
ev = events(); cnt = collections.Counter(); rows = []; matched = [0, 0]
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g); d = dt.date.fromisoformat(g[0]['day']).toordinal()
    for e in g:
        if e['sid'] in R and e['s1'] != e['s2']:
            fa, fb = feat(e['players'][0], d), feat(e['players'][1], d)
            if fa and fb:
                rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), n=min(cnt[e['teams'][0]], cnt[e['teams'][1]]), y=int(e['s1'] > e['s2']),
                                 o=lg(float(R[e['sid']]['ensemble'])), x=(fa[0] - fb[0], fa[1] - fb[1])))
    for e in g:
        for t in e['teams']: cnt[t] += 1
        allp = e['players'][0] + e['players'][1]
        for p in allp:
            for _ in e['maps']: G.add(p, d, 0)
        mv = S.get(e['sid'], {}).get('mvp', '')
        for name in [x for x in mv.split(',') if x.strip()]:
            n = norm(name); hit = [p for p in allp if norm(p.split(':', 1)[1]) == n]
            matched[bool(hit)] += 1
            if len(hit) == 1: M.add(hit[0], d, 0)
def fit(V, j):
    b = 0.
    for _ in range(25):
        gr = h = 0.
        for r in V:
            q = sg(r['o'] + b * r['x'][j]); gr += (r['y'] - q) * r['x'][j]; h += q * (1 - q) * r['x'][j] ** 2
        b += gr / (h + 1e-9)
    return b
out = dict(mvp_names_matched=matched[1], unmatched=matched[0])
for sub, keep in (('all', lambda r: True), ('first5', lambda r: r['n'] < 5)):
    Sx = [r for r in rows if keep(r)]
    for j, nm in enumerate(('mvp_rate', 'star')):
        res = []
        for yr in range(2019, 2027):
            b = fit([r for r in Sx if r['yr'] < yr], j)
            res += [dict(t=r['t'], d=ll(sg(r['o'] + b * r['x'][j]), r['y']) - ll(sg(r['o']), r['y'])) for r in Sx if r['yr'] == yr]
        by = collections.defaultdict(list)
        for r in res: by[r['t']].append(r['d'])
        rng = random.Random(33); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        out[f'{sub}_{nm}'] = dict(n=len(res), b_all=round(fit(Sx, j), 3), d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_mvp_prior.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
