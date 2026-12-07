"""Round 96 copy of round 58 sim_backtest.py with the round-93 name link (NL) and a wider sd grid. Round 58: does a frozen-rating tournament simulation give calibrated title chances?
For each M-series / MSC event from 2023 (M4..M7, MSC 2023-26): run the pooled international Elo (k32, regress 0.9,
k_off 16, the M8 model) walk-forward to the day before the event, freeze every team's rating at its first series of
the event, and
 (A) full-field view: rank of the eventual champion among all event teams, favourite hit rate;
 (B) knockout view: Monte Carlo title chance among the real knockout teams (random seeding; 8 teams -> double elim Bo5,
     Bo7 final as at M-series; otherwise single elim Bo5 with byes, Bo7 final), ratings x shrink s.
Scored by log score of the champion vs uniform 1/n and multi-class Brier. Shrink s fitted leave-future-out
(each event scored with s chosen on earlier events only; first event uses s=1)."""
import collections, copy, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from intl_name_link import NL  # round 96: name link
EVENTS = ['M4 World Championship', 'MSC/2023', 'M5 World Championship', 'MSC/2024', 'M6 World Championship',
          'MSC/2025', 'M7 World Championship', 'MSC/2026']
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
def series(pa, bo, rng):
    need = bo // 2 + 1; a = b = 0
    while a < need and b < need:
        if rng.random() < pa: a += 1
        else: b += 1
    return a == need
def sim(R0, teams, s, sims, seed, sd=0.):
    rng = random.Random(seed); c = collections.Counter(); R = dict(R0)
    pm = lambda x, y: 1 / (1 + 10 ** (s * (R[y] - R[x]) / 400))
    m = lambda x, y, bo=5: (x, y) if series(pm(x, y), bo, rng) else (y, x)
    for _ in range(sims):
        for t in teams: R[t] = R0[t] + rng.gauss(0, sd)
        q = list(teams); rng.shuffle(q)
        if len(q) == 8:
            ub1 = [m(q[i], q[i + 1]) for i in range(0, 8, 2)]
            ub2 = [m(ub1[0][0], ub1[1][0]), m(ub1[2][0], ub1[3][0])]
            lb1 = [m(ub1[0][1], ub1[1][1]), m(ub1[2][1], ub1[3][1])]
            lb2 = [m(lb1[0][0], ub2[1][1]), m(lb1[1][0], ub2[0][1])]
            ubf = m(ub2[0][0], ub2[1][0]); lb3 = m(lb2[0][0], lb2[1][0]); lbf = m(lb3[0], ubf[1])
            c[m(ubf[0], lbf[0], 7)[0]] += 1
        else:
            while len(q) & (len(q) - 1): q.append(None)
            while len(q) > 1:
                nq = []
                for i in range(0, len(q), 2):
                    x, y = q[i], q[i + 1]
                    if x is None or y is None: nq.append(x or y); continue
                    nq.append(m(x, y, 7 if len(q) == 2 else 5)[0])
                q = nq
            c[q[0]] += 1
    return {t: c[t] / sims for t in teams}
def main():
    ev = bt.load(); eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); i = 0; out = []
    for T in EVENTS:
        E = [e for e in ev if e['tournament'] == T]; start = E[0]['day']
        while ev[i]['day'] < start: eng.update(ev[i]); i += 1
        fr = copy.deepcopy(eng); R = {}
        for e in E:
            for j in (0, 1):
                if e['teams'][j] not in R: R[e['teams'][j]] = fr.team(e, j)
        fin = [e for e in E if e['bo'] == 7][-1]; champ = fin['teams'][0 if fin['s1'] > fin['s2'] else 1]
        ko = sorted({t for e in E if any(k in e['sid'] for k in KO) for t in e['teams']})
        rank = sorted(R, key=lambda t: -R[t]).index(champ) + 1
        rk_ko = sorted(ko, key=lambda t: -R[t]).index(champ) + 1 if champ in ko else None
        grid = {s: sim(R, ko, s, 4000, 1) for s in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5)}
        out.append(dict(event=T, start=start, n_all=len(R), n_ko=len(ko), champion=champ.split('|')[1], champ_rank_all=rank,
                        champ_rank_ko=rk_ko, fav_all=max(R, key=R.get).split('|')[1],
                        p_champ={s: g[champ] for s, g in grid.items()},
                        brier={s: sum((g[t] - (t == champ)) ** 2 for t in ko) for s, g in grid.items()},
                        p_fav_ko={s: max(g.values()) for s, g in grid.items()},
                        p_champ_sd={sd: sim(R, ko, 1.0, 4000, 1, sd)[champ] for sd in (0, 50, 75, 100, 125, 150, 175, 200, 250)}))
    S = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5); res = {}
    for s in S:
        res[s] = dict(log=sum(-math.log(max(o['p_champ'][s], 1e-4)) for o in out) / len(out),
                      brier=sum(o['brier'][s] for o in out) / len(out))
    uni = dict(log=sum(math.log(o['n_ko']) for o in out) / len(out), brier=sum(1 - 1 / o['n_ko'] for o in out) / len(out))
    # leave-future-out shrink
    lfo = []
    for k, o in enumerate(out):
        s = 1.0 if k == 0 else min(S, key=lambda s: sum(-math.log(max(p['p_champ'][s], 1e-4)) for p in out[:k]))
        lfo.append((o['event'], s, o['p_champ'][s]))
    sdres = {sd: sum(-math.log(max(o['p_champ_sd'][sd], 1e-4)) for o in out) / len(out) for sd in (0, 50, 75, 100, 125, 150, 175, 200, 250)}
    print('rating-noise sd log score', sdres)
    lfo_log = sum(-math.log(max(p, 1e-4)) for _, _, p in lfo) / len(lfo)
    summ = dict(noise_sd_log=sdres, events=out, by_shrink=res, uniform=uni, leave_future_out=lfo, lfo_log=lfo_log,
                fav_all_won=sum(o['champ_rank_all'] == 1 for o in out), champ_top3_all=sum(o['champ_rank_all'] <= 3 for o in out),
                mean_p_fav_ko_s1=sum(o['p_fav_ko'][1.0] for o in out) / len(out),
                fav_ko_won=sum(o['champ_rank_ko'] == 1 for o in out))
    (Path(__file__).parent / 'out_sim_backtest_nl.json').write_text(json.dumps(summ, indent=1, default=str))
    for o in out: print(o['event'], o['n_all'], o['n_ko'], o['champion'], 'rank all', o['champ_rank_all'], 'rank ko', o['champ_rank_ko'], 'fav', o['fav_all'], 'p@1', round(o['p_champ'][1.0], 3), 'pfav', round(o['p_fav_ko'][1.0], 3))
    print('by shrink', {s: {k: round(v, 3) for k, v in r.items()} for s, r in res.items()}); print('uniform', uni)
    print('lfo', lfo, round(lfo_log, 3)); print({k: summ[k] for k in ('fav_all_won', 'champ_top3_all', 'mean_p_fav_ko_s1', 'fav_ko_won')})
if __name__ == '__main__': main()
