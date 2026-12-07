"""Does fielding an unusual lineup matter beyond team strength? MPL PH S17-S18 only (the seasons with per-map
player lists from ph-mpl.com). Usual lineup = the five players a team used most in its EARLIER maps of the same
season (needs >= 6 earlier maps). Expected map win = pre-series Kalman series probability from
../2026-12-04_ambitious/out_predictions.csv converted back to a per-map probability."""
import collections, json, math
import pandas as pd
from common import HERE
V = HERE.parents[1]


def map_p(sp, bo):
    lo, hi = 1e-4, 1 - 1e-4
    import backtest as bt
    for _ in range(50):
        mid = (lo + hi) / 2
        if bt.series_p(mid, bo) < sp: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def main():
    s = pd.read_csv(V / 'research/2026-12-04_ambitious/data/series.csv'); p = pd.read_csv(V / 'research/2026-12-04_ambitious/out_predictions.csv')
    o = pd.read_csv(V / 'data/curated/player_hero_observations.csv')
    mr = pd.read_csv(V / 'data/curated/map_results.csv')
    s = s[s.season >= 17].merge(p[['key', 'kalman']], left_on='canonical_key', right_on='key')
    win = {(r.source_fixture_id, int(r.game_number)): r.winner for r in mr.itertuples()}
    seen = collections.defaultdict(collections.Counter); nprior = collections.Counter(); rows = []
    for r in s.sort_values('date').itertuples():
        first = sorted([r.team_a_code, r.team_b_code])[0]
        mp = map_p(r.kalman, int(r.best_of))
        ob = o[o.source_fixture_id == r.source_fixture_id]
        lineups = {}
        for (g, t), d in ob.groupby(['game_number', 'team_code']):
            lineups[(int(g), t)] = set(d.player.str.casefold())
        games = sorted({g for g, _ in lineups})
        for g in games:
            w = win.get((r.source_fixture_id, g))
            if w is None: continue
            for t in (r.team_a_code, r.team_b_code):
                key = (r.season, t)
                if (g, t) not in lineups: continue
                if nprior[key] >= 6:
                    usual = {x for x, _ in seen[key].most_common(5)}
                    dev = len(lineups[(g, t)] - usual)
                    pe = mp if t == first else 1 - mp
                    rows.append(dict(dev=dev, y=int(w == t), pe=pe, game=g))
        for g in games:   # update after the whole series (pre-series info only for every map of it)
            for t in (r.team_a_code, r.team_b_code):
                if (g, t) in lineups:
                    seen[(r.season, t)].update(lineups[(g, t)]); nprior[(r.season, t)] += 1
    d = pd.DataFrame(rows); out = {}
    for k, g in d.groupby(d.dev.clip(upper=2)):
        exp = g.pe.sum(); obs = g.y.sum(); var = (g.pe * (1 - g.pe)).sum()
        out[f'players_outside_usual_five={k}{"+" if k == 2 else ""}'] = dict(maps=len(g), won=int(obs), expected=round(exp, 1),
                                                                            excess_pts=round(100 * (obs - exp) / len(g), 1), z=round((obs - exp) / math.sqrt(var), 2))
    (HERE / 'out_lineup_test.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
