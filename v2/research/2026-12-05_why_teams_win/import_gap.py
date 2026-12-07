"""Round 336: PH-import level shift in the season-start (EB) prior. season_start.rows_with_end counts the old-team
strength of players arriving from another league in 'imp', but that strength is league-relative (0 = average in the
OLD league), so the PH -> MY/SG/ID level gap is invisible. Here: imp split into imp_ph / imp_other, plus ph_n = share
of the roster whose previous team was MPL PH while the new team is not (a level shift). The prior regression and
EB-Kalman use [core, mover, imp_other, imp_ph, ph_n, 1]; everything else is the official rolling_eval.py.
Usage: [IMPGAP_F=core,mover,imp,ph_n] python3 import_gap.py OUTDIR [count]"""
import sys, collections, json, datetime as dt
from pathlib import Path
import numpy as np
import rolling_eval as R
import season_start as SS
from portability import strengths
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
PH = 'MPL PH'
import os
F = os.environ.get('IMPGAP_F', 'core,mover,imp_other,imp_ph,ph_n').split(',')

def rows_with_end(ev):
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
        grp = collections.Counter(prev.values()); f = dict(core=0., mover=0., imp=0., imp_ph=0., imp_other=0., ph_n=0.); known = 0
        for p, y in prev.items():
            if league[tt(y)] != league[t]:
                k = 'imp_ph' if league[tt(y)] == PH else 'imp_other'
                f['imp'] += S[y]; f[k] += S[y]
                if k == 'imp_ph': f['ph_n'] += 1
            else:
                f['core' if grp[y] >= 3 else 'mover'] += S[y]
            known += 1
        n = max(len(ps), 5)
        rows[x] = dict(team=x, league=league[t], start=start[t], y=S[x], known=known / n, **{k: v / n for k, v in f.items()})
        for p in ps: hist[p].append(x)
    return rows

def fit_prior_before(rows, year):
    tr = [r for r in rows.values() if '2016' <= r['start'][:4] < year]
    X = np.array([[r[k] for k in F] + [1.] for r in tr]); Y = np.array([r['y'] for r in tr])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b; hi = np.array([r['known'] >= .6 for r in tr])
    return b, float(np.var(res[hi])), float(np.var(res[~hi]))

class EB2(SS.EBKalman):
    def _init(self, e, i):
        t = e['teams'][i]
        if t in self.m or self.prior.get(t) is None: return super()._init(e, i)
        r = self.prior[t]
        self.m[t] = float(self.b @ ([r[k] for k in F] + [1.])) - self.b[-1]
        self.v[t] = self.scale * (self.vh if r['known'] >= .6 else self.vl)
        self.last[t] = dt.date.fromisoformat(e['day'])

if len(sys.argv) > 2 and sys.argv[2] == 'count':
    from common import events
    rows = rows_with_end(events()); c = collections.Counter(); tot = collections.Counter(); coefs = {}
    for r in rows.values():
        key = f"{r['league']}|{r['start'][:4]}"; tot[key] += 1; c[key] += r['ph_n'] > 0
    for y in ('2023', '2024', '2025', '2026'):
        b, *_ = fit_prior_before(rows, y); coefs[y] = dict(zip(F + ['const'], [round(float(x), 3) for x in b]))
    res = dict(teamseasons_with_ph_import={k: [c[k], tot[k]] for k in sorted(tot) if k.split('|')[1] >= '2019' and c[k]}, prior_coefs=coefs)
    (out / 'count.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1)); sys.exit()
R.HERE = out; R.rows_with_end = rows_with_end; R.fit_prior_before = fit_prior_before; R.EBKalman = EB2
R.main()
