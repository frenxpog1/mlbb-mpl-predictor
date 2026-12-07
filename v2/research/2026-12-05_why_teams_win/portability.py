"""How much of a team's strength travels with its players? (the 'Kelra question', 2026-12-05)

Team strength per domestic tournament = Bradley-Terry on all its maps (hindsight, ridge), centred per tournament.
For each team in a later tournament we look up every rostered player's most recent earlier domestic team and that
team's strength, then split players into:
  core   : came with >=2 teammates from the same previous team (a group that stayed together)
  mover  : came alone (or with one teammate) from a team in the SAME league
  import : came from a team in a DIFFERENT league
Regression: strength_now = b_core*sum(core prev)/5 + b_mover*sum(mover prev)/5 + b_import*sum(import prev)/5 + c.
If b_core >> b_mover, strength lives in the group/system rather than in individual skill. Bootstrap over teams.
"""
import collections, json, random
import numpy as np
from common import HERE, events
from hindsight import bt_fit


def strengths(ev):
    by_t = collections.defaultdict(list)
    for e in ev:
        if e['kind'] == 'domestic':
            by_t[e['tournament']].append(e)
    S, start, league, roster = {}, {}, {}, collections.defaultdict(set)
    for t, ss in by_t.items():
        teams = sorted({x for e in ss for x in e['teams']})
        th = bt_fit([(e['teams'][0], e['teams'][1], int(w == 1)) for e in ss for w in e['maps']], teams, lam=0.3)
        mu = sum(th.values()) / len(th)
        for x in teams:
            S[x] = th[x] - mu
        start[t] = min(e['day'] for e in ss); league[t] = ss[0]['league']
        for e in ss:
            for i in (0, 1):
                roster[e['teams'][i]].update(e['players'][i])
    return S, start, league, roster


def build_rows(ev, min_year='2019'):
    S, start, league, roster = strengths(ev)
    team_t = {x: x.split('|')[0] for x in S}
    order = sorted(S, key=lambda x: start[team_t[x]])
    last = {}  # player -> previous team id
    rows = []
    for x in order:
        t = team_t[x]
        ps = [p for p in roster[x] if p]
        if start[t][:4] >= min_year and len(ps) >= 4:
            prev = {p: last[p] for p in ps if p in last}
            grp = collections.Counter(prev.values())
            core = mover = imp = 0.; kinds = collections.Counter()
            for p, y in prev.items():
                v = S[y] / len(ps) * 5 / 5  # per-player share, scaled to a 5-player team below
                if league[team_t[y]] != league[t]:
                    imp += S[y]; kinds['import'] += 1
                elif grp[y] >= 3:
                    core += S[y]; kinds['core'] += 1
                else:
                    mover += S[y]; kinds['mover'] += 1
            n = len(ps)
            rows.append(dict(team=x, league=league[t], start=start[t], y=S[x], core=core / n, mover=mover / n,
                             imp=imp / n, kinds=dict(kinds), n=n))
        for p in ps:
            last[p] = x
    return rows


def ols(rows, cols):
    X = np.array([[r[c] for c in cols] + [1.] for r in rows]); Y = np.array([r['y'] for r in rows])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None)
    return b


def main():
    ev = events(); rows = build_rows(ev); cols = ['core', 'mover', 'imp']
    out = {}
    for name, sel in (('all_leagues', lambda r: True), ('MPL PH', lambda r: r['league'] == 'MPL PH'),
                      ('MPL ID', lambda r: r['league'] == 'MPL ID')):
        R = [r for r in rows if sel(r)]
        b = ols(R, cols); rng = random.Random(5); bs = []
        for _ in range(1000):
            bs.append(ols([rng.choice(R) for _ in R], cols))
        bs = np.array(bs)
        out[name] = dict(teams=len(R), **{c: dict(coef=round(float(b[i]), 3), ci95=[round(float(np.percentile(bs[:, i], 2.5)), 3),
                                                                                round(float(np.percentile(bs[:, i], 97.5)), 3)])
                                          for i, c in enumerate(cols)},
                         players=dict(collections.Counter(k for r in R for k, v in r['kinds'].items() for _ in range(v))))
    (HERE / 'out_portability.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
