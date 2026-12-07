"""Round 222: cross-check MLBBHub (mpl.mlbbhub.com, used with permission; drafts partly Liquipedia CC BY-SA 3.0)
against our Liquipedia core events for the overlapping seasons (PH/ID S17-18, MY S18). Series matched by league,
season, date (+-1 day) and team names; hub short names (AE, NAVI) are mapped to core names via an alias table learned
from series that are unique on (same day, same oriented score). Reports series-score agreement and what is new."""
import collections, csv, json, re, datetime
from common import HERE, events
SRC = '/mnt/project-files/mlbbhub/2026-12-07/'
S = list(csv.DictReader(open(SRC + 'series.csv', encoding='utf-8'))); G = list(csv.DictReader(open(SRC + 'games.csv', encoding='utf-8')))
LG = {'ph': 'Philippines', 'id': 'Indonesia', 'my': 'Malaysia'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
idx = collections.defaultdict(list)
for e in events():
    if e['kind'] == 'domestic' and e['tournament'].startswith('MPL/'): idx[(e['tournament'].split('/')[1], str(e.get('season')))].append(e)
close = lambda a, b: abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days) <= 1
core = lambda e, i: e['teams'][i].split('|')[-1]
ALIAS = {}
for s in S:   # learn aliases
    if s['region'] not in LG or s['score_a'] in ('', None): continue
    sa, sb = int(s['score_a']), int(s['score_b'])
    if sa == sb: continue
    m = [e for e in idx[(LG[s['region']], s['season'])] if e['day'] == s['date'] and (e['s1'], e['s2']) in ((sa, sb), (sb, sa))]
    if len(m) == 1:
        e = m[0]; flip = (e['s1'], e['s2']) != (sa, sb)
        ALIAS.setdefault((s['region'], s['team_a']), collections.Counter())[core(e, 1 if flip else 0)] += 1
        ALIAS.setdefault((s['region'], s['team_b']), collections.Counter())[core(e, 0 if flip else 1)] += 1
AL = {k: v.most_common(1)[0][0] for k, v in ALIAS.items()}
out = collections.Counter(); bad = []
for s in S:
    if s['region'] not in LG or s['score_a'] in ('', None): continue
    sa, sb = int(s['score_a']), int(s['score_b'])
    x, y = norm(AL.get((s['region'], s['team_a']), s['team_a'])), norm(AL.get((s['region'], s['team_b']), s['team_b']))
    f = lambda u, v: u == v or u in v or v in u
    m = [e for e in idx[(LG[s['region']], s['season'])] if close(e['day'], s['date']) and
         ((f(norm(core(e, 0)), x) and f(norm(core(e, 1)), y)) or (f(norm(core(e, 0)), y) and f(norm(core(e, 1)), x)))]
    if not m: out['no_match'] += 1; bad.append((s['region'], s['season'], s['date'], s['team_a'], s['team_b'], sa, sb)); continue
    e = m[0]; aorient = f(norm(core(e, 0)), x)
    same = (e['s1'], e['s2']) == ((sa, sb) if aorient else (sb, sa))
    out['matched'] += 1; out['score_agree' if same else 'score_differ'] += 1
    if not same: bad.append((s['region'], s['season'], s['date'], s['team_a'], s['team_b'], sa, sb, core(e, 0), core(e, 1), e['s1'], e['s2']))
res = dict(hub_series_in_overlap=sum(1 for s in S if s['region'] in LG and s['score_a'] not in ('', None)), aliases=len(AL), counts=dict(out), problems=bad[:20],
           games_by_region_season=dict(collections.Counter(f"{g['region']} S{g['season']}" for g in G)),
           new_fields=dict(per_map_players_and_heroes='all 931 games (PH S17-18, ID S17-18, MY S18); new for MY S18 (PH S17-18 and ID were already available)',
                           per_player_kda_gold_damage='all games', team_gold_lord_turtle_towers='PH S17-18 only',
                           durations='ID S17-18, MY S18', pick_order='NOT available (picks in wiki slot order)'))
(HERE / 'out_mlbbhub_check.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(res, indent=1, default=str)[:2500])
