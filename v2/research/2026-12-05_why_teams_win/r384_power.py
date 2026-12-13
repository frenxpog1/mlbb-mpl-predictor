"""Round 409: power of the pre-registered R384 check (frozen c .1, early series = either team < 5 series in the
tournament, ensemble logit + c * last-residual difference) on future seasons. Per-series dLL (R384 minus ensemble) on
2022-26 early domestic series; a pseudo-season = one tournament drawn per league (with replacement) from that league's
2022-26 tournaments. Effect sizes: observed (no shift) and per-series dLL re-centred to a target mean E. Decision rule
as watch_first5.py: mean dLL < 0 and one-sided tournament-bootstrap p < .05, n >= 30. Reports power after 1-4 years
(2 tournaments = 2 MPL seasons per league per year, as in 2022-26)."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events, ll

R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
last = {}; cnt = collections.Counter(); D = collections.defaultdict(list); tl = {}
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    early = min(cnt[t0], cnt[t1]) < 5
    y = int(R[s]['y']); p = float(R[s]['ensemble']); d = last.get(t0, 0.) - last.get(t1, 0.)
    if early and R[s]['year'] >= '2022':
        D[R[s]['tournament']].append(ll(sg(lg(p) + .1 * d), y) - ll(p, y)); tl[R[s]['tournament']] = R[s]['league']
    last[t0] = y - p; last[t1] = -(y - p); cnt[t0] += 1; cnt[t1] += 1
by_lg = collections.defaultdict(list)
for t, L in tl.items(): by_lg[L].append(t)
allv = np.concatenate([np.array(v) for v in D.values()]); obs = float(allv.mean())
per_year = collections.Counter(R[s]['year'] for s in R if R[s]['year'] >= '2022')
tours_per_year = {L: round(len(ts) / 5, 2) for L, ts in by_lg.items()}
def decide(groups, rng, B=400):
    sums = np.array([g.sum() for g in groups]); ns = np.array([len(g) for g in groups])
    if ns.sum() < 30 or sums.sum() >= 0: return False
    idx = rng.integers(0, len(groups), size=(B, len(groups)))
    bs = sums[idx].sum(1) / ns[idx].sum(1)
    return (bs >= 0).mean() < .05
def power(E, seasons, per_league, sims=1000, seed=409):
    rng = np.random.default_rng(seed)
    arr = {t: np.array(v) - (obs - E if E is not None else 0.) for t, v in D.items()}
    hits = 0
    for _ in range(sims):
        G = [arr[by_lg[L][rng.integers(len(by_lg[L]))]] for L in by_lg for _ in range(seasons * per_league)]
        hits += decide(G, rng)
    return round(hits / sims, 3)
out = dict(observed_early_dll=round(obs, 5), n_early_2022_26=int(len(allv)), tournaments=len(D),
           tournaments_per_league_year=tours_per_year, mean_early_per_tournament=round(len(allv) / len(D), 1), power={})
for name, E in (('observed_-0.0021', None), ('E_-0.0008', -0.0008), ('E_-0.0013', -0.0013), ('E_-0.0030', -0.0030), ('E_0_false_alarm', 0.0)):
    out['power'][name] = {f'{k}_years_({2*k}_seasons)': power(E, k, 2) for k in (1, 2, 3, 4)}
    print(name, out['power'][name], flush=True)
(HERE / 'out_r384_power.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
