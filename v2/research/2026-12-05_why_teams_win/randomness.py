"""How random is each league, and in what way? (2026-12-05)

1. Skill share: of the spread in map win rates within a season, how much is real strength vs coin-flip noise
   (classical test theory / luck-vs-skill split). Reported per league and year.
2. Within-season drift: correlate first-half and second-half map win shares of the same team-season. Under fixed
   strength the halves correlate as much as their reliability allows; the shortfall measures how much strength
   changes inside a season (regime shifts: patches, roster swaps, form).
3. Are maps inside a series independent coin flips at the pre-series strength? Excess of 'same winner in maps 1
   and 2' over the independent prediction gives an intra-series correlation rho (day form + rating error).
"""
import collections, json, math, random
from common import HERE, LEAGUES, events, walk_map_probs


def team_season_maps(ev, league):
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in ev:
        if e['league'] != league or e['kind'] != 'domestic':
            continue
        for w in e['maps']:
            for i in (0, 1):
                per[e['tournament']][e['teams'][i]].append((e['day'], int(w == i + 1)))
    return per


def var_split(v):
    """v: list of (win share, n). Returns observed var, binomial noise, true var."""
    mu = sum(p for p, _ in v) / len(v)
    obs = sum((p - mu) ** 2 for p, _ in v) / (len(v) - 1)
    noise = sum(mu * (1 - mu) / n for _, n in v) / len(v)
    return obs, noise, obs - noise


def skill_and_drift(ev, league):
    per = team_season_maps(ev, league)
    by_year = collections.defaultdict(list); halves = []
    for t, teams in per.items():
        v = [(sum(x for _, x in m) / len(m), len(m)) for m in teams.values() if len(m) >= 10]
        if len(v) < 6:
            continue
        year = min(d for m in teams.values() for d, _ in m)[:4]
        obs, noise, true = var_split(v)
        by_year[year].append(dict(t=t, obs=obs, noise=noise, true=true, teams=len(v)))
        for m in teams.values():
            if len(m) < 16:
                continue
            m = sorted(m); h = len(m) // 2
            a, b = m[:h], m[h:]
            halves.append((t, sum(x for _, x in a) / len(a), len(a), sum(x for _, x in b) / len(b), len(b)))
    # within-season persistence: cov(half1, half2) estimates var of the persistent part; each half's true var from
    # var - noise. persistence = cov / sqrt(true1*true2); 1 = strength fixed all season, <1 = drift.
    by_t = collections.defaultdict(list)
    for row in halves:
        by_t[row[0]].append(row[1:])
    covs, t1s, t2s = [], [], []
    for t, rows in by_t.items():
        if len(rows) < 6:
            continue
        a = [r[0] for r in rows]; b = [r[2] for r in rows]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (len(a) - 1)
        oa, na, ta = var_split([(r[0], r[1]) for r in rows]); ob, nb, tb = var_split([(r[2], r[3]) for r in rows])
        covs.append(cov); t1s.append(ta); t2s.append(tb)
    persistence = (sum(covs) / len(covs)) / math.sqrt(max(1e-9, sum(t1s) / len(t1s) * sum(t2s) / len(t2s))) if covs else None
    years = {}
    for y, rows in sorted(by_year.items()):
        o = sum(r['obs'] for r in rows) / len(rows); n = sum(r['noise'] for r in rows) / len(rows)
        years[y] = dict(seasons=len(rows), skill_share=round(max(0, 1 - n / o), 3), true_sd=round(max(0, o - n) ** .5, 3))
    allo = [r for rows in by_year.values() for r in rows]
    o = sum(r['obs'] for r in allo) / len(allo); n = sum(r['noise'] for r in allo) / len(allo)
    return dict(skill_share_all=round(1 - n / o, 3), true_win_share_sd=round((o - n) ** .5, 3), by_year=years,
                within_season_persistence=round(persistence, 3) if persistence is not None else None,
                seasons_for_persistence=len(covs))


def intra_series(ev, league, years=('2021', '2022', '2023', '2024', '2025', '2026')):
    rows = [(e, p) for e, p in walk_map_probs(ev, league) if e['day'][:4] in years and len(e['maps']) >= 2]
    same = sum(e['maps'][0] == e['maps'][1] for e, _ in rows)
    exp_same = sum(p * p + (1 - p) * (1 - p) for _, p in rows)
    var_term = sum(2 * p * (1 - p) for _, p in rows)
    rho = (same - exp_same) / var_term
    se = math.sqrt(sum((p * p + (1 - p) ** 2) * (1 - p * p - (1 - p) ** 2) for _, p in rows)) / var_term
    # bo3 sweep share vs independent model
    bo3 = [(e, p) for e, p in rows if e['bo'] == 3]
    sweeps = sum(len(e['maps']) == 2 for e, _ in bo3)
    return dict(series=len(rows), maps12_same=same, expected_if_independent=round(exp_same, 1), rho=round(rho, 3),
                rho_se=round(se, 3), bo3=len(bo3), bo3_sweeps=sweeps,
                bo3_sweeps_expected=round(sum(p * p + (1 - p) ** 2 for _, p in bo3), 1))


def main():
    ev = events()
    out = {lg: dict(**skill_and_drift(ev, lg), intra_series=intra_series(ev, lg)) for lg in LEAGUES}
    (HERE / 'out_randomness.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
