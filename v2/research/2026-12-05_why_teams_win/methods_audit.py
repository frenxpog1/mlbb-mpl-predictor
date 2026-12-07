"""Round 105: methods audit. (1) Family-wise / FDR correction for the adopted changes against the number of candidate
tests run in rounds 1-104 (152 README findings, ~1-4 variants each: m = 152 and 300). z from the reported 95% CIs.
(2) Reliability tables + expected calibration error (10 bins) for the pre-match ensemble (series, 2022-26) and the live
map model (draft + stomp, rolling 2022-26). (3) Diebold-Mariano-style test with series-clustered variance on map log-loss
differences for the adopted live terms (draft vs none, stomp on top of draft)."""
import collections, csv, json, math
import numpy as np
from scipy.stats import norm
from common import HERE, ll
import stomp_robust as S
out = {}
# (1)
adopted = {'draft_terms_r11': (-0.0055, -0.0077, -0.0033), 'shrink_40_10_r72': (-0.0011, -0.0018, -0.0003),
           'stomp_r102': (-0.00195, -0.00318, -0.00063)}
P = {k: 2 * norm.sf(abs(d) / ((hi - lo) / 3.92)) for k, (d, lo, hi) in adopted.items()}
P['extra_stats_r53'] = 2 * norm.sf(2.4)
for m in (152, 300):
    srt = sorted(P.items(), key=lambda kv: kv[1])
    out[f'm{m}'] = {k: dict(p=float(f'{p:.2g}'), holm_pass=bool(p <= 0.05 / (m - i)), bh_pass=bool(p <= 0.05 * (i + 1) / m)) for i, (k, p) in enumerate(srt)}
# (2)
def rel(ps, ys, bins=10):
    ps, ys = np.array(ps), np.array(ys); idx = np.minimum((ps * bins).astype(int), bins - 1); rows = []; ece = 0.
    for b in range(bins):
        s = idx == b
        if s.sum(): rows.append([round(b / bins, 1), int(s.sum()), round(float(ps[s].mean()), 3), round(float(ys[s].mean()), 3)]); ece += s.sum() * abs(ps[s].mean() - ys[s].mean())
    return dict(ece=round(float(ece / len(ps)), 4), bins=rows)
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')) if r['year'] >= '2022']
out['prematch_ensemble_2022_26'] = rel([float(r['ensemble']) for r in R], [int(r['y']) for r in R])
nod = S.roll(False, range(2022, 2027))  # draft, no stomp
Z0 = lambda x: x['z'][:3]
def roll(Z):
    Pp = []
    for yr in range(2022, 2027):
        tr = [x for x in S.X if x['year'] < yr]; b = S.fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        Pp += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in S.X if x['year'] == yr]
    return Pp
none = roll(Z0); full = S.roll(True, range(2022, 2027))
out['live_map_draft_stomp_2022_26'] = rel([p for _, p in full], [x['y'] for x, _ in full])
out['live_series_after_g1'] = rel([S.ser(x, p) for x, p in full if x['g'] > 1], [x['sy'] for x, p in full if x['g'] > 1])
# (3)
def dm(A, B):
    c = collections.defaultdict(float); n = len(A)
    for (x, pa), (_, pb) in zip(A, B): c[x['sid']] += ll(pb, x['y']) - ll(pa, x['y'])
    v = np.array(list(c.values())); d = v.sum() / n; se = math.sqrt(len(v) / (len(v) - 1) * ((v - v.mean() * 0) ** 2).sum()) / n
    return dict(dLL=round(d, 5), t=round(d / se, 2), p=float(f'{2 * norm.sf(abs(d / se)):.2g}'), clusters=len(v))
out['dm_draft_vs_none'] = dm(none, nod); out['dm_stomp_on_draft'] = dm(nod, full); out['dm_draft_stomp_vs_none'] = dm(none, full)
(HERE / 'out_methods_audit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
