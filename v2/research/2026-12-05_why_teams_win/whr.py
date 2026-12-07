"""Round 99: Whole-History Rating (Coulom 2008) per MPL season. Within a team-season, strength r(day) follows a Wiener
process (variance w2 per day, natural logit units); the season start has prior N(m0, v0) where m0 = the official
own-league Elo engine's start value for that team key (player carry, regressed; converted to logit units). Each match
day: MAP refit (Newton, dense, all past maps of the season) and predict that day's series from each team's latest-day
rating (map p -> series p). Tune (w2, v0) per league on 2019-21 (SG: 2021-22, no earlier rows), test 2022-26 vs out_rolling_predictions (elo,
ensemble), plus ensemble(WHR, EB-Kalman). Tournament bootstrap."""
import collections, csv, itertools, json, math, random, sys
import numpy as np
from pathlib import Path
H = Path(__file__).parent; sys.path.insert(0, str(H.parents[0] / '2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
C = math.log(10) / 400
def day_num(d): return (np.datetime64(d) - np.datetime64('2017-01-01')).astype(int)
def fit(teams, maps, prior, w2, v0, x0):
    """teams: list of (team, day) params in order; maps: list of (ia, ib, ya); prior: dict team->(m0); chain links."""
    n = len(teams); x = x0.copy()
    idx_by_team = collections.defaultdict(list)
    for i, (t, d) in enumerate(teams): idx_by_team[t].append(i)
    for _ in range(25):
        g = np.zeros(n); Hm = np.zeros((n, n))
        for t, ids in idx_by_team.items():
            i0 = ids[0]; g[i0] += (x[i0] - prior[t]) / v0; Hm[i0, i0] += 1 / v0
            for a, b in zip(ids, ids[1:]):
                dd = max(1, teams[b][1] - teams[a][1]); v = w2 * dd; diff = x[b] - x[a]
                g[b] += diff / v; g[a] -= diff / v; Hm[a, a] += 1 / v; Hm[b, b] += 1 / v; Hm[a, b] -= 1 / v; Hm[b, a] -= 1 / v
        if maps:
            M = np.array(maps); ia, ib, y = M[:, 0].astype(int), M[:, 1].astype(int), M[:, 2]
            p = 1 / (1 + np.exp(-(x[ia] - x[ib]))); r = p - y; w = p * (1 - p)
            np.add.at(g, ia, r); np.add.at(g, ib, -r)
            np.add.at(Hm, (ia, ia), w); np.add.at(Hm, (ib, ib), w); np.add.at(Hm, (ia, ib), -w); np.add.at(Hm, (ib, ia), -w)
        step = np.linalg.solve(Hm + 1e-9 * np.eye(n), g); x -= step
        if np.abs(step).max() < 1e-6: break
    return x
def run_league(ev, lg_, w2, v0):
    eng = bt.Engine(scope='league', league=lg_, **SET[lg_]); out = {}
    by_t = collections.defaultdict(list)
    for e in ev:
        if e['league'] == lg_ and e['kind'] == 'domestic': by_t[e['tournament']].append(e)
    seasons = {t: S for t, S in by_t.items()}
    # walk events in order: predictions need the Elo engine state (for priors) up to the season start only
    state = {}  # tournament -> dict(teams=[], idx={}, maps=[], prior={}, x=array)
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['league'] != lg_ or e['kind'] != 'domestic': continue
            T = e['tournament']; st = state.setdefault(T, dict(teams=[], idx={}, maps=[], prior={}, x=np.zeros(0), last={}))
            for i in (0, 1):
                t = e['teams'][i]
                if t not in st['prior']: st['prior'][t] = eng.team(e, i) * C
            if e['s1'] != e['s2'] and e['maps']:
                ra = st['x'][st['last'][e['teams'][0]]] if e['teams'][0] in st['last'] else st['prior'][e['teams'][0]]
                rb = st['x'][st['last'][e['teams'][1]]] if e['teams'][1] in st['last'] else st['prior'][e['teams'][1]]
                out[e['sid']] = bt.series_p(1 / (1 + math.exp(-(ra - rb))), max(e['bo'], 1))
        touched = set()
        for e in g:
            eng.update(e)
            if e['league'] != lg_ or e['kind'] != 'domestic' or not e['maps']: continue
            T = e['tournament']; st = state[T]; dn = int(day_num(e['day'])); ii = []
            for t in e['teams']:
                if (t, dn) not in st['idx']:
                    st['idx'][(t, dn)] = len(st['teams']); st['teams'].append((t, dn)); st['x'] = np.append(st['x'], st['x'][st['last'][t]] if t in st['last'] else st['prior'][t])
                st['last'][t] = st['idx'][(t, dn)]; ii.append(st['idx'][(t, dn)])
            for w in e['maps']: st['maps'].append((ii[0], ii[1], 1. if w == 1 else 0.))
            touched.add(T)
        for T in touched:
            st = state[T]
            # teams list must be ordered by day within each team: it is, since appended chronologically
            st['x'] = fit(st['teams'], st['maps'], st['prior'], w2, v0, st['x'])
    return out
def main():
    ev = bt.load(); R = {r['sid']: r for r in csv.DictReader(open(H / 'out_rolling_predictions.csv', encoding='utf-8'))}
    W2 = (0.0005, 0.002, 0.008); V0 = (0.1, 0.3, 1.0); res = {}; chosen = {}; preds = {}
    L = lambda p, y: -math.log(min(max(p if y else 1 - p, 1e-9), 1))
    for lg_ in SET:
        best = None
        for w2 in W2:
            for v0 in V0:
                P = run_league(ev, lg_, w2, v0); tr = [L(P[s], int(r['y'])) for s, r in R.items() if s in P and r['league'] == lg_ and r['year'] < '2022']
                if not tr: tr = [L(P[s], int(r['y'])) for s, r in R.items() if s in P and r['league'] == lg_ and r['year'] < '2023']
                sc = sum(tr) / len(tr); res[f'{lg_}|{w2}|{v0}'] = round(sc, 5)
                if best is None or sc < best[0]: best = (sc, w2, v0, P)
                print(lg_, w2, v0, round(sc, 5), flush=True)
        chosen[lg_] = (best[1], best[2]); preds.update(best[3])
    lgt = lambda p: math.log(p / (1 - p))
    rows = []
    for s, r in R.items():
        if s not in preds or r['year'] < '2022': continue
        y = int(r['y']); pw = min(max(preds[s], 1e-6), 1 - 1e-6); eb = min(max(float(r['eb_kalman']), 1e-6), 1 - 1e-6)
        ens2 = 1 / (1 + math.exp(-(lgt(pw) + lgt(eb)) / 2))
        rows.append(dict(t=r['tournament'], y=y, elo=L(float(r['elo']), y), ens=L(float(r['ensemble']), y), whr=L(pw, y), whr_eb=L(ens2, y),
                         acc=dict(elo=(float(r['elo']) > .5) == y, ens=(float(r['ensemble']) > .5) == y, whr=(pw > .5) == y, whr_eb=(ens2 > .5) == y)))
    by = collections.defaultdict(list)
    for i, r in enumerate(rows): by[r['t']].append(i)
    T = sorted(by); rnd = random.Random(99); boots = [[j for t in (rnd.choice(T) for _ in T) for j in by[t]] for _ in range(2000)]
    def cmp(a, b):
        d = [r[a] - r[b] for r in rows]; bs = sorted(sum(d[j] for j in ii) / len(ii) for ii in boots)
        return dict(d=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
    out = dict(chosen=chosen, tune=res, n=len(rows), ll={k: round(sum(r[k] for r in rows) / len(rows), 5) for k in ('elo', 'ens', 'whr', 'whr_eb')},
               acc={k: round(sum(r['acc'][k] for r in rows) / len(rows), 4) for k in ('elo', 'ens', 'whr', 'whr_eb')},
               whr_vs_elo=cmp('whr', 'elo'), whr_eb_vs_ens=cmp('whr_eb', 'ens'))
    (H / 'out_whr.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'tune'}, indent=1))
if __name__ == '__main__': main()
