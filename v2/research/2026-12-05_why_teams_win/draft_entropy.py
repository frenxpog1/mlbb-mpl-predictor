"""Round 104: draft entropy (information theory). From core+extra maps (canon hero names), strictly earlier days, 120-day
window: H(team) = Shannon entropy (bits) of a team's hero picks; own surprise = mean -log2 p_team(h) of the 5 heroes a
team picks (Laplace 0.5 over ~130 heroes) = how unusual the draft is for that team; field surprise = same vs all teams'
picks. (a) Pre-series: rolling series logistic on ensemble logit + entropy diff (A-B), 2022-26 by year, series
bootstrap. (b) Live: draft-aware live map model + stomp dm (stomp_robust X) + surprise diffs."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll
from draft_features import load_maps, SNAP, rd
from hero_alias import canon_maps
from live_calibration import fit
import stomp_robust as S
W, A0, K = 120, 0.5, 130
team = {}
for snap in (SNAP, S.EXTRA):
    for s in rd(snap / 'series.csv'): team[s['series_id']] = (s['team1_key'].casefold(), s['team2_key'].casefold())
maps = canon_maps(sorted(S.core + load_maps(S.EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
tc = collections.defaultdict(collections.Counter); tn = collections.Counter(); fc = collections.Counter(); fn = [0]
hist = collections.deque(); F = {}; ENT = {}; cur = None; pend = []
def ent(t):
    n = tn[t]; return -sum(c / n * math.log2(c / n) for c in tc[t].values()) if n else None
sur = lambda c, n, hs: sum(-math.log2((c[h] + A0) / (n + A0 * K)) for h in hs) / len(hs)
for m in maps:
    d = m['day']
    if d != cur:
        for (t, hs) in pend:
            hist.append((cur, t, hs)); tc[t].update(hs); tn[t] += len(hs); fc.update(hs); fn[0] += len(hs)
        pend = []; cur = d
        while hist and hist[0][0] < d - W:
            _, t, hs = hist.popleft(); tc[t].subtract(hs); tn[t] -= len(hs); fc.subtract(hs); fn[0] -= len(hs)
            tc[t] = +tc[t]
    ta, tb = team.get(m['sid'], (None, None))
    if not ta: continue
    if tn[ta] >= 25 and tn[tb] >= 25:
        F[(m['sid'], m['g'])] = (sur(tc[ta], tn[ta], m['a']) - sur(tc[tb], tn[tb], m['b']), sur(fc, fn[0], m['a']) - sur(fc, fn[0], m['b']))
        if m['g'] == 1: ENT[m['sid']] = ent(ta) - ent(tb)
    pend += [(ta, m['a']), (tb, m['b'])]
out = dict(n_map_feats=len(F), n_series_ent=len(ENT))
# (b) live
X = [x for x in S.X if (x['sid'][0], x['g']) in F]
for x in X: x['su'] = F[(x['sid'][0], x['g'])]
def roll(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
base, cb = roll(lambda x: x['z'] + [x['d']])
for k, Z in (('own_surprise', lambda x: x['z'] + [x['d'], x['su'][0]]), ('field_surprise', lambda x: x['z'] + [x['d'], x['su'][1]]),
             ('both', lambda x: x['z'] + [x['d'], x['su'][0], x['su'][1]])):
    P, c = roll(Z); out['live_' + k] = dict(coefs_full=c, **S.cmp(base, P))
out['live_n'] = len(base)
# (a) pre-series
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')) if r['sid'] in ENT]
lgt = lambda p: math.log(p / (1 - p))
Y = [dict(sid=(r['sid'], int(r['year'])), year=int(r['year']), y=int(r['y']), e=lgt(min(max(float(r['ensemble']), 1e-4), 1 - 1e-4)), h=ENT[r['sid']]) for r in R]
def roll2(Z):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in Y if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in Y if x['year'] == yr]
    return P
pa, pb = roll2(lambda x: [x['e']]), roll2(lambda x: [x['e'], x['h']])
out['pre_series_entropy'] = dict(**S.cmp(pa, pb), acc=[S.acc(pa), S.acc(pb)],
                                 coef=[round(float(v), 4) for v in fit(np.array([[x['e'], x['h']] for x in Y]), np.array([x['y'] for x in Y]))])
(HERE / 'out_draft_entropy.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
