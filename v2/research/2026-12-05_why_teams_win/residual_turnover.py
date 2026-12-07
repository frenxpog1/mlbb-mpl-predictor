"""Round 389 (BRAINSTORM_R387 H4+H3). Frame of residual_feedback.py (ensemble, early = either team < 5 series this
tournament, tuning 2019-21, scoring 2022-26, tournament bootstrap).
(1) Off-season turnover of a team-tournament = share of its roster-card players not on the card of the same team name
    (after '|') in its previous tournament of the same league; teams with no previous tournament = 1.0.
    c = c0 + c1 * mean turnover of the two teams; compared with R384 (c .1); R384 gain by turnover tercile.
(2) Per league: early lag-1 residual autocorrelation (team's consecutive early series) and R384 gain, beside Round-1
    strength persistence - descriptive."""
import collections, csv, json, math, random
from common import HERE, events, ll
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
card = {}; prevcard = {}; seen_t = {}; turn = {}
last = {}; cnt = collections.Counter(); rows = []; pairs = collections.defaultdict(list)
for e in events():
    for k, team in enumerate(e['teams']):
        key = (e['league'], team.split('|', 1)[1])
        if (e['tournament'], team) not in turn:
            prev = card.get(key) if seen_t.get(key) != e['tournament'] else None
            pl = set(e['players'][k]) if e['players'][k] else set()
            turn[(e['tournament'], team)] = 1.0 if not prev or not pl else len(pl - prev) / len(pl)
        if e['players'][k]: card[key] = set(e['players'][k])
        seen_t[key] = e['tournament']
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    y = int(R[s]['y']); p = float(R[s]['ensemble']); early = min(cnt[t0], cnt[t1]) < 5
    rows.append(dict(t=R[s]['tournament'], lg=R[s]['league'], yr=R[s]['year'], y=y, p=p, early=early,
                     d=last.get(t0, 0.) - last.get(t1, 0.), tv=(turn[t0] + turn[t1]) / 2))
    r = y - p
    for t, rr in ((t0, r), (t1, -r)):
        if cnt[t] < 5 and t in last and R[s]['year'] >= '2022': pairs[R[s]['league']].append((last[t], rr))
    last[t0], last[t1] = r, -r; cnt[t0] += 1; cnt[t1] += 1
f = lambda r, c0, c1: sg(lg(r['p']) + ((c0 + c1 * r['tv']) * r['d'] if r['early'] else 0.))
tr = [r for r in rows if r['yr'] <= '2021']; te = [r for r in rows if r['yr'] >= '2022']
sc = lambda V, c0, c1: sum(ll(f(r, c0, c1), r['y']) for r in V) / len(V)
def boot(V, g, h):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(g(r), r['y']) - ll(h(r), r['y']))
    T = list(by); rnd = random.Random(389)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
c0, c1 = min(((a, b) for a in (0, .05, .1, .2) for b in (0, .1, .2, .4)), key=lambda cc: sc(tr, *cc))
E = [r for r in te if r['early']]
out = dict(tuned=[c0, c1], turnover_mean_early=round(sum(r['tv'] for r in E) / len(E), 3),
           interaction_vs_base=boot(E, lambda r: f(r, c0, c1), lambda r: r['p']),
           interaction_vs_R384=boot(E, lambda r: f(r, c0, c1), lambda r: f(r, .1, 0)))
q = sorted(r['tv'] for r in E); cut = [q[len(q) // 3], q[2 * len(q) // 3]]
out['R384_by_turnover_tercile'] = {nm: boot(V, lambda r: f(r, .1, 0), lambda r: r['p']) for nm, V in (
    ('low', [r for r in E if r['tv'] < cut[0]]), ('mid', [r for r in E if cut[0] <= r['tv'] < cut[1]]), ('high', [r for r in E if r['tv'] >= cut[1]]))}
out['tercile_cuts'] = cut
PERS = {'MPL PH': .97, 'MPL ID': .97, 'MPL MY': .83, 'MPL SG': .64}
def corr(P):
    X, Y = zip(*P); mx, my = sum(X) / len(X), sum(Y) / len(Y)
    return sum((x - mx) * (y - my) for x, y in P) / math.sqrt(sum((x - mx) ** 2 for x in X) * sum((y - my) ** 2 for y in Y))
out['per_league'] = {L: dict(persistence_R1=PERS.get(L), lag1_early_autocorr=round(corr(pairs[L]), 3), n_pairs=len(pairs[L]),
                             R384_early=boot([r for r in E if r['lg'] == L], lambda r: f(r, .1, 0), lambda r: r['p'])) for L in sorted(pairs)}
(HERE / 'out_residual_turnover.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
