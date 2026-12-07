"""Round 175: dataset audit across the three Liquipedia layers (core, extra, more). Read-only.
(1) duplicate maps across/within layers: same day + same two 5-hero drafts (either orientation); winner agreement.
(2) maps dropped for <5 picks per side, by layer and year. (3) series date precision/flags. (4) hero-name variants
that normalise to the same string (spaces/punctuation/case) after hero_alias.canon. (5) does any duplicate touch the
rolling test set (core sids in out_rolling_predictions)? The draft-stat walk uses core+extra; duplicates there
double-count a map in hero form/counters (not a leak: stats use earlier days only)."""
import collections, csv, json, re, datetime as dt
from common import HERE
from draft_features import load_maps, SNAP
from hero_alias import canon
D = HERE.parents[1] / 'data/multi_league'
LAY = {'core': SNAP, 'extra': D / 'mac_update_2026-12-06/liquipedia_extra', 'more': D / 'mac_update_2026-12-06b/liquipedia_more'}
out = {}
maps = {k: load_maps(p) for k, p in LAY.items()}
out['maps_loaded'] = {k: len(v) for k, v in maps.items()}
fp = collections.defaultdict(list)
for k, ms in maps.items():
    for m in ms:
        a, b = frozenset(map(canon, m['a'])), frozenset(map(canon, m['b']))
        key = (m['day'],) + tuple(sorted([tuple(sorted(a)), tuple(sorted(b))]))
        win = tuple(sorted(a)) if m['y'] == 1 else tuple(sorted(b))
        fp[key].append((k, m['sid'], win))
pairs = collections.Counter(); within = collections.Counter(); disagree = collections.Counter(); ex = []
for key, L in fp.items():
    if len(L) < 2: continue
    lays = [l for l, _, _ in L]
    for l in set(lays):
        if lays.count(l) > 1: within[l] += 1
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            if L[i][0] != L[j][0]:
                pr = '+'.join(sorted((L[i][0], L[j][0]))); pairs[pr] += 1
                if L[i][2] != L[j][2]: disagree[pr] += 1; len(ex) < 5 and ex.append([L[i][1], L[j][1]])
out['duplicate_maps_across_layers'] = dict(pairs); out['winner_disagreements'] = dict(disagree); out['disagree_examples'] = ex
out['duplicate_maps_within_layer'] = dict(within)
roll = {r['sid'] for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
core_dup = {sid for L in fp.values() if len(L) > 1 for l, sid, _ in L if l == 'core' and any(x[0] != 'core' for x in L)}
out['core_maps_duplicated_in_extra_or_more'] = len(core_dup); out['of_which_in_rolling_series'] = len(core_dup & roll)
drop = collections.defaultdict(collections.Counter); prec = collections.defaultdict(collections.Counter)
for k, p in LAY.items():
    S = {s['series_id']: s for s in csv.DictReader(open(p / 'series.csv', encoding='utf-8'))}
    for s in S.values(): prec[k][s['date_precision'] or 'blank'] += 1; prec[k]['flag:' + (s['date_flag'] or 'none')] += 1
    for m in csv.DictReader(open(p / 'maps.csv', encoding='utf-8')):
        s = S.get(m['series_id']); y = (s['date'][:4] if s and s['date'] else 'nodate')
        na = len([h for h in m['team1_picks'].split('|') if h.strip()]); nb = len([h for h in m['team2_picks'].split('|') if h.strip()])
        if m['winner'] in ('1', '2') and (na != 5 or nb != 5): drop[k][y] += 1
out['maps_dropped_lt5_picks'] = {k: dict(sorted(v.items())) for k, v in drop.items()}
out['date_precision'] = {k: dict(v) for k, v in prec.items()}
names = collections.Counter(canon(h) for ms in maps.values() for m in ms for h in m['a'] + m['b'])
norm = collections.defaultdict(list)
for h in names: norm[re.sub(r'[^a-z0-9]', '', h)].append(h)
out['hero_names'] = len(names); out['hero_name_variants_same_normal_form'] = {k: v for k, v in norm.items() if len(v) > 1}
out['rare_hero_names_le3'] = sorted([h for h, c in names.items() if c <= 3])
(HERE / 'out_data_audit.json').write_text(json.dumps(out, indent=1, default=str)); print(json.dumps(out, indent=1, default=str))
