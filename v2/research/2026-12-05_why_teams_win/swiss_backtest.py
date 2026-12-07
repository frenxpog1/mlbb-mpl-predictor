"""Round 242: are picks/m8_sim.py's Swiss-stage qualification odds calibrated? Past Swiss stages: M6 and M7 (16 teams,
5 rounds, Bo1, Bo3 when a team can advance or be eliminated, 3 wins advance / 3 losses out - same rules as m8_sim).
Ratings: pooled international Elo (k32, regress 0.9, k_off 16; the M8 model) walk-forward to the stage's first day and
frozen (as sim_backtest.py, R58). Monte Carlo with per-tournament rating noise sd 0/75/150/250. Scored per team
(advance yes/no): Brier and log loss vs naive 0.5 (8 of 16 advance)."""
import collections, copy, csv, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from intl_name_link import NL, contains  # noqa: E402
import re
HERE = Path(__file__).resolve().parent
SNAP = V / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
STAGE = {s['series_id']: s['stage'] for s in csv.DictReader(open(SNAP / 'series.csv', encoding='utf-8'))}
def series(pa, bo, rng):
    need = bo // 2 + 1; a = b = 0
    while a < need and b < need:
        if rng.random() < pa: a += 1
        else: b += 1
    return a == need
def swiss(R0, teams, sd, sims, seed=1):
    rng = random.Random(seed); adv = collections.Counter()
    for _ in range(sims):
        R = {t: R0[t] + rng.gauss(0, sd) for t in teams}; pm = lambda x, y: 1 / (1 + 10 ** ((R[y] - R[x]) / 400))
        rec = {t: [0, 0] for t in teams}
        while any(r[0] < 3 and r[1] < 3 for r in rec.values()):
            groups = collections.defaultdict(list)
            for t, r in rec.items():
                if r[0] < 3 and r[1] < 3: groups[tuple(r)].append(t)
            for k, g in groups.items():
                rng.shuffle(g)
                for i in range(0, len(g) - 1, 2):
                    x, y = g[i], g[i + 1]; bo = 3 if 2 in k else 1
                    wx = series(pm(x, y), bo, rng); rec[x][0 if wx else 1] += 1; rec[y][1 if wx else 0] += 1
                if len(g) % 2: rec[g[-1]][0] += 1
        for t, r in rec.items(): adv[t] += r[0] >= 3
    return {t: adv[t] / sims for t in teams}
ev = bt.load(); eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); i = 0; out = []
for T in ('M6 World Championship', 'M7 World Championship'):
    E = [e for e in ev if e['tournament'] == T and STAGE.get(e['sid']) == 'Swiss Stage']
    if not E: continue
    start = E[0]['day']
    while ev[i]['day'] < start: eng.update(ev[i]); i += 1
    # one team can appear under two keys inside an event (e.g. 'rrq' / 'rrq hoshi', 'srg.og' / 'selangor red giants',
    # 'dfyg' / 'dianfengyaoguai'): merge by shared roster players, name containment or acronym (round 242 fix)
    PL = collections.defaultdict(set)
    for e in E:
        for j in (0, 1): PL[e['teams'][j]] |= {p for p in e['players'][j] if p}
    keys = sorted(PL, key=lambda k: -len(PL[k])); canon = {}
    acr = lambda x: ''.join(w[0] for w in re.findall(r'[a-z0-9]+', x.split('|')[-1]))
    nm = lambda x: re.sub(r'[^a-z0-9]', '', x.split('|')[-1])
    for k in keys:
        for c in set(canon.values()):
            by_players = len(PL[k] & PL[c]) >= 3
            by_name = not PL[k] and (contains(k.split('|')[-1], c.split('|')[-1]) or nm(k) == acr(c) or nm(c) == acr(k))
            if by_players or by_name:
                canon[k] = c; break
        else: canon[k] = k
    fr = copy.deepcopy(eng); R = {}
    for e in E:
        for j in (0, 1):
            c = canon[e['teams'][j]]
            if c not in R: R[c] = fr.team(e, j)
            else: R[c] = max(R[c], fr.team(e, j)) if R[c] == 0 else R[c]
    wins = collections.Counter()
    for e in E: wins[canon[e['teams'][0 if e['s1'] > e['s2'] else 1]]] += 1
    merged = sorted((k.split('|')[-1], c.split('|')[-1]) for k, c in canon.items() if k != c)
    advanced = {t: int(wins[t] >= 3) for t in R}
    P = {sd: swiss(R, list(R), sd, 20000) for sd in (0, 75, 150, 250)}
    out.append(dict(event=T, merged=merged, n_teams=len(R), n_series=len(E), advanced=sum(advanced.values()),
                    teams=[dict(team=t.split('|')[-1], rating=round(R[t]), adv=advanced[t], **{f'p_sd{sd}': round(P[sd][t], 3) for sd in P}) for t in sorted(R, key=lambda t: -R[t])]))
rows = [t for o in out for t in o['teams']]
def score(key):
    br = sum((r[key] - r['adv']) ** 2 for r in rows) / len(rows)
    ll = -sum(math.log(min(max(r[key] if r['adv'] else 1 - r[key], 1e-4), 1)) for r in rows) / len(rows)
    return dict(brier=round(br, 4), logloss=round(ll, 4))
res = dict(events=[dict(event=o['event'], merged=o['merged'], n_teams=o['n_teams'], n_series=o['n_series'], advanced=o['advanced']) for o in out],
           naive=dict(brier=0.25, logloss=round(math.log(2), 4)), **{f'sd{sd}': score(f'p_sd{sd}') for sd in (0, 75, 150, 250)},
           calibration_sd150=[dict(bin=b, n=len(x), pred=round(sum(r['p_sd150'] for r in x) / len(x), 3), adv=round(sum(r['adv'] for r in x) / len(x), 3))
                              for b, x in (('<35%', [r for r in rows if r['p_sd150'] < .35]), ('35-65%', [r for r in rows if .35 <= r['p_sd150'] <= .65]), ('>65%', [r for r in rows if r['p_sd150'] > .65])) if x],
           detail=out, note='32 team outcomes from two events: very low power; descriptive check of the M8 Swiss model.')
(HERE / 'out_swiss_backtest.json').write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != 'detail'}, indent=1))
