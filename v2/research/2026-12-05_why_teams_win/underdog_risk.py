"""Round 241: underdog draft risk. Game theory says the side behind should take variance. On core+extra drafted maps
2023-26 (strict walk-forward draft stats, live_model.json settings), per team: rare = heroes with < 20 (decayed) games
in the hero-form memory, unc = mean 1/sqrt(games + 5). Pre-map odds: rolling ensemble series odds -> map chance,
+ score + side (live model without draft); with draft: live_model.json coefs_with_draft on strict features.
Q1: on maps with a clear underdog (pre-draft map chance < 0.4), does the underdog draft riskier than the favourite?
Q2: does the underdog's extra risk change its result beyond form+counters? Fit on 2023-24, test on 2025-26 (LL change,
series-bootstrap CI)."""
import collections, csv, datetime as dt, json, math, random, sys
from common import HERE, events
from draft_features import load_maps, walk, lg
from hero_alias import canon_maps
V = HERE.parents[1]; sys.path.insert(0, str(V / 'picks'))
from draft_helper import map_p, sg
CFG = json.loads((V / 'picks/live_model.json').read_text())
EX = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
maps = load_maps(); maps = sorted(maps + load_maps(EX), key=lambda m: (m['day'], m['sid'], m['g']))
try: maps = canon_maps(maps)
except Exception: pass
E = {e['sid']: e for e in events()}
ROLL = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
# strict walk keeping risk stats
from draft_features import State
st = State(hero_half=CFG['hero_half'], pair_half=CFG['pair_half'], shrink=tuple(CFG.get('shrink', (5, 3, 3))))
rows = []; pending = []; cur = None
c0 = CFG['coefs_without_draft']; c1 = CFG['coefs_with_draft']
for m in maps:
    if m['day'] != cur:
        for p in pending: st.update(*p)
        pending = []; cur = m['day']
    e = E.get(m['sid'])
    if e and m['sid'] in ROLL and e['day'] >= '2023-01-01' and e['kind'] == 'domestic':
        f = st.features(m['a'], m['b'], m['day'])
        def risk(hs):
            gs = [st.hero_rate(h, m['day'])[1] for h in hs]
            return sum(g < 20 for g in gs), sum(1 / math.sqrt(g + 5) for g in gs) / 5
        rA, uA = risk(m['a']); rB, uB = risk(m['b'])
        bo = e['bo']; seq = e['maps'][:m['g'] - 1]; sa = sum(x == 1 for x in seq); sb = sum(x == 2 for x in seq)
        need = bo // 2 + 1
        if sa < need and sb < need:
            mp = map_p(ROLL[m['sid']], bo); z = math.log(mp / (1 - mp)); s = {'blue': 1, 'red': -1}.get(m['side'], 0)
            p0 = sg(c0[0] + c0[1] * z + c0[2] * (sa - sb) + c0[3] * s)
            p1 = sg(c1[0] + c1[1] * z + c1[2] * (sa - sb) + c1[3] * s + c1[4] * f[0] + c1[5] * f[1])
            rows.append(dict(sid=m['sid'], year=int(e['day'][:4]), y=m['y'], p0=p0, p1=p1, rA=rA, rB=rB, uA=uA, uB=uB))
    pending.append((m['a'], m['b'], m['y'], m['day']))
U = [r for r in rows if r['p0'] < 0.4 or r['p0'] > 0.6]
def paired(key):
    d = [((r[key + 'A'] - r[key + 'B']) if r['p0'] < .5 else (r[key + 'B'] - r[key + 'A'])) for r in U]
    by = collections.defaultdict(list)
    for r, v in zip(U, d): by[r['sid']].append(v)
    ks = list(by); rnd = random.Random(1); bs = []
    for _ in range(2000):
        vs = [v for k in (rnd.choice(ks) for _ in ks) for v in by[k]]; bs.append(sum(vs) / len(vs))
    bs.sort(); fav = sum((r[key + 'B'] if r['p0'] < .5 else r[key + 'A']) for r in U) / len(U)
    return dict(n=len(U), underdog_minus_fav=round(sum(d) / len(d), 4), ci=[round(bs[50], 4), round(bs[1949], 4)], fav_mean=round(fav, 3))
def xval(r, key):
    und_A = r['p0'] < .5; diff = (r[key + 'A'] - r[key + 'B']) if und_A else (r[key + 'B'] - r[key + 'A'])
    return diff * (1 if und_A else -1)   # >0 pushes toward A when A is the riskier underdog
def fit(R, key):
    b = 0.
    for _ in range(50):
        g = h = 0.
        for r in R:
            x = xval(r, key); q = sg(lg(r['p1']) + b * x); g += (r['y'] - q) * x; h += q * (1 - q) * x * x
        if h == 0: return 0.
        b += g / (h + 1.)
    return b
LL = lambda R, key, b: -sum(math.log(sg(lg(r['p1']) + b * xval(r, key)) if r['y'] else 1 - sg(lg(r['p1']) + b * xval(r, key))) for r in R) / len(R)
def oos(key):
    tr = [r for r in U if r['year'] <= 2024]; te = [r for r in U if r['year'] >= 2025]; b = fit(tr, key)
    by = collections.defaultdict(list)
    for r in te: by[r['sid']].append(r)
    ks = list(by); rnd = random.Random(2); ds = []
    for _ in range(1000):
        rs = [r for k in (rnd.choice(ks) for _ in ks) for r in by[k]]; ds.append(LL(rs, key, b) - LL(rs, key, 0.))
    ds.sort()
    und_won = sum((r['y'] if r['p0'] < .5 else 1 - r['y']) for r in te) / len(te)
    return dict(beta_2023_24=round(b, 3), n_train=len(tr), n_test=len(te), test_ll_change=round(LL(te, key, b) - LL(te, key, 0.), 5),
                ci=[round(ds[25], 5), round(ds[974], 5)], beta_full=round(fit(U, key), 3), underdog_win_rate_test=round(und_won, 3))
res = dict(maps=len(rows), clear_underdog_maps=len(U), q1_rare_heroes=paired('r'), q1_uncertainty=paired('u'),
           q2_rare_heroes=oos('r'), q2_uncertainty=oos('u'),
           note='Q1 >0: underdogs draft riskier. Q2 beta>0: extra underdog risk helps it beyond form+counters; test LL < 0 = helps out of sample.')
(HERE / 'out_underdog_risk.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
