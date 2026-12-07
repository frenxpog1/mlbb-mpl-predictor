"""Round 272: hero Bradley-Terry ratings vs adopted form+counter draft stats in the live map model.
Hero ratings: walk-forward by day (a day's maps see only earlier days), logit(map) = sum r(team1 heroes) - sum r(team2),
SGD step eta per map plus daily decay toward 0 (half-life 90 days). Maps = core + extra layers (as adopted).
Live map model rows = 4 MPLs from out_rolling_predictions.csv (base = map logit from ensemble pre-series p, score
diff, side); coefficients fitted on <=2022, tested 2023-26. Models: base+form/counter (adopted, shrink 40/10),
base+hero BT (replacement), base+both (add-on). eta chosen on <=2022 in-sample. Series bootstrap CI. Report only.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); extra = load_maps(EXTRA)
allm = sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g']))
fb, _ = walk(allm, shrink=(40, 10, 10))
def hero_walk(maps, eta, half=90):
    r = collections.defaultdict(float); last = {}; k = math.log(2) / half; feat = {}; pend = []; cur = None
    def val(h, d):
        if h in last: r[h] *= math.exp(-k * (d - last[h]))
        last[h] = d; return r[h]
    for m in maps:
        if m['day'] != cur:
            for a, b, y, d in pend:
                s = sum(val(h, d) for h in a) - sum(val(h, d) for h in b); g = y - 1 / (1 + math.exp(-s))
                for h in a: r[h] += eta * g
                for h in b: r[h] -= eta * g
            pend = []; cur = m['day']
        d = m['day']; feat[(m['sid'], m['g'])] = sum(val(h, d) for h in m['a']) - sum(val(h, d) for h in m['b'])
        pend.append((m['a'], m['b'], m['y'], d))
    return feat
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}
HB = {eta: hero_walk(allm, eta) for eta in (0.01, 0.03, 0.1)}
rows = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fb and sa < need and sb < need:
            rows.append(dict(sid=r['sid'], year=int(r['year']), league=r['league'], y=int(w == 1),
                             base=[mp, sa - sb, side.get(k, 0)], fc=fb[k][:2], hb={eta: HB[eta][k] for eta in HB}))
        sa += w == 1; sb += w != 1
tr = [x for x in rows if x['year'] <= 2022]; te = [x for x in rows if x['year'] >= 2023]
def Z(xs, kind, eta=None):
    return np.array([x['base'] + (x['fc'] if kind in ('fc', 'both') else []) + ([x['hb'][eta]] if kind in ('hb', 'both') else []) for x in xs])
def pred(b, Zm): return 1 / (1 + np.exp(-(b[0] + Zm @ b[1:])))
def insample(kind, eta):
    b = fit(Z(tr, kind, eta), np.array([x['y'] for x in tr])); p = pred(b, Z(tr, kind, eta))
    return sum(ll(q, x['y']) for q, x in zip(p, tr)) / len(tr)
eta_scores = {eta: round(insample('hb', eta), 5) for eta in HB}
eta = min(eta_scores, key=eta_scores.get)
P = {}
for kind in ('base', 'fc', 'hb', 'both'):
    b = fit(Z(tr, kind, eta), np.array([x['y'] for x in tr])); P[kind] = pred(b, Z(te, kind, eta))
def cmp(a, c, idx):
    by = collections.defaultdict(list)
    for i in idx: by[te[i]['sid']].append(ll(P[c][i], te[i]['y']) - ll(P[a][i], te[i]['y']))
    ids = list(by); rng = random.Random(272); n = sum(len(v) for v in by.values())
    bs = sorted(sum(sum(by[s]) for s in cc) / sum(len(by[s]) for s in cc) for cc in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 5), ci95=[round(bs[25], 5), round(bs[975], 5)])
acc = lambda k, idx: round(sum((P[k][i] > .5) == te[i]['y'] for i in idx) / len(idx) * 100, 1)
out = dict(n_train=len(tr), n_test=len(te), eta_insample=eta_scores, eta=eta,
           corr_hb_form=round(float(np.corrcoef([x['hb'][eta] for x in te], [x['fc'][0] for x in te])[0, 1]), 3))
for L in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'all'):
    idx = [i for i, x in enumerate(te) if L == 'all' or x['league'] == L]
    out[L] = dict(n=len(idx), acc={k: acc(k, idx) for k in P}, hb_vs_base=cmp('base', 'hb', idx),
                  hb_vs_fc=cmp('fc', 'hb', idx), both_vs_fc=cmp('fc', 'both', idx))
(HERE / 'out_hero_bt.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
