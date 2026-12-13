"""Round 432: production-weighted returning share for MPL ID (id-mpl.com box scores S9-S18, v2/data/multi_league/
idmpl_2026-12-05). List slots in players.csv are not role-ordered (mean gold share .19-.21 per slot), so the role proxy
is each player's within-team rank by gold share in that game. Production per game = (gold share - mean share at that
rank) + (damage share - mean damage share at that rank); per player per tournament = mean over games (>= 5 games).
At each ID tournament, for each team (Liquipedia roster card from events()), ret_same = sum of last ID tournament's
production of card players who were on a same-named team, ret_any = sum for card players with any previous-season
production, head_same = count of returning same-team players. Term c * (x_A - x_B) added to the frozen S4 logit
('s12+r384') on ID early series; c fit on 2022-23, scored 2024-26 and leave-one-season-out; tournament bootstrap."""
import collections, csv, json, math, random
norm = lambda x: ''.join(ch for ch in x.split(':', 1)[-1].casefold() if ch.isalnum())
from common import HERE, events, ll
D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'
P = list(csv.DictReader(open(D / 'players.csv'))); L = {r['match_id']: r for r in csv.DictReader(open(D / 'links.csv'))}
games = collections.defaultdict(list)
for r in P: games[(r['match_id'], r['game'], r['side'])].append(r)
f = lambda x: float(x or 0)
rank_g = collections.defaultdict(list); rank_d = collections.defaultdict(list); per = []
for k, rs in games.items():
    if k[0] not in L or len(rs) != 5: continue
    tg = sum(f(r['gold']) for r in rs); td = sum(f(r['damage']) for r in rs)
    if tg <= 0 or td <= 0: continue
    srt = sorted(rs, key=lambda r: -f(r['gold']))
    for i, r in enumerate(srt):
        gs, ds = f(r['gold']) / tg, f(r['damage']) / td; rank_g[i].append(gs); rank_d[i].append(ds)
        per.append((L[k[0]]['tournament'], norm(r['player']), i, gs, ds))
mg = {i: sum(v) / len(v) for i, v in rank_g.items()}; md = {i: sum(v) / len(v) for i, v in rank_d.items()}
prod = collections.defaultdict(list)
for t, p, i, gs, ds in per: prod[(t, p)].append((gs - mg[i]) + (ds - md[i]))
prod = {k: sum(v) / len(v) for k, v in prod.items() if len(v) >= 5}
snum = lambda t: int(t.rsplit(' ', 1)[1]) if t.startswith('MPL/Indonesia/Season') else None
ev = events(); card = {}; team_of = collections.defaultdict(set)
for e in ev:
    if e['tournament'].startswith('MPL/Indonesia/Season'):
        for i, t in enumerate(e['teams']):
            card[t] = [norm(p) for p in e['players'][i] if p]
            for p in card[t]: team_of[(e['tournament'], p)].add(t.split('|', 1)[1])
feat = {}
for t, ps in card.items():
    tour, name = t.split('|', 1); s = snum(tour)
    if s is None: continue
    prev = f'MPL/Indonesia/Season {s - 1}'
    rs = [prod.get((prev, p)) for p in ps]; same = [name in team_of.get((prev, p), set()) for p in ps]
    feat[t] = dict(ret_same=sum(x for x, sm in zip(rs, same) if x is not None and sm), ret_any=sum(x for x in rs if x is not None),
                   head_same=sum(same), has_prev=any(x is not None for x in rs))
src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'pc432'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']; teams = {e['sid']: e['teams'] for e in ev}
V = []
for s, r in rows.items():
    if B[s]['league'] != 'MPL ID' or not r['early']: continue
    a, b = teams[s]
    if a not in feat or b not in feat or not (feat[a]['has_prev'] and feat[b]['has_prev']): continue
    V.append(dict(t=r['t'], y=r['y'], yr=B[s]['year'], z=r['s12+r384'], ens=r['ens'],
                  **{k: feat[a][k] - feat[b][k] for k in ('ret_same', 'ret_any', 'head_same')}))
C = [x / 10 for x in range(-30, 31)]
def fit(W, k, scale): return min(C, key=lambda c: sum(ll(sg(r['z'] + c * scale * r[k]), r['y']) for r in W))
def boot(W, k, c, scale, seed=432):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(r['z'] + c * scale * r[k]), r['y']) - ll(sg(r['z']), r['y']))
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in x) / sum(len(by[t]) for t in x) for x in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), c=c, d_ll_vs_S4=round(sum(map(sum, by.values())) / len(W), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
sd = {k: (sum(r[k] ** 2 for r in V) / len(V)) ** .5 or 1 for k in ('ret_same', 'ret_any', 'head_same')}
tr = [r for r in V if r['yr'] <= '2023']; te = [r for r in V if r['yr'] >= '2024']
out = dict(n_id_early_with_feats=len(V), n_players_with_prod=len(prod), rank_mean_gold_share={i: round(v, 3) for i, v in mg.items()}, feats={})
for k in ('ret_same', 'ret_any', 'head_same'):
    s1 = 1 / sd[k]; c = fit(tr, k, s1)
    loso = collections.defaultdict(list); tours = sorted({r['t'] for r in V})
    for T in tours:
        cT = fit([r for r in V if r['t'] != T], k, s1)
        for r in V:
            if r['t'] == T: loso[T].append(ll(sg(r['z'] + cT * s1 * r[k]), r['y']) - ll(sg(r['z']), r['y']))
    out['feats'][k] = dict(c_per_sd_2022_23=c, test_2024_26=boot(te, k, c, s1),
                           loso_d_ll=round(sum(map(sum, loso.values())) / sum(map(len, loso.values())), 5))
(HERE / 'out_prod_continuity.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
