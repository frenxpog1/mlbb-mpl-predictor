"""Round 119: ban phases. Maps with 5 bans per team; positions 1-3 = phase 1 (before picks), 4-5 = phase 2 (after the
first picks), per the video-data thread's order check. For each team's bans in a phase: target score = mean over banned
heroes of [log1p(opponent's decayed 365-day pick count of that hero) (comfort denial)] and [logit hero form] (meta
denial), strictly earlier days, core+extra maps, canon names. Terms (A-B) per phase on top of draft + stomp live model
(stomp_robust rows), rolling 2024-26 trained from 2023, series bootstrap."""
import csv, collections, json, math, datetime as dt
import numpy as np
from draft_features import State, Dec, lg, rd
from hero_alias import canon
import stomp_robust as S
from live_calibration import fit
from common import HERE
START = dt.date(2023, 1, 1).toordinal()
info = {}
for snap in (S.SNAP, S.EXTRA):
    ser = {s['series_id']: s for s in rd(snap / 'series.csv')}
    for m in rd(snap / 'maps.csv'):
        s = ser.get(m['series_id'])
        if not s: continue
        ba = [canon(h.strip().casefold()) for h in m['team1_bans'].split('|') if h.strip()]; bb = [canon(h.strip().casefold()) for h in m['team2_bans'].split('|') if h.strip()]
        info[(m['series_id'], int(m['game_number']))] = (s['team1_key'].casefold(), s['team2_key'].casefold(), ba, bb)
st = State(shrink=(40, 10, 3)); comfort = Dec(365); F = {}; cur = None; pend = []
for m in S.allc:
    d = m['day']
    if d != cur:
        for a, b, y, dd, ta, tb in pend:
            st.update(a, b, y, dd)
            for h in a: comfort.add((ta, h), dd, 1)
            for h in b: comfort.add((tb, h), dd, 1)
        pend = []; cur = d
    inf = info.get((m['sid'], m['g']))
    if not inf: continue
    ta, tb, ba, bb = inf
    if d >= START and len(ba) == 5 and len(bb) == 5:
        def sc(bans, opp):
            c = np.mean([math.log1p(comfort.get((opp, h), d)[1]) for h in bans]); f = np.mean([lg(st.hero_rate(h, d)[0]) for h in bans]); return c, f
        a1, a2, b1, b2 = sc(ba[:3], tb), sc(ba[3:], tb), sc(bb[:3], ta), sc(bb[3:], ta)
        F[(m['sid'], m['g'])] = dict(p1c=a1[0] - b1[0], p1f=a1[1] - b1[1], p2c=a2[0] - b2[0], p2f=a2[1] - b2[1])
    pend.append((m['a'], m['b'], m['y'], d, ta, tb))
X = [x for x in S.X if x['year'] >= 2023 and (x['sid'][0], x['g']) in F]
for x in X: x['bn'] = F[(x['sid'][0], x['g'])]
def roll(Z):
    P = []
    for yr in (2024, 2025, 2026):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return P, [round(float(v), 4) for v in fit(np.array([Z(x) for x in X]), np.array([x['y'] for x in X]))]
base, _ = roll(lambda x: x['z'] + [x['d']]); out = dict(n=len(X))
for k, ks in (('phase2_comfort', ['p2c']), ('phase2_form', ['p2f']), ('phase1_comfort', ['p1c']), ('phase1_form', ['p1f']), ('all4', ['p1c', 'p1f', 'p2c', 'p2f'])):
    P, c = roll(lambda x, ks=ks: x['z'] + [x['d']] + [x['bn'][q] for q in ks]); out[k] = dict(coef_tail=c[-len(ks):], **S.cmp(base, P))
out['mean_abs'] = {q: round(float(np.mean([abs(x['bn'][q]) for x in X])), 3) for q in ('p1c', 'p1f', 'p2c', 'p2f')}
(HERE / 'out_ban_phases.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
