"""Round 265: is MLBB getting harder (or easier) to predict over time, once season balance is accounted for?
Uses the 58 league-seasons in out_balance.json (R167: rolling-ensemble accuracy/log loss, Noll-Scully ratio).
OLS: metric ~ year + NS + league fixed effects, weighted by series count; plus the year-only model. Descriptive."""
import json
import numpy as np
from common import HERE
S = json.load(open(HERE / 'out_balance.json'))['seasons']
L = sorted({s['league'] for s in S})
def ols(ykey, use_ns):
    X, y, w = [], [], []
    for s in S:
        yr = int(s['start'][:4]) - 2022
        row = [yr] + ([s['ns']] if use_ns else []) + [1. if s['league'] == l else 0. for l in L]
        X.append(row); y.append(s[ykey]); w.append(s['n'])
    X, y, w = np.array(X), np.array(y), np.array(w, float)
    W = np.sqrt(w)[:, None]; b, *_ = np.linalg.lstsq(X * W, y * W[:, 0], rcond=None)
    r = y - X @ b; s2 = (w * r ** 2).sum() / (len(y) - X.shape[1]); cov = s2 * np.linalg.inv((X * w[:, None]).T @ X)
    se = np.sqrt(np.diag(cov))
    out = dict(year_coef=round(float(b[0]), 4), year_se=round(float(se[0]), 4))
    if use_ns: out.update(ns_coef=round(float(b[1]), 4), ns_se=round(float(se[1]), 4))
    return out
ns_trend = ols_ns = None
X = np.array([[int(s['start'][:4]) - 2022] + [1. if s['league'] == l else 0. for l in L] for s in S]); y = np.array([s['ns'] for s in S])
bns, *_ = np.linalg.lstsq(X, y, rcond=None)
out = dict(n_seasons=len(S), acc_year_only=ols('acc', False), acc_year_and_ns=ols('acc', True),
           ll_year_only=ols('ll', False), ll_year_and_ns=ols('ll', True), ns_trend_per_year=round(float(bns[0]), 4))
(HERE / 'out_drift_by_year.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
