"""Cross-league patterns (2026-12-05): do the same in-series patterns hold in every league?
Uses pre-series ratings from the league-only engine (settings from backtest results) so 'beyond strength' is measured.
Also tests one pooled pattern on the PH gate: engine settings chosen on all four leagues' 2021-22 data instead of PH's."""
import collections, json, math, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import backtest as b

def in_series(ev, lg, cfg):
    eng = b.Engine(scope='league', league=lg, **cfg)
    stats = dict(after_win=[], after_loss=[], blue=[], g1_series=[])
    for _, group in b.itertools.groupby(ev, key=lambda e: e['day']):
        group = list(group)
        pre = {}
        for e in group:
            if e['league'] == lg: pre[e['sid']] = eng.predict(e)
        for e in group:
            if e['league'] == lg and e['sid'] in pre and e['day'] >= '2021':
                p = pre[e['sid']]; prev = None
                for w in e['maps']:
                    won = (w == 1)
                    if prev is not None:
                        # residual of team 1's result vs its pre-series map probability, by previous map result
                        (stats['after_win'] if prev else stats['after_loss']).append(won - p)
                    prev = won
                if e['maps'] and e['bo'] in (3, 5, 7):
                    stats['g1_series'].append(int((e['maps'][0] == 1) == (e['s1'] > e['s2'])))
            eng.update(e)
    m = lambda x: round(sum(x) / len(x), 4) if x else None
    rng = random.Random(1)
    def ci(x):
        bs = sorted(sum(rng.choice(x) for _ in x) / len(x) for _ in range(1000)); return [round(bs[25], 3), round(bs[974], 3)]
    return dict(after_map_win_residual=m(stats['after_win']), n_w=len(stats['after_win']), ci_w=ci(stats['after_win']),
                after_map_loss_residual=m(stats['after_loss']), n_l=len(stats['after_loss']), ci_l=ci(stats['after_loss']),
                momentum_gap=round(m(stats['after_win']) - m(stats['after_loss']), 4),
                game1_winner_wins_series=m(stats['g1_series']), n_series=len(stats['g1_series']))

def main():
    ev = b.load()
    res = json.loads((HERE / 'results.json').read_text())
    out = dict(in_series={lg: in_series(ev, lg, res['leagues'][lg]['own_league_only']['settings']) for lg in b.LEAGUES})
    # blue side by league (2021+)
    import csv
    # pooled settings: choose cfg minimising the sum of 2021-22 log loss over all four leagues, then PH test
    grid = [dict(k=k, regress=g) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9)]
    T21 = lambda r: '2021' <= r['day'][:4] <= '2022'
    tot = {}
    rows_ph = {}
    for i, cfg in enumerate(grid):
        s = 0.
        for lg in b.LEAGUES:
            rows = b.run(ev, b.Engine(scope='league', league=lg, **cfg), lambda e, lg=lg: e['league'] == lg)
            sc = b.score([r for r in rows if T21(r)]); s += sc['log_loss'] * sc['n']
            if lg == 'MPL PH': rows_ph[i] = rows
        tot[i] = s
    best = min(tot, key=tot.get)
    s12 = lambda r: r['season'] and 12 <= int(r['season']) <= 17
    own_cfg = res['leagues']['MPL PH']['own_league_only']['settings']
    own_i = grid.index(own_cfg)
    out['pooled_settings_ph_gate'] = dict(pooled_choice=grid[best], ph_only_choice=own_cfg,
        ph_S12_S17_pooled=b.score([r for r in rows_ph[best] if s12(r)]),
        ph_S12_S17_own=b.score([r for r in rows_ph[own_i] if s12(r)]))
    (HERE / 'patterns.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    return out

if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
