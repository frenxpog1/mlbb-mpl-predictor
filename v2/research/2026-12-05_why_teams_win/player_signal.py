"""Is there player-specific value that team ratings miss? (2026-12-05)
After predicting each team's strength from its players' previous team strengths (portability regression), the
leftover (residual) is assigned to the players who arrived (movers + imports). If some players reliably lift or sink
the teams they join, a player's residuals on different arrivals should correlate. Split-half over arrivals."""
import collections, json, math, random
import numpy as np
from common import HERE, events
from portability import build_rows, ols


def main():
    ev = events(); rows = build_rows(ev, min_year='2017'); cols = ['core', 'mover', 'imp']
    b = ols(rows, cols)
    # need per-player arrival info: rebuild with player lists
    from portability import strengths
    S, start, league, roster = strengths(ev)
    team_t = {x: x.split('|')[0] for x in S}
    order = sorted(S, key=lambda x: start[team_t[x]]); last = {}; arrivals = collections.defaultdict(list)
    res = {r['team']: r['y'] - (b[0] * r['core'] + b[1] * r['mover'] + b[2] * r['imp'] + b[3]) for r in rows}
    for x in order:
        ps = [p for p in roster[x] if p]
        if x in res:
            prev = {p: last.get(p) for p in ps}
            grp = collections.Counter(v for v in prev.values() if v)
            for p, y in prev.items():
                if y and grp[y] < 3:
                    arrivals[p].append(res[x])
        for p in ps: last[p] = x
    multi = {p: a for p, a in arrivals.items() if len(a) >= 2}
    a1 = [a[0] for a in multi.values()]; a2 = [a[1] for a in multi.values()]
    r = float(np.corrcoef(a1, a2)[0, 1])
    rng = random.Random(3); null = []
    for _ in range(2000):
        sh = a2[:]; rng.shuffle(sh); null.append(np.corrcoef(a1, sh)[0, 1])
    p = sum(abs(x) >= abs(r) for x in null) / len(null)
    out = dict(players_with_2plus_arrivals=len(multi), corr_first_vs_second_arrival=round(r, 3), perm_p=round(p, 3),
               coefs=[round(float(x), 3) for x in b])
    (HERE / 'out_player_signal.json').write_text(json.dumps(out, indent=1)); print(out)


if __name__ == '__main__':
    main()
