"""Round 365: bought core vs retained core in the EB season-start prior (2026-12-07).
'core' = >= 3 players whose previous team was the same team-season. Retained = that previous team-season belongs to
the same org (normalised team name after '|'), bought = another org. The prior's core feature is split into
core_retained and core_bought. Step 1 counts; step 2 (if >= 25 bought-core team-seasons) rolling_eval into OUTDIR.
"""
import collections, json, re, sys
from pathlib import Path
import numpy as np
import rolling_eval as R
from season_start import EBKalman
from portability import strengths
from common import events

norm = lambda x: re.sub(r'[^a-z0-9]', '', x.split('|', 1)[1].lower()) if '|' in x else x


def rows_split(ev):
    S, start, league, roster = strengths(ev)
    end = collections.defaultdict(str)
    for e in ev:
        if e['kind'] == 'domestic': end[e['tournament']] = max(end[e['tournament']], e['day'])
    tt = lambda x: x.split('|')[0]
    order = sorted(S, key=lambda x: start[tt(x)]); hist = collections.defaultdict(list); rows = {}
    for x in order:
        t = tt(x); ps = [p for p in roster[x] if p]; prev = {}
        for p in ps:
            ok = [y for y in hist[p] if end[tt(y)] < start[t]]
            if ok: prev[p] = ok[-1]
        grp = collections.Counter(prev.values()); f = dict(core_ret=0., core_buy=0., mover=0., imp=0.); known = 0
        for p, y in prev.items():
            if league[tt(y)] != league[t]: k = 'imp'
            elif grp[y] >= 3: k = 'core_ret' if norm(y) == norm(x) else 'core_buy'
            else: k = 'mover'
            f[k] += S[y]; known += 1
        n = max(len(ps), 5)
        cores = {y for y in grp if grp[y] >= 3 and league[tt(y)] == league[t]}
        rows[x] = dict(team=x, league=league[t], start=start[t], y=S[x], known=known / n,
                       bought=any(norm(y) != norm(x) for y in cores), retained=any(norm(y) == norm(x) for y in cores),
                       **{k: v / n for k, v in f.items()})
        rows[x]['core'] = rows[x]['core_ret'] + rows[x]['core_buy']
        for p in ps: hist[p].append(x)
    return rows


def fit_split(rows, year):
    tr = [r for r in rows.values() if '2016' <= r['start'][:4] < year]
    X = np.array([[r['core_ret'], r['core_buy'], r['mover'], r['imp'], 1.] for r in tr]); Y = np.array([r['y'] for r in tr])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b; hi = np.array([r['known'] >= .6 for r in tr])
    return b, float(np.var(res[hi])), float(np.var(res[~hi]))


class EBSplit(EBKalman):
    def _init(self, e, i):
        t = e['teams'][i]
        if t in self.m or self.prior.get(t) is None: return super()._init(e, i)
        r = self.prior[t]
        self.m[t] = float(self.b @ [r['core_ret'], r['core_buy'], r['mover'], r['imp'], 1.]) - self.b[4]
        self.v[t] = self.scale * (self.vh if r['known'] >= .6 else self.vl)
        import datetime as dt; self.last[t] = dt.date.fromisoformat(e['day'])


if __name__ == '__main__' or True:
    ev = events(); rows = rows_split(ev)
    c = collections.Counter((r['league'], r['start'][:4] >= '2019', 'bought' if r['bought'] else ('retained' if r['retained'] else 'none')) for r in rows.values())
    cnt = dict(bought_2019plus=sum(v for k, v in c.items() if k[1] and k[2] == 'bought'),
               retained_2019plus=sum(v for k, v in c.items() if k[1] and k[2] == 'retained'),
               bought_all=sum(v for k, v in c.items() if k[2] == 'bought'), by=dict((f'{k[0]}|{"19+" if k[1] else "pre"}|{k[2]}', v) for k, v in sorted(c.items())))
    b, _, _ = fit_split(rows, '2027'); cnt['coefs_all_years'] = dict(zip(['core_ret', 'core_buy', 'mover', 'imp', 'const'], [round(float(x), 3) for x in b]))
    ex = [x for x, r in rows.items() if r['bought']][:8]; cnt['examples'] = ex
    print(json.dumps(cnt, indent=1))
    if len(sys.argv) > 1 and cnt['bought_all'] >= 25:
        R.HERE = Path(sys.argv[1]); R.HERE.mkdir(exist_ok=True)
        R.rows_with_end = rows_split; R.fit_prior_before = fit_split; R.EBKalman = EBSplit
        R.main()
    Path('out_bought_core_counts.json').write_text(json.dumps(cnt, indent=1))  # merged into out_bought_core.json with compare_rolling output
