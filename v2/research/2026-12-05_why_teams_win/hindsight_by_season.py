"""Hindsight (perfect season strength) series accuracy per MPL PH season vs walk-forward Elo: how much the ceiling
itself moves with how lopsided a season is."""
import collections, json, math
from common import HERE, events, walk_map_probs
from hindsight import bt_fit
import backtest as bt


def main():
    ev = events(); prior = {e['sid']: p for e, p in walk_map_probs(ev, 'MPL PH')}
    by_t = collections.defaultdict(list)
    for e in ev:
        if e['league'] == 'MPL PH' and e['kind'] == 'domestic':
            by_t[e['tournament']].append(e)
    out = {}
    for t, ss in sorted(by_t.items(), key=lambda kv: kv[1][0]['day']):
        teams = sorted({x for e in ss for x in e['teams']}); h = w = n = 0
        for e in ss:
            if e['s1'] == e['s2']: continue
            th = bt_fit([(o['teams'][0], o['teams'][1], int(m == 1)) for o in ss if o is not e for m in o['maps']], teams)
            q = bt.series_p(1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]]))), e['bo']); y = e['s1'] > e['s2']
            h += (q > .5) == y; w += (bt.series_p(prior[e['sid']], e['bo']) > .5) == y; n += 1
        out[t.split('/')[-1]] = dict(series=n, hindsight=round(h / n, 3), walk_forward=round(w / n, 3))
    (HERE / 'out_hindsight_by_season.json').write_text(json.dumps(out, indent=1))
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    main()
