"""Round 243: information arrival within a series. Domestic MPL series 2023-26 whose every map has a 5v5 draft (core +
extra layers for hero stats, strict walk-forward). Timeline of team1's series chance with the packaged live-model
arithmetic (live_model.json; stomp term left out - core maps lack durations here): pre-series (rolling ensemble ->
map chance, side unknown), then for each map: after its draft (score + side + draft form/counters), after its result.
Per step and best-of: mean |change|, series log loss and accuracy; share of the log-loss drop from drafts vs results."""
import collections, csv, json, math, sys
from common import HERE, events
from draft_features import load_maps, State
from hero_alias import canon_maps
V = HERE.parents[1]; sys.path.insert(0, str(V / 'picks'))
from draft_helper import map_p, sg, win_from
CFG = json.loads((V / 'picks/live_model.json').read_text()); c0, c1 = CFG['coefs_without_draft'], CFG['coefs_with_draft']
EX = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
maps = sorted(load_maps() + load_maps(EX), key=lambda m: (m['day'], m['sid'], m['g']))
try: maps = canon_maps(maps)
except Exception: pass
E = {e['sid']: e for e in events()}
ROLL = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
st = State(hero_half=CFG['hero_half'], pair_half=CFG['pair_half'], shrink=tuple(CFG.get('shrink', (5, 3, 3))))
F = {}; pending = []; cur = None
for m in maps:
    if m['day'] != cur:
        for p in pending: st.update(*p)
        pending = []; cur = m['day']
    if m['sid'] in ROLL: F[(m['sid'], m['g'])] = (st.features(m['a'], m['b'], m['day']), {'blue': 1, 'red': -1}.get(m['side'], 0))
    pending.append((m['a'], m['b'], m['y'], m['day']))
def ser(p, mp, sa, sb, need): return p * win_from(mp, need - sa - 1, need - sb) + (1 - p) * win_from(mp, need - sa, need - sb - 1)
T = []
for sid, pre in ROLL.items():
    e = E.get(sid)
    if not e or e['kind'] != 'domestic' or e['day'] < '2023-01-01' or e['s1'] == e['s2']: continue
    bo = e['bo']; need = bo // 2 + 1; seq = e['maps']
    if bo not in (3, 5, 7) or not seq or any((sid, g + 1) not in F for g in range(len(seq))): continue
    mp = map_p(pre, bo); z = math.log(mp / (1 - mp)); y = int(e['s1'] > e['s2'])
    tl = [('pre', pre)]; sa = sb = 0
    for g, w in enumerate(seq):
        f, s = F[(sid, g + 1)]
        p1 = sg(c1[0] + c1[1] * z + c1[2] * (sa - sb) + c1[3] * s + c1[4] * f[0] + c1[5] * f[1])
        tl.append((f'G{g + 1} draft', ser(p1, mp, sa, sb, need)))
        sa += w == 1; sb += w == 2
        if sa >= need or sb >= need: tl.append((f'G{g + 1} result', float(sa > sb))); break
        p0 = sg(c0[0] + c0[1] * z + c0[2] * (sa - sb))
        tl.append((f'G{g + 1} result', ser(p0, mp, sa, sb, need)))
    T.append(dict(bo=bo, y=y, tl=tl))
LL = lambda p, y: -math.log(min(max(p if y else 1 - p, 1e-9), 1))
out = {}
for bo in (3, 5, 7):
    S = [t for t in T if t['bo'] == bo]
    if not S: continue
    steps = collections.OrderedDict()
    for t in S:
        for i, (k, p) in enumerate(t['tl']):
            d = steps.setdefault(k, dict(n=0, ll=0., acc=0, move=0., i=i))
            d['n'] += 1; d['ll'] += LL(p, t['y']); d['acc'] += (p > .5) == t['y'] if p not in (0., 1.) else 1
            if i: d['move'] += abs(p - t['tl'][i - 1][1])
    tab = []
    for k, d in steps.items():
        if d['n'] < 30: continue
        tab.append(dict(step=k, n=d['n'], series_ll=round(d['ll'] / d['n'], 3), accuracy=round(100 * d['acc'] / d['n'], 1), mean_abs_move=round(100 * d['move'] / d['n'], 1)))
    dr = rs = 0.
    for t in S:
        for i in range(1, len(t['tl'])):
            dl = LL(t['tl'][i - 1][1], t['y']) - LL(t['tl'][i][1], t['y'])
            if 'draft' in t['tl'][i][0]: dr += dl
            else: rs += dl
    out[f'Bo{bo}'] = dict(series=len(S), timeline=tab, ll_drop_share_drafts=round(dr / (dr + rs), 3), ll_drop_share_results=round(rs / (dr + rs), 3))
(HERE / 'out_information_arrival.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
