"""Round 234: mid-series substitutions (MLBBHub per-map players, PH/MY/ID S17-18; credit: Data: MLBBHub (mpl.mlbbhub.com)).
A sub = a team's five on map k (k >= 2) differs from its own five on map k-1. Effect on map k beyond the live model
(pre-series ensemble + score + side + stomp) as offset; split by reactive (team lost map k-1) vs not, and by whether the
incoming player is a regular (in the team's usual five before the series) or an outsider."""
import collections, json, math, random, sys
src = open(__file__.replace('subs_hub.py', 'lineup_hub.py')).read().split("if __name__ == '__subs__': raise SystemExit")[0]
g = {'__file__': __file__.replace('subs_hub.py', 'lineup_hub.py'), '__name__': 'lineup_hub_part'}; exec(compile(src, 'lineup_hub.py', 'exec'), g)
SR, L, HERE = g['SR'], g['L'], g['HERE']
R = []
for x in SR:
    if x['pre'] is None: continue
    bo, rows = x['bo'], x['rows']; need = bo // 2 + 1; a = b = 0; prev = None
    for k, r in enumerate(rows):
        if a >= need or b >= need: break
        if prev is not None:
            pm, last = (prev['mins'], 'A' if prev['y'] else 'B') if prev['mins'] is not None else (None, None)
            p = L.live_odds(x['pre'], bo, a, b, r['side'], None, None, pm, last)[0]
            sub = {}
            for T in ('A', 'B'):
                cur, old = r['lu'].get(T), prev['lu'].get(T)
                if not cur or not old or len(cur) != 5 or len(old) != 5: sub[T] = None; continue
                new = set(cur) - set(old)
                if not new: sub[T] = (0, None, None); continue
                lost = (prev['y'] == 0) if T == 'A' else (prev['y'] == 1)
                us = x['usual'][T]; reg = None if us is None else all(p in us for p in new)
                sub[T] = (1, lost, reg)
            if sub['A'] is not None and sub['B'] is not None:
                R.append(dict(sid=x['s']['match_id'], reg=x['s']['region'], p=p, y=r['y'], sA=sub['A'], sB=sub['B']))
        a += r['y']; b += 1 - r['y']; prev = r
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
def cell(sel):
    """team-view residual pts for subbing teams matching sel(lost, regular), opponents not subbing."""
    d = []
    for r in R:
        for T, o, sign in (('A', 'B', 1), ('B', 'A', -1)):
            st, so = r['s' + T], r['s' + o]
            if st[0] == 1 and so[0] == 0 and sel(st[1], st[2]):
                d.append((r['sid'], sign * (r['y'] - r['p']), r))
    if not d: return dict(n=0)
    by = collections.defaultdict(list)
    for sid, v, _ in d: by[sid].append(v)
    ks = list(by); rnd = random.Random(11); bs = []
    for _ in range(2000):
        vs = [v for k in (rnd.choice(ks) for _ in ks) for v in by[k]]; bs.append(sum(vs) / len(vs))
    bs.sort(); m = sum(v for _, v, _ in d) / len(d)
    exp_win = sum((r['p'] if s > 0 else 1 - r['p']) for (_, v, r), s in zip(d, [1 if r['sA'][0] == 1 and r['sB'][0] == 0 else -1 for _, _, r in d])) / len(d)
    return dict(n=len(d), vs_expected_pts=round(100 * m, 1), ci_pts=[round(100 * bs[50], 1), round(100 * bs[1949], 1)], expected_win=round(exp_win, 3))
res = dict(maps_k2plus=len(R), team_maps_with_sub=sum((r['sA'][0] == 1) + (r['sB'][0] == 1) for r in R),
           any_sub=cell(lambda l, g_: True), reactive_after_loss=cell(lambda l, g_: l), after_win=cell(lambda l, g_: not l),
           regular_in=cell(lambda l, g_: g_ is True), outsider_in=cell(lambda l, g_: g_ is False),
           by_region={rg: dict(n=sum(1 for r in R if r['reg'] == rg), subs=sum((r['sA'][0] == 1) + (r['sB'][0] == 1) for r in R if r['reg'] == rg)) for rg in ('ph', 'id', 'my')},
           note='pts = subbing team result minus live-model expectation (opponent not subbing on that map); CI series bootstrap 95%.')
(HERE / 'out_subs_hub.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
