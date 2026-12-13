"""Round 392: league-specific sign of the R384 early residual feedback (is MPL SG mean-reverting?). Frame of
residual_feedback.py. c_L tuned per league on 2019-21 (grid C), scored 2022-26 per league and pooled vs pooled c .1
(tournament bootstrap). Plus early lag-1 residual autocorrelation per league and year (team's consecutive early series)."""
import collections, csv, json, math, random
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
C = [-.3, -.2, -.1, -.05, 0, .05, .1, .2, .3]
last = {}; cnt = collections.Counter(); rows = []; pairs = collections.defaultdict(list)
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    y = int(R[s]['y']); p = float(R[s]['ensemble']); L = R[s]['league']; yr = R[s]['year']
    rows.append(dict(t=R[s]['tournament'], lg=L, yr=yr, y=y, p=p, early=min(cnt[t0], cnt[t1]) < 5, d=last.get(t0, 0.) - last.get(t1, 0.)))
    r = y - p
    for t, rr in ((t0, r), (t1, -r)):
        if cnt[t] < 5 and t in last: pairs[(L, yr)].append((last[t], rr))
    last[t0], last[t1] = r, -r; cnt[t0] += 1; cnt[t1] += 1
f = lambda r, c: sg(lg(r['p']) + (c * r['d'] if r['early'] else 0.))
sc = lambda V, c: sum(ll(f(r, c), r['y']) for r in V) / len(V)
def boot(V, g, h):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(g(r), r['y']) - ll(h(r), r['y']))
    T = list(by); rnd = random.Random(392)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def corr(P):
    if len(P) < 10: return None
    X, Y = zip(*P); mx, my = sum(X) / len(X), sum(Y) / len(Y)
    den = math.sqrt(sum((x - mx) ** 2 for x in X) * sum((y - my) ** 2 for y in Y))
    return round(sum((x - mx) * (y - my) for x, y in P) / den, 3) if den else None
LG = sorted({r['lg'] for r in rows}); out = {'per_league': {}}
cL = {}
for L in LG:
    tr = [r for r in rows if r['lg'] == L and r['yr'] <= '2021']; te = [r for r in rows if r['lg'] == L and r['yr'] >= '2022' and r['early']]
    cL[L] = min(C, key=lambda c: sc(tr, c)) if tr else .1
    # sign check on test: best c on 2022-26 (descriptive only)
    out['per_league'][L] = dict(c_tuned_2019_21=cL[L], n_train=len(tr), c_best_2022_26_descriptive=min(C, key=lambda c: sc(te, c)),
                                own_c_vs_base=boot(te, lambda r, c=cL[L]: f(r, c), lambda r: r['p']),
                                own_c_vs_pooled=boot(te, lambda r, c=cL[L]: f(r, c), lambda r: f(r, .1)),
                                autocorr_by_year={y: corr(pairs[(L, y)]) for y in sorted({k[1] for k in pairs if k[0] == L})})
E = [r for r in rows if r['yr'] >= '2022' and r['early']]
out['pooled_per_league_c_vs_pooled_c'] = boot(E, lambda r: f(r, cL[r['lg']]), lambda r: f(r, .1))
(HERE / 'out_residual_sg.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
