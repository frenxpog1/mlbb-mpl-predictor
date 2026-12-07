"""Pick-order tests on maps whose Liquipedia pick lists look like real draft order (pick_order_check.py verdict
'draft order (likely)', 13 tournaments, mostly 2022). Snake: B1, R1 R2, B2 B3, R3 R4, B4 B5, R5.
Walk-forward hero stats (draft_features.State, shrink 40/10, all core maps in date order; a day's maps see only earlier
days). Per pick: form = logit hero win rate; counter = mean logit pair win rate vs the 5 enemy heroes.
(1) Validation: late picks should counter better than early ones (the last pick sees the whole enemy draft).
    Compare mean counter by snake position; same slot index in role-order maps as a placebo.
(2) Does order add win information beyond the full-draft form+counter? Logistic on these maps (blue win):
    base = full-draft form diff + counter, + 'late counter' = counter of the last two picks of each side
    (B4,B5 vs R4,R5), tournament-grouped CV. Report only.
"""
import csv, collections, json, math, random, statistics as st, datetime as dt
import numpy as np
from common import HERE, ll
from draft_features import State, lg
from live_calibration import fit
S = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
verdict = {r['tournament']: r['verdict'] for r in csv.DictReader(open(HERE / 'out_pick_order_check.csv', encoding='utf-8'))}
ser = {s['series_id']: s for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8'))}
maps = []
for m in csv.DictReader(open(S / 'maps.csv', encoding='utf-8')):
    s = ser.get(m['series_id'])
    if not s or not s['date'] or m['winner'] not in ('1', '2'): continue
    a = [h.strip().casefold() for h in m['team1_picks'].split('|')]; b = [h.strip().casefold() for h in m['team2_picks'].split('|')]
    if len(a) != 5 or len(b) != 5: continue
    maps.append(dict(t=s['tournament'], day=dt.date.fromisoformat(s['date'][:10]).toordinal(), a=a, b=b, y=int(m['winner'] == '1'),
                     side=m['team1_side'], sid=m['series_id'], g=int(m['game_number'])))
maps.sort(key=lambda m: (m['day'], m['sid'], m['g']))
st_ = State(shrink=(40, 10, 10)); cur = None; pend = []; R = []
for m in maps:
    if m['day'] != cur:
        for p in pend: st_.update(*p)
        pend = []; cur = m['day']
    if m['side'] in ('blue', 'red') and verdict.get(m['t']) in ('draft order (likely)', 'role order'):
        bl, rd = (m['a'], m['b']) if m['side'] == 'blue' else (m['b'], m['a'])
        yb = m['y'] if m['side'] == 'blue' else 1 - m['y']; d = m['day']
        form = lambda h: lg(st_.hero_rate(h, d)[0])
        cnt = lambda h, foes: sum(lg(st_.pair_rate(h, x, d)[0]) for x in foes) / 5
        R.append(dict(t=m['t'], kind=verdict[m['t']], y=yb,
                      fb=[form(h) for h in bl], fr=[form(h) for h in rd], cb=[cnt(h, rd) for h in bl], cr=[cnt(h, bl) for h in rd]))
    pend.append((m['a'], m['b'], m['y'], m['day']))
SN = [('b', 0), ('r', 0), ('r', 1), ('b', 1), ('b', 2), ('r', 2), ('r', 3), ('b', 3), ('b', 4), ('r', 4)]
out = {}
for kind in ('draft order (likely)', 'role order'):
    X = [r for r in R if r['kind'] == kind]
    cnt_by = [round(st.mean(r['c' + s][i] for r in X), 4) for s, i in SN]
    form_by = [round(st.mean(r['f' + s][i] for r in X), 4) for s, i in SN]
    late = [ (r['cr'][3] + r['cr'][4]) / 2 - (r['cr'][0] + r['cr'][1]) / 2 for r in X]
    rng = random.Random(1); bs = sorted(st.mean(rng.choice(late) for _ in late) for _ in range(1000))
    out[kind] = dict(maps=len(X), counter_by_snake=cnt_by, form_by_snake=form_by,
                     red_late_minus_early_counter=round(st.mean(late), 4), ci95=[round(bs[25], 4), round(bs[975], 4)])
# (2) predictive add-on on draft-order maps, tournament-grouped CV
X = [r for r in R if r['kind'] == 'draft order (likely)']
def feats(r, extra):
    base = [sum(r['fb']) - sum(r['fr']), sum(r['cb']) / 5 - sum(r['cr']) / 5]
    if extra: base += [(r['cb'][3] + r['cb'][4]) / 2 - (r['cr'][3] + r['cr'][4]) / 2, r['fb'][0] - r['fr'][0]]
    return base
ts = sorted({r['t'] for r in X}); d = []; acc = {0: 0, 1: 0}
for t in ts:
    tr = [r for r in X if r['t'] != t]; te = [r for r in X if r['t'] == t]
    for e in (0, 1):
        b = fit(np.array([feats(r, e) for r in tr]), np.array([r['y'] for r in tr]))
        p = 1 / (1 + np.exp(-(b[0] + np.array([feats(r, e) for r in te]) @ b[1:])))
        for q, r in zip(p, te):
            if e == 0: d.append([ll(q, r['y'])])
            else: d[len(d) - len(te) + te.index(r)].append(ll(q, r['y']))
            acc[e] += (q > .5) == r['y']
diff = [x[1] - x[0] for x in d]; rng = random.Random(2)
bs = sorted(st.mean(rng.choice(diff) for _ in diff) for _ in range(1000))
out['order_features_addon'] = dict(maps=len(diff), d_ll=round(st.mean(diff), 5), ci95=[round(bs[25], 5), round(bs[975], 5)],
                                   acc_base=round(100 * acc[0] / len(diff), 1), acc_order=round(100 * acc[1] / len(diff), 1))
(HERE / 'out_pick_order_tests.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
