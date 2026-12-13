"""Round 411: stack the frozen season-start items on 2022-26 domestic rolling predictions, no retuning.
S1 = transfer-filled priors (R87-88; out_rolling_predictions_transfer_r88.csv ensemble, Elo half swapped, EB-K same).
S2 = two-season player memory (R27; two_season.py ens_two, run here unchanged, per-league-year walk-forward tuning).
R384 = early last-series residual feedback, c .1 frozen, residuals of whatever base is being scored.
Stack of S1+S2 = ensemble logit + (S1 - ens) + (S2 - ens) logit deltas (each replaces only the Elo half, so deltas
are on the same half). Scored vs the plain ensemble on all 2022-26 series and on early series (either team < 5 series
in the tournament), tournament bootstrap; additivity check = stacked gain vs sum of single gains."""
import collections, csv, json, math, random, runpy, io, contextlib
from common import HERE, events, ll

lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
B = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
T = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions_transfer_r88.csv'))}
with contextlib.redirect_stdout(io.StringIO()):
    ns = runpy.run_path(str(HERE / 'two_season.py'), run_name='two_season_r411')
TW = {s: r['ens_two'] for s, r in ns['rows'].items()}
ev = events()
base = {}
for s, r in B.items():
    if r['year'] < '2022' or s not in TW or s not in T: continue
    e0 = lg(float(r['ensemble']))
    base[s] = dict(ens=e0, s1=lg(T[s]), s2=lg(TW[s]), s12=e0 + (lg(T[s]) - e0) + (lg(TW[s]) - e0))
models = ['ens', 's1', 's2', 's12']
# R384 feedback on each base (residuals from that base's own predictions)
rows = {s: dict(y=int(B[s]['y']), t=B[s]['tournament'], **{m: v for m, v in base[s].items()}) for s in base}
for m in models:
    last = {}; cnt = collections.Counter()
    for e in ev:
        s = e['sid']
        if s not in B: continue
        t0, t1 = [(e['tournament'], t) for t in e['teams']]
        early = min(cnt[t0], cnt[t1]) < 5
        y = int(B[s]['y'])
        if s in rows:
            rows[s]['early'] = early
            rows[s][m + '+r384'] = rows[s][m] + (.1 * (last.get(t0, 0.) - last.get(t1, 0.)) if early else 0.)
            p = sg(rows[s][m])
        else:
            p = float(B[s]['ensemble'])
        last[t0] = y - p; last[t1] = -(y - p); cnt[t0] += 1; cnt[t1] += 1
def boot(V, m, seed=411):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']))
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    acc = sum((sg(r[m]) > .5) == r['y'] for r in V) / len(V)
    return dict(d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                p_one=round(sum(x >= 0 for x in bs) / len(bs), 3), acc=round(acc, 4))
V = list(rows.values()); VE = [r for r in V if r['early']]
cands = ['s1', 's2', 's12', 'ens+r384', 's1+r384', 's2+r384', 's12+r384']
out = dict(n_all=len(V), n_early=len(VE), base_acc_all=round(sum((sg(r['ens']) > .5) == r['y'] for r in V) / len(V), 4),
           all={m: boot(V, m) for m in cands}, early={m: boot(VE, m) for m in cands})
for k in ('all', 'early'):
    d = out[k]; out[k]['additivity'] = dict(sum_singles=round(d['s1']['d_ll'] + d['s2']['d_ll'] + d['ens+r384']['d_ll'], 5),
                                            full_stack=d['s12+r384']['d_ll'])
cor = lambda a, b: (lambda xs, ys: sum((x - sum(xs) / len(xs)) * (y - sum(ys) / len(ys)) for x, y in zip(xs, ys)) /
                    math.sqrt(sum((x - sum(xs) / len(xs)) ** 2 for x in xs) * sum((y - sum(ys) / len(ys)) ** 2 for y in ys)))(
    [r[a] - r['ens'] for r in VE], [r[b] - r['ens'] for r in VE])
out['early_delta_corr'] = dict(s1_s2=round(cor('s1', 's2'), 3), s1_r384=round(cor('s1', 'ens+r384'), 3), s2_r384=round(cor('s2', 'ens+r384'), 3))
(HERE / 'out_season_start_stack.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# power of the full stack on early series (same pseudo-year scheme as r384_power.py: 2 tournaments per league/year)
import numpy as np
D = collections.defaultdict(list); TL = {B[s]['tournament']: B[s]['league'] for s in rows}
for r in VE: D[r['t']].append(ll(sg(r['s12+r384']), r['y']) - ll(sg(r['ens']), r['y']))
byl = collections.defaultdict(list)
for t in D: byl[TL[t]].append(t)
arr = {t: np.array(v) for t, v in D.items()}; rng = np.random.default_rng(411)
def dec(G, B_=400):
    su = np.array([g.sum() for g in G]); n = np.array([len(g) for g in G])
    if n.sum() < 30 or su.sum() >= 0: return False
    i = rng.integers(0, len(G), size=(B_, len(G))); return ((su[i].sum(1) / n[i].sum(1)) >= 0).mean() < .05
pw = {}
for yrs in (0.5, 1, 2):
    k = max(1, int(2 * yrs)); pw[f'{yrs}_years'] = round(sum(dec([arr[byl[L][rng.integers(len(byl[L]))]] for L in byl for _ in range(k)]) for _ in range(1000)) / 1000, 3)
out['stack_power_early'] = pw
(HERE / 'out_season_start_stack.json').write_text(json.dumps(out, indent=1)); print('power', pw)
