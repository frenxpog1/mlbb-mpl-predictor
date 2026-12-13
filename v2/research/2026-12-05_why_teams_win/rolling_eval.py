"""Round 3: rolling-origin backtest over every year and league (2026-12-05).

For each test year Y (2019..2026) and league, settings are chosen by log loss on the two previous years only
(Y-2, Y-1), then frozen for Y. The empirical-Bayes prior is refitted using only teams whose seasons started before Y.
Every series is predicted walk-forward by day. Pooled over years and leagues this gives ~3,000 test series instead of
~500, so smaller real gains become visible.
Candidates vs own-league Elo: Kalman (round 1), EB-Kalman (round 2), Ensemble (mean logit of Elo and EB-Kalman),
EB-Kalman+calibration (logit slope fitted on the two tuning years). Holm over the 4 candidates; bootstrap resamples
whole tournaments (series in a season are not independent).
"""
import collections, json, math, random
import numpy as np
from common import HERE, LEAGUES, events, ll, END_YEAR, DEV_LAST_YEAR
import backtest as bt
from kalman_ml import Kalman, GRID as KGRID
from season_start import rows_with_end, EBKalman

YEARS = [str(y) for y in range(2019, END_YEAR + 1)]  # R476: was range(2019, 2027)
EGRID = [dict(k=k, regress=g) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9)]
EBGRID = [dict(scale=s, q=q) for s in (0.5, 1, 1.5, 2) for q in (0, 0.001, 0.003)]


def fit_prior_before(rows, year):
    tr = [r for r in rows.values() if r['start'][:4] < year and r['start'][:4] >= '2016']
    X = np.array([[r['core'], r['mover'], r['imp'], 1.] for r in tr]); Y = np.array([r['y'] for r in tr])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b; hi = np.array([r['known'] >= .6 for r in tr])
    return b, float(np.var(res[hi])), float(np.var(res[~hi]))


def runs(ev, make, grid, want):
    """config index -> {sid: row}"""
    return [{r['sid']: r for r in bt.run(ev, make(c), want)} for c in grid]


def pick(rowsets, lg, year):
    tune = [str(int(year) - 2), str(int(year) - 1)]
    best = None
    for i, rs in enumerate(rowsets):
        t = [r for r in rs.values() if r['league'] == lg and r['day'][:4] in tune]
        if not t: continue
        s = sum(ll(r['p'], r['y']) for r in t) / len(t)
        if best is None or s < best[0]: best = (s, i)
    return None if best is None else best[1]


def main():
    ev = events(); want = lambda e: e['league'] in LEAGUES
    tour = {e['sid']: e['tournament'] for e in ev}
    phase = {}
    by_t = collections.defaultdict(list)
    for e in ev: by_t[e['tournament']].append(e['sid'])
    for t, ss in by_t.items():
        for i, s in enumerate(ss): phase[s] = ('early', 'mid', 'late')[min(2, 3 * i // len(ss))]
    elo = {lg: runs(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), EGRID, lambda e, lg=lg: e['league'] == lg) for lg in LEAGUES}
    kal = runs(ev, lambda c: Kalman(**c), KGRID, want)
    prow = rows_with_end(ev)
    out_rows = collections.defaultdict(dict)  # model -> sid -> row
    for year in YEARS:
        b, vh, vl = fit_prior_before(prow, year)
        eb = runs(ev, lambda c: EBKalman(prow, b, vh, vl, **c), EBGRID, want)
        for lg in LEAGUES:
            ie, ik, ib = pick(elo[lg], lg, year), pick(kal, lg, year), pick(eb, lg, year)
            if None in (ie, ik, ib):
                continue
            tune = [str(int(year) - 2), str(int(year) - 1)]
            # calibration slope for EB on tuning years (1-D logistic fit by Newton)
            T = [r for r in eb[ib].values() if r['league'] == lg and r['day'][:4] in tune]
            a = 1.
            for _ in range(25):
                z = [math.log(r['p'] / (1 - r['p'])) for r in T]; q = [1 / (1 + math.exp(-a * x)) for x in z]
                g = sum(x * (r['y'] - qq) for x, r, qq in zip(z, T, q)); h = sum(x * x * qq * (1 - qq) for x, qq in zip(z, q))
                a += g / max(h, 1e-9)
            for sid, r in eb[ib].items():
                if r['league'] != lg or r['day'][:4] != year: continue
                e_, k_ = elo[lg][ie][sid], kal[ik][sid]
                lgt = lambda p: math.log(p / (1 - p))
                ens = 1 / (1 + math.exp(-(lgt(e_['p']) + lgt(r['p'])) / 2))
                cal = 1 / (1 + math.exp(-a * lgt(r['p'])))
                for name, p in (('elo', e_['p']), ('kalman', k_['p']), ('eb_kalman', r['p']), ('ensemble', ens), ('eb_calibrated', cal)):
                    out_rows[name][sid] = dict(p=p, y=r['y'], league=lg, year=year, phase=phase[sid], t=tour[sid])
        print('year done', year, flush=True)
    sids = sorted(out_rows['elo'])
    def summ(name, sel):
        R = [out_rows[name][s] for s in sids if sel(out_rows['elo'][s])]
        return dict(n=len(R), acc=round(sum((r['p'] > .5) == r['y'] for r in R) / len(R), 4),
                    ll=round(sum(ll(r['p'], r['y']) for r in R) / len(R), 4)) if R else None
    models = ['elo', 'kalman', 'eb_kalman', 'ensemble', 'eb_calibrated']
    dev = lambda r: int(r['year']) <= DEV_LAST_YEAR  # R476: headline numbers = development years only
    res = dict(overall={m: summ(m, dev) for m in models},
               prospective={m: summ(m, lambda r: not dev(r)) for m in models},
               by_league={lg: {m: summ(m, lambda r, lg=lg: r['league'] == lg and dev(r)) for m in models} for lg in LEAGUES},
               by_phase={ph: {m: summ(m, lambda r, ph=ph: r['phase'] == ph and dev(r)) for m in models} for ph in ('early', 'mid', 'late')},
               by_year={y: {m: summ(m, lambda r, y=y: r['year'] == y) for m in models} for y in YEARS})
    # tournament-block bootstrap vs elo
    tours = sorted({out_rows['elo'][s]['t'] for s in sids}); bys = collections.defaultdict(list)
    for s in sids: bys[out_rows['elo'][s]['t']].append(s)
    rng = random.Random(20261205); tests = {}
    for m in models[1:]:
        d = {t: [ll(out_rows[m][s]['p'], out_rows[m][s]['y']) - ll(out_rows['elo'][s]['p'], out_rows['elo'][s]['y']) for s in bys[t]] for t in tours}
        acc = {t: [((out_rows[m][s]['p'] > .5) == out_rows[m][s]['y']) - ((out_rows['elo'][s]['p'] > .5) == out_rows['elo'][s]['y']) for s in bys[t]] for t in tours}
        bs = []
        for _ in range(2000):
            pick_t = [rng.choice(tours) for _ in tours]
            num = sum(sum(d[t]) for t in pick_t); den = sum(len(d[t]) for t in pick_t); bs.append(num / den)
        bs.sort(); mean = sum(sum(v) for v in d.values()) / len(sids)
        p = 2 * min(sum(x >= 0 for x in bs), sum(x <= 0 for x in bs)) / len(bs)
        tests[m] = dict(d_ll=round(mean, 4), ci95=[round(bs[49], 4), round(bs[1949], 4)], p=round(p, 4),
                        d_acc_pts=round(100 * sum(sum(v) for v in acc.values()) / len(sids), 2))
    order = sorted(tests, key=lambda m: tests[m]['p']); run_max = 0
    for i, m in enumerate(order):
        run_max = max(run_max, min(1, (len(order) - i) * tests[m]['p'])); tests[m]['p_holm'] = round(run_max, 4)
    res['vs_elo'] = tests
    (HERE / 'out_rolling_eval.json').write_text(json.dumps(res, indent=1))
    # keep per-series predictions for later rounds
    with open(HERE / 'out_rolling_predictions.csv', 'w') as f:
        f.write('sid,league,year,phase,tournament,y,' + ','.join(models) + '\n')
        for s in sids:
            r = out_rows['elo'][s]
            f.write(f"{s},{r['league']},{r['year']},{r['phase']},\"{r['t']}\",{r['y']}," + ','.join(f"{out_rows[m][s]['p']:.5f}" for m in models) + '\n')
    print(json.dumps({k: res[k] for k in ('overall', 'vs_elo', 'by_league', 'by_phase')}, indent=1))


if __name__ == '__main__':
    main()
