"""R349: value of (expert-level) pre-season information - an ORACLE ceiling, not a model. EB-Kalman's initial team mean
becomes m0 = (1-a)*EB prior + a*hindsight season strength y (portability.strengths via season_start rows; y uses the
season's own future maps). Everything else is the official rolling_eval.py. Report per a: within-league-season Spearman
of m0 with y (to find the a whose ranking quality matches experts' 0.47 vs the prior's 0.38 on R344's 69 team-seasons),
and rolling 2019-26 LL / accuracy vs baseline out_rolling_predictions.csv by phase.
Usage: python3 voi_preseason.py OUTDIR a   (or: python3 voi_preseason.py OUTDIR summary a1,a2,...)"""
import sys, collections, json, math, csv
from pathlib import Path
import numpy as np
import rolling_eval as R
import season_start as SS
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
if sys.argv[2] != 'summary':
    A = float(sys.argv[2])
    class EBO(SS.EBKalman):
        def _init(self, e, i):
            t = e['teams'][i]; new = t not in self.m
            super()._init(e, i)
            r = self.prior.get(t)
            if new and r is not None: self.m[t] = (1 - A) * self.m[t] + A * r['y']
    R.HERE = out; R.EBKalman = EBO; R.main(); sys.exit()
# summary
from common import HERE, events
rows = SS.rows_with_end(events())
def rk(v): return np.argsort(np.argsort(v)).astype(float)
res = {}
base = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
L = lambda p, y: -math.log(p if y else 1 - p)
for a in [float(x) for x in sys.argv[3].split(',')]:
    # ranking quality of m0 (prior from fit_prior_before(year))
    g = collections.defaultdict(list); cache = {}
    for x, r in rows.items():
        yr = r['start'][:4]
        if not ('2019' <= yr <= '2026') or r['league'] not in R.LEAGUES: continue
        if yr not in cache: cache[yr] = R.fit_prior_before(rows, yr)[0]
        b = cache[yr]; pr = float(b @ [r['core'], r['mover'], r['imp'], 1.]) - b[3]
        g[x.split('|')[0]].append(((1 - a) * pr + a * r['y'], r['y']))
    sp = [np.corrcoef(rk([u for u, _ in v]), rk([w for _, w in v]))[0, 1] for v in g.values() if len(v) >= 5]
    d = Path(sys.argv[1]).parent / f'r349_{a}' / 'out_rolling_predictions.csv'
    n = {r['sid']: r for r in csv.DictReader(open(d))}
    S = sorted(set(base) & set(n)); out_ = dict(rank_corr_m0_vs_truth=round(float(np.mean(sp)), 3))
    for m in ('eb_kalman', 'ensemble'):
        ph = collections.defaultdict(list)
        for s in S: ph[base[s]['phase']].append(L(float(n[s][m]), int(base[s]['y'])) - L(float(base[s][m]), int(base[s]['y'])))
        dl = sum(sum(v) for v in ph.values()) / len(S)
        acc = lambda R_: sum((float(R_[s][m]) > .5) == int(base[s]['y']) for s in S) / len(S)
        out_[m] = dict(dLL=round(dl, 5), acc=[round(acc(base), 4), round(acc(n), 4)], by_phase={k: round(sum(v) / len(v), 5) for k, v in sorted(ph.items())})
    res[str(a)] = out_
(Path(HERE) / 'out_voi_preseason.json').write_text(json.dumps(dict(note='oracle ceiling: m0 mixes hindsight strength (future maps); not a model', results=res), indent=1))
print(json.dumps(res, indent=1))
