"""Paired comparison for the domestic-carry fix on 2023-26 series of each league: vs the original pooled engine
(frozen pooled settings) and vs the own-league engine. Holm correction over the 8 comparisons."""
import json
from common import HERE, LEAGUES, OWN, events
from carry_fix import DomCarry
from kalman_ml import paired
import backtest as bt

POOLED = {'MPL PH': dict(k=16, regress=0.5, k_off=64), 'MPL ID': dict(k=16, regress=0.9, k_off=64),
          'MPL MY': dict(k=16, regress=0.9, k_off=16), 'MPL SG': dict(k=32, regress=0.9, k_off=0)}


def main():
    ev = events(); fix = json.loads((HERE / 'out_carry_fix.json').read_text()); out = {}; ps = []
    T23 = lambda r: r['day'][:4] >= '2023'
    for lg in LEAGUES:
        want = lambda e, lg=lg: e['league'] == lg
        rows = lambda m: {r['sid']: r for r in bt.run(ev, m, want) if T23(r) and r['p'] is not None}
        F = rows(DomCarry(scope='pooled', **fix[lg]['settings']))
        P = rows(bt.Engine(scope='pooled', **POOLED[lg])); O = rows(bt.Engine(scope='league', league=lg, **OWN[lg]))
        out[lg] = dict(fix_vs_pooled=paired(P, F), fix_vs_own=paired(O, F))
        ps += [(lg, 'fix_vs_pooled', out[lg]['fix_vs_pooled']['p_boot']), (lg, 'fix_vs_own', out[lg]['fix_vs_own']['p_boot'])]
    ps.sort(key=lambda x: x[2]); m = len(ps); run_max = 0
    for i, (lg, k, p) in enumerate(ps):
        run_max = max(run_max, min(1, (m - i) * p)); out[lg][k]['p_holm'] = round(run_max, 3)
    (HERE / 'out_carry_fix_paired.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
