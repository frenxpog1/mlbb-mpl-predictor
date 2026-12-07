"""Round 259: season-phase ensemble weights. Rolling predictions (out_rolling_predictions.csv) of Elo, Kalman and
EB-Kalman pooled in logit space with weights summing to 1 (grid step 0.1), chosen per season phase (early/mid/late
tertiles) on years <= 2022, tested 2023-26 against the official equal-weight ensemble; a single shared weight set
is the control (R20: stacking no gain). Series bootstrap CI. Report only (2026-12-07)."""
import csv, json, math, random, itertools
from common import HERE, ll
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x)); cl = lambda p: min(max(p, 1e-4), 1 - 1e-4)
R = [dict(ph=r['phase'], yr=r['year'], y=int(r['y']), e=float(r['ensemble']), x=[lg(cl(float(r[k]))) for k in ('elo', 'kalman', 'eb_kalman')])
     for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))]
# what is the official ensemble? check against equal-logit pools
chk = {name: sum(abs(sg(sum(w * v for w, v in zip(W, r['x']))) - r['e']) for r in R) / len(R)
       for name, W in (('elo+eb', (.5, 0, .5)), ('all3', (1 / 3, 1 / 3, 1 / 3)), ('elo+kal', (.5, .5, 0)))}
G = [(a / 10, b / 10, round(1 - a / 10 - b / 10, 1)) for a in range(11) for b in range(11 - a)]
pool = lambda r, W: cl(sg(sum(w * v for w, v in zip(W, r['x']))))
def L(rows, W): return sum(ll(pool(r, W), r['y']) for r in rows) / len(rows)
tr = [r for r in R if r['yr'] <= '2022']; te = [r for r in R if r['yr'] >= '2023']
shared = min(G, key=lambda W: L(tr, W)); per = {ph: min(G, key=lambda W: L([r for r in tr if r['ph'] == ph], W)) for ph in ('early', 'mid', 'late')}
def cmp(rows, f):
    d = [ll(f(r), r['y']) - ll(cl(r['e']), r['y']) for r in rows]; rng = random.Random(259)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    return dict(n=len(d), d_ll=round(sum(d) / len(d), 5), ci95=[round(bs[50], 5), round(bs[1950], 5)], acc=round(sum((f(r) > .5) == r['y'] for r in rows) / len(rows), 4))
out = dict(ensemble_definition_mae=chk, shared_weights=shared, phase_weights=per,
           ensemble_test=dict(ll=round(sum(ll(cl(r['e']), r['y']) for r in te) / len(te), 5), acc=round(sum((r['e'] > .5) == r['y'] for r in te) / len(te), 4)),
           shared_vs_ens=cmp(te, lambda r: pool(r, shared)), phase_vs_ens=cmp(te, lambda r: pool(r, per[r['ph']])),
           by_phase={ph: dict(shared=cmp([r for r in te if r['ph'] == ph], lambda r: pool(r, shared)), phase=cmp([r for r in te if r['ph'] == ph], lambda r: pool(r, per[ph]))) for ph in per})
(HERE / 'out_phase_weights.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
