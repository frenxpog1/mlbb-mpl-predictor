"""Round 102: robustness of round 101's stomp signal. dm = +-max(0,(16-d)/4), d = previous map's minutes, sign +1 when
team A lost that map. (a) Domestic draft-aware live map model (canon hero names, core+extra stats, shrink 40/10),
rolling by year, test 2022-26 (and 2023-26), series bootstrap. (b) Internationals 2022-26: pooled NL Elo pre-series
chance, live map coefficients fitted on all domestic years, with/without dm. (c) Series-level live LL/acc at states
after map 1+ (next map's draft known), domestic rolling and internationals."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, ll, events
from live_states import map_p, win_from
from draft_features import load_maps, walk, lg, SNAP
from live_calibration import fit
from hero_alias import canon_maps
import backtest as bt
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
feat = walk(allc, shrink=(40, 10, 3))[0]
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def dmv(sid, g, lastw):
    d = dur.get((sid, g - 1)) if g > 1 else None
    return 0. if not d else (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4)
def series_rows(sid, e, mpp, year):
    out = []; mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    if not e.get('maps_known', True): return out  # audit fix R476: map order unknown
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            z = [mp, sa - sb, side.get(k, 0)] + feat[k][:2]
            out.append(dict(sid=(sid, year), year=year, g=i + 1, y=int(w == 1), z=z, d=dmv(sid, i + 1, lastw), sa=sa, sb=sb, need=need,
                            pm=mpp, sy=int(e['s1'] > e['s2'])))
        sa += w == 1; sb += w != 1; lastw = w
    return out
ev = {e['sid']: e for e in events()}; X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] in (3, 5, 7): X += series_rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
Z = lambda x, dm: x['z'] + ([x['d']] if dm else [])
pr = lambda b, x, dm: 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x, dm)))))
def roll(dm, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x, dm) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, pr(b, x, dm)) for x in X if x['year'] == yr]
    return P
def cmp(A, B, key=lambda x, p: ll(p, x['y'])):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = key(x, pb) - key(x, pa); by[x['sid']].append(v); yrs[x['sid'][1] if isinstance(x['sid'], tuple) else 0].append(v)
    ids = list(by); rng = random.Random(102); n = sum(len(v) for v in by.values())
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(sum(v) for v in by.values()) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
acc = lambda P: round(sum((p > .5) == x['y'] for x, p in P) / len(P), 4)
def ser(x, p):  # live series prob given next-map prob p
    return p * win_from(x['pm'], x['need'] - x['sa'] - 1, x['need'] - x['sb']) + (1 - p) * win_from(x['pm'], x['need'] - x['sa'], x['need'] - x['sb'] - 1)
sl = lambda x, p: ll(min(max(ser(x, p), 1e-6), 1 - 1e-6), x['sy'])
out = {}
for nm, yrs in (('test_2022_26', range(2022, 2027)), ('test_2023_26', range(2023, 2027))):
    A, B = roll(False, yrs), roll(True, yrs)
    out['domestic_' + nm] = dict(map=cmp(A, B), acc=[acc(A), acc(B)])
    a2 = [t for t in A if t[0]['g'] > 1]; b2 = [t for t in B if t[0]['g'] > 1]
    out['domestic_' + nm]['map_after_g1'] = cmp(a2, b2)
    out['domestic_' + nm]['series_after_g1'] = dict(**cmp(a2, b2, sl), acc=[round(sum((ser(x, p) > .5) == x['sy'] for x, p in P) / len(P), 4) for P in (a2, b2)])
bf = {dm: fit(np.array([Z(x, dm) for x in X]), np.array([x['y'] for x in X])) for dm in (False, True)}
out['full_coefs'] = {str(k): [round(float(v), 4) for v in b] for k, b in bf.items()}
# internationals
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            I += series_rows(e['sid'], e, eng.predict(e), int(e['day'][:4]))
    for e in g: eng.update(e)
IA = [(x, pr(bf[False], x, False)) for x in I]; IB = [(x, pr(bf[True], x, True)) for x in I]
i2a = [t for t in IA if t[0]['g'] > 1]; i2b = [t for t in IB if t[0]['g'] > 1]
out['intl_2022_26'] = dict(map=cmp(IA, IB), acc=[acc(IA), acc(IB)], map_after_g1=cmp(i2a, i2b),
                           series_after_g1=dict(**cmp(i2a, i2b, sl), acc=[round(sum((ser(x, p) > .5) == x['sy'] for x, p in P) / len(P), 4) for P in (i2a, i2b)]),
                           n_with_dur=sum(1 for x in I if x['d'] != 0))
S = [(x, p) for x, p in IA if x['d'] != 0 and abs(x['d']) >= 0.67]  # previous map <= 13.3 min
out['intl_desc_stomp_loser'] = dict(n=len(S), expected=round(sum(p if x['d'] > 0 else 1 - p for x, p in S) / max(1, len(S)), 3),
                                    won=round(sum(x['y'] if x['d'] > 0 else 1 - x['y'] for x, p in S) / max(1, len(S)), 3))
(HERE / 'out_stomp_robust.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
