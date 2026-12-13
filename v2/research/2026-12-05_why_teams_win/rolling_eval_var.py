"""Round 408a: reproduce the EB-Kalman leg of rolling_eval.py (same per-year prior refit, same 12-config grid, same
per-league pick on the two previous years) while recording each team's posterior rating variance at prediction time.
Check: eb_kalman p must equal out_rolling_predictions.csv (5 decimals). Writes out_rolling_var.csv (sid,var_a,var_b)."""
import csv, sys
import rolling_eval as R, backtest as bt
from common import HERE, LEAGUES, events
from season_start import rows_with_end, EBKalman

class EBV(EBKalman):
    def __init__(self, *a, **kw): super().__init__(*a, **kw); self.rec = {}
    def predict(self, e):
        p = super().predict(e); a, b = e['teams']; self.rec[e['sid']] = (self.v[a], self.v[b]); return p

ev = events(); want = lambda e: e['league'] in LEAGUES; prow = rows_with_end(ev)
ref = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
out = {}; bad = 0
for year in R.YEARS:
    b, vh, vl = R.fit_prior_before(prow, year)
    sets, recs = [], []
    for c in R.EBGRID:
        m = EBV(prow, b, vh, vl, **c); sets.append({r['sid']: r for r in bt.run(ev, m, want)}); recs.append(m.rec)
    for lg in LEAGUES:
        ib = R.pick(sets, lg, year)
        if ib is None: continue
        for sid, r in sets[ib].items():
            if r['league'] != lg or r['day'][:4] != year or sid not in ref: continue
            if f"{r['p']:.5f}" != ref[sid]['eb_kalman']: bad += 1
            out[sid] = recs[ib][sid]
    print('year', year, len(out), 'mismatch', bad, flush=True)
with open(HERE / 'out_rolling_var.csv', 'w') as f:
    f.write('sid,var_a,var_b\n')
    for s, (va, vb) in out.items(): f.write(f'{s},{va:.6f},{vb:.6f}\n')
print('rows', len(out), 'of', len(ref), 'mismatches', bad)
