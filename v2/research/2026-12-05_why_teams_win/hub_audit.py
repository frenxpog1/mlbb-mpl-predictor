"""Round 237: audit MLBBHub (mpl.mlbbhub.com, with permission) games/players against Liquipedia core maps (winner, side,
duration, 5 heroes per team) and id-mpl.com official ID pages (5 players per team, duration). Series linked by the R222
alias/date matching; orientation from the core series (team1). Hero names alnum-normalised."""
import collections, csv, datetime, json, re
from common import HERE, events
import draft_features as DF
from hero_alias import canon
hn = lambda h: n(canon((h or '').strip().casefold()))
SRC = '/mnt/project-files/mlbbhub/2026-12-07/'
LG = {'ph': 'Philippines', 'id': 'Indonesia', 'my': 'Malaysia'}
n = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
f = lambda u, v: bool(u) and bool(v) and (u == v or u in v or v in u)
core = lambda e, i: e['teams'][i].split('|')[-1]
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
S = rd(SRC + 'series.csv'); G = collections.defaultdict(list)
for g in rd(SRC + 'games.csv'): G[g['match_id']].append(g)
P = collections.defaultdict(lambda: collections.defaultdict(list))
for p in rd(SRC + 'players.csv'): P[(p['match_id'], p['game'])][n(p['team'])].append((n(p['player']), n(p['hero'])))
CM = collections.defaultdict(dict)
for m in rd(DF.SNAP / 'maps.csv'): CM[m['series_id']][int(m['game_number'])] = m
idx = collections.defaultdict(list)
for e in events():
    if e['kind'] == 'domestic' and e['tournament'].startswith('MPL/'): idx[(e['tournament'].split('/')[1], str(e.get('season')))].append(e)
AC = {}
for s in S:
    if s['region'] not in LG or s['score_a'] in ('', None): continue
    sa, sb = int(s['score_a']), int(s['score_b'])
    m = [e for e in idx[(LG[s['region']], s['season'])] if e['day'] == s['date'] and (e['s1'], e['s2']) in ((sa, sb), (sb, sa))]
    if len(m) == 1 and sa != sb:
        e = m[0]; fl = (e['s1'], e['s2']) != (sa, sb)
        AC.setdefault((s['region'], s['team_a']), collections.Counter())[core(e, 1 if fl else 0)] += 1
        AC.setdefault((s['region'], s['team_b']), collections.Counter())[core(e, 0 if fl else 1)] += 1
AL = {k: v.most_common(1)[0][0] for k, v in AC.items()}
close = lambda a, b: abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days) <= 1
def link(s):
    x, y = n(AL.get((s['region'], s['team_a']), s['team_a'])), n(AL.get((s['region'], s['team_b']), s['team_b']))
    for e in idx[(LG[s['region']], s['season'])]:
        if not close(e['day'], s['date']): continue
        if f(n(core(e, 0)), x) and f(n(core(e, 1)), y): return e, True
        if f(n(core(e, 0)), y) and f(n(core(e, 1)), x): return e, False
    return None, None
def mmss(t):
    try: a, b = t.split(':'); return int(a) * 60 + int(b)
    except Exception: return None
IL = {r['series_id']: r for r in rd(HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05/links.csv')}
IG = {(r['match_id'], int(r['game'])): r for r in rd(HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05/games.csv')}
IP = collections.defaultdict(lambda: collections.defaultdict(set))
for r in rd(HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05/players.csv'): IP[(r['match_id'], int(r['game']))][r['side']].add(n(r['player']))
C = collections.Counter(); bad = collections.defaultdict(list)
def note(k, v):
    if len(bad[k]) < 20: bad[k].append(v)
for s in S:
    if s['region'] not in LG or not G.get(s['match_id']): continue
    e, a_is_1 = link(s)
    if e is None: C['series_unlinked'] += 1; continue
    C['series_linked'] += 1; cm = CM.get(e['sid'], {})
    for g in G[s['match_id']]:
        gn = int(g['game']); m = cm.get(gn)
        if g['winner_side'] not in ('a', 'b'): C['hub_no_winner'] += 1; continue
        if m is None: C['core_map_missing'] += 1; note('core_map_missing', (s['region'], s['season'], s['date'], s['team_a'], s['team_b'], gn)); continue
        ga_is_1 = f(n(g['team_a']), n(core(e, 0))) or f(n(AL.get((s['region'], g['team_a']), '')), n(core(e, 0)))
        ga_is_2 = f(n(g['team_a']), n(core(e, 1))) or f(n(AL.get((s['region'], g['team_a']), '')), n(core(e, 1)))
        if ga_is_1 == ga_is_2: C['game_orientation_unknown'] += 1; continue
        hub_w1 = (g['winner_side'] == 'a') == ga_is_1
        C['maps_compared'] += 1
        if m['winner'] in ('1', '2'):
            ok = hub_w1 == (m['winner'] == '1'); C['winner_agree' if ok else 'winner_differ'] += 1
            if not ok: note('winner_differ', (s['region'], s['season'], s['date'], s['team_a'], s['team_b'], gn))
        side1_hub = g['side_a'] if ga_is_1 else {'blue': 'red', 'red': 'blue'}.get(g['side_a'])
        if side1_hub and m['team1_side']:
            ok = side1_hub == m['team1_side'].lower(); C['side_agree' if ok else 'side_differ'] += 1
            if not ok: note('side_differ', (s['region'], s['date'], s['team_a'], s['team_b'], gn, side1_hub, m['team1_side']))
        if g.get('duration_sec') and mmss(m['duration']):
            d = abs(int(float(g['duration_sec'])) - mmss(m['duration'])); C['dur_compared'] += 1; C['dur_within_5s'] += d <= 5
            if d > 5:
                note('duration_differ', (s['region'], s['date'], s['team_a'], gn, g['duration_sec'], m['duration']))
                if any(abs(int(float(g['duration_sec'])) - (mmss(o['duration']) or -99)) <= 5 for k_, o in cm.items() if k_ != gn): C['dur_matches_other_game_number'] += 1
        teams = P.get((s['match_id'], g['game']), {})
        t1 = n(g['team_a']) if ga_is_1 else n(g['team_b'])
        h1 = {h for k, v in teams.items() if f(k, t1) for _, h in v}; h2 = {h for k, v in teams.items() if not f(k, t1) for _, h in v}
        c1 = {hn(h) for h in m['team1_picks'].split('|') if h.strip()}; c2 = {hn(h) for h in m['team2_picks'].split('|') if h.strip()}
        if len(h1) == 5 and len(c1) == 5 and len(h2) == 5 and len(c2) == 5:
            C['draft_compared'] += 1
            if h1 == c1 and h2 == c2: C['draft_agree'] += 1
            elif h1 == c2 and h2 == c1: C['draft_swapped'] += 1; note('draft_swapped', (s['region'], s['date'], s['team_a'], gn))
            else:
                C['draft_differ'] += 1; note('draft_differ', (s['region'], s['date'], s['team_a'], gn, sorted(h1 ^ c1), sorted(h2 ^ c2)))
        # id-mpl.com players
        if s['region'] == 'id' and e['sid'] in IL:
            il = IL[e['sid']]; ig = IG.get((il['match_id'], gn))
            if ig:
                left_is_1 = il['left_is_team1'] == '1'
                p1 = {p for k, v in teams.items() if f(k, t1) for p, _ in v}; p2 = {p for k, v in teams.items() if not f(k, t1) for p, _ in v}
                o1, o2 = (IP[(il['match_id'], gn)]['left'], IP[(il['match_id'], gn)]['right']) if left_is_1 else (IP[(il['match_id'], gn)]['right'], IP[(il['match_id'], gn)]['left'])
                if len(o1) == 5 and len(p1) == 5:
                    C['idmpl_players_compared'] += 1; ok = p1 == o1 and p2 == o2; C['idmpl_players_agree'] += ok
                    if not ok and (p1 | p2) == (o1 | o2): C['idmpl_players_same_ten_sides_swapped'] += 1
                    if not ok: note('idmpl_players_differ', (s['date'], s['team_a'], gn, sorted(p1 ^ o1), sorted(p2 ^ o2)))
                if g.get('duration_sec') and ig['duration_s']:
                    d = abs(int(float(g['duration_sec'])) - int(ig['duration_s'])); C['idmpl_dur_compared'] += 1; C['idmpl_dur_within_5s'] += d <= 5
rate = lambda a, b: round(C[a] / C[b], 4) if C[b] else None
res = dict(counts=dict(C), rates=dict(winner=rate('winner_agree', 'maps_compared'), side=round(C['side_agree'] / max(1, C['side_agree'] + C['side_differ']), 4),
           duration_5s=rate('dur_within_5s', 'dur_compared'), draft=rate('draft_agree', 'draft_compared'), draft_swapped=rate('draft_swapped', 'draft_compared'),
           idmpl_players=rate('idmpl_players_agree', 'idmpl_players_compared'), idmpl_duration_5s=rate('idmpl_dur_within_5s', 'idmpl_dur_compared')),
           examples=dict(bad))
(HERE / 'out_hub_audit.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps({k: res[k] for k in ('counts', 'rates')}, indent=1)); print({k: v[:4] for k, v in bad.items()})
