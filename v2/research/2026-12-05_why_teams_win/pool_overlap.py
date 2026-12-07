"""Round 187 (Frenx-style): hero-pool overlap / ban war. Each org's comfort pool = 120-day decayed pick counts per
hero (core+extra maps, canon names, strictly earlier days; org = team name without tournament prefix/suffixes as in
rivalry.py). Overlap = cosine similarity of the two pools before the series (both teams want the same heroes ->
ban war). Tests: (1) series level, variance term logit(ensemble) x overlap_z (do contested-pool matchups flatten or
sharpen favourites?), rolling 2023-26, tuning 2021-22, ridge-1 fit; (2) map level in the live model (stomp_robust
rows): mp x overlap_z, plus a ban-war measure = share of both teams' bans spent on the shared pool. Series
bootstrap."""
import collections, csv, json, math, random, re
import numpy as np
from common import HERE, ll, events
from draft_features import Dec, rd
from hero_alias import canon
import stomp_robust as S
from live_calibration import fit
ev = {e['sid']: e for e in events()}
SUF = re.compile(r'\b(esports?|e-sports|gaming|team|club|ph|id|my|sg|mlbb)\b')
def org(k): return re.sub(r'\s+', ' ', SUF.sub('', k.split('|')[-1].lower())).strip()
info = {}
for snap in (S.SNAP, S.EXTRA):
    ser = {s['series_id']: s for s in rd(snap / 'series.csv')}
    for m in rd(snap / 'maps.csv'):
        s = ser.get(m['series_id'])
        if not s: continue
        bans = [[canon(h.strip().casefold()) for h in m[c].split('|') if h.strip()] for c in ('team1_bans', 'team2_bans')]
        info[(m['series_id'], int(m['game_number']))] = (org(s['team1_key']), org(s['team2_key']), bans[0], bans[1])
pool = Dec(120); heroes = set(); byday = collections.defaultdict(list)
for m in S.allc:
    inf = info.get((m['sid'], m['g']))
    if inf: byday[m['day']].append((inf[0], m['a'], inf[1], m['b'])); heroes.update(m['a'] + m['b'])
H = sorted(heroes)
def vec(o, d): return np.array([pool.get((o, h), d)[1] for h in H])
def cos(u, v):
    nu, nv = np.linalg.norm(u), np.linalg.norm(v); return float(u @ v / (nu * nv)) if nu > 0 and nv > 0 else None
import datetime as dt
need_s = collections.defaultdict(list)   # day -> series sids
for sid, e in ev.items():
    need_s[dt.date.fromisoformat(e['day'][:10]).toordinal()].append(sid)
need_m = collections.defaultdict(list)
for x in S.X:
    k = (x['sid'][0], x['g'])
    if k in info: need_m[dt.date.fromisoformat(ev[x['sid'][0]]['day'][:10]).toordinal()].append(x)
OV, MW = {}, {}
for d in sorted(set(byday) | set(need_s) | set(need_m)):
    for sid in need_s.get(d, []):
        e = ev[sid]; OV[sid] = cos(vec(org(e['teams'][0]), d), vec(org(e['teams'][1]), d))
    for x in need_m.get(d, []):
        ta, tb, ba, bb = info[(x['sid'][0], x['g'])]
        va, vb = vec(ta, d), vec(tb, d); shared = {H[i] for i in np.argsort(-np.minimum(va, vb))[:10] if min(va[i], vb[i]) > 0}
        bans = ba + bb; MW[(x['sid'][0], x['g'])] = (cos(va, vb), (sum(h in shared for h in bans) / len(bans)) if bans else None)
    for ta, a, tb, b in byday.get(d, []):
        for h in a: pool.add((ta, h), d, 1)
        for h in b: pool.add((tb, h), d, 1)
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    ov = OV.get(r['sid'])
    if ov is None: continue
    p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)
    R.append(dict(sid=r['sid'], y=int(r['y']), year=int(r['year']), p=p, o=math.log(p / (1 - p)), ov=ov))
mu = np.mean([x['ov'] for x in R if x['year'] < 2023]); sd = np.std([x['ov'] for x in R if x['year'] < 2023])
for x in R: x['oz'] = (x['ov'] - mu) / sd
def fit1(xs, f):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for x in xs:
            v = f(x); q = 1 / (1 + math.exp(-(x['o'] + b * v))); g += (x['y'] - q) * v; h += q * (1 - q) * v * v
        h += 1.0; b += (g - b) / h
    return b
f = lambda x: x['o'] * x['oz']
def roll(years):
    P = []
    for yr in years:
        b = fit1([x for x in R if x['year'] < yr], f)
        P += [(x, 1 / (1 + math.exp(-(x['o'] + b * f(x))))) for x in R if x['year'] == yr]
    return P
def cmp(P):
    d = [ll(p, x['y']) - ll(x['p'], x['y']) for x, p in P]; rng = random.Random(187)
    bs = sorted(np.mean([rng.choice(d) for _ in d]) for _ in range(2000))
    return dict(n=len(d), dLL=round(float(np.mean(d)), 5), ci=[round(float(bs[50]), 5), round(float(bs[1949]), 5)])
def desc(rows):
    a = np.array([(x['y'] if x['p'] >= .5 else 1 - x['y'], max(x['p'], 1 - x['p'])) for x in rows])
    se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), fav_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
RR = [x for x in R if x['year'] >= 2021]; q = np.quantile([x['ov'] for x in RR], [1 / 3, 2 / 3])
out = dict(n_series=len(R), overlap_mean=round(float(np.mean([x['ov'] for x in RR])), 3),
           favourites_by_overlap={lab: desc([x for x in RR if lo <= x['ov'] < hi]) for lab, lo, hi in (('low', -1, q[0]), ('mid', q[0], q[1]), ('high', q[1], 2))},
           tune_2021_22=cmp(roll(range(2021, 2023))), rolling_2023_26=cmp(roll(range(2023, 2027))), full_coef=round(fit1(R, f), 4))
# map level
X = [x for x in S.X if x['year'] >= 2023 and (x['sid'][0], x['g']) in MW and MW[(x['sid'][0], x['g'])][0] is not None and MW[(x['sid'][0], x['g'])][1] is not None]
for x in X: x['ov'] = (MW[(x['sid'][0], x['g'])][0] - mu) / sd; x['bw'] = MW[(x['sid'][0], x['g'])][1]
def mroll(Z):
    P = []
    for yr in (2024, 2025, 2026):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P
base = mroll(lambda x: x['z'] + [x['d']]); out['map_n'] = len(X); out['banwar_share_mean'] = round(float(np.mean([x['bw'] for x in X])), 3)
for k, Z in (('mp_x_overlap', lambda x: x['z'] + [x['d'], x['z'][0] * x['ov']]), ('mp_x_banwar', lambda x: x['z'] + [x['d'], x['z'][0] * (x['bw'] - .5)]), ('form_x_overlap', lambda x: x['z'] + [x['d'], x['z'][3] * x['ov']])):
    out[k] = S.cmp(base, mroll(Z))
(HERE / 'out_pool_overlap.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
