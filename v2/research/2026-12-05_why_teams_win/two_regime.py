"""Round 255: per-team two-regime season start (idea from lit dive 9, R249; target = R213 gap in returning teams'
first 5-10 series). Domestic leagues only, walk-forward by day.
  carry Elo : series Elo (k 32), team identity across seasons by league + name, rating x0.7 at a new season
  reset Elo : every team starts at 0 each season (k_reset)
  mixture   : each team-season carries P(carry regime) = w, prior w0, updated after each series by the likelihood of
              its result under each regime (tempered by tau); team rating = w*carry + (1-w)*reset
Applied to the official rolling ensemble as a logit shift: logit(ens) + (logit p_mix - logit p_carry).
Hyper-parameters (w0, k_reset, tau) chosen on 2019-22, scored on 2023-26 (all series and teams' first 10 series of a
season). Series bootstrap CI. Report only (2026-12-07)."""
import collections, csv, itertools, json, math, random
from common import HERE, events, ll
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
E = lambda a, b: 1 / (1 + 10 ** ((b - a) / 400))
ENS = {r['sid']: (float(r['ensemble']), r['year']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
EV = sorted([e for e in events() if e['kind'] == 'domestic' and e['sid'] in ENS], key=lambda e: e['day'])

def run(w0, k_reset, tau, k=32, regress=0.7):
    C, R, W, season, nser = {}, {}, {}, {}, collections.Counter(); out = []
    for day, g in itertools.groupby(EV, key=lambda e: e['day']):
        g = list(g); upd = []
        for e in g:
            ids = [(e['league'], t.split('|')[-1].casefold()) for t in e['teams']]
            for i in ids:
                if season.get(i) != e['tournament']:
                    C[i] = regress * C.get(i, 0.); R[i] = 0.; W[i] = w0 if i in season else 0.0; season[i] = e['tournament']; nser[i] = 0
            a, b = ids
            pc = E(C[a], C[b]); pr = E(R[a], R[b])
            ra = W[a] * C[a] + (1 - W[a]) * R[a]; rb = W[b] * C[b] + (1 - W[b]) * R[b]; pm = E(ra, rb)
            y = int(e['s1'] > e['s2']); p0, yr = ENS[e['sid']]
            pa = sg(lg(min(max(p0, 1e-4), 1 - 1e-4)) + lg(min(max(pm, 1e-4), 1 - 1e-4)) - lg(min(max(pc, 1e-4), 1 - 1e-4)))
            out.append(dict(sid=e['sid'], year=yr, y=y, ens=p0, adj=pa, early=min(nser[a], nser[b]) < 10 and (W[a] > 0 or W[b] > 0)))
            upd.append((a, b, y, pc, pr))
        for a, b, y, pc, pr in upd:
            for i, sgn in ((a, 1), (b, -1)):
                lc = pc if (y == 1) == (sgn == 1) else 1 - pc; lr = pr if (y == 1) == (sgn == 1) else 1 - pr
                if 0 < W[i] < 1:
                    o = math.log(W[i] / (1 - W[i])) + tau * (math.log(lc) - math.log(lr)); W[i] = min(max(sg(o), 1e-3), 1 - 1e-3)
                nser[i] += 1
            C[a] += k * (y - pc); C[b] -= k * (y - pc); R[a] += k_reset * (y - pr); R[b] -= k_reset * (y - pr)
    return out
def score(rows, key): return sum(ll(min(max(r[key], 1e-4), 1 - 1e-4), r['y']) for r in rows) / len(rows)
grid = []
for w0, kr, tau in itertools.product((0.5, 0.7, 0.85, 0.95), (32, 48, 64), (0.5, 1.0)):
    rows = [r for r in run(w0, kr, tau) if r['year'] < '2023']
    grid.append((score(rows, 'adj') - score(rows, 'ens'), w0, kr, tau))
grid.sort(); best = grid[0]
rows = [r for r in run(*best[1:]) if r['year'] >= '2023']
def cmp(sub):
    d = [ll(min(max(r['adj'], 1e-4), 1 - 1e-4), r['y']) - ll(min(max(r['ens'], 1e-4), 1 - 1e-4), r['y']) for r in sub]
    rng = random.Random(255); bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    return dict(n=len(sub), d_ll=round(sum(d) / len(d), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)],
                acc_ens=round(sum((r['ens'] > .5) == r['y'] for r in sub) / len(sub), 4), acc_adj=round(sum((r['adj'] > .5) == r['y'] for r in sub) / len(sub), 4))
out = dict(tuned_on='2019-22', best=dict(w0=best[1], k_reset=best[2], tau=best[3], train_d_ll=round(best[0], 4)),
           grid_top5=[dict(d=round(g[0], 4), w0=g[1], k_reset=g[2], tau=g[3]) for g in grid[:5]],
           test_all=cmp(rows), test_early=cmp([r for r in rows if r['early']]), test_rest=cmp([r for r in rows if not r['early']]))
(HERE / 'out_two_regime.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
