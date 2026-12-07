"""Where is the reducible error? Compare walk-forward Elo with leave-one-out season hindsight by how far into the
season the series is (thirds of each tournament's series order), 2023-26."""
import collections, json, math
import numpy as np
from common import HERE, LEAGUES, events, walk_map_probs, ll
from hindsight import bt_fit
import backtest as bt


def main():
    ev = events(); out = {}
    for lg in LEAGUES:
        prior = {e['sid']: p for e, p in walk_map_probs(ev, lg)}
        by_t = collections.defaultdict(list)
        for e in ev:
            if e['league'] == lg and e['kind'] == 'domestic' and e['day'][:4] >= '2023':
                by_t[e['tournament']].append(e)
        agg = collections.defaultdict(lambda: [0, 0, 0., 0., 0])
        for t, ss in by_t.items():
            teams = sorted({x for e in ss for x in e['teams']})
            for i, e in enumerate(ss):
                if e['s1'] == e['s2']: continue
                th = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']], teams)
                q = bt.series_p(1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]]))), e['bo'])
                p = bt.series_p(prior[e['sid']], e['bo']); y = e['s1'] > e['s2']
                ph = ('1_first_third', '2_middle_third', '3_last_third')[min(2, 3 * i // len(ss))]
                a = agg[ph]; a[0] += (p > .5) == y; a[1] += (q > .5) == y; a[2] += ll(p, y); a[3] += ll(q, y); a[4] += 1
        out[lg] = {ph: dict(n=a[4], walk_forward=round(a[0] / a[4], 3), hindsight=round(a[1] / a[4], 3),
                            gap_pts=round(100 * (a[1] - a[0]) / a[4], 1), ll_wf=round(a[2] / a[4], 4), ll_hind=round(a[3] / a[4], 4))
                   for ph, a in sorted(agg.items())}
    (HERE / 'out_gap_by_phase.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
