"""Round 108 (Frenx: Escalera, Benthings, Ribo quit as they got older). Does performance decline with career length?
Core events, domestic MPL series with the rolling ensemble expectation (2019-26). Per player-tournament: team residual =
series won minus expected (ensemble). (a) Within-player trend: residual vs years since debut with player fixed effects
(demeaned), cluster bootstrap by player. (b) Final seasons: players whose last MPL appearance is before 2026-01 and who
played >= 4 MPL tournaments: residual in last 2 tournaments vs their earlier tournaments. (c) Team level: share of
players with >= 5 years since debut as a pre-series term next to the ensemble, rolling 2022-26."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, events
from live_calibration import fit
ev = events(); E = {e['sid']: e for e in ev}; D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
first = {}
for e in ev:
    for t in e['players']:
        for p in t: first.setdefault(p, D(e['day']))
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
pt = collections.defaultdict(lambda: [0., 0, 0., None])  # (player, tournament) -> resid sum, n, career yrs, day
lastday = {}
for r in R:
    e = E[r['sid']]; y = int(r['y']); p = float(r['ensemble'])
    for i in (0, 1):
        res = (y if i == 0 else 1 - y) - (p if i == 0 else 1 - p)
        for pl in e['players'][i]:
            s = pt[(pl, r['tournament'])]; s[0] += res; s[1] += 1; s[2] = (D(e['day']) - first[pl]) / 365; s[3] = e['day']
            lastday[pl] = max(lastday.get(pl, ''), e['day'])
rows = [(pl, t, s[0] / s[1], s[2], s[3], s[1]) for (pl, t), s in pt.items() if s[1] >= 5]
byp = collections.defaultdict(list)
for r in rows: byp[r[0]].append(r)
out = {}
# (a) within-player slope (residual per career year), players with >= 3 tournaments
def slope(players):
    xs, ys = [], []
    for pl in players:
        rr = byp[pl]; mx = np.mean([r[3] for r in rr]); my = np.mean([r[2] for r in rr])
        xs += [r[3] - mx for r in rr]; ys += [r[2] - my for r in rr]
    xs, ys = np.array(xs), np.array(ys); return float((xs * ys).sum() / (xs * xs).sum())
P3 = [pl for pl, rr in byp.items() if len(rr) >= 3]; rnd = random.Random(108)
bs = sorted(slope([rnd.choice(P3) for _ in P3]) for _ in range(1000))
out['within_player_slope_pts_per_year'] = dict(players=len(P3), slope=round(slope(P3) * 100, 2), ci=[round(bs[25] * 100, 2), round(bs[975] * 100, 2)])
cy = collections.defaultdict(list)
for r in rows: cy[min(int(r[3]), 6)].append(r[2])
out['resid_by_career_year_pts'] = {k: dict(n=len(v), resid=round(float(np.mean(v)) * 100, 1)) for k, v in sorted(cy.items())}
# (b) final seasons
fin = []
for pl, rr in byp.items():
    rr = sorted(rr, key=lambda r: r[4])
    if len(rr) >= 4 and lastday[pl] < '2026-01-01':
        fin.append((np.mean([r[2] for r in rr[-2:]]), np.mean([r[2] for r in rr[:-2]]), pl))
f = np.array([(a, b) for a, b, _ in fin]); d = f[:, 0] - f[:, 1]
bs = sorted(np.mean(d[[rnd.randrange(len(d)) for _ in d]]) for _ in range(1000))
out['final_two_vs_earlier_pts'] = dict(players=len(fin), last2=round(float(f[:, 0].mean()) * 100, 1), earlier=round(float(f[:, 1].mean()) * 100, 1),
                                         diff=round(float(d.mean()) * 100, 1), ci=[round(bs[25] * 100, 1), round(bs[975] * 100, 1)])
# control: same comparison for active players (last 2 so far vs earlier)
act = [(np.mean([r[2] for r in sorted(rr, key=lambda r: r[4])[-2:]]) - np.mean([r[2] for r in sorted(rr, key=lambda r: r[4])[:-2]])) for pl, rr in byp.items() if len(rr) >= 4 and lastday[pl] >= '2026-01-01']
out['control_active_last2_minus_earlier_pts'] = dict(players=len(act), diff=round(float(np.mean(act)) * 100, 1))
ex = {}
for pl in ('page:Escalera', 'page:Benthings', 'page:Ribo'):
    ex[pl] = [dict(t=r[1].split('/')[-1], career_yrs=round(r[3], 1), resid_pts=round(r[2] * 100, 1), n=r[5]) for r in sorted(byp.get(pl, []), key=lambda r: r[4])]
out['examples'] = ex
# (c) team share of 5+ year players as a term
lg = lambda p: math.log(p / (1 - p)); X = []
for r in R:
    e = E[r['sid']]; d0 = D(e['day'])
    if not e['players'][0] or not e['players'][1]: continue
    sh = [sum((d0 - first[p]) / 365 >= 5 for p in e['players'][i]) / len(e['players'][i]) for i in (0, 1)]
    X.append(dict(t=r['tournament'], year=int(r['year']), y=int(r['y']), z=lg(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)), f=sh[0] - sh[1]))
ll = lambda p, y: -math.log(p if y else 1 - p)
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
A, B = roll(lambda x: [x['z']]), roll(lambda x: [x['z'], x['f']])
by = collections.defaultdict(list)
for (x, a), (_, b) in zip(A, B): by[x['t']].append(ll(b, x['y']) - ll(a, x['y']))
T = list(by); n = sum(map(len, by.values())); bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
out['team_share_5yr_term'] = dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                                  coef=[round(float(v), 4) for v in fit(np.array([[x['z'], x['f']] for x in X]), np.array([x['y'] for x in X]))])
(HERE / 'out_aging.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
