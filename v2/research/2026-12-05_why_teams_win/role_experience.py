"""Round 129 (team science): is experience in high-impact roles worth more than average roster experience?
Roles from Liquipedia roster cards (role column: exp/jgl/mid/gold/roam, ~half of main-roster rows). Per team and series
(strictly earlier maps only): x_role = log1p(career maps of the card's player in that role, all core events);
same_role = log1p(career maps the player played while listed in the same role); new_in_role = player not on the
org's previous tournament card (any role). Offsets on the rolling ensemble logit (A-B differences), coefficients
fitted on 2019-23, test 2024-26 domestic (roles are labelled mostly from 2024, so role terms are also fitted on <=2024 and tested 2025-26), tournament bootstrap; also the first 5 series of each team's tournament.
Compared with average roster experience (mean over the 5 card players) and with the frozen experienced-core index's
building blocks (not modified)."""
import collections, csv, json, math, random, itertools
import numpy as np
from common import HERE, events
from live_calibration import fit
from draft_features import lg
V = HERE.parents[1]; ML = V / 'data/multi_league'
rd = lambda p: list(csv.DictReader(open(p, newline='', encoding='utf-8')))
P = rd(ML / 'identity_2026-12-05/player_identity.csv')
ident = {((p['roster_link'] or p['roster_name']).strip(), p['roster_flag']): p['identity'] for p in P}
link = {(x['tournament'], x['team_key']): x['roster_card'] for x in rd(ML / 'identity_2026-12-05/team_key_links.csv') if x['roster_card']}
ROLE = {'exp': 'exp', 'jgl': 'jgl', 'jungle': 'jgl', 'jungler': 'jgl', 'mid': 'mid', 'gold': 'gold', 'roam': 'roam', 'roamer': 'roam'}
role = {}
for r in rd(ML / 'liquipedia_2026-12-05/rosters.csv'):
    if r['group'] != 'main': continue
    pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag'])); rl = ROLE.get(r['role'].strip().casefold())
    if pid and rl: role[(r['tournament'], r['team'].strip(), pid)] = rl
S = {s['series_id']: s for s in rd(ML / 'liquipedia_2026-12-05/series.csv')}
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
maps_all = collections.Counter(); maps_role = collections.Counter(); prev_card = {}; cur_card = {}
org = lambda t: t.split('|', 1)[1]
team_n = collections.Counter(); X = []
for _, g in itertools.groupby(ev, key=lambda e: e['day']):
    g = list(g); upd = []
    for e in g:
        s = S.get(e['sid']); cards = [link.get((e['tournament'], s[f'team{i}_key'].strip()), '') if s else '' for i in (1, 2)]
        feats = []
        for i in (0, 1):
            ps = e['players'][i]; rl = {role.get((e['tournament'], cards[i], p)): p for p in ps if role.get((e['tournament'], cards[i], p))}
            pk = (org(e['teams'][i]), e['league'])
            prev = prev_card.get(pk, set()) if cur_card.get(pk, (None,))[0] != e['tournament'] else cur_card[pk][2]
            f = dict(avg=np.mean([math.log1p(maps_all[p]) for p in ps]) if ps else None)
            for k in ('jgl', 'roam', 'gold', 'exp', 'mid'):
                p = rl.get(k); f[k] = math.log1p(maps_all[p]) if p else None
                f[k + '_same'] = math.log1p(maps_role[(p, k)]) if p else None
                f[k + '_new'] = (int(p not in prev) if prev else None) if p else None
            feats.append(f)
        r = R.get(e['sid'])
        if r and e['kind'] == 'domestic' and e['s1'] != e['s2']:
            p = min(max(float(r['ensemble']), 1e-6), 1 - 1e-6)
            X.append(dict(t=e['tournament'], year=int(r['year']), y=int(r['y']), z=lg(p), fa=feats[0], fb=feats[1],
                          early=min(team_n[(e['tournament'], e['teams'][0])], team_n[(e['tournament'], e['teams'][1])]) < 5))
        for i in (0, 1): team_n[(e['tournament'], e['teams'][i])] += 1
        upd.append((e, cards))
    for e, cards in upd:
        for i in (0, 1):
            pk = (org(e['teams'][i]), e['league'])
            if cur_card.get(pk, (None,))[0] != e['tournament']:
                if pk in cur_card: prev_card[pk] = cur_card[pk][1]
                cur_card[pk] = (e['tournament'], set(e['players'][i]), prev_card.get(pk, set()))
            for p in e['players'][i]:
                maps_all[p] += len(e['maps']); k = role.get((e['tournament'], cards[i], p))
                if k: maps_role[(p, k)] += len(e['maps'])
def run(keys, rows, cut=2023):
    sel = [x for x in rows if all(x['fa'][k] is not None and x['fb'][k] is not None for k in keys)]
    Z = lambda x, ks: [x['z']] + [x['fa'][k] - x['fb'][k] for k in ks]
    tr = [x for x in sel if x['year'] <= cut]; te = [x for x in sel if x['year'] > cut]
    if len(tr) < 150 or len(te) < 100: return dict(n_train=len(tr), n_test=len(te), result='too few')
    b0 = fit(np.array([Z(x, []) for x in tr]), np.array([x['y'] for x in tr])); b1 = fit(np.array([Z(x, keys) for x in tr]), np.array([x['y'] for x in tr]))
    sg = lambda v: 1 / (1 + math.exp(-v)); ll = lambda p, y: -math.log(p if y else 1 - p)
    by = collections.defaultdict(list); be = collections.defaultdict(list)
    for x in te:
        d = ll(sg(b1[0] + b1[1:] @ np.array(Z(x, keys))), x['y']) - ll(sg(b0[0] + b0[1:] @ np.array(Z(x, []))), x['y'])
        by[x['t']].append(d)
        if x['early']: be[x['t']].append(d)
    def ci(B):
        n = sum(map(len, B.values())); T = list(B); rnd = random.Random(129)
        bs = np.array([sum(sum(B[t]) for t in c) / sum(len(B[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000))])
        return dict(n=n, dLL=round(sum(map(sum, B.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)], p_one=round(float((bs >= 0).mean()), 3))
    return dict(n_train=len(tr), coefs=[round(float(v), 3) for v in b1[2:]], all=ci(by), first5=ci(be))
out = {'n_domestic': len(X), 'coverage_jgl_roam_both': sum(1 for x in X if None not in (x['fa']['jgl'], x['fb']['jgl'], x['fa']['roam'], x['fb']['roam']))}
TESTS = {'avg_experience': ['avg'], 'jungler': ['jgl'], 'roamer': ['roam'], 'gold': ['gold'], 'jgl+roam': ['jgl', 'roam'],
         'avg+jgl+roam': ['avg', 'jgl', 'roam'], 'same_role jgl+roam': ['jgl_same', 'roam_same'], 'new_in_role jgl+roam': ['jgl_new', 'roam_new'],
         'all five roles': ['exp', 'jgl', 'mid', 'gold', 'roam']}
for nm, ks in TESTS.items(): out[nm] = run(ks, X); print(nm, out[nm], flush=True)
out['role_years'] = dict(collections.Counter(x['year'] for x in X if x['fa']['jgl'] is not None))
for nm, ks in TESTS.items(): out['train_to_2024__' + nm] = run(ks, X, 2024); print('t2024', nm, out['train_to_2024__' + nm], flush=True)
(HERE / 'out_role_experience.json').write_text(json.dumps(out, indent=1))
# leave-one-tournament-out CV inside the years that have roles (2025-26), offsets on the ensemble
def loto(keys, base_keys=()):
    sel = [x for x in X if x['year'] >= 2025 and all(x['fa'][k] is not None and x['fb'][k] is not None for k in set(keys) | set(base_keys))]
    Z = lambda x, ks: [x['z']] + [x['fa'][k] - x['fb'][k] for k in ks]
    sg = lambda v: 1 / (1 + math.exp(-v)); ll = lambda p, y: -math.log(p if y else 1 - p)
    by = collections.defaultdict(list)
    for t in sorted({x['t'] for x in sel}):
        tr = [x for x in sel if x['t'] != t]; te = [x for x in sel if x['t'] == t]
        b0 = fit(np.array([Z(x, list(base_keys)) for x in tr]), np.array([x['y'] for x in tr])); b1 = fit(np.array([Z(x, list(base_keys) + list(keys)) for x in tr]), np.array([x['y'] for x in tr]))
        for x in te: by[t].append(ll(sg(b1[0] + b1[1:] @ np.array(Z(x, list(base_keys) + list(keys)))), x['y']) - ll(sg(b0[0] + b0[1:] @ np.array(Z(x, list(base_keys)))), x['y']))
    n = sum(map(len, by.values())); T = list(by); rnd = random.Random(1291)
    bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000))])
    return dict(n=n, tournaments=len(T), dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)])
out['loto_2025_26'] = {'avg': loto(['avg']), 'jgl+roam': loto(['jgl', 'roam']), 'jgl+roam beyond avg': loto(['jgl', 'roam'], ['avg']),
                       'same_role jgl+roam beyond avg': loto(['jgl_same', 'roam_same'], ['avg']), 'new_in_role jgl+roam': loto(['jgl_new', 'roam_new']),
                       'exp+mid+gold beyond avg': loto(['exp', 'mid', 'gold'], ['avg'])}
print(json.dumps(out['loto_2025_26'], indent=1))
(HERE / 'out_role_experience.json').write_text(json.dumps(out, indent=1))
