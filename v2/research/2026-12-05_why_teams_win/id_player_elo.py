"""Round 154: player Elo from MPL ID official per-map lineups (id-mpl.com, S9 Feb 2022 - S18; 725 matches, 1,877 maps).
Team model: Elo per team code. Player model: team rating = mean of the 5 players on the map, every player updated by
the map result. Both regress toward 0 by factor r at each new tournament. Rolling by season: (k, r) tuned on all
earlier seasons (from S9), scored on the next season (S11-S18); blend = average of the two logits. Metric: pre-series
log loss (ratings before game 1, series chance from the map chance and the best-of) and map log loss, tournament
bootstrap. Note: team model sees the same maps, so the only difference is identity (team code vs the 5 players)."""
import collections, csv, itertools, json, math, random
from common import HERE, events
import backtest as bt
D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'
rd = lambda f: list(csv.DictReader(open(D / f, encoding='utf-8')))
link = {r['match_id']: r for r in rd('links.csv')}; E = {e['sid']: e for e in events()}
players = collections.defaultdict(lambda: {'left': [], 'right': []})
for r in rd('players.csv'): players[(r['match_id'], r['game'])][r['side']].append(r['player'].casefold())
maps = []
for g in rd('games.csv'):
    l = link.get(g['match_id']); key = (g['match_id'], g['game'])
    if not l or not l['tournament'] or len(players[key]['left']) != 5 or len(players[key]['right']) != 5 or g['winner_side'] not in ('left', 'right'): continue
    maps.append(dict(mid=g['match_id'], g=int(g['game']), day=l['day'], tour=l['tournament'], sid=l['series_id'], L=g['team_left'], R=g['team_right'],
                     pl=players[key]['left'], pr=players[key]['right'], y=int(g['winner_side'] == 'left')))
maps.sort(key=lambda m: (m['day'], int(m['mid']), m['g']))
season = lambda t: int(t.rsplit(' ', 1)[1])
LASTLINEUP = True  # pre-series player rating uses each team's previous lineup (no peeking at the game-1 lineup)
def run(kind, k, r):
    rt = collections.defaultdict(float); cur = None; out = []; pre = {}; lastl = {}
    for m in maps:
        if m['tour'] != cur:
            for x in rt: rt[x] *= r
            cur = m['tour']
        a = rt[m['L']] if kind == 'team' else sum(rt[p] for p in m['pl']) / 5
        b = rt[m['R']] if kind == 'team' else sum(rt[p] for p in m['pr']) / 5
        p = bt.expect(a, b)
        if m['mid'] not in pre:
            if kind == 'player' and LASTLINEUP:
                la, lb = lastl.get(m['L'], m['pl']), lastl.get(m['R'], m['pr'])
                pre[m['mid']] = bt.expect(sum(rt[q] for q in la) / 5, sum(rt[q] for q in lb) / 5)
            else: pre[m['mid']] = p
        lastl[m['L']], lastl[m['R']] = m['pl'], m['pr']
        out.append((m, p, pre[m['mid']])); res = m['y'] - p
        if kind == 'team': rt[m['L']] += k * res; rt[m['R']] -= k * res
        else:
            for q in m['pl']: rt[q] += k * res
            for q in m['pr']: rt[q] -= k * res
    return out
nll = lambda y, p: -math.log(min(max(p if y else 1 - p, 1e-9), 1))
GRID = [(k, r) for k in (16, 24, 32, 48, 64) for r in (0.5, 0.7, 0.9, 1.0)]
runs = {(kind, k, r): run(kind, k, r) for kind in ('team', 'player') for k, r in GRID}
def series_rows(rs):
    S = {}
    for m, p, p0 in rs:
        if m['mid'] in S: continue
        e = E.get(m['sid']); bo = e['bo'] if e and e['bo'] in (3, 5, 7) else 3
        S[m['mid']] = dict(m=m, p=bt.series_p(p0, bo), bo=bo)
    return S
wins = collections.Counter(); games = collections.Counter()
for m in maps: wins[m['mid']] += m['y']; games[m['mid']] += 1
def ywin(mid): return int(wins[mid] > games[mid] - wins[mid])
SR = {key: series_rows(v) for key, v in runs.items()}
seasons = sorted({season(m['tour']) for m in maps})
res = collections.defaultdict(list); chosen = {}
for s in seasons:
    if s < 11: continue
    for kind in ('team', 'player'):
        def tune_ll(key): v = [x for x in SR[key].values() if season(x['m']['tour']) < s and wins[x['m']['mid']] * 2 != games[x['m']['mid']]]; return sum(nll(ywin(x['m']['mid']), x['p']) for x in v) / len(v)
        best = min(((kind, k, r) for k, r in GRID), key=tune_ll); chosen[(s, kind)] = best[1:]
        for mid, x in SR[best].items():
            if season(x['m']['tour']) == s and wins[mid] * 2 != games[mid]: res[(kind, mid)] = (x['p'], ywin(mid), x['m']['tour'])
lg = lambda p: math.log(min(max(p, 1e-6), 1 - 1e-6) / (1 - min(max(p, 1e-6), 1 - 1e-6)))
mids = sorted({mid for (kd, mid) in res if kd == 'team'} & {mid for (kd, mid) in res if kd == 'player'})
ENS = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
SID = {m['mid']: m['sid'] for m in maps}
mids = [m for m in mids if SID[m] in ENS]
def ens(m):
    r = ENS[SID[m]]; e = E[SID[m]]; L0 = link[m]
    p = float(r['ensemble']); return p if L0['left_is_team1'] == '1' else 1 - p
rows = [dict(ens=ens(m), t=res[('team', m)][2], y=res[('team', m)][1], team=res[('team', m)][0], player=res[('player', m)][0],
             blend=1 / (1 + math.exp(-(lg(res[('team', m)][0]) + lg(res[('player', m)][0])) / 2))) for m in mids]
for r in rows: r['ens_player'] = 1 / (1 + math.exp(-(lg(r['ens']) + lg(r['player'])) / 2))
def cmp(a, b):
    by = collections.defaultdict(list)
    for r in rows: by[r['t']].append(nll(r['y'], r[b]) - nll(r['y'], r[a]))
    T = list(by); rng = random.Random(154); n = len(rows)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rng.choice(T) for _ in T] for _ in range(2000)))
    return dict(dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
out = dict(n_maps=len(maps), n_series_scored=len(rows), seasons_scored='S11-S18',
           ll={k: round(sum(nll(r['y'], r[k]) for r in rows) / len(rows), 4) for k in ('team', 'player', 'blend', 'ens', 'ens_player')},
           acc={k: round(100 * sum((r[k] > .5) == r['y'] for r in rows) / len(rows), 1) for k in ('team', 'player', 'blend', 'ens', 'ens_player')},
           player_vs_team=cmp('team', 'player'), blend_vs_team=cmp('team', 'blend'), player_vs_ensemble=cmp('ens', 'player'), ens_player_blend_vs_ensemble=cmp('ens', 'ens_player'),
           chosen={f'S{s} {kd}': list(v) for (s, kd), v in sorted(chosen.items())})
(HERE / 'out_id_player_elo.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
