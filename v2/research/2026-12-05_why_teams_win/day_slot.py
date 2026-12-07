"""Round 163 (Frenx-style): match slot within the matchday. Liquipedia series.csv has start times (minute_utc for
most series). For each domestic series: slot within its tournament-day (1 = first), whether either team already
played earlier that day, and local start hour (UTC+8 PH/MY/SG, UTC+7 ID). Round 69 covered the previous day's maps
(no fatigue); this is within-day. Questions: do favourites hold their edge in the first slot vs later (stage nerves,
warm-up) and late-night slots; does a team on its second series of the day do better/worse than expected?
Residual terms on logit(ensemble): fav-scaling x first slot, fav-scaling x late (local >= 20:00), same-day
earlier series (team1 minus team2). Rolling 2023-26, series bootstrap; tuning 2021-22."""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, ll
from draft_features import SNAP
S = {}
for r in csv.DictReader(open(SNAP / 'series.csv', encoding='utf-8')):
    if r['date_precision'] == 'minute_utc' and r['status'] == 'played': S[r['series_id']] = r
TZ = {'MPL ID': 7}
groups = collections.defaultdict(list)
for sid, r in S.items():
    t = dt.datetime.fromisoformat(r['date'].replace('Z', '+00:00')) + dt.timedelta(hours=TZ.get(r['league'], 8))
    S[sid]['_t'] = t; groups[(r['tournament'], t.date())].append(sid)
info = {}
for g in groups.values():
    g.sort(key=lambda s: S[s]['_t']); times = sorted({S[s]['_t'] for s in g}); seen = collections.Counter()
    for s in g:
        r = S[s]; slot = times.index(r['_t']) + 1
        info[s] = dict(slot=slot, nslots=len(times), hour=r['_t'].hour + r['_t'].minute / 60,
                       e1=seen[r['team1_key']], e2=seen[r['team2_key']])
        seen[r['team1_key']] += 1; seen[r['team2_key']] += 1
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), league=r['league'], p=p, o=math.log(p / (1 - p)), I=info.get(r['sid'])))
def feat(v, x):
    I = x['I']
    if not I: return 0.
    if v == 'fav_x_first': return x['o'] * (I['slot'] == 1 and I['nslots'] > 1)
    if v == 'fav_x_late': return x['o'] * (I['hour'] >= 20)
    if v == 'same_day_earlier': return (I['e1'] > 0) - (I['e2'] > 0)
def fit1(xs, f):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x)
            if not v: continue
            q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b) / h
    return b
def roll(v, years):
    out = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], lambda x: feat(v, x))
        out += [(x, 1 / (1 + math.exp(-(x['o'] + b * feat(v, x))))) for x in R if x['year'] == yr]
    return out
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(163)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
def desc(rows):
    rows = [x for x in rows]
    if not rows: return None
    fw = [(x['y'] if x['p'] >= .5 else 1 - x['y'], max(x['p'], 1 - x['p'])) for x in rows]; a = np.array(fw)
    se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), fav_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3),
                excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
H = [x for x in R if x['I']]
out = {'n_rolling': len(R), 'n_with_start_time': len(H), 'share_multi_slot_days': round(np.mean([x['I']['nslots'] > 1 for x in H]), 3)}
out['favourites_by_slot'] = {str(k): desc([x for x in H if min(x['I']['slot'], 4) == k and x['I']['nslots'] > 1]) for k in (1, 2, 3, 4)}
out['favourites_by_local_hour'] = {'<17': desc([x for x in H if x['I']['hour'] < 17]), '17-20': desc([x for x in H if 17 <= x['I']['hour'] < 20]), '>=20': desc([x for x in H if x['I']['hour'] >= 20])}
sd = [x for x in H if (x['I']['e1'] > 0) != (x['I']['e2'] > 0)]
a = np.array([(x['y'] if x['I']['e1'] > 0 else 1 - x['y'], x['p'] if x['I']['e1'] > 0 else 1 - x['p']) for x in sd]) if sd else np.zeros((0, 2))
out['team_on_second_series_of_day'] = dict(n=len(a), won=round(float(a[:, 0].mean()), 3) if len(a) else None, expected=round(float(a[:, 1].mean()), 3) if len(a) else None)
VARS = ('fav_x_first', 'fav_x_late', 'same_day_earlier')
out['tune_2021_22'] = {v: cmp(roll(v, range(2021, 2023)))['dLL'] for v in VARS}
out['rolling_2023_26'] = {v: cmp(roll(v, range(2023, 2027))) for v in VARS}
out['full_coef'] = {v: round(fit1(R, lambda x, v=v: feat(v, x)), 3) for v in VARS}
(HERE / 'out_day_slot.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
