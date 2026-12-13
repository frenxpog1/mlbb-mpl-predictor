"""Round 128: confirmatory scoring of the pre-registered candidates (notes/PREREGISTERED_S19.md) plus the provisional
live-tool items, on series dated on/after --after (default 2026-12-07 = first day after the freeze). NO refitting:
every coefficient below is copied from the frozen note or from the shipped picks/*.json bundles.

How to use when new data lands (S19, M8):
  1. Put the new Mac snapshot where the loaders read it (data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05
     for core series/maps/rosters, mac_update_2026-12-06/liquipedia_extra for extra maps), as earlier updates did.
  2. python rolling_eval.py   (re-creates out_rolling_predictions.csv; its settings are rolling, chosen on earlier years)
  3. python score_preregistered.py [--after 2026-12-07]  -> out_score_preregistered.json
PASS = mean log-loss change < 0 with one-sided bootstrap p < 0.05 (tournament clusters). With fewer than 30 series (pre-
match items) or 60 maps (live items) the item reports 'not enough data yet'. --pseudo-after DATE runs the same code on
older data ONLY to check the code path; such output is labelled NOT A TEST (those data shaped the candidates).
Item 7 (international variants) is scored by picks/m8_score.py (p_roll / p_ke vs frozen), not here.
Round 476 audit fix: the PASS rule above is replaced by tools/prospective_test.py (>= 5 tournaments else 'insufficient
evidence'; cluster t-test + tournament bootstrap, larger p; Holm across all items of the run; PASS / not passed only with
--checkpoint NAME from PREREGISTERED_S19.md 'Evaluation schedule', otherwise 'interim'). Unknown-order series are
skipped in the live map items."""
import argparse, collections, csv, json, math, random, itertools, datetime as dt
import numpy as np
from common import HERE, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from hero_alias import canon_maps
from intl_name_link import NL
import backtest as bt
import sys as _sys; _sys.path.insert(0, str(HERE.parents[1] / 'tools')); import prospective_test as pt
V = HERE.parents[1]
EXTRA = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
sg = lambda x: 1 / (1 + math.exp(-x)); LL = lambda p, y: -math.log(max(p if y else 1 - p, 1e-12))
ap = argparse.ArgumentParser(); ap.add_argument('--after', default='2026-12-07'); ap.add_argument('--pseudo-after'); ap.add_argument('--checkpoint')
a = ap.parse_args(); AFTER = a.pseudo_after or a.after; PSEUDO = bool(a.pseudo_after) or (a.pseudo_after or a.after) < pt.PROSPECTIVE_START  # R482: earlier windows are development data
ev = events(); E = {e['sid']: e for e in ev}
pt.validate_checkpoint(a.checkpoint, AFTER, PSEUDO, ev)  # round 482 (audit 2 bug 3)
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
def verdict(by, minimum):
    return pt.cluster_test(by, minimum)
# ---------- pre-match items 1, 3, 4, 5 (domestic, decided series) ----------
D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
first_card = {}; champ_day = collections.defaultdict(list); shared = collections.Counter()
last_day = collections.defaultdict(str); by_t = collections.defaultdict(list)
for e in ev: by_t[e['tournament']].append(e); last_day[e['tournament']] = max(last_day[e['tournament']], e['day'])
title_events = {}
for t, es in by_t.items():   # winner of the tournament's last-day series = title (MPL / MSC / M), as frozen
    if not (t.startswith('MPL/') or t.startswith('MSC') or t.startswith('M') and t[1:2].isdigit()): continue
    fin = [e for e in es if e['day'] == last_day[t] and e['s1'] != e['s2']]
    if fin: title_events[fin[-1]['sid']] = 1
cnt = collections.Counter(); hist = collections.defaultdict(list)
SET = {l: s for l, s in __import__('common').OWN.items()}
eng = {l: bt.Engine(scope='league', league=l, **s) for l, s in SET.items()}
names = collections.defaultdict(set); flag = {}; nser = collections.Counter()
norm = lambda s: ''.join(ch for ch in s.casefold() if ch.isalnum())
pre_rows = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        ps = e['players']
        def champ(i): return np.mean([any(c < D(e['day']) for c in champ_day.get(p, [])) for p in ps[i]]) if ps[i] else 0.
        def fam(i):
            pr = [shared[tuple(sorted((x, y)))] for j, x in enumerate(ps[i]) for y in ps[i][j + 1:]]
            return math.log1p(np.mean(pr)) if pr else 0.
        if e['league'] in eng and e['kind'] == 'domestic':
            for i, t in enumerate(e['teams']):
                if t not in eng[e['league']].base:
                    kc = sum(p in eng[e['league']].carry for p in ps[i]); n = norm(t.split('|', 1)[1])
                    flag[t] = int(kc < 3 and n not in names[e['league']]); names[e['league']].add(n)
        r = R.get(e['sid'])
        if r and e['kind'] == 'domestic' and e['s1'] != e['s2'] and e['day'] >= AFTER:
            p = min(max(float(r['ensemble']), 1e-6), 1 - 1e-6); z = lg(p); y = int(e['s1'] > e['s2'])
            idx = lambda i: ((champ(i) - 0.2113) / 0.3096 + (fam(i) - 3.3885) / 0.8481) / 2
            f = 0 if p >= .5 else 1; fav, dog = e['teams'][f], e['teams'][1 - f]
            reg = not ('playoff' in e['tournament'].casefold() or e['bo'] >= 5)
            nw = int(flag.get(e['teams'][0], 0) and nser[e['teams'][0]] < 20) - int(flag.get(e['teams'][1], 0) and nser[e['teams'][1]] < 20)
            hot = int(len(hist[dog]) >= 3 and hist[dog][-3:] == [1, 1, 1])
            pre_rows.append(dict(t=e['tournament'], y=y, base=p,
                                 c1=(sg(0.0403 + 0.8746 * z), sg(0.0397 + 0.8167 * z + 0.0990 * (idx(0) - idx(1)))),
                                 c3=(p, sg(z + 0.114) if reg else p), c4=(p, sg(z - 0.10 * nw)),
                                 c5=(p, sg(z * 0.85) if hot else p)))
        if r and e['s1'] != e['s2']:
            p = float(r['ensemble']); f = 0 if p >= .5 else 1; w = 0 if e['s1'] > e['s2'] else 1
            hist[e['teams'][f]].append(int(w == f)); hist[e['teams'][1 - f]].append(int(w != f))
        for t in e['teams']: nser[t] += 1
    for e in g:
        for x in eng.values(): x.update(e)
        n_maps = len(e['maps'])
        for i in (0, 1):
            ps = e['players'][i]
            for j, x in enumerate(ps):
                for y2 in ps[j + 1:]: shared[tuple(sorted((x, y2)))] += n_maps
        if e['sid'] in title_events:
            w = 0 if e['s1'] > e['s2'] else 1
            for pl in e['players'][w]: champ_day[pl].append(D(e['day']))
out = dict(after=AFTER, label='NOT A TEST - code-path check on data that shaped the candidates' if PSEUDO else 'confirmatory',
           frozen='notes/PREREGISTERED_S19.md', items={})
for key, name in (('c1', '1 experienced-core index'), ('c3', '3 team1 intercept'), ('c4', '4 newcomer discount'), ('c5', '5 hot underdog')):
    by = collections.defaultdict(list)
    for x in pre_rows: by[x['t']].append(LL(x[key][1], x['y']) - LL(x[key][0], x['y']))
    out['items'][name] = verdict(by, 30)
# ---------- item 6: Beta-mixed exact scores (domestic + international, frozen kappa 10, at series start) ----------
G = np.linspace(0.005, 0.995, 199)
def sdist(q, need):
    o = collections.defaultdict(float)
    def go(x, y, pr):
        if x == need or y == need: o[(x, y)] += pr; return
        go(x + 1, y, pr * q); go(x, y + 1, pr * (1 - q))
    go(0, 0, 1.); return o
def mdist(q, need, k=10):
    from scipy.stats import beta as B
    w = B.pdf(G, k * q, k * (1 - q)); w /= w.sum(); o = collections.defaultdict(float)
    for gq, wi in zip(G, w):
        for s, v in sdist(gq, need).items(): o[s] += wi * v
    return o
ieng = NL(scope='pooled', k=32, regress=0.9, k_off=16); ipre = {}
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international': ipre[e['sid']] = ieng.predict(e)
    for e in g: ieng.update(e)
by6 = collections.defaultdict(list); by6b3 = collections.defaultdict(list)
for e in ev:
    if e['day'] < AFTER or e['bo'] not in (3, 5, 7) or e['s1'] == e['s2']: continue
    q = map_p(float(R[e['sid']]['ensemble']), e['bo']) if e['sid'] in R else (map_p(ipre[e['sid']], e['bo']) if e['sid'] in ipre else None)
    if q is None: continue
    need = e['bo'] // 2 + 1; s = (e['s1'], e['s2'])
    if max(s) != need: continue
    v = -math.log(max(mdist(q, need)[s], 1e-12)) + math.log(max(sdist(q, need)[s], 1e-12))
    by6[e['tournament']].append(v)
    if need == 2: by6b3[e['tournament']].append(v)
out['items']['6 beta-mixed exact scores'] = verdict(by6, 30)
out['items']['6b Bo3 urn (live_model --exact, r127)'] = verdict(by6b3, 30)
# ---------- live map items: 2 stomp, draft, extra-event hero stats, shrink 40/10 ----------
cfg = json.loads((V / 'picks/live_model.json').read_text())
core = canon_maps(load_maps()); extra = canon_maps(load_maps(EXTRA))
allc = sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g']))
start = D(AFTER)
F_cur = walk(allc, hero_half=90, pair_half=365, shrink=tuple(cfg['shrink']))[0]
F_s5 = walk(allc, hero_half=90, pair_half=365, shrink=(5, 3, 3))[0]
F_core = walk(sorted(core, key=lambda m: (m['day'], m['sid'], m['g'])), hero_half=90, pair_half=365, shrink=(5, 3, 3))[0]
J = lambda f: json.loads((V / 'picks' / f).read_text())['coefs']
c_s5, c_core = J('draft_model_shrink5_2026-12-06.json'), J('draft_model_core_only_2026-12-05.json')
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
from draft_features import SNAP
dur = {}
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    try: mm, ss = m['duration'].split(':')[-2:]; dur[(m['series_id'], int(m['game_number']))] = int(mm) + int(ss) / 60
    except (ValueError, TypeError): pass
lin = lambda c, v: sg(c[0] + sum(ci * vi for ci, vi in zip(c[1:], v)))
L = {k: collections.defaultdict(list) for k in ('2 stomp (no draft)', '2 stomp (with draft)', 'draft terms', 'extra-event hero stats', 'shrink 40/10')}
for e in ev:
    if e['day'] < AFTER or e['bo'] not in (3, 5, 7) or e['s1'] == e['s2'] or not e.get('maps_known', True): continue
    pre = float(R[e['sid']]['ensemble']) if e['sid'] in R else ipre.get(e['sid'])
    if pre is None: continue
    mp = map_p(pre, e['bo']); z = lg(min(max(mp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0; lastw = None
    for i, w in enumerate(e['maps']):
        if sa >= need or sb >= need: break
        k = (e['sid'], i + 1); y = int(w == 1); base = [z, sa - sb, side.get(k, 0)]
        dmin = dur.get((e['sid'], i)) if i else None
        if dmin and lastw is not None:
            dm = (-1 if lastw == 1 else 1) * max(0., (16 - dmin) / 4)
            L['2 stomp (no draft)'][e['tournament']].append(LL(lin(cfg['coefs_without_draft_prev_map'], base + [dm]), y) - LL(lin(cfg['coefs_without_draft'], base), y))
            if k in F_cur:
                fd = F_cur[k][:2]
                L['2 stomp (with draft)'][e['tournament']].append(LL(lin(cfg['coefs_with_draft_prev_map'], base + fd + [dm]), y) - LL(lin(cfg['coefs_with_draft'], base + fd), y))
        if k in F_cur and k in F_s5 and k in F_core:
            pc = lin(cfg['coefs_with_draft'], base + F_cur[k][:2])
            L['draft terms'][e['tournament']].append(LL(pc, y) - LL(lin(cfg['coefs_without_draft'], base), y))
            L['extra-event hero stats'][e['tournament']].append(LL(lin(c_s5, base + F_s5[k][:2]), y) - LL(lin(c_core, base + F_core[k][:2]), y))
            L['shrink 40/10'][e['tournament']].append(LL(pc, y) - LL(lin(c_s5, base + F_s5[k][:2]), y))
        sa += w == 1; sb += w != 1; lastw = w
for k, by in L.items(): out['items'][k] = verdict(by, 60)
out['items']['7 international variants'] = dict(result='scored by picks/m8_score.py (p_roll / p_ke vs frozen)')
conf = {k: v for k, v in out['items'].items() if 'status' in v}; pt.holm(conf)
for v in conf.values(): v['result'] = pt.label(v, checkpoint=a.checkpoint, pseudo=PSEUDO)
out['_test'] = dict(rule='tools/prospective_test.py, Holm over %d items' % len(conf), checkpoint=a.checkpoint or 'none (interim)')
name = 'out_score_preregistered%s.json' % ('_PSEUDO_NOT_A_TEST' if PSEUDO else '')
(HERE / name).write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
