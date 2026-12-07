"""Round 32: does a team's hero pool fit the current meta? (2026-12-05)
Pre-series features, walk-forward by day (only earlier days):
  fit   : usage-weighted mean logit(current hero form, 90-day half-life) over the heroes the team picked in the past
          (usage decayed, 60-day half-life), team1 minus team2
  depth : number of the 15 most in-form heroes (min 10 decayed games) the team has picked >= 2 (decayed) times, diff
Offset logistic on the ensemble logit, coefficient fitted on all earlier years (rolling 2019-26), all series and each
team's first 5 series. Tournament bootstrap.
"""
import collections, csv, json, math, random, itertools, datetime as dt
from draft_features import load_maps, State, Dec, SNAP, rd, HERE
from common import ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
maps = load_maps(); st = State(); use = collections.defaultdict(lambda: Dec(60))
team = lambda sid, i: S[sid][f'team{i}_key'].casefold()
heroes = set(h for m in maps for h in m['a'] + m['b'])
def feats(t, d):
    u = use[t]; tot = 0.; acc = 0.; dep = 0
    rates = {h: st.hero_rate(h, d) for h in heroes}
    top = sorted((h for h in heroes if rates[h][1] >= 10), key=lambda h: -rates[h][0])[:15]
    for h in heroes:
        g = u.get(h, d)[1]
        if g > 0: tot += g; acc += g * lg(rates[h][0])
    dep = sum(u.get(h, d)[1] >= 2 for h in top)
    return (acc / tot if tot else 0.), dep
# series days and order
sdays = {sid: dt.date.fromisoformat(S[sid]['date'][:10]).toordinal() for sid in R if S.get(sid, {}).get('date')}
by_day = collections.defaultdict(list)
for sid, d in sdays.items(): by_day[d].append(sid)
mby = collections.defaultdict(list)
for m in maps: mby[m['day']].append(m)
X = {}
for d in sorted(set(by_day) | set(mby)):
    for sid in by_day.get(d, []):
        f1, f2 = feats(team(sid, 1), d), feats(team(sid, 2), d)
        X[sid] = (f1[0] - f2[0], f1[1] - f2[1])
    for m in mby.get(d, []):
        st.update(m['a'], m['b'], m['y'], d)
        for i, hs in ((1, m['a']), (2, m['b'])):
            for h in hs: use[team(m['sid'], i)].add(h, d, 1)
from common import events
cnt = collections.Counter(); rows = []
for e in events():
    if e['sid'] in X and e['s1'] != e['s2']:
        rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), n=min(cnt[e['teams'][0]], cnt[e['teams'][1]]), y=int(e['s1'] > e['s2']),
                         o=lg(float(R[e['sid']]['ensemble'])), x=X[e['sid']]))
    for t in e['teams']: cnt[t] += 1
def fit(V, j):
    b = 0.
    for _ in range(25):
        gr = h = 0.
        for r in V:
            q = sg(r['o'] + b * r['x'][j]); gr += (r['y'] - q) * r['x'][j]; h += q * (1 - q) * r['x'][j] ** 2
        b += gr / (h + 1e-9)
    return b
out = {}
for sub, keep in (('all', lambda r: True), ('first5', lambda r: r['n'] < 5)):
    Sx = [r for r in rows if keep(r)]
    for j, nm in enumerate(('fit', 'depth')):
        res = []
        for yr in range(2019, 2027):
            b = fit([r for r in Sx if r['yr'] < yr], j)
            res += [dict(t=r['t'], d=ll(sg(r['o'] + b * r['x'][j]), r['y']) - ll(sg(r['o']), r['y'])) for r in Sx if r['yr'] == yr]
        by = collections.defaultdict(list)
        for r in res: by[r['t']].append(r['d'])
        rng = random.Random(32); ts = list(by)
        bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        out[f'{sub}_{nm}'] = dict(n=len(res), b_all=round(fit(Sx, j), 3), d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_meta_fit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
