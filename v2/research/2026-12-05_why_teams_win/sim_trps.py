"""Round 263: tournament rank probability score (TRPS, lit dive 10) for the knockout simulator of R58 (sim_backtest.py)
on M4-M7 and MSC 2023-26. Same frozen pooled-Elo ratings and knockout teams as R58; the simulator now records each
team's placement bucket: 8-team double elimination -> 1, 2, 3, 4, 5-6, 7-8 (losers of LB round 2 and 1); single
elimination -> 1, 2, 3-4, 5-8, ... Actual buckets: ordered by each team's last knockout series in the data with the
same bucket sizes (champion = winner of the last Bo7). TRPS = mean over teams of mean over bucket cut-points of
(cumulative predicted - cumulative actual)^2; lower is better; flat = uniform over placements. Rating noise sd
0/75/150/250 (M8 default 150). Report only (2026-12-07). Note: random seeding, as in R58."""
import collections, copy, json, math, random, sys
from pathlib import Path
H = Path('.').resolve(); sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / '2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
ns = {'__file__': str(H / 'sim_backtest.py'), '__name__': 'x'}; exec(open(H / 'sim_backtest.py').read(), ns)
EVENTS, KO, series = ns['EVENTS'], ns['KO'], ns['series']
def sizes(n):
    if n == 8: return [1, 1, 1, 1, 2, 2]
    s, k = [1, 1], 2
    while sum(s) < n: s.append(min(k, n - sum(s))); k *= 2
    return s
def sim(R0, teams, sims, sd, seed=1):
    rng = random.Random(seed); cnt = {t: collections.Counter() for t in teams}; R = dict(R0)
    pm = lambda x, y: 1 / (1 + 10 ** ((R[y] - R[x]) / 400))
    m = lambda x, y, bo=5: (x, y) if series(pm(x, y), bo, rng) else (y, x)
    for _ in range(sims):
        for t in teams: R[t] = R0[t] + rng.gauss(0, sd)
        q = list(teams); rng.shuffle(q); place = {}
        if len(q) == 8:
            ub1 = [m(q[i], q[i + 1]) for i in range(0, 8, 2)]
            ub2 = [m(ub1[0][0], ub1[1][0]), m(ub1[2][0], ub1[3][0])]
            lb1 = [m(ub1[0][1], ub1[1][1]), m(ub1[2][1], ub1[3][1])]
            for w, l in lb1: place[l] = 5
            lb2 = [m(lb1[0][0], ub2[1][1]), m(lb1[1][0], ub2[0][1])]
            for w, l in lb2: place[l] = 4
            ubf = m(ub2[0][0], ub2[1][0]); lb3 = m(lb2[0][0], lb2[1][0]); place[lb3[1]] = 3
            lbf = m(lb3[0], ubf[1]); place[lbf[1]] = 2
            f = m(ubf[0], lbf[0], 7); place[f[1]] = 1; place[f[0]] = 0
        else:
            nb = len(sizes(len(q))); rnd = 0
            while len(q) & (len(q) - 1): q.append(None)
            while len(q) > 1:
                nq = []
                for i in range(0, len(q), 2):
                    x, y = q[i], q[i + 1]
                    if x is None or y is None: nq.append(x or y); continue
                    w, l = m(x, y, 7 if len(q) == 2 else 5); nq.append(w); place[l] = nb - 1 - rnd
                q = nq; rnd += 1
            place[q[0]] = 0
        for t in teams: cnt[t][place[t]] += 1
    nb = len(sizes(len(teams)))
    return {t: [cnt[t][b] / sims for b in range(nb)] for t in teams}
def trps(P, act, nb):
    tot = 0.
    for t, dist in P.items():
        cp = ca = 0.; s = 0.
        for b in range(nb - 1):
            cp += dist[b]; ca += act[t] == b; s += (cp - ca) ** 2
        tot += s / (nb - 1)
    return tot / len(P)
ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); i = 0; res = []
for T in EVENTS:
    E = [e for e in ev if e['tournament'] == T]; start = E[0]['day']
    while ev[i]['day'] < start: eng.update(ev[i]); i += 1
    fr = copy.deepcopy(eng); R = {}
    for e in E:
        for j in (0, 1):
            if e['teams'][j] not in R: R[e['teams'][j]] = fr.team(e, j)
    KOE = [e for e in E if any(k in e['sid'] for k in KO)]
    ko = sorted({t for e in KOE for t in e['teams']}); n = len(ko); sz = sizes(n); nb = len(sz)
    last = {t: max(j for j, e in enumerate(KOE) if t in e['teams']) for t in ko}
    fin = [e for e in E if e['bo'] == 7][-1]; champ = fin['teams'][0 if fin['s1'] > fin['s2'] else 1]
    order = sorted(ko, key=lambda t: (-(t == champ), -last[t]))
    act, k = {}, 0
    for b, s in enumerate(sz):
        for t in order[k:k + s]: act[t] = b
        k += s
    flat = {t: [s / n for s in sz] for t in ko}
    row = dict(event=T, n_ko=n, flat=round(trps(flat, act, nb), 4))
    for sd in (0, 75, 150, 250): row[f'sd{sd}'] = round(trps(sim(R, ko, 4000, sd), act, nb), 4)
    res.append(row); print(row)
avg = {k: round(sum(r[k] for r in res) / len(res), 4) for k in ('flat', 'sd0', 'sd75', 'sd150', 'sd250')}
out = dict(events=res, mean=avg, best=min(('sd0', 'sd75', 'sd150', 'sd250'), key=lambda k: avg[k]))
(H / 'out_sim_trps.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out['mean']), out['best'])
