"""Round 117: survival analysis of streaks within a team-season (domestic, rolling ensemble predictions 2019-26).
(a) Discrete-time hazard: P(lose next series) = logistic(offset logit(1-p) + b * streak state), states = current win
streak 3+, loss streak 3+, just lost after a 4+ win streak ('first loss'), weeks-into-season third; fitted all years with
the offset (a residual test), cluster bootstrap by team-season. (b) Longest win streak per team-season vs 2,000 Monte
Carlo seasons from the model probabilities (independent series): mean, and the PIT distribution (are real streaks
longer or shorter than independence implies?)."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events
E = {e['sid']: e for e in events()}
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
seas = collections.defaultdict(list)
for r in R:
    e = E[r['sid']]; p = float(r['ensemble']); y = int(r['y'])
    seas[(r['tournament'], e['teams'][0])].append((e['day'], e['order'], p, y)); seas[(r['tournament'], e['teams'][1])].append((e['day'], e['order'], 1 - p, 1 - y))
lg = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6)))
rows = []
for k, s in seas.items():
    s.sort(); n = len(s); w = l = 0; best = 0; first_loss_flag = 0
    for i, (_, _, p, y) in enumerate(s):
        rows.append(dict(k=k, off=lg(p), y=y, w3=int(w >= 3), l3=int(l >= 3), fl=first_loss_flag, third=min(2, 3 * i // max(n, 1))))
        first_loss_flag = int(y == 0 and w >= 4)
        w, l = (w + 1, 0) if y else (0, l + 1)
def fitb(rs, cols):
    b = np.zeros(len(cols) + 1)
    X = np.array([[1] + [r[c] for c in cols] for r in rs], float); o = np.array([r['off'] for r in rs]); y = np.array([r['y'] for r in rs])
    for _ in range(25):
        p = 1 / (1 + np.exp(-(o + X @ b))); g = X.T @ (y - p); H = (X * (p * (1 - p))[:, None]).T @ X + 1e-6 * np.eye(len(b)); b += np.linalg.solve(H, g)
    return b
cols = ['w3', 'l3', 'fl']; b = fitb(rows, cols)
keys = list(seas); idx = collections.defaultdict(list)
for i, r in enumerate(rows): idx[r['k']].append(i)
rnd = random.Random(117); bs = []
for _ in range(300):
    ks = [rnd.choice(keys) for _ in keys]; bs.append(fitb([rows[i] for k in ks for i in idx[k]], cols))
bs = np.array(bs)
out = dict(n_series_team=len(rows), team_seasons=len(seas),
           hazard_terms={c: dict(coef_logit=round(float(b[j + 1]), 3), ci=[round(float(np.percentile(bs[:, j + 1], 2.5)), 3), round(float(np.percentile(bs[:, j + 1], 97.5)), 3)],
                                 n=sum(r[c] for r in rows)) for j, c in enumerate(cols)})
# descriptive residuals
for c in cols:
    S = [r for r in rows if r[c]]; out['hazard_terms'][c]['won'] = round(float(np.mean([r['y'] for r in S])), 3); out['hazard_terms'][c]['expected'] = round(float(np.mean([1 / (1 + math.exp(-r['off'])) for r in S])), 3)
# (b) longest streak vs Monte Carlo
def longest(ys):
    m = c = 0
    for y in ys: c = c + 1 if y else 0; m = max(m, c)
    return m
pit = []; real = []; sim_mean = []; rng = np.random.default_rng(117)
for k, s in seas.items():
    if len(s) < 8: continue
    ps = np.array([x[2] for x in s]); obs = longest([x[3] for x in s]); sims = [longest(rng.random(len(ps)) < ps) for _ in range(2000)]
    sims = np.array(sims); pit.append(float((sims < obs).mean() + 0.5 * (sims == obs).mean())); real.append(obs); sim_mean.append(float(sims.mean()))
pit = np.array(pit)
out['longest_streak'] = dict(team_seasons=len(pit), real_mean=round(float(np.mean(real)), 2), sim_mean=round(float(np.mean(sim_mean)), 2),
                             pit_mean=round(float(pit.mean()), 3), pit_se=round(float(pit.std() / math.sqrt(len(pit))), 3),
                             pit_deciles=[round(float(v), 3) for v in np.histogram(pit, bins=5, range=(0, 1))[0] / len(pit)])
(HERE / 'out_streaks.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
