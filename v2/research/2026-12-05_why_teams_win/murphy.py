"""Round 273: Murphy decomposition of the Brier score, pre-match series forecasts (rolling 2019-26, 4 MPLs).
Brier = reliability - resolution + uncertainty (10 equal-width bins; within-bin variance term reported so the
identity closes). Bias-corrected resolution subtracts the expected noise sum_k n_k*o_k(1-o_k)/(n_k-1)/N.
Skill score vs climatology BSS = (res - rel)/unc. By model (elo, ensemble), league and year. Report only.
"""
import csv, collections, json
from common import HERE
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
def murphy(xs, key):
    N = len(xs); ybar = sum(int(r['y']) for r in xs) / N; B = collections.defaultdict(list)
    for r in xs: p = float(r[key]); B[min(int(p * 10), 9)].append((p, int(r['y'])))
    rel = res = wbv = resc = 0.
    for v in B.values():
        n = len(v); pk = sum(p for p, _ in v) / n; ok = sum(y for _, y in v) / n
        rel += n * (pk - ok) ** 2; res += n * (ok - ybar) ** 2; wbv += sum((p - pk) ** 2 for p, _ in v)
        if n > 1: resc += n * (ok - ybar) ** 2 - n * ok * (1 - ok) / (n - 1)
    unc = ybar * (1 - ybar); brier = sum((float(r[key]) - int(r['y'])) ** 2 for r in xs) / N
    return dict(n=N, brier=round(brier, 4), rel=round(rel / N, 4), res=round(res / N, 4), res_bias_corr=round(resc / N, 4),
                unc=round(unc, 4), bss=round((res - rel) / N / unc, 3), acc=round(100 * sum((float(r[key]) > .5) == (r['y'] == '1') for r in xs) / N, 1))
out = {}
for key in ('elo', 'ensemble'):
    out[key] = dict(all=murphy(R, key),
                    league={L: murphy([r for r in R if r['league'] == L], key) for L in sorted({r['league'] for r in R})},
                    year={y: murphy([r for r in R if r['year'] == y], key) for y in sorted({r['year'] for r in R})})
(HERE / 'out_murphy.json').write_text(json.dumps(out, indent=1))
for key in out:
    a = out[key]['all']; print(key, a)
for L in out['ensemble']['league']: print(L, out['elo']['league'][L], out['ensemble']['league'][L])
for y in out['ensemble']['year']: print(y, out['ensemble']['year'][y])
