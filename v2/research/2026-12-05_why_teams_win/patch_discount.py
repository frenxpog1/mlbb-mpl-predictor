"""Round 160: should a hero's form be discounted right after a patch that changed it? (2026-12-07)
Official patch notes: www.mobilelegends.com loads them through a signed API (server-side key), so not used (no
bypass). Source: existing patches.csv (109 patches 2019-10 to 2026-05-13, 35 with hero BUFF/NERF lists).
Per map, heroes changed by a patch released in the last W days (W=30; 14/60 in tuning view) are 'fresh'.
Variants added to the adopted live map model (pre-series map logit, score, side, form, counter, stomp):
  split : form of fresh heroes as its own term (coef < form coef => discount)
  reset : for fresh heroes replace 90-day form by since-patch form (shrink 5)  [replaces form]
  bn    : buff(+1)/nerf(-1) count of fresh heroes, team1 minus team2
Rolling 2023-26 test (maps up to 2026-05-31, patch list ends 2026-05-13), series bootstrap; tuning view 2021-22."""
import bisect, collections, csv, json, math, random
import datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, SNAP, State
from live_calibration import fit
from hero_alias import canon_maps, canon
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
PF = HERE.parents[1] / 'research/2026-11-29/MLBB-continuation/source/patches.csv'
P = []
for r in csv.DictReader(open(PF, encoding='utf-8')):
    adj = {canon(k.casefold()): v.upper() for k, v in json.loads(r['hero_adjustments'] or '{}').items()}
    if adj: P.append((dt.date.fromisoformat(r['release_timestamp'][:10]).toordinal(), adj))
P.sort(key=lambda x: x[0]); PD = [p[0] for p in P]; END = dt.date(2026, 5, 31).toordinal()
ev = events(); E = {e['sid']: e for e in ev}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
heroes_seen = {h for m in allc for h in m['a'] + m['b']}
unmatched = sorted({h for _, a in P for h in a if h not in heroes_seen})
WS = (14, 30, 60)
def fresh(d, W):
    """hero -> (direction, patch day) for heroes changed by patches released in (d-W, d]; latest patch wins."""
    out = {}; i = bisect.bisect_right(PD, d)
    for j in range(i - 1, -1, -1):
        if PD[j] <= d - W: break
        for h, v in P[j][1].items(): out.setdefault(h, ({'BUFF': 1, 'NERF': -1}.get(v, 0), PD[j]))
    return out
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
since = collections.defaultdict(list)   # hero -> [(day, win)]
for m in allc:
    if m['day'] != cur:
        for a, b, y, d in pend:
            st.update(a, b, y, d)
            for hs, w in ((a, y), (b, 1 - y)):
                for h in hs: since[h].append((d, w))
        pend = []; cur = m['day']
    d = m['day']; f = st.features(m['a'], m['b'], d); out = {'form': f[0], 'co': f[1]}
    for W in WS:
        fr = fresh(d, W)
        hf = lambda h: lg(st.hero_rate(h, d)[0])
        def sp(h):
            pday = fr[h][1]; g = [w for dd, w in since[h] if dd >= pday]; return lg((sum(g) + 5) / (len(g) + 10))
        fx = lambda hs: sum(hf(h) for h in hs if h in fr)
        rs = lambda hs: sum(sp(h) if h in fr else hf(h) for h in hs)
        bn = lambda hs: sum(fr[h][0] for h in hs if h in fr)
        out[W] = dict(split=fx(m['a']) - fx(m['b']), reset=rs(m['a']) - rs(m['b']), bn=bn(m['a']) - bn(m['b']),
                      nf=sum(h in fr for h in m['a'] + m['b']))
    feat[(m['sid'], m['g'])] = out
    pend.append((m['a'], m['b'], m['y'], d))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dayof = {(m['sid'], m['g']): m['day'] for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def rows(sid, e, mpp, year):
    out = []; mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat and dayof.get(k, 0) <= END:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            F = feat[k]
            out.append(dict(sid=sid, year=year, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0), F['form'], F['co'], dm], F=F))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
def Zf(var, W):
    if var == 'base': return lambda x: x['z']
    if var == 'split': return lambda x: x['z'] + [x['F'][W]['split']]
    if var == 'bn': return lambda x: x['z'] + [x['F'][W]['bn']]
    if var == 'reset': return lambda x: x['z'][:3] + [x['F'][W]['reset']] + x['z'][4:]
def roll(var, W=30, years=range(2023, 2027)):
    Pr = []; Z = Zf(var, W)
    for yr in years:
        tr = [x for x in X if x['year'] < yr]
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        Pr += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x)))))) for x in X if x['year'] == yr]
    return Pr
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(160); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
VARS = ('split', 'reset', 'bn')
out = {'n_maps': len(X), 'patches_with_hero_changes': len(P), 'unmatched_patch_heroes': unmatched,
       'share_maps_with_fresh_hero_W30': round(np.mean([x['F'][30]['nf'] > 0 for x in X]), 3),
       'mean_fresh_heroes_per_map_W30': round(float(np.mean([x['F'][30]['nf'] for x in X])), 2)}
out['tune_2021_22'] = {f'{v}_W{W}': cmp(roll('base', W, range(2021, 2023)), roll(v, W, range(2021, 2023)))['dLL'] for v in VARS for W in WS}
base = roll('base')
for v in VARS: out[f'{v}_W30'] = cmp(base, roll(v, 30))
fb = {v: fit(np.array([Zf(v, 30)(x) for x in X]), np.array([x['y'] for x in X])) for v in ('base',) + VARS}
out['full_coefs_W30'] = {v: [round(float(c), 3) for c in b] for v, b in fb.items()}
(HERE / 'out_patch_discount.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
