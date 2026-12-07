"""Round 384: within-season team residual autocorrelation (2026-12-07). For each team-season, the sequence of that
team's series residuals r = y_team - p_team (rolling 2019-26 predictions). Pooled lag-1..3 autocorrelation per model,
permutation null (shuffle order within each team-season, 2,000 perms). Positive = ratings adapt too slowly."""
import collections, csv, json, random
from common import HERE, events

R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
MODELS = ('elo', 'eb_kalman', 'ensemble')
seq = collections.defaultdict(list)   # (tournament, team) -> [(idx, {model: r}, league)]
for e in events():
    s = e['sid']
    if s not in R: continue
    y = int(R[s]['y'])
    for i, t in enumerate(e['teams']):
        sign = 1 if i == 0 else -1
        seq[(e['tournament'], t)].append(({m: sign * (y - float(R[s][m])) for m in MODELS}, R[s]['league']))


def ac(groups, m, lag):
    num = den = n = 0.
    for g in groups:
        x = [r[m] for r in g]
        den += sum(v * v for v in x); n += len(x)
        num += sum(x[i] * x[i + lag] for i in range(len(x) - lag))
    pairs = sum(max(0, len(g) - lag) for g in groups)
    return (num / pairs) / (den / n) if pairs else float('nan')


def test(groups, m, lag, perms=2000, seed=384):
    obs = ac(groups, m, lag); rng = random.Random(seed); null = []
    for _ in range(perms):
        sh = []
        for g in groups:
            g2 = g[:]; rng.shuffle(g2); sh.append(g2)
        null.append(ac(sh, m, lag))
    mu = sum(null) / len(null)
    p = sum(abs(v - mu) >= abs(obs - mu) for v in null) / len(null)
    return dict(ac=round(obs, 4), null_mean=round(mu, 4), p_two_sided=round(p, 4))


G = [[r for r, _ in v] for v in seq.values() if len(v) >= 4]
out = dict(team_seasons=len(G), series_obs=sum(map(len, G)), all={}, early={}, later={}, by_league={})
for m in MODELS:
    out['all'][m] = {f'lag{k}': test(G, m, k) for k in (1, 2, 3)}
    out['early'][m] = test([g[:5] for g in G], m, 1, 1000)
    out['later'][m] = test([g[5:] for g in G if len(g) > 7], m, 1, 1000)
for L in sorted({lg for v in seq.values() for _, lg in v}):
    GL = [[r for r, _ in v] for v in seq.values() if len(v) >= 4 and v[0][1] == L]
    out['by_league'][L] = test(GL, 'ensemble', 1, 1000)
(HERE / 'out_residual_autocorr.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
