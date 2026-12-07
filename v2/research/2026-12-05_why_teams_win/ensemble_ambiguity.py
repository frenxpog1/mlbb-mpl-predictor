"""Round 329/332: ensemble ambiguity screen (Krogh & Vedelsby 1995). For the adopted pool (equal-logit Elo + EB-Kalman)
and each candidate member, using rolling out-of-sample pre-match predictions (rolling_eval.py format CSVs):
  - corr of logits with the pool, ambiguity A_c = mean (p_c - p_pool)^2,
  - pair ambiguity A_pair = mean of the two members' squared spread around the pool,
  - 'signal' = corr(p_c - p_pool, y - p_pool) (does the disagreement point the right way?),
  - LL of a 3-member equal-logit pool vs the 2-member pool (descriptive only; no tuning, no adoption).
Screen rule from notes/LITERATURE_COMBINE_2026-12.md: a member is worth a full test only if A_c >= 2 * A_pair.
Usage: python3 ensemble_ambiguity.py [name=csv:column ...]   (defaults below; /tmp files are reruns from earlier rounds)"""
import sys, csv, json, math
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
def load(path, col):
    with open(path) as f: return {r['sid']: (float(r[col]), int(r['y'])) for r in csv.DictReader(f)}
base = HERE / 'out_rolling_predictions.csv'
E, K, P = load(base, 'elo'), load(base, 'eb_kalman'), load(base, 'ensemble')
default = {'plain_kalman': f'{base}:kalman', 'eb_calibrated': f'{base}:eb_calibrated',
           'transfer_elo_r89': f'{HERE}/out_rolling_predictions_transfer_r89.csv:elo',
           'transfer_ebk_r89': f'{HERE}/out_rolling_predictions_transfer_r89.csv:eb_kalman',
           'trend_kalman_1.6e-4': '/tmp/r309_1.6e-4/out_rolling_predictions.csv:eb_kalman',
           'trend_kalman_4e-5': '/tmp/r309_4e-5/out_rolling_predictions.csv:eb_kalman',
           'asym_0.3_ebk': '/tmp/asym_0.3/out_rolling_predictions.csv:eb_kalman'}
cands = dict(a.split('=', 1) for a in sys.argv[1:]) or default
sids = sorted(P); y = np.array([P[s][1] for s in sids]); pp = np.array([P[s][0] for s in sids])
pe = np.array([E[s][0] for s in sids]); pk = np.array([K[s][0] for s in sids])
LL = lambda p: float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))
A_pair = float(np.mean(((pe - pp) ** 2 + (pk - pp) ** 2) / 2))
out = dict(n=len(sids), pool_ll=round(LL(pp), 4), pool_acc=round(float(np.mean((pp > .5) == y)), 4),
           pair=dict(ambiguity=round(A_pair, 6), corr_logit_elo_ebk=round(float(np.corrcoef([lg(x) for x in pe], [lg(x) for x in pk])[0, 1]), 4)),
           rule='screen pass if ambiguity >= 2x pair ambiguity', candidates={})
for name, spec in cands.items():
    path, col = spec.rsplit(':', 1)
    if not Path(path).exists(): out['candidates'][name] = 'missing file'; continue
    C = load(path, col); ok = [i for i, s in enumerate(sids) if s in C]
    pc = np.array([C[sids[i]][0] for i in ok]); yy, ppp = y[ok], pp[ok]
    A = float(np.mean((pc - ppp) ** 2))
    p3 = np.array([sg((lg(pe[i]) + lg(pk[i]) + lg(C[sids[i]][0])) / 3) for i in ok])
    ll = lambda p: float(np.mean(-(yy * np.log(p) + (1 - yy) * np.log(1 - p))))
    out['candidates'][name] = dict(n=len(ok), corr_logit_with_pool=round(float(np.corrcoef([lg(x) for x in pc], [lg(x) for x in ppp])[0, 1]), 4),
        ambiguity=round(A, 6), ratio_to_pair=round(A / A_pair, 2), passes=A >= 2 * A_pair,
        signal_corr=round(float(np.corrcoef(pc - ppp, yy - ppp)[0, 1]), 4),
        own_ll=round(ll(pc), 4), pool3_minus_pool_ll=round(ll(p3) - ll(ppp), 4))
(HERE / 'out_ensemble_ambiguity.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
