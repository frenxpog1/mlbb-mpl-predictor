"""Why did adding other leagues make MPL PH predictions worse? (2026-12-05)
Same engine and settings both ways (k 16, regress 0.5); pooled adds k_off 64 (the frozen pooled settings).
For every PH series 2023-26 we attribute the log-loss difference (pooled - own) to: season phase, and whether the
two models even disagree on the starting ratings (a team whose players' carried values came from an international
event or another league)."""
import collections, itertools, json, math
from common import HERE, events, ll
import backtest as bt


def run(ev, eng):
    out = {}; first = {}
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['league'] == 'MPL PH':
                out[e['sid']] = eng.predict(e)
        for e in g:
            eng.update(e)
    return out


def main():
    ev = events()
    own = run(ev, bt.Engine(scope='league', league='MPL PH', k=16, regress=0.5))
    pool = run(ev, bt.Engine(scope='pooled', k=16, regress=0.5, k_off=64))
    # what did players do since their previous PH tournament? (international or other league in between)
    last_ph = {}; outside = collections.defaultdict(set)
    flag = {}
    for e in ev:
        for i in (0, 1):
            for p in e['players'][i]:
                if e['league'] == 'MPL PH':
                    if p in outside and outside[p]:
                        flag[(e['tournament'], e['teams'][i])] = flag.get((e['tournament'], e['teams'][i]), 0) + 1
                    outside[p] = set() if last_ph.get(p) != e['tournament'] else outside[p]
                    last_ph[p] = e['tournament']
                else:
                    outside[p].add(e['league'])
    by_t = collections.defaultdict(list)
    for e in ev:
        if e['league'] == 'MPL PH' and e['day'][:4] >= '2023' and e['s1'] != e['s2']:
            by_t[e['tournament']].append(e)
    agg = collections.defaultdict(lambda: [0, 0., 0, 0])
    for t, ss in by_t.items():
        for i, e in enumerate(ss):
            y = e['s1'] > e['s2']
            po, pp = bt.series_p(own[e['sid']], e['bo']), bt.series_p(pool[e['sid']], e['bo'])
            touched = any(flag.get((e['tournament'], e['teams'][j]), 0) for j in (0, 1))
            for key in (('phase', ('first_third', 'middle_third', 'last_third')[min(2, 3 * i // len(ss))]),
                        ('team_has_players_back_from_international_or_other_league', touched),
                        ('models_pick_different_team', (po > .5) != (pp > .5))):
                a = agg[key]; a[0] += 1; a[1] += ll(pp, y) - ll(po, y); a[2] += (po > .5) == y; a[3] += (pp > .5) == y
    out = {f'{k[0]}={k[1]}': dict(n=a[0], mean_ll_delta=round(a[1] / a[0], 4), total_ll_delta=round(a[1], 2),
                                  own_acc=round(a[2] / a[0], 3), pooled_acc=round(a[3] / a[0], 3)) for k, a in sorted(agg.items(), key=str)}
    (HERE / 'out_why_pooled_hurt.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
