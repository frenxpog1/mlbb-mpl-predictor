"""Round 400: innovation-whiteness diagnostic for R384. For c in C, walk-forward adjusted predictions on early series
(either team < 5 series this tournament); mode 'recursive' feeds back residuals of the ADJUSTED prediction, mode 'plain'
of the unadjusted ensemble (as R384). Lag-1 autocorrelation of each team's consecutive early residuals (adjusted), per
period, with a within-team-tournament permutation null (1000 reps). Diagnostic only; frozen c .1 unchanged."""
import collections, csv, json, math, random
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
EV = [e for e in events() if e['sid'] in R]
def run(c, recursive):
    last = {}; cnt = collections.Counter(); seq = collections.defaultdict(list); L = collections.defaultdict(list)
    for e in EV:
        s = e['sid']; t0, t1 = [(e['tournament'], t) for t in e['teams']]
        y = int(R[s]['y']); p0 = float(R[s]['ensemble']); early = min(cnt[t0], cnt[t1]) < 5
        p = sg(lg(p0) + (c * (last.get(t0, 0.) - last.get(t1, 0.)) if early else 0.))
        per = '2019_21' if R[s]['year'] <= '2021' else '2022_26'
        if early: L[per].append(ll(p, y))
        r = y - (p if recursive else p0)
        ra = y - p
        for t, sgn in ((t0, 1), (t1, -1)):
            if cnt[t] < 5: seq[(per, t)].append(sgn * ra)
        last[t0], last[t1] = r, -r; cnt[t0] += 1; cnt[t1] += 1
    out = {}
    for per in ('2019_21', '2022_26'):
        S = [v for k, v in seq.items() if k[0] == per and len(v) > 1]
        def ac(S):
            P = [(a, b) for v in S for a, b in zip(v, v[1:])]; X, Y = zip(*P)
            mx, my = sum(X) / len(X), sum(Y) / len(Y)
            return sum((x - mx) * (y - my) for x, y in P) / math.sqrt(sum((x - mx) ** 2 for x in X) * sum((y - my) ** 2 for y in Y))
        a = ac(S); rnd = random.Random(400); null = []
        for _ in range(1000):
            null.append(ac([rnd.sample(v, len(v)) for v in S]))
        mn = sum(null) / len(null)
        out[per] = dict(lag1=round(a, 4), null_mean=round(mn, 4), excess=round(a - mn, 4), p_one_sided=round(sum(x >= a for x in null) / len(null), 3),
                        early_ll=round(sum(L[per]) / len(L[per]), 5))
    return out
res = {f'{m}_c{c}': run(c, m == 'recursive') for m in ('plain', 'recursive') for c in (0, .1, .2, .3)}
(HERE / 'out_whiteness_r384.json').write_text(json.dumps(res, indent=1))
for k, v in res.items(): print(k, v)
