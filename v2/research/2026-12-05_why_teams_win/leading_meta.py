"""Round 123: leading-meta transfer. Does hero form learned only from OTHER leagues/layers (which often play a patch
earlier or more often) predict a map beyond the adopted pooled hero form + counters + stomp? Per map in league L on day d:
other-league form = sum over picked heroes of logit((w+40)/(g+80)) with w,g decayed counts (half-life H days) from maps
in every league/layer except L, strictly before day d. Also a meta-trend term = pooled 30-day form minus pooled 90-day
form (is the meta moving?). Live map model as round 102 (pre-series map logit, score diff, side, form, counter, stomp),
rolling by year 2023-26 (fit on earlier years), series bootstrap; internationals 2022-26 with domestic-fit coefs."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, SNAP, Dec
from live_calibration import fit
from hero_alias import canon_maps
from intl_name_link import NL
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = {e['sid']: e for e in events()}
core = load_maps(); extra = load_maps(EXTRA); xs = {m['sid'] for m in extra}
allc = canon_maps(sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g'])))
feat = walk(allc, shrink=(40, 10, 3))[0]
league = lambda sid: 'extra' if sid in xs else ev[sid]['league'] if sid in ev else 'other_mpl'
HL = (30, 60)
class Multi:
    def __init__(s): s.d = {h: collections.defaultdict(lambda h=h: Dec(h)) for h in HL + (90,)}
    def get(s, h, lgname, hero, day, excl=True):
        w = g = 0.
        for L, dec in s.d[h].items():
            if excl and L == lgname: continue
            a, b = dec.get(hero, day); w += a; g += b
        return w, g
    def add(s, L, hero, day, win):
        for h in s.d: s.d[h][L].add(hero, day, win)
M = Multi(); O = {}; pend = []; cur = None
rate = lambda w, g: lg((w + 40) / (g + 80))
for m in allc:
    if m['day'] != cur:
        for p in pend: M.add(*p)
        pend = []; cur = m['day']
    L = league(m['sid']); f = {}
    for h in HL: f['o%d' % h] = sum(rate(*M.get(h, L, x, m['day'])) for x in m['a']) - sum(rate(*M.get(h, L, x, m['day'])) for x in m['b'])
    tr = lambda hs: sum(rate(*M.get(30, L, x, m['day'], False)) - rate(*M.get(90, L, x, m['day'], False)) for x in hs)
    f['trend'] = tr(m['a']) - tr(m['b']); O[(m['sid'], m['g'])] = f
    for hs, win in ((m['a'], m['y']), (m['b'], 1 - m['y'])):
        for x in hs: pend.append((L, x, m['day'], win))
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
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat and k in O:
            out.append(dict(sid=(sid, year), year=year, g=i + 1, y=int(w == 1),
                            z=[mp, sa - sb, side.get(k, 0)] + feat[k][:2] + [dmv(sid, i + 1, lastw)], o=O[k]))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] in (3, 5, 7): X += series_rows(r['sid'], e, map_p(float(r['ensemble']), e['bo']), int(r['year']))
Z = lambda x, k: x['z'] + [x['o'][j] for j in k]
pr = lambda b, x, k: 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x, k)))))
def roll(k, years=range(2023, 2027)):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; b = fit(np.array([Z(x, k) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, pr(b, x, k)) for x in X if x['year'] == yr]
    return P
def cmp(A, B):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): v = ll(pb, x['y']) - ll(pa, x['y']); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rng = random.Random(123); n = sum(len(v) for v in by.values())
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(sum(v) for v in by.values()) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())})
acc = lambda P: round(sum((p > .5) == x['y'] for x, p in P) / len(P), 4)
out = {'n_maps_domestic': len(X)}
base = roll(())
VAR = {'other30': ('o30',), 'other60': ('o60',), 'trend': ('trend',), 'other30+trend': ('o30', 'trend')}
# tuning check on 2021-22 only (fit on earlier years), then the rolling test
tune = roll((), range(2021, 2023))
out['tune_2021_22'] = {nm: cmp(tune, roll(k, range(2021, 2023)))['dLL'] for nm, k in VAR.items()}
for nm, k in VAR.items():
    B = roll(k); out[nm] = dict(map=cmp(base, B), acc=[acc(base), acc(B)])
full = {nm: fit(np.array([Z(x, k) for x in X]), np.array([x['y'] for x in X])) for nm, k in [('base', ())] + list(VAR.items())}
out['full_coefs'] = {nm: [round(float(v), 4) for v in b] for nm, b in full.items()}
out['corr_o30_form'] = round(float(np.corrcoef([x['o']['o30'] for x in X], [x['z'][3] for x in X])[0, 1]), 3)
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(events(), key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            I += series_rows(e['sid'], e, eng.predict(e), int(e['day'][:4]))
    for e in g: eng.update(e)
IA = [(x, pr(full['base'], x, ())) for x in I]
out['intl_2022_26'] = {nm: dict(map=cmp(IA, [(x, pr(full[nm], x, k)) for x in I])) for nm, k in VAR.items()}
(HERE / 'out_leading_meta.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
