"""Round 130: comeback / late-game style from MPL ID official match data (id-mpl.com, S9-S18).
Comeback map = won with fewer kills than the opponent (gold is final-state, so winners nearly always lead it; kills are
the best available proxy of who was ahead). Per team (official short name) and tournament: comeback rate
(comeback wins / maps where it had fewer kills, plus wins share), long-map win rate (maps > 20 min).
(a) Persistence: split-half within tournament and next-tournament correlation of the empirical-Bayes-shrunk rates
    (residual vs the team's overall map win rate, so it is a style, not strength).
(b) Pre-series: team's past (all earlier maps, decayed 365 d) comeback-rate residual and long-map residual as offsets on
    the rolling ensemble logit; rolling by season (fit on earlier seasons, test S12-S18), tournament bootstrap.
(c) Live: next map after a long previous map (>20 min): does the long-map residual difference predict the next map
    beyond the live map logit + score (domestic live rows for MPL ID)?"""
import collections, csv, json, math, random, datetime as dt
import numpy as np
from common import HERE, events
from live_calibration import fit
from live_states import map_p
from draft_features import lg
V = HERE.parents[1]; IDM = V / 'data/multi_league/idmpl_2026-12-05'
rd = lambda p: list(csv.DictReader(open(p, newline='', encoding='utf-8')))
links = {r['match_id']: r for r in rd(IDM / 'links.csv') if r['series_id']}
G = [g for g in rd(IDM / 'games.csv') if g['match_id'] in links]
D = lambda s: dt.date.fromisoformat(s[:10]).toordinal()
maps = []
for g in G:
    L = links[g['match_id']]; kl, kr = int(g['kills_left']), int(g['kills_right']); dur = int(g['duration_s'] or 0) / 60
    for side, team, opp, k, ko in (('left', g['team_left'], g['team_right'], kl, kr), ('right', g['team_right'], g['team_left'], kr, kl)):
        maps.append(dict(mid=g['match_id'], game=int(g['game']), sid=L['series_id'], day=D(L['day']), t=L['tournament'], team=team, opp=opp,
                         win=int(g['winner_side'] == side), behind=int(k < ko), long=int(dur > 20), dur=dur))
maps.sort(key=lambda m: (m['day'], m['mid'], m['game']))
# (a) persistence of style residuals
def style(ms):
    w = np.mean([m['win'] for m in ms]) if ms else .5
    beh = [m for m in ms if m['behind']]; lon = [m for m in ms if m['long']]
    cb = (sum(m['win'] for m in beh) + 2 * .2) / (len(beh) + 2) if True else None   # shrink to ~league comeback rate
    lr = (sum(m['win'] for m in lon) + 3 * w) / (len(lon) + 3)
    return cb - 0.2 * 0 - (0.2 + 0.6 * (w - .5)), lr - w, len(beh), len(lon)
by_tt = collections.defaultdict(list)
for m in maps: by_tt[(m['t'], m['team'])].append(m)
league_cb = np.mean([m['win'] for m in maps if m['behind']])
half = []; nxt = []
order_t = sorted({m['t'] for m in maps}, key=lambda t: min(x['day'] for x in maps if x['t'] == t))
for (t, team), ms in by_tt.items():
    if len(ms) < 16: continue
    a, b = ms[::2], ms[1::2]; half.append((style(a), style(b)))
    i = order_t.index(t)
    if i + 1 < len(order_t) and (order_t[i + 1], team) in by_tt and len(by_tt[(order_t[i + 1], team)]) >= 16:
        nxt.append((style(ms), style(by_tt[(order_t[i + 1], team)])))
corr = lambda P, j: round(float(np.corrcoef([p[0][j] for p in P], [p[1][j] for p in P])[0, 1]), 3)
out = dict(n_maps=len(G), league_comeback_win_rate=round(float(league_cb), 3), long_map_share=round(float(np.mean([m['long'] for m in maps])), 3),
           split_half=dict(n=len(half), comeback=corr(half, 0), long_map=corr(half, 1)),
           next_tournament=dict(n=len(nxt), comeback=corr(nxt, 0), long_map=corr(nxt, 1)))
# (b) pre-series offsets with decayed past residuals
HL = 365; kd = math.log(2) / HL
st = collections.defaultdict(lambda: [0., 0., 0., 0., 0., 0., None])  # wins, maps, beh_wins, beh_n, long_wins, long_n, day
def get(team, day):
    s = st[team]
    if s[6] is None: return 0., 0.
    f = math.exp(-kd * (day - s[6])); w, n, bw, bn, lw, ln = (x * f for x in s[:6])
    wr = (w + 2) / (n + 4); cb = (bw + 5 * league_cb) / (bn + 5); lr = (lw + 5 * wr) / (ln + 5)
    return cb - league_cb - 0.6 * (wr - .5), lr - wr
def add(m):
    s = st[m['team']]; f = 1. if s[6] is None else math.exp(-kd * (m['day'] - s[6]))
    s[:6] = [x * f for x in s[:6]]; s[0] += m['win']; s[1] += 1
    if m['behind']: s[2] += m['win']; s[3] += 1
    if m['long']: s[4] += m['win']; s[5] += 1
    s[6] = m['day']
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
ev = {e['sid']: e for e in events()}
by_sid = collections.defaultdict(list)
for m in maps: by_sid[m['sid']].append(m)
Xs = []; Xm = []
for sid in sorted(by_sid, key=lambda s: min(m['day'] for m in by_sid[s])):
    ms = by_sid[sid]; day = ms[0]['day']; e = ev.get(sid); r = R.get(sid)
    left = links[ms[0]['mid']]['left_is_team1'] == '1'
    tl = [m for m in ms if m['game'] == 1]; a_team = tl[0]['team'] if left else tl[1]['team']; b_team = tl[1]['team'] if left else tl[0]['team']
    fa, fb = get(a_team, day), get(b_team, day)
    season = int(r['tournament'].split('Season ')[-1]) if r else None
    if r and e and e['s1'] != e['s2']:
        Xs.append(dict(t=r['tournament'], season=season, y=int(r['y']), z=lg(min(max(float(r['ensemble']), 1e-6), 1 - 1e-6)), cb=fa[0] - fb[0], lr=fa[1] - fb[1]))
        # (c) live rows: maps after a long previous map
        if e['bo'] in (3, 5, 7):
            q = map_p(float(r['ensemble']), e['bo']); need = e['bo'] // 2 + 1; sa = sb = 0
            gm = {(m['game'], m['team']): m for m in ms}
            for i, w in enumerate(e['maps']):
                if sa >= need or sb >= need: break
                prev = gm.get((i, a_team))
                if i >= 1 and prev and prev['long']:
                    Xm.append(dict(t=r['tournament'], season=season, y=int(w == 1), z=[lg(q), sa - sb], lr=fa[1] - fb[1]))
                sa += w == 1; sb += w != 1
    for m in ms: add(m)
sg = lambda v: 1 / (1 + math.exp(-v)); ll = lambda p, y: -math.log(p if y else 1 - p)
def roll(rows, Z0, Z1, first=12):
    by = collections.defaultdict(list)
    for s in range(first, 19):
        tr = [x for x in rows if x['season'] < s]; te = [x for x in rows if x['season'] == s]
        if not te or len(tr) < 50: continue
        b0 = fit(np.array([Z0(x) for x in tr]), np.array([x['y'] for x in tr])); b1 = fit(np.array([Z1(x) for x in tr]), np.array([x['y'] for x in tr]))
        for x in te: by[x['t']].append(ll(sg(b1[0] + b1[1:] @ np.array(Z1(x))), x['y']) - ll(sg(b0[0] + b0[1:] @ np.array(Z0(x))), x['y']))
    n = sum(map(len, by.values())); T = list(by); rnd = random.Random(130)
    bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000))])
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)])
out['pre_series'] = dict(comeback=roll(Xs, lambda x: [x['z']], lambda x: [x['z'], x['cb']]),
                         long_map=roll(Xs, lambda x: [x['z']], lambda x: [x['z'], x['lr']]),
                         both=roll(Xs, lambda x: [x['z']], lambda x: [x['z'], x['cb'], x['lr']]))
out['live_after_long_map'] = dict(n_rows=len(Xm), test=roll(Xm, lambda x: x['z'], lambda x: x['z'] + [x['lr']]))
(HERE / 'out_comebacks.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
