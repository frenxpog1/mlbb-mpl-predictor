"""Pre-season standings odds for an MPL regular season (round 207, 2026-12-07). Built on round 150's standings_sim.py.

  python3 picks/s19_preseason.py --season "MPL/Philippines/Season 19" [--qualify 6] [--sims 20000] [--out file.csv]
  python3 picks/s19_preseason.py --season "MPL/Philippines/Season 18" --dry-run     # backtest: rate from data before
                                                                                     # S18, compare with what happened
Ratings: own-league Elo (backtest.Engine, scope league, k 32, regress 0.7) as of the season's first series; new teams
get a rating from their players' carried ratings (>= 3 known players), else 0. The season's own schedule from the
snapshot is simulated (unplayed or all series); if the snapshot has teams but fewer than 2 series per team, a double
round robin of Bo3s is used. Output per team: expected series wins, expected rank, chance of finishing top 1 and of
making the top --qualify. Round 150 backtest: pre-season Spearman ~0.43 on average (PH 0.60) - treat as a rough guide.
Round 220: each simulation also draws a team rating error (normal, sd --sd Elo points, default from --calibrate) so the
output carries 80% intervals for series wins and final rank (wins_lo/wins_hi, rank_lo/rank_hi = 10th/90th pct).
  python3 picks/s19_preseason.py --calibrate    # coverage of the 80% bands on past seasons for a grid of sd
"""
import argparse, collections, csv, itertools, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))
from common import events  # noqa: E402
import backtest as bt  # noqa: E402


SD_DEFAULT = 140.0   # round 220 --calibrate: 80% wins-band coverage 0.71 at sd 100, 0.82 at 150 (tune seasons)
CAL_TUNE = [f'MPL/{c}/Season {n}' for c in ('Philippines', 'Indonesia', 'Malaysia') for n in (15, 16, 17)] + [f'MPL/Singapore/Season {n}' for n in (9, 10, 11)]
CAL_TEST = ['MPL/Philippines/Season 18', 'MPL/Indonesia/Season 18', 'MPL/Malaysia/Season 18', 'MPL/Singapore/Season 12']


def simulate(ev, season, sims, sd, rng):
    GI = {e['sid']: i for i, e in enumerate(ev)}
    E = [e for e in ev if e['tournament'] == season]
    if not E: return None
    reg = [e for e in E if not e['sid'].split('-')[1].endswith('PL')]
    L = E[0]['league']; first = min(GI[e['sid']] for e in reg)
    eng = bt.Engine(scope='league', league=L, k=32, regress=0.7)
    for e in ev[:first]: eng.update(e)
    rating = {}
    for e in sorted(reg, key=lambda e: GI[e['sid']]):
        for i in (0, 1):
            if e['teams'][i] not in rating: rating[e['teams'][i]] = eng.team(e, i)
    teams = sorted(rating); idx = {t: i for i, t in enumerate(teams)}
    cnt = collections.Counter(t for e in reg for t in e['teams'])
    sched = [(e['teams'][0], e['teams'][1], max(e['bo'], 1)) for e in reg] if min(cnt.values()) >= 2 else \
        [(x, y, 3) for x, y in itertools.permutations(teams, 2)]
    S = sims; W = np.zeros((S, len(teams))); M = np.zeros((S, len(teams)))
    noise = rng.normal(0, sd, (S, len(teams))) if sd > 0 else np.zeros((S, len(teams)))
    for x, y, bo in sched:
        diff = rating[x] - rating[y] + noise[:, idx[x]] - noise[:, idx[y]]
        p = np.array([bt.expect(d, 0.) for d in diff]) if sd > 0 else bt.expect(rating[x], rating[y]); need = bo // 2 + 1; sa = np.zeros(S); sb = np.zeros(S)
        for _ in range(2 * need - 1):
            live = (sa < need) & (sb < need); r = rng.random(S) < p; sa += live & r; sb += live & ~r
        wa = sa >= need; W[:, idx[x]] += wa; W[:, idx[y]] += ~wa; M[:, idx[x]] += sa - sb; M[:, idx[y]] += sb - sa
    key = W * 100 + M + rng.random(W.shape) * 1e-3; ranks = (-key).argsort(axis=1).argsort(axis=1) + 1
    return dict(E=E, reg=reg, rating=rating, teams=teams, idx=idx, sched=sched, W=W, M=M, ranks=ranks)


def actual(reg):
    act = collections.Counter(); md = collections.Counter()
    for e in reg:
        if e['s1'] == e['s2']: continue
        act[e['teams'][0] if e['s1'] > e['s2'] else e['teams'][1]] += 1; md[e['teams'][0]] += e['s1'] - e['s2']; md[e['teams'][1]] += e['s2'] - e['s1']
    return act, md


def coverage(ev, seasons, sd, sims=4000):
    inw = inr = n = 0
    for sname in seasons:
        R = simulate(ev, sname, sims, sd, np.random.default_rng(220))
        if R is None: continue
        act, md = actual(R['reg']); teams = R['teams']
        aw = [act[t] * 100 + md[t] for t in teams]; arank = np.argsort(np.argsort(-np.array(aw))) + 1
        for j, t in enumerate(teams):
            i = R['idx'][t]; w = R['W'][:, i]; r = R['ranks'][:, i]
            inw += np.quantile(w, .1) <= act[t] <= np.quantile(w, .9); inr += np.quantile(r, .1) <= arank[j] <= np.quantile(r, .9); n += 1
    return n, inw / n, inr / n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--season'); ap.add_argument('--qualify', type=int, default=6)
    ap.add_argument('--sims', type=int, default=20000); ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--out')
    ap.add_argument('--sd', type=float, default=None, help='team rating error sd in Elo points (default: calibrated)')
    ap.add_argument('--calibrate', action='store_true')
    a = ap.parse_args(); rng = np.random.default_rng(207); ev = events()
    if a.calibrate:
        print('80% band coverage (wins, rank): tune = PH/ID/MY S15-17 + SG S9-11; test = S18 (SG S12)')
        for sd in (0, 50, 100, 150, 200, 250, 300):
            nt, cw, cr = coverage(ev, CAL_TUNE, sd); ns, sw, sr = coverage(ev, CAL_TEST, sd)
            print(f'  sd {sd:3d}: tune n {nt} wins {cw:.2f} rank {cr:.2f} | test n {ns} wins {sw:.2f} rank {sr:.2f}')
        return
    if not a.season: sys.exit('--season is required (or use --calibrate)')
    sd = SD_DEFAULT if a.sd is None else a.sd
    R = simulate(ev, a.season, a.sims, sd, rng)
    if R is None: sys.exit(f'{a.season} not in this snapshot yet (needs its Liquipedia page with teams); try a newer snapshot')
    reg, rating, teams, idx, sched, W, ranks, S = R['reg'], R['rating'], R['teams'], R['idx'], R['sched'], R['W'], R['ranks'], a.sims
    q = lambda v, x: round(float(np.quantile(v, x)), 1)
    rows = sorted(({'team': t.split('|')[-1], 'rating': round(rating[t], 1), 'exp_wins': round(float(W[:, i].mean()), 2),
                    'wins_lo': q(W[:, i], .1), 'wins_hi': q(W[:, i], .9),
                    'exp_rank': round(float(ranks[:, i].mean()), 2), 'rank_lo': q(ranks[:, i], .1), 'rank_hi': q(ranks[:, i], .9),
                    'p_first': round(float((ranks[:, i] == 1).mean()), 3),
                    f'p_top{a.qualify}': round(float((ranks[:, i] <= a.qualify).mean()), 3)} for t, i in idx.items()), key=lambda r: r['exp_rank'])
    print(f'{a.season}: {len(teams)} teams, {len(sched)} series simulated {S}x, rating sd {sd:g}' + (' (double round robin)' if len(sched) != len(reg) else ''))
    for r in rows: print(r)
    if a.out:
        with open(a.out, 'w', newline='') as f: w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    if a.dry_run:
        act, md = actual(reg)
        ew = [W[:, idx[t]].mean() for t in teams]; aw = [act[t] * 100 + md[t] for t in teams]
        rk = lambda v: np.argsort(np.argsort(-np.array(v))).astype(float)
        sp = float(np.corrcoef(rk(ew), rk(aw))[0, 1]); arank = dict(zip(teams, rk(aw) + 1))
        print(f'DRY RUN vs actual: Spearman {sp:.2f}; mean rank error {np.mean([abs(ranks[:, idx[t]].mean() - arank[t]) for t in teams]):.2f}')
        for t in teams: print(f"  {t.split('|')[-1]:<28} predicted rank {ranks[:, idx[t]].mean():4.1f}  actual {int(arank[t])}")


if __name__ == '__main__':
    main()
