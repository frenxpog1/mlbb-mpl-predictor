"""Round 233: lineup deviation with MLBBHub per-map players (PH S17-18, MY S18, ID S17-18; data used with permission,
credit: Data: MLBBHub (mpl.mlbbhub.com)). Usual five = 5 most frequent players over the team's previous maps this season
(walk-forward, >= 5 previous maps). Deviation flag = 1+ player outside the usual five.
(a) series: game-1 lineup deviation vs the rolling-ensemble pre-series odds (logit offset + beta * (flagA - flagB)).
(b) map: next-map live model (pre + score + side + stomp, picks/live_model.py arithmetic) as offset + beta * (flagA - flagB).
Effects in pts and in-sample LL change with bootstrap CIs (series resampled). Compare R8 (ID official, -1.5 pts n.s.)."""
import collections, csv, datetime, json, math, random, re, sys
from pathlib import Path
from common import HERE, events
V = HERE.parents[1]
import importlib.util as iu
sp = iu.spec_from_file_location('m8_live', V / 'picks/m8_live.py'); L = iu.module_from_spec(sp); sp.loader.exec_module(L)
SRC = '/mnt/project-files/mlbbhub/2026-12-07/'
LG = {'ph': 'Philippines', 'id': 'Indonesia', 'my': 'Malaysia'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
f = lambda u, v: bool(u) and bool(v) and (u == v or u in v or v in u)
core = lambda e, i: e['teams'][i].split('|')[-1]
S = {s['match_id']: s for s in csv.DictReader(open(SRC + 'series.csv', encoding='utf-8'))}
G = {(g['match_id'], g['game']): g for g in csv.DictReader(open(SRC + 'games.csv', encoding='utf-8'))}
P = collections.defaultdict(lambda: collections.defaultdict(list))
for p in csv.DictReader(open(SRC + 'players.csv', encoding='utf-8')):
    P[(p['match_id'], p['game'])][p['team']].append(norm(p['player']))
ROLL = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
idx = collections.defaultdict(list)
for e in events():
    if e['kind'] == 'domestic' and e['tournament'].startswith('MPL/'): idx[(e['tournament'].split('/')[1], str(e.get('season')))].append(e)
AC = {}
for s in S.values():
    if s['region'] not in LG or s['score_a'] in ('', None): continue
    sa, sb = int(s['score_a']), int(s['score_b'])
    m = [e for e in idx[(LG[s['region']], s['season'])] if e['day'] == s['date'] and (e['s1'], e['s2']) in ((sa, sb), (sb, sa))]
    if len(m) == 1 and sa != sb:
        e = m[0]; fl = (e['s1'], e['s2']) != (sa, sb)
        AC.setdefault((s['region'], s['team_a']), collections.Counter())[core(e, 1 if fl else 0)] += 1
        AC.setdefault((s['region'], s['team_b']), collections.Counter())[core(e, 0 if fl else 1)] += 1
AL = {k: v.most_common(1)[0][0] for k, v in AC.items()}
close = lambda a, b: abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days) <= 1
def pre_for(s):
    x, y = norm(AL.get((s['region'], s['team_a']), s['team_a'])), norm(AL.get((s['region'], s['team_b']), s['team_b']))
    for e in idx[(LG[s['region']], s['season'])]:
        if not close(e['day'], s['date']) or e['sid'] not in ROLL: continue
        if f(norm(core(e, 0)), x) and f(norm(core(e, 1)), y): return ROLL[e['sid']]
        if f(norm(core(e, 0)), y) and f(norm(core(e, 1)), x): return 1 - ROLL[e['sid']]
    return None

cov = collections.Counter(); hist = collections.defaultdict(collections.Counter); nmaps = collections.Counter()
SER, MAPS, SR = [], [], []   # SR: per-series rows for round 234 (subs_hub.py)
order = sorted(S.values(), key=lambda s: (s['date'] or '', s['match_id']))
for s in order:
    if s['region'] not in LG: continue
    gs = sorted([g for k, g in G.items() if k[0] == s['match_id'] and g['winner_side'] in ('a', 'b')], key=lambda g: int(g['game']))
    if not gs: continue
    bo = int(s['best_of'] or 3); A, B = norm(s['team_a']), norm(s['team_b'])
    rows = []
    for g in gs:
        teams = P.get((s['match_id'], g['game']), {})
        names = list(teams)
        ga_name = g['team_a']; ga_is_A = f(norm(ga_name), A) or f(norm(AL.get((s['region'], ga_name), '')), norm(AL.get((s['region'], s['team_a']), 'x')))
        if not ga_is_A and not (f(norm(ga_name), B) or f(norm(AL.get((s['region'], ga_name), '')), norm(AL.get((s['region'], s['team_b']), 'x')))):
            cov['orientation_unknown'] += 1; rows = None; break
        yA = int((g['winner_side'] == 'a') == ga_is_A)
        side = {'blue': 1, 'red': -1}.get(g['side_a'], 0) * (1 if ga_is_A else -1)
        mins = float(g['duration_sec']) / 60 if g.get('duration_sec') else None
        # lineups: player-team name -> A or B
        lu = {}
        for nm_, pl in teams.items():
            if f(norm(nm_), norm(ga_name)): lu['A' if ga_is_A else 'B'] = pl
            else: lu['B' if ga_is_A else 'A'] = pl
        flags = {}
        for T, key in (('A', (s['region'], s['season'], A)), ('B', (s['region'], s['season'], B))):
            pl = lu.get(T)
            if pl and len(pl) == 5 and nmaps[key] >= 5:
                usual = {p for p, _ in hist[key].most_common(5)}; flags[T] = int(any(p not in usual for p in pl))
            else: flags[T] = None
        rows.append(dict(y=yA, side=side, mins=mins, fA=flags['A'], fB=flags['B'], lu=lu))
    if not rows: continue
    pre = pre_for(s); cov['linked' if pre is not None else 'unlinked'] += 1
    SR.append(dict(s=s, pre=pre, bo=bo, rows=rows, usual={T: {p for p, _ in hist[(s['region'], s['season'], X)].most_common(5)} if nmaps[(s['region'], s['season'], X)] >= 5 else None for T, X in (('A', A), ('B', B))}))
    if pre is not None:
        need = bo // 2 + 1; a = b = 0; prev = None
        for k, r in enumerate(rows):
            if a >= need or b >= need: break
            pm, last = (prev['mins'], 'A' if prev['y'] else 'B') if prev and prev['mins'] is not None else (None, None)
            p = L.live_odds(pre, bo, a, b, r['side'], None, None, pm, last)[0]
            if r['fA'] is not None and r['fB'] is not None:
                MAPS.append(dict(sid=s['match_id'], reg=s['region'], p=p, y=r['y'], x=r['fA'] - r['fB'], fA=r['fA'], fB=r['fB']))
            a += r['y']; b += 1 - r['y']; prev = r
        r0 = rows[0]
        if r0['fA'] is not None and r0['fB'] is not None:
            sa_ = sum(r['y'] for r in rows); SER.append(dict(sid=s['match_id'], reg=s['region'], p=pre, y=int(sa_ > len(rows) - sa_), x=r0['fA'] - r0['fB'], fA=r0['fA'], fB=r0['fB']))
    for r in rows:   # update history after the series (walk-forward)
        for T, key in (('A', (s['region'], s['season'], A)), ('B', (s['region'], s['season'], B))):
            pl = r['lu'].get(T)
            if pl: hist[key].update(pl); nmaps[key] += 1

if __name__ == '__subs__': raise SystemExit
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
def fit(R):
    b = 0.
    for _ in range(50):
        g = h = 0.
        for r in R:
            q = sg(lg(min(max(r['p'], 1e-6), 1 - 1e-6)) + b * r['x']); g += (r['y'] - q) * r['x']; h += q * (1 - q) * r['x'] ** 2
        if h == 0: return 0.
        b += g / (h + 1.0)   # light ridge
    return b
def ll(R, b): return -sum(math.log(sg(lg(min(max(r['p'], 1e-6), 1 - 1e-6)) + b * r['x']) if r['y'] else 1 - sg(lg(min(max(r['p'], 1e-6), 1 - 1e-6)) + b * r['x'])) for r in R) / len(R)
def resid(R):   # pts: team with a deviating lineup vs expectation (from that team's view)
    d = [(r['y'] - r['p']) * (-1) for r in R if r['fA'] and not r['fB']] + [(r['y'] - r['p']) for r in R if r['fB'] and not r['fA']]
    return (round(100 * sum(d) / len(d), 1), len(d)) if d else (None, 0)
def boot(R, n=1000):
    by = collections.defaultdict(list)
    for r in R: by[r['sid']].append(r)
    ks = list(by); rnd = random.Random(7); bs, ds = [], []
    for _ in range(n):
        Rb = [r for k in (rnd.choice(ks) for _ in ks) for r in by[k]]
        b = fit(Rb); bs.append(b); ds.append(ll(Rb, b) - ll(Rb, 0.))
    bs.sort(); ds.sort(); return [round(bs[int(.025 * n)], 3), round(bs[int(.975 * n)], 3)], [round(ds[int(.025 * n)], 4), round(ds[int(.975 * n)], 4)]
def block(R):
    if not R: return {}
    b = fit(R); ci_b, ci_d = boot(R)
    dev_rate = sum(r['fA'] + r['fB'] for r in R) / (2 * len(R))
    return dict(n=len(R), deviation_rate=round(dev_rate, 3), deviating_team_vs_expected_pts=resid(R), beta=round(b, 3), beta_ci=ci_b,
                ll_change_in_sample=round(ll(R, b) - ll(R, 0.), 4), ll_change_ci=ci_d)
res = dict(coverage=dict(cov), series_all=block(SER), series_ph_my=block([r for r in SER if r['reg'] != 'id']),
           maps_all=block(MAPS), maps_ph_my=block([r for r in MAPS if r['reg'] != 'id']), maps_id=block([r for r in MAPS if r['reg'] == 'id']),
           note='Negative beta / negative pts = a team fielding someone outside its usual five does worse than expected. '
                'In-sample LL change with one fitted parameter; CI from series bootstrap. R8 (ID official 2022-26): -1.5 pts, z -0.9.')
(HERE / 'out_lineup_hub.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
