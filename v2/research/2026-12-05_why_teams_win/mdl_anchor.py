"""Round 467: out-of-domain replication of the A441 persistent-anchor idea on MDL (development leagues).
Walk-forward series Elo per league (k, season regress tuned on MDL ID tournaments starting before 2022). Each team's
start-of-tournament prior = its carried (regressed) rating at its first series of the tournament. Anchor:
logit = (1-w)*elo_logit + w*prior_logit once both teams have >= n0 series in the tournament. w, n0 tuned on MDL ID <2022;
frozen w .1 / n0 10 (A441 spec) also reported. Test: MDL ID 2022-26 + MDL PH 2023-26 late series, tournament bootstrap."""
import collections, csv, json, math, random, re
from pathlib import Path
H = Path(__file__).parent; V = H.parents[1]
SRC = V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_extra/series.csv'
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.casefold())
rows = [r for r in csv.DictReader(open(SRC, encoding='utf-8')) if r['league'] in ('MDL Indonesia', 'MDL Philippines')
        and r['status'] == 'played' and r['winner'] in ('1', '2') and r['stage_type'] != 'qualifier' and r['date']]
rows.sort(key=lambda r: (r['date'], r['series_id']))
tstart = {}
for r in rows: tstart.setdefault(r['tournament'], r['date'][:10])
C = math.log(10) / 400
def run(k, reg):
    out = []
    for lg in ('MDL Indonesia', 'MDL Philippines'):
        R = collections.defaultdict(float); seen = {}; cnt = collections.Counter(); prior = {}; cur = None
        for r in (x for x in rows if x['league'] == lg):
            t = r['tournament']
            if t != cur:
                cur = t; seen = {}
                for a in R: R[a] *= reg
            a, b = norm(r['team1_key']), norm(r['team2_key'])
            for x in (a, b):
                if x not in seen: seen[x] = 1; prior[(t, x)] = R[x]; cnt[(t, x)] = 0
            e = (R[a] - R[b]) * C; pz = (prior[(t, a)] - prior[(t, b)]) * C
            y = int(r['winner'] == '1')
            out.append(dict(lg=lg, t=t, yr=int(tstart[t][:4]), y=y, e=e, pz=pz, n=min(cnt[(t, a)], cnt[(t, b)])))
            p = 1 / (1 + math.exp(-e)); d = k * (y - p); R[a] += d; R[b] -= d
            cnt[(t, a)] += 1; cnt[(t, b)] += 1
    return out
nll = lambda y, z: math.log1p(math.exp(-z)) if y else math.log1p(math.exp(z))
tune = lambda o: [x for x in o if x['lg'] == 'MDL Indonesia' and x['yr'] < 2022]
test = lambda o: [x for x in o if (x['lg'] == 'MDL Indonesia' and x['yr'] >= 2022) or x['lg'] == 'MDL Philippines']
grid = [(k, g) for k in (16, 24, 32, 48, 64) for g in (0.3, 0.5, 0.7, 0.9, 1.0)]
k, reg = min(grid, key=lambda kg: sum(nll(x['y'], x['e']) for x in tune(run(*kg))))
O = run(k, reg)
def anch(x, w, n0): return (1 - w) * x['e'] + w * x['pz'] if x['n'] >= n0 else x['e']
W = [i / 20 for i in range(0, 11)]; N0 = (5, 10, 15)
w_t, n_t = min(((w, n) for w in W for n in N0), key=lambda wn: sum(nll(x['y'], anch(x, *wn)) for x in tune(O)))
def evaluate(w, n0, subset):
    late = [x for x in subset if x['n'] >= n0]
    d = [nll(x['y'], anch(x, w, n0)) - nll(x['y'], x['e']) for x in late]
    by = collections.defaultdict(list)
    for i, x in enumerate(late): by[x['t']].append(i)
    T = sorted(by); rnd = random.Random(467); bs = []
    for _ in range(2000):
        s = [rnd.choice(T) for _ in T]; m = sum(len(by[t]) for t in s)
        bs.append(sum(d[j] for t in s for j in by[t]) / m)
    bs.sort()
    acc = lambda z: sum((z > 0) == (x['y'] == 1) for x, z in zip(late, [anch(x, w, n0) for x in late])) / len(late)
    return dict(n=len(late), dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                acc_elo=round(sum((x['e'] > 0) == (x['y'] == 1) for x in late) / len(late), 4), acc_anchor=round(acc(None), 4),
                all_dLL=round(sum(nll(x['y'], anch(x, w, n0)) - nll(x['y'], x['e']) for x in subset) / len(subset), 5))
TE = test(O); res = dict(k=k, regress=reg, n_tune=len(tune(O)), n_test=len(TE), tuned=dict(w=w_t, n0=n_t))
res['frozen_w.1_n10'] = evaluate(0.1, 10, TE); res['tuned_spec'] = evaluate(w_t, n_t, TE)
res['by_league'] = {lg: evaluate(0.1, 10, [x for x in TE if x['lg'] == lg]) for lg in ('MDL Indonesia', 'MDL Philippines')}
res['by_year'] = {y: (lambda s: dict(n=len([x for x in s if x['n'] >= 10]), dLL=round(sum(nll(x['y'], anch(x, .1, 10)) - nll(x['y'], x['e']) for x in s if x['n'] >= 10) / max(1, len([x for x in s if x['n'] >= 10])), 5)))([x for x in TE if x['yr'] == y]) for y in sorted({x['yr'] for x in TE})}
res['w_curve_test'] = {w: round(sum(nll(x['y'], anch(x, w, 10)) - nll(x['y'], x['e']) for x in TE if x['n'] >= 10) / max(1, sum(x['n'] >= 10 for x in TE)), 5) for w in (0.05, 0.1, 0.2, 0.3, 0.5)}
json.dump(res, open(H / 'out_mdl_anchor.json', 'w'), indent=1); print(json.dumps(res, indent=1))
