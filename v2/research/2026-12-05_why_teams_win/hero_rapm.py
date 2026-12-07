"""Round 325: RAPM-style hero ratings = R272 hero BT with a team-strength offset in the map logit (rolling-ensemble map p
where available, in-layer walk-forward logit Elo K 0.15 elsewhere) and an L2 shrink lam toward 0 at every update;
(eta, lam) chosen on <=2022 in-sample. R272 docstring: Round 272: hero Bradley-Terry ratings vs adopted form+counter draft stats in the live map model.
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
from draft_features import SNAP, rd
TK = {}
for _p in (SNAP, EXTRA):
    for _s in rd(_p / 'series.csv'): TK[_s['series_id']] = (_s['team1_key'].casefold().strip(), _s['team2_key'].casefold().strip())
_EV = {e['sid']: e for e in events()}; PM = {}
for _r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    _e = _EV.get(_r['sid'])
    if _e and _e['bo'] in (1, 3, 5, 7): PM[_r['sid']] = map_p(float(_r['ensemble']), _e['bo'])
def offsets(maps):
    E = collections.defaultdict(float); off = {}; pend = []; cur = None
    for m in maps:
        if m['day'] != cur:
            for sid, y, pe in pend:
                if sid in TK: ta, tb = TK[sid]; E[ta] += 0.15 * (y - pe); E[tb] -= 0.15 * (y - pe)
            pend = []; cur = m['day']
        pe = 1 / (1 + math.exp(-(E[TK[m['sid']][0]] - E[TK[m['sid']][1]]))) if m['sid'] in TK else 0.5
        p = PM.get(m['sid'], pe); off[(m['sid'], m['g'])] = lg(min(max(p, 1e-4), 1 - 1e-4)); pend.append((m['sid'], m['y'], pe))
    return off
OFF = offsets(allm)
def hero_walk(maps, eta, lam=0., half=90):
    r = collections.defaultdict(float); last = {}; k = math.log(2) / half; feat = {}; pend = []; cur = None
    def val(h, d):
        if h in last: r[h] *= math.exp(-k * (d - last[h]))
        last[h] = d; return r[h]
    for m in maps:
        if m['day'] != cur:
            for a, b, y, d, o in pend:
                s = o + sum(val(h, d) for h in a) - sum(val(h, d) for h in b); g = y - 1 / (1 + math.exp(-s))
                for h in a: r[h] += eta * (g - lam * r[h])
                for h in b: r[h] -= eta * (g + lam * r[h])
            pend = []; cur = m['day']
        d = m['day']; feat[(m['sid'], m['g'])] = sum(val(h, d) for h in m['a']) - sum(val(h, d) for h in m['b'])
        pend.append((m['a'], m['b'], m['y'], d, OFF[(m['sid'], m['g'])]))
    return feat
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}
HB = {(eta, lam): hero_walk(allm, eta, lam) for eta in (0.01, 0.03, 0.1) for lam in (0., 0.05, 0.2)}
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
eta_scores = {str(k): round(insample('hb', k), 5) for k in HB}
_sc = {k: insample('hb', k) for k in HB}
eta = min(_sc, key=_sc.get)
P = {}
for kind in ('base', 'fc', 'hb', 'both'):
    b = fit(Z(tr, kind, eta), np.array([x['y'] for x in tr])); P[kind] = pred(b, Z(te, kind, eta))
def cmp(a, c, idx):
    by = collections.defaultdict(list)
    for i in idx: by[te[i]['sid']].append(ll(P[c][i], te[i]['y']) - ll(P[a][i], te[i]['y']))
    ids = list(by); rng = random.Random(325); n = sum(len(v) for v in by.values())
    bs = sorted(sum(sum(by[s]) for s in cc) / sum(len(by[s]) for s in cc) for cc in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 5), ci95=[round(bs[25], 5), round(bs[975], 5)])
acc = lambda k, idx: round(sum((P[k][i] > .5) == te[i]['y'] for i in idx) / len(idx) * 100, 1)
out = dict(n_train=len(tr), n_test=len(te), eta_lam_insample=eta_scores, eta_lam=list(eta),
           corr_hb_form=round(float(np.corrcoef([x['hb'][eta] for x in te], [x['fc'][0] for x in te])[0, 1]), 3))
for L in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'all'):
    idx = [i for i, x in enumerate(te) if L == 'all' or x['league'] == L]
    out[L] = dict(n=len(idx), acc={k: acc(k, idx) for k in P}, hb_vs_base=cmp('base', 'hb', idx),
                  hb_vs_fc=cmp('fc', 'hb', idx), both_vs_fc=cmp('fc', 'both', idx))
(HERE / 'out_hero_rapm.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
