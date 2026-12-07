"""Round 252: per-league reliability of the live map tool on MLBBHub S18 (PH/ID/MY; Data: MLBBHub (mpl.mlbbhub.com)).
Re-runs m8_live_replay.py (R228) to get per-map chances (ref = score-only, pre = before draft, post = after draft),
then ECE (10 equal-width bins), calibration slope (logistic on logit p) and accuracy per league, compared with the
round-151 numbers for 2023-26 (live map ECE 0.006, slope 1.05, acc 62.5%). Report only (2026-12-07).
Caveat: S18 maps are inside the period the live-model coefficients were fitted on (not a clean holdout)."""
import json, math
import numpy as np
ns = {'__file__': 'm8_live_replay.py', '__name__': 'replay'}
exec(open('m8_live_replay.py').read(), ns)
R = ns['R']; HERE = ns['HERE']
def stats(rows, key):
    p = np.clip(np.array([r[key] for r in rows]), 1e-4, 1 - 1e-4); y = np.array([r['y'] for r in rows])
    bins = np.minimum((p * 10).astype(int), 9); ece = sum(abs(p[bins == b].mean() - y[bins == b].mean()) * (bins == b).sum() for b in range(10) if (bins == b).any()) / len(p)
    X = np.log(p / (1 - p)); a, b = 0., 1.
    for _ in range(50):
        q = 1 / (1 + np.exp(-(a + b * X))); W = q * (1 - q)
        H = np.array([[W.sum(), (W * X).sum()], [(W * X).sum(), (W * X * X).sum()]]) + 1e-9 * np.eye(2)
        a, b = np.array([a, b]) + np.linalg.solve(H, np.array([np.sum(y - q), np.sum((y - q) * X)]))
    return dict(n=len(p), acc=round(float(((p > .5) == y).mean()), 3), ll=round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 4),
                ece=round(float(ece), 3), slope=round(float(b), 2), intercept=round(float(a), 2))
out = {'r151_reference': dict(live_map_ece=0.006, slope=1.049, acc=0.625)}
for reg in ('ph', 'id', 'my', 'all'):
    rows = [r for r in R if reg == 'all' or r['region'] == reg]
    out[reg] = {k: stats(rows, k) for k in ('ref', 'pre', 'post')}
(HERE / 'out_hub_reliability.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
