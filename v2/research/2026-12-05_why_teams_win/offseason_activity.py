"""Round 219: off-season activity. R213 put the remaining headroom on returning teams whose strength changed over the
off-season. Is off-season play (events between the end of the league's previous MPL tournament and the start of
this one) a visible proxy? Sources (mac_update_2026-12-06b): core layer (MSC/M and other MPL-adjacent events),
liquipedia_extra (MDL, ESL/Snapdragon, MCT, SEA Games...), liquipedia_more (tiered tournaments); deduped by series_id,
played series with a date only. A team-season's activity = series played by a team whose name equals the MPL team's
name, or whose registered roster in that tournament shares >= 3 players with the MPL roster card.
Outcome: residual (y - rolling ensemble p) over the team's first 10 series; tournament-clustered z; usable terms
(any activity; off-season win rate minus .5 shrunk by n/(n+10)) fitted <=2022, tested 2023-26."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events
D = HERE.parent.parent / 'data/multi_league/mac_update_2026-12-06b'
norm = lambda s: ' '.join(s.lower().replace('-', ' ').split())
seen = set(); OFF = []   # (date, tournament, team1, team2, s1, s2)
for sub in ('liquipedia_2026-12-05', 'liquipedia_extra', 'liquipedia_more'):
    for r in csv.DictReader(open(D / sub / 'series.csv', encoding='utf-8')):
        if r['series_id'] in seen or not r['date'] or r.get('status', 'played') not in ('played', ''): continue
        if r['league'].startswith('MPL') and r['kind'] == 'domestic': continue
        try: s1, s2 = int(r['score1']), int(r['score2'])
        except ValueError: continue
        seen.add(r['series_id']); OFF.append((r['date'][:10], r['tournament'], norm(r['team1_key']), norm(r['team2_key']), s1, s2))
ROST = collections.defaultdict(set)
for sub in ('liquipedia_2026-12-05', 'liquipedia_extra', 'liquipedia_more'):
    p = D / sub / 'rosters.csv'
    if not p.exists(): continue
    for r in csv.DictReader(open(p, encoding='utf-8')):
        if r['group'] == 'main' and r['player']: ROST[(r['tournament'], norm(r['team']))].add(norm(r['player']))
ev = events(); ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
act = {}   # team key -> dict(n, w, maps)
for lg in LEAGUES:
    by_t = collections.OrderedDict()
    for e in ev:
        if e['league'] == lg and e['kind'] == 'domestic': by_t.setdefault(e['tournament'], []).append(e)
    tl = list(by_t)
    for ti in range(1, len(tl)):
        prev_end = max(e['day'] for e in by_t[tl[ti - 1]]); start = min(e['day'] for e in by_t[tl[ti]])
        prev_names = {x.split('|')[-1] for e in by_t[tl[ti - 1]] for x in e['teams']}
        win = [o for o in OFF if prev_end < o[0] < start]
        cards = {}
        for e in by_t[tl[ti]]:
            for x, c in zip(e['teams'], e['players']): cards.setdefault(x, {norm(p.split(':', 1)[-1]) for p in c})
        for x, card in cards.items():
            nm = norm(x.split('|')[-1])
            if x.split('|')[-1] not in prev_names: continue   # returning teams only
            n = w = 0
            for d, t, a, b, s1, s2 in win:
                side = None
                for i, tm in ((0, a), (1, b)):
                    if tm == nm or len(card & ROST.get((t, tm), set())) >= 3: side = i
                if side is None or s1 == s2: continue
                n += 1; w += int((s1 > s2) == (side == 0))
            act[x] = dict(n=n, w=w, gap_days=(np.datetime64(start) - np.datetime64(prev_end)).astype(int))
rows = []; cnt = collections.Counter(); ser = []
for e in ev:
    p = ens.get(e['sid'])
    if p is None or e['s1'] == e['s2']: continue
    y = int(e['s1'] > e['s2']); f = []
    for x, px, yx in ((e['teams'][0], p, y), (e['teams'][1], 1 - p, 1 - y)):
        cnt[x] += 1; a = act.get(x)
        if a and cnt[x] <= 10:
            wr = (a['w'] / a['n'] - .5) * a['n'] / (a['n'] + 10) if a['n'] else 0.
            rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), r=yx - px, any=int(a['n'] > 0), logn=math.log1p(a['n']), wr=wr))
            f.append((int(a['n'] > 0), wr))
        else: f.append(None)
    if f[0] is not None and f[1] is not None: ser.append((int(e['day'][:4]), p, y, f[0][0] - f[1][0], f[0][1] - f[1][1]))
def clus(R, key):
    x = np.array([r[key] for r in R], float); y = np.array([r['r'] for r in R]); x = x - x.mean()
    b = (x * y).sum() / (x * x).sum(); g = collections.defaultdict(float)
    for xi, yi, r in zip(x, y, R): g[r['t']] += xi * (yi - b * xi)
    se = math.sqrt(sum(v * v for v in g.values())) / (x * x).sum(); return dict(coef=round(float(b), 4), z=round(float(b / se), 2))
res = dict(offseason_series_pool=len(OFF), returning_team_seasons=len(act),
           share_active=round(float(np.mean([a['n'] > 0 for a in act.values()])), 3),
           median_series_if_active=float(np.median([a['n'] for a in act.values() if a['n']] or [0])))
for per, sel in (('all', lambda r: True), ('<=2022', lambda r: r['yr'] <= 2022), ('2023-26', lambda r: r['yr'] >= 2023)):
    R = [r for r in rows if sel(r)]
    res[per] = dict(n=len(R), any_active=clus(R, 'any'), log_series=clus(R, 'logn'), shrunk_winrate=clus(R, 'wr'),
                    resid_active_pts=round(100 * np.mean([r['r'] for r in R if r['any']]), 1),
                    resid_idle_pts=round(100 * np.mean([r['r'] for r in R if not r['any']]), 1))
L = lambda p: math.log(p / (1 - p))
def fit(T):
    b = np.zeros(2)
    for _ in range(30):
        g = np.zeros(2); H = np.eye(2)
        for _, p, y, d1, d2 in T:
            x = np.array([d1, d2]); q = 1 / (1 + math.exp(-(L(min(max(p, 1e-4), 1 - 1e-4)) + b @ x))); g += (y - q) * x; H += q * (1 - q) * np.outer(x, x)
        b = b + np.linalg.solve(H, g - b)
    return b
tr = [s for s in ser if s[0] <= 2022]; te = [s for s in ser if s[0] >= 2023]; bb = fit(tr); d = []
for _, p, y, d1, d2 in te:
    p = min(max(p, 1e-4), 1 - 1e-4); q = 1 / (1 + math.exp(-(L(p) + bb @ np.array([d1, d2])))); d.append(-math.log(q if y else 1 - q) + math.log(p if y else 1 - p))
d = np.array(d); rg = np.random.default_rng(219); bs = [d[rg.integers(0, len(d), len(d))].mean() for _ in range(2000)]
res['term'] = dict(coef_any_winrate=[round(float(x), 3) for x in bb], n_train=len(tr), n_test=len(te), dLL=round(float(d.mean()), 5),
                   ci95=[round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)])
(HERE / 'out_offseason_activity.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))

# single-feature terms (any activity only), fitted <=2022 and on 2019-22 + check by year
def fit1d(T, j):
    b = 0.
    for _ in range(30):
        g = h = 0.
        for row in T:
            p, y, x = row[1], row[2], row[3 + j]; q = 1 / (1 + math.exp(-(L(min(max(p, 1e-4), 1 - 1e-4)) + b * x))); g += (y - q) * x; h += q * (1 - q) * x * x
        b += (g - b) / (h + 1.)
    return b
single = {}
for j, nm in ((0, 'any'), (1, 'winrate')):
    b1 = fit1d(tr, j); d = []
    for row in te:
        p = min(max(row[1], 1e-4), 1 - 1e-4); q = 1 / (1 + math.exp(-(L(p) + b1 * row[3 + j]))); d.append(-math.log(q if row[2] else 1 - q) + math.log(p if row[2] else 1 - p))
    d = np.array(d); bs = [d[rg.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    single[nm] = dict(coef=round(float(b1), 3), dLL=round(float(d.mean()), 5), ci95=[round(float(np.quantile(bs, .025)), 5), round(float(np.quantile(bs, .975)), 5)])
res['single_terms'] = single
(HERE / 'out_offseason_activity.json').write_text(json.dumps(res, indent=1)); print(json.dumps(single, indent=1))
