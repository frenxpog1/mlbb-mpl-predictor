"""Round 177: draft-agreement confidence tiers (M8 cheat sheet). Built from upset_draft.py (round 161).
--- template: Round 161: upset anatomy by draft. Pre-series favourite = rolling ensemble >= 65% (series). For each map they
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
import itertools
from intl_name_link import NL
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
    for x in X:
        if x['year'] == yr:
            z = np.array(x['z']); R.append(dict(x, p=1 / (1 + math.exp(-(b[0] + b[1:] @ z))), dr=b[4] * z[3] + b[5] * z[4]))
bfull = fit(np.array([x['z'] for x in X]), np.array([x['y'] for x in X]))
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['bo'] in (3, 5, 7) and e['s1'] != e['s2']:
            mp_ = eng.predict(e)
            # rows() takes a series p; the engine gives a map p, so overwrite the map logit directly
            for x in rows(e['sid'], e, 0.5, int(e['day'][:4]), 'INTL'):
                x['z'][0] = lg(min(max(mp_, 1e-4), 1 - 1e-4)); x['sp'] = mp_; I.append(x)
    for e in g: eng.update(e)
for x in I:
    z = np.array(x['z']); x['p'] = 1 / (1 + math.exp(-(bfull[0] + bfull[1:] @ z))); x['dr'] = bfull[4] * z[3] + bfull[5] * z[4]
def tiers(rows, conf_key):
    out = {}
    for lo, hi in ((.5, .6), (.6, .7), (.7, 1.01)):
        for lab, cond in (('draft_agrees', lambda d: d > .1), ('draft_neutral', lambda d: abs(d) <= .1), ('draft_disagrees', lambda d: d < -.1)):
            sel = []
            for x in rows:
                c = x[conf_key]; s = 1 if c >= .5 else -1
                if lo <= max(c, 1 - c) < hi and cond(s * x['dr']): sel.append((x, s))
            if not sel: continue
            fav_right = np.mean([(x['y'] == 1) == (s == 1) for x, s in sel]); live_right = np.mean([(x['p'] >= .5) == (x['y'] == 1) for x, s in sel])
            out[f'{int(lo*100)}-{min(int(hi*100),100)}% | {lab}'] = dict(maps=len(sel), share=round(len(sel) / len(rows), 3), fav_map_win=round(float(fav_right), 3), live_model_acc=round(float(live_right), 3))
    return out
for x in R: x['mapfav'] = 1 / (1 + math.exp(-x['z'][0]))
for x in I: x['mapfav'] = x['sp']
out = {'domestic_2023_26_maps': len(R), 'intl_2022_26_maps': len(I),
       'domestic_tiers_by_prematch_map_chance': tiers(R, 'mapfav'), 'intl_tiers_by_prematch_map_chance': tiers(I, 'mapfav')}
(HERE / 'out_draft_tiers.json').write_text(json.dumps(out, indent=1, default=float))
L = ['# Draft-agreement cheat sheet (round 177, 2026-12-07)', '',
     'How often the pre-match favourite wins a map, by its pre-match map chance and whether the locked draft (hero form + counters, live model terms) agrees.',
     'Draft "agrees" = draft logit > +0.1 for the favourite; "disagrees" < -0.1. Rolling out-of-sample 2023-26 (domestic) / 2022-26 (MSC+M).', '']
for name, key in (('Domestic MPL', 'domestic_tiers_by_prematch_map_chance'), ('Internationals', 'intl_tiers_by_prematch_map_chance')):
    L += [f'## {name}', '', '| favourite pre-match map chance | draft | maps | share | favourite won map | live model right |', '|---|---|---|---|---|---|']
    L += [f"| {k.replace(' | ', ' | ').replace('_', ' ')} | {v['maps']} | {100*v['share']:.0f}% | {100*v['fav_map_win']:.1f}% | {100*v['live_model_acc']:.1f}% |" for k, v in out[key].items()] + ['']
open('/mnt/project-files/frenx_vs_model/draft_agreement_cheatsheet.md', 'w').write('\n'.join(L))
print(json.dumps(out, indent=1, default=float))
