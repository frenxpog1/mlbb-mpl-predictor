"""Round 132: audit of the shipped live map model (picks/live_model.json coefs_with_draft[_prev_map], no refit) by
league, map number and draft-strength bucket: log loss, Brier, calibration slope/intercept (logistic recalibration of
the model logit), ECE (10 bins). Note: the shipped coefficients were fitted on all domestic years, so domestic numbers
are mildly in-sample; internationals (NL pre-series chance) are out of sample. Per-league recalibration (slope +
intercept on the model logit) fitted on <=2022, tested 2023-26, tournament bootstrap. Stomp term by league: refit of
the dm coefficient alone on top of the shipped no-stomp model, per league (descriptive)."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
from live_states import map_p
from draft_features import load_maps, walk, lg, SNAP
from hero_alias import canon_maps
from intl_name_link import NL
from live_calibration import fit
V = HERE.parents[1]; EXTRA = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
cfg = json.loads((V / 'picks/live_model.json').read_text())
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
feat = walk(allc, hero_half=90, pair_half=365, shrink=tuple(cfg['shrink']))[0]
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
sg = lambda v: 1 / (1 + math.exp(-v)); lin = lambda c, v: c[0] + sum(a * b for a, b in zip(c[1:], v))
def rows(sid, e, pre, year, t, league):
    out = []; mp = map_p(pre, e['bo']); z = lg(min(max(mp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            base = [z, sa - sb, side.get(k, 0)] + feat[k][:2]
            L = lin(cfg['coefs_with_draft_prev_map'], base + [dm]) if d else lin(cfg['coefs_with_draft'], base)
            L0 = lin(cfg['coefs_with_draft'], base)
            decider = sa == need - 1 and sb == need - 1
            out.append(dict(t=t, year=year, league=league, y=int(w == 1), L=L, L0=L0, dm=dm, g='G1' if i == 0 else 'decider' if decider else 'G2+',
                            draft=abs(0.2476 * feat[k][0] + 2.8989 * feat[k][1])))
        sa += w == 1; sb += w != 1; lastw = w
    return out
ev = events(); E = {e['sid']: e for e in ev}; X = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7): X += rows(r['sid'], e, float(r['ensemble']), int(r['year']), r['tournament'], r['league'])
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16)
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2019' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            X += rows(e['sid'], e, eng.predict(e), int(e['day'][:4]), e['tournament'], 'International')
    for e in g: eng.update(e)
def metrics(S):
    if len(S) < 50: return None
    p = np.array([sg(x['L']) for x in S]); y = np.array([x['y'] for x in S])
    b = fit(np.array([[x['L']] for x in S]), y)
    bins = np.minimum((p * 10).astype(int), 9); ece = sum(abs(p[bins == k].mean() - y[bins == k].mean()) * (bins == k).sum() for k in range(10) if (bins == k).any()) / len(S)
    return dict(n=len(S), ll=round(float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))), 4), brier=round(float(np.mean((p - y) ** 2)), 4),
                acc=round(float(np.mean((p > .5) == y)), 4), cal_intercept=round(float(b[0]), 3), cal_slope=round(float(b[1]), 3), ece=round(float(ece), 4))
T = [x for x in X if x['year'] >= 2023]
out = dict(note='domestic mildly in-sample (shipped coefs fit on all domestic years); internationals out of sample')
out['by_league_2023_26'] = {l: metrics([x for x in T if x['league'] == l]) for l in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'International')}
out['by_map_2023_26'] = {g: metrics([x for x in T if x['g'] == g]) for g in ('G1', 'G2+', 'decider')}
qs = np.quantile([x['draft'] for x in T], [1 / 3, 2 / 3])
out['by_draft_strength_2023_26'] = {nm: metrics([x for x in T if f(x['draft'])]) for nm, f in (('weak', lambda d: d <= qs[0]), ('medium', lambda d: qs[0] < d <= qs[1]), ('strong', lambda d: d > qs[1]))}
# per-league recalibration fit <=2022, test 2023-26
by = collections.defaultdict(list); detail = {}
for l in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'International'):
    tr = [x for x in X if x['league'] == l and x['year'] <= 2022]; te = [x for x in T if x['league'] == l]
    b = fit(np.array([[x['L']] for x in tr]), np.array([x['y'] for x in tr])); detail[l] = [round(float(v), 3) for v in b]
    for x in te:
        p0 = sg(x['L']); p1 = sg(b[0] + b[1] * x['L']); by[x['t']].append(-math.log(p1 if x['y'] else 1 - p1) + math.log(p0 if x['y'] else 1 - p0))
n = sum(map(len, by.values())); Tt = list(by); rnd = random.Random(132)
bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(Tt) for _ in Tt] for _ in range(2000))])
out['per_league_recalibration'] = dict(params_fit_le_2022=detail, n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)])
# stomp coefficient by league (descriptive): logistic of y on [L0, dm] where dm != 0, all years
out['stomp_coef_by_league'] = {}
for l in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG', 'International'):
    S = [x for x in X if x['league'] == l and x['dm'] != 0]
    if len(S) < 80: continue
    b = fit(np.array([[x['L0'], x['dm']] for x in S]), np.array([x['y'] for x in S]))
    out['stomp_coef_by_league'][l] = dict(n=len(S), dm_coef=round(float(b[2]), 3))
(HERE / 'out_live_audit_league.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
# follow-up: map-number recalibration (G1 / G2+ / decider), fitted <=2022, tested 2023-26, domestic and intl separately
def recal(keyf, sel, name):
    by = collections.defaultdict(list); params = {}
    for k in sorted({keyf(x) for x in X if sel(x)}):
        tr = [x for x in X if sel(x) and keyf(x) == k and x['year'] <= 2022]; te = [x for x in T if sel(x) and keyf(x) == k]
        if len(tr) < 100: continue
        b = fit(np.array([[x['L']] for x in tr]), np.array([x['y'] for x in tr])); params[k] = [round(float(v), 3) for v in b]
        for x in te:
            p0 = sg(x['L']); p1 = sg(b[0] + b[1] * x['L']); by[x['t']].append(-math.log(p1 if x['y'] else 1 - p1) + math.log(p0 if x['y'] else 1 - p0))
    n = sum(map(len, by.values())); Tt = list(by); rnd = random.Random(1321)
    bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(Tt) for _ in Tt] for _ in range(2000))])
    out[name] = dict(params=params, n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)],
                     by_year={y: round(float(np.mean([v for t, vs in by.items() for v in vs if t in {x['t'] for x in T if x['year'] == y}])), 5) for y in range(2023, 2027)})
    print(name, out[name])
recal(lambda x: x['g'], lambda x: x['league'] != 'International', 'map_number_recal_domestic')
recal(lambda x: x['g'], lambda x: x['league'] == 'International', 'map_number_recal_intl')
recal(lambda x: x['g'] == 'G1', lambda x: True, 'g1_vs_rest_recal_all')
(HERE / 'out_live_audit_league.json').write_text(json.dumps(out, indent=1))
