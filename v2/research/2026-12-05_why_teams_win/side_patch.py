"""R340: does the blue/red side edge vary by patch? (1) per-patch blue win rate 2021-26 on maps with known side,
overdispersion vs binomial (chi-square, method-of-moments tau^2). (2) walk-forward per-patch side term: blue rate so far
in the current patch (days before today), shrunk to the running all-time blue rate with k pseudo-maps; feature =
side x (logit shrunk patch rate - logit running rate), added to the adopted live map model z=[mp, score diff, side, form,
counter, stomp]; rolling 2023-26 (train 2021..prior year), series bootstrap. Built on meta_speed_stomp.py's head.
Out: out_side_patch.json."""
import bisect, collections, csv, datetime, json, math
src = open('meta_speed_stomp.py').read(); exec(src[:src.index('\nbase, b0 = roll(')])
P = sorted(datetime.date.fromisoformat(r['release_timestamp'][:10]).toordinal() for r in csv.DictReader(open(HERE.parents[2] / 'csv_data/patches.csv')))
od = lambda day: datetime.date.fromisoformat(day).toordinal()
pidx = lambda d: bisect.bisect_right(P, d) - 1
X.sort(key=lambda x: (x['day'], x['sid'], x['z'][1]))
# (1) overdispersion
cnt = collections.defaultdict(lambda: [0, 0])
for x in X:
    sd = x['z'][2]
    if sd and x['year'] >= 2021: c = cnt[pidx(od(x['day']))]; c[0] += (x['y'] == 1) == (sd == 1); c[1] += 1
ks = [k for k, v in cnt.items() if v[1] >= 20]; W = sum(cnt[k][0] for k in ks); N = sum(cnt[k][1] for k in ks); p0 = W / N
chi = sum((cnt[k][0] - cnt[k][1] * p0) ** 2 / (cnt[k][1] * p0 * (1 - p0)) for k in ks); df = len(ks) - 1
from math import lgamma
def chi2_sf(x, k):  # regularized upper gamma via series
    a = k / 2; x = x / 2; s = t = 1 / a; n = 1
    while t > 1e-12: t *= x / (a + n); s += t; n += 1
    return max(0., 1 - math.exp(-x + a * math.log(x) - lgamma(a)) * s)
nbar = N / len(ks); tau2 = max(0., (chi - df) / df * p0 * (1 - p0) / nbar)
part1 = dict(patches=len(ks), maps=N, blue_rate=round(p0, 4), chi2=round(chi, 2), df=df, p=round(chi2_sf(chi, df), 4), tau_sd_pts=round(100 * math.sqrt(tau2), 2),
             rates={str(k): [cnt[k][0], cnt[k][1]] for k in sorted(ks)})
# (2) walk-forward feature
def add(k):
    pw = collections.defaultdict(lambda: [0, 0]); gw = [0, 0]; i = 0
    days = sorted({x['day'] for x in X}); byday = collections.defaultdict(list)
    for x in X: byday[x['day']].append(x)
    for d in days:
        g = (gw[0] + 50 * .52) / (gw[1] + 50); c = pw[pidx(od(d))]; r = (c[0] + k * g) / (c[1] + k)
        for x in byday[d]: x['sp'] = x['z'][2] * (lg(r) - lg(g))
        for x in byday[d]:
            sd = x['z'][2]
            if sd: b = (x['y'] == 1) == (sd == 1); c[0] += b; c[1] += 1; gw[0] += b; gw[1] += 1
res = {}
base, _ = roll(lambda x: x['z'], X)
for k in (20, 60, 150):
    add(k); t, b1 = roll(lambda x: x['z'] + [x['sp']], X); res[f'k{k}'] = dict(cmp(base, t), coef=round(float(b1[-1]), 3))
out = dict(part1_overdispersion=part1, part2_walkforward=res)
(HERE / 'out_side_patch.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in part1.items() if k != 'rates'}, indent=1)); print(json.dumps(res, indent=1))
