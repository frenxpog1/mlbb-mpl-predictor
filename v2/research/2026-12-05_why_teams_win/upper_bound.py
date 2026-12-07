"""Round 126: upper-bound study. How much would the live model gain from (a) perfect pre-match strength or (b) a perfect
hero-strength model? Oracles use hindsight (future data) on purpose; they are ceilings, never models.
(a) Hindsight strength: per tournament, each team's map win rate with the current series removed (shrunk 2/4), logit
difference replaces the pre-series map logit. (b) Hindsight hero form: each hero's win rate on all core+extra maps within
+-60 days of the map (future included), current series removed, shrink 40, replaces rolling hero form.
Live map model as round 102; rolling by year 2023-26; series accuracy after map 1 via independent-maps formula."""
import collections, csv, json, math, bisect
import numpy as np
from common import HERE, ll, events
from live_states import map_p, win_from
from draft_features import load_maps, walk, lg, SNAP
from live_calibration import fit
from hero_alias import canon_maps
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = {e['sid']: e for e in events()}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
feat = walk(allc, shrink=(40, 10, 3))[0]
# (b) hindsight hero form
H = collections.defaultdict(list)  # hero -> list of (day, sid, win)
for m in allc:
    for hs, w in ((m['a'], m['y']), (m['b'], 1 - m['y'])):
        for h in hs: H[h].append((m['day'], m['sid'], w))
for h in H: H[h].sort()
days = {h: [t[0] for t in v] for h, v in H.items()}
def hrate(h, d, sid):
    v = H.get(h, []); i, j = bisect.bisect_left(days.get(h, []), d - 60), bisect.bisect_right(days.get(h, []), d + 60)
    w = g = 0
    for t in v[i:j]:
        if t[1] != sid: w += t[2]; g += 1
    return lg((w + 40) / (g + 80))
cmap = {(m['sid'], m['g']): m for m in allc}
def hform(k):
    m = cmap[k]; return sum(hrate(h, m['day'], m['sid']) for h in m['a']) - sum(hrate(h, m['day'], m['sid']) for h in m['b'])
# (a) hindsight strength
T = collections.defaultdict(lambda: [0, 0])
for e in ev.values():
    for i, t in enumerate(e['teams']):
        w = sum((x == 1) == (i == 0) for x in e['maps']); T[(e['tournament'], t)][0] += w; T[(e['tournament'], t)][1] += len(e['maps'])
def hstr(e):
    r = []
    for i, t in enumerate(e['teams']):
        w = sum((x == 1) == (i == 0) for x in e['maps']); W, G = T[(e['tournament'], t)]
        r.append(lg((W - w + 2) / (G - len(e['maps']) + 4)))
    return r[0] - r[1]
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def dmv(sid, g, lastw):
    d = dur.get((sid, g - 1)) if g > 1 else None
    return 0. if not d else (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4)
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); hs = hstr(e)
    need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            X.append(dict(sid=r['sid'], year=int(r['year']), g=i + 1, y=int(w == 1), sa=sa, sb=sb, need=need, sy=int(e['s1'] > e['s2']),
                          base=[mp, sa - sb, side.get(k, 0)] + feat[k][:2] + [dmv(r['sid'], i + 1, lastw)], hs=hs, hf=hform(k), mpp=mpp))
        sa += w == 1; sb += w != 1; lastw = w
V = {'live_model': lambda x: x['base'],
     'oracle_strength': lambda x: [x['hs']] + x['base'][1:],
     'oracle_heroes': lambda x: x['base'][:3] + [x['hf']] + x['base'][4:],
     'oracle_both': lambda x: [x['hs']] + x['base'][1:3] + [x['hf']] + x['base'][4:],
     'no_draft': lambda x: x['base'][:3] + [x['base'][5]]}
out = {'n_maps': len(X)}
for nm, f in V.items():
    P = []
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x)))))) for x in X if x['year'] == yr]
    # series prob after map>=2 states: next map p, then independent maps at this variant's map-1 implied level (use base pre-series map prob)
    s = [(x, p) for x, p in P if x['g'] > 1]
    ser = lambda x, p: p * win_from(x['mpp'], x['need'] - x['sa'] - 1, x['need'] - x['sb']) + (1 - p) * win_from(x['mpp'], x['need'] - x['sa'], x['need'] - x['sb'] - 1)
    out[nm] = dict(map_ll=round(sum(ll(p, x['y']) for x, p in P) / len(P), 4), map_acc=round(sum((p > .5) == x['y'] for x, p in P) / len(P), 4),
                   map1_acc=round(np.mean([(p > .5) == x['y'] for x, p in P if x['g'] == 1]), 4),
                   series_after_g1_acc=round(sum((ser(x, p) > .5) == x['sy'] for x, p in s) / len(s), 4), coefs=[round(float(v), 3) for v in b])
(HERE / 'out_upper_bound.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: (v if not isinstance(v, dict) else {a: b for a, b in v.items() if a != 'coefs'}) for k, v in out.items()}, indent=1))
