"""Test the diagnosis: pooled data hurt PH because short international events overwrite players' carried ratings.
Variant 'domestic_carry': internationals still update team ratings during the event and league offsets, but a
player's carried value (used to seed his next team) is only written by domestic leagues. Same tuning protocol as
../2026-12-05_all_leagues (grid chosen on 2021-22 log loss, scored 2023-26)."""
import json
from common import HERE, LEAGUES, events
import backtest as bt


class DomCarry(bt.Engine):
    def update(self, e):
        if not self.uses(e):
            return
        saved = dict(self.carry) if e['kind'] == 'international' else None
        super().update(e)
        if saved is not None:
            self.carry = saved


def main():
    ev = events(); out = {}
    T21, T23 = (lambda r: '2021' <= r['day'][:4] <= '2022'), (lambda r: r['day'][:4] >= '2023')
    grid = [dict(k=k, regress=g, k_off=ko) for k in (16, 24, 32) for g in (0.5, 0.7, 0.9) for ko in (0, 16, 32, 64)]
    for lg in LEAGUES:
        want = lambda e, lg=lg: e['league'] == lg
        res, _ = bt.tune_eval(ev, lambda c: DomCarry(scope='pooled', **c), grid, want, T21, T23)
        out[lg] = res
    (HERE / 'out_carry_fix.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
