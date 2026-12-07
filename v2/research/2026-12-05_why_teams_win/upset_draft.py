"""Round 161: upset anatomy by draft. Pre-series favourite = rolling ensemble >= 65% (series). For each map they
played (Bo3/5/7, 2023-26 rolling live map model as adopted: pre-series map logit, score, side, form, counter, stomp),
the draft contribution = coef_form*form + coef_counter*counter (from the favourite's view, coefs fitted on earlier
years). Questions: how often did the locked draft point to the underdog on maps the favourite lost vs won; how often
did the live map model flip to the underdog after the draft; how much of the upset maps' log loss the draft recovers;
series-level: share of series upsets where the underdog's drafts were favourable on the maps they won. By league/year."""
import collections, csv, json, math
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, lg, SNAP, State
from live_calibration import fit
from hero_alias import canon_maps
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
ev = events(); E = {e['sid']: e for e in ev}
core = load_maps(); allc = canon_maps(sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
st = State(shrink=(40, 10, 3)); feat = {}; pend = []; cur = None
for m in allc:
    if m['day'] != cur:
        for p in pend: st.update(*p)
        pend = []; cur = m['day']
    f = st.features(m['a'], m['b'], m['day']); feat[(m['sid'], m['g'])] = (f[0], f[1]); pend.append((m['a'], m['b'], m['y'], m['day']))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
def rows(sid, e, sp, year, league):
    out = []; mp = lg(min(max(map_p(sp, e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        k = (sid, i + 1)
        if sa >= need or sb >= need: break
        if k in feat:
            d = dur.get((sid, i)) if i else None
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - d) / 4) if d and lastw is not None else 0.
            out.append(dict(sid=sid, year=year, league=league, sp=sp, y=int(w == 1), z=[mp, sa - sb, side.get(k, 0), *feat[k], dm]))
        sa += w == 1; sb += w != 1; lastw = w
    return out
X = []; S = {}
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = E[r['sid']]
    if e['bo'] in (3, 5, 7):
        sp = float(r['ensemble']); X += rows(r['sid'], e, sp, int(r['year']), r['league'])
        S[r['sid']] = (sp, int(r['y']), r['league'], int(r['year']))
R = []
for yr in range(2023, 2027):
    tr = [x for x in X if x['year'] < yr]; b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
    nd = b.copy(); nd[4] = nd[5] = 0
    for x in X:
        if x['year'] != yr: continue
        z = np.array(x['z']); p = 1 / (1 + math.exp(-(b[0] + b[1:] @ z))); q = 1 / (1 + math.exp(-(nd[0] + nd[1:] @ z)))
        R.append(dict(x, p=p, q=q, dr=b[4] * z[3] + b[5] * z[4]))
def fav_view(r):
    s = 1 if r['sp'] >= .5 else -1; fw = r['y'] if s == 1 else 1 - r['y']
    pf = r['p'] if s == 1 else 1 - r['p']; qf = r['q'] if s == 1 else 1 - r['q']
    return dict(fw=fw, pf=pf, qf=qf, dr=s * r['dr'])
def summ(rs):
    v = [fav_view(r) for r in rs if max(r['sp'], 1 - r['sp']) >= .65]
    up = [x for x in v if not x['fw']]; ok = [x for x in v if x['fw']]
    if not up or not ok: return None
    g = lambda L, f: round(float(np.mean([f(x) for x in L])), 3)
    llq = sum(ll(x['qf'], x['fw']) for x in up); llp = sum(ll(x['pf'], x['fw']) for x in up)
    return dict(maps=len(v), fav_map_win=g(v, lambda x: x['fw']), upset_maps=len(up),
                draft_vs_fav_on_upsets=g(up, lambda x: x['dr'] < 0), draft_vs_fav_on_fav_wins=g(ok, lambda x: x['dr'] < 0),
                mean_draft_logit_upsets=g(up, lambda x: x['dr']), mean_draft_logit_fav_wins=g(ok, lambda x: x['dr']),
                live_flipped_to_dog_on_upsets=g(up, lambda x: x['pf'] < .5 <= x['qf']),
                live_flipped_to_dog_on_fav_wins=g(ok, lambda x: x['pf'] < .5 <= x['qf']),
                upset_LL_recovered_by_draft_pct=round(100 * (llq - llp) / llq, 1),
                fav_map_win_when_draft_strongly_against=g([x for x in v if x['dr'] < -.3], lambda x: x['fw']),
                n_draft_strongly_against=sum(x['dr'] < -.3 for x in v),
                fav_map_win_when_draft_strongly_for=g([x for x in v if x['dr'] > .3], lambda x: x['fw']))
out = {'all_2023_26': summ(R)}
out['by_league'] = {l: summ([r for r in R if r['league'] == l]) for l in sorted({r['league'] for r in R})}
out['by_year'] = {y: summ([r for r in R if r['year'] == y]) for y in range(2023, 2027)}
# series level: favourite >= 65% lost the series
bys = collections.defaultdict(list)
for r in R: bys[r['sid']].append(fav_view(r))
ups = [s for s, (sp, y, l, yr) in S.items() if s in bys and max(sp, 1 - sp) >= .65 and (y == 1) != (sp >= .5)]
dogwins = [x for s in ups for x in bys[s] if not x['fw']]
out['series_upsets'] = dict(n=len(ups), dog_map_wins=len(dogwins),
    share_dog_wins_with_draft_for_dog=round(float(np.mean([x['dr'] < 0 for x in dogwins])), 3),
    share_upset_series_draft_for_dog_on_every_dog_win=round(float(np.mean([all(x['dr'] < 0 for x in bys[s] if not x['fw']) for s in ups])), 3),
    share_upset_series_no_draft_warning=round(float(np.mean([all(x['dr'] >= 0 for x in bys[s] if not x['fw']) for s in ups])), 3))
(HERE / 'out_upset_draft.json').write_text(json.dumps(out, indent=1, default=int)); print(json.dumps(out, indent=1, default=int))
