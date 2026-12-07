"""Round 228: end-to-end replay of picks/m8_live.py over every MLBBHub S18 match (PH/ID/MY; data used with permission,
credit: Data: MLBBHub (mpl.mlbbhub.com)). Pre-series odds = rolling ensemble (out_rolling_predictions.csv, no hindsight)
linked via the R222 alias/date matching; unlinked series fall back to 50%. At each pre-map state: next-map chance
before draft (score [+ side + prev-map stomp]) and after draft (+ locked 5v5 heroes); score-only reference = live
model with side 0, no draft, no stomp. Reports coverage, map LL/acc, series calibration and edge cases."""
import collections, csv, datetime, json, math, re, sys, glob
from pathlib import Path
from common import HERE, events
V = HERE.parents[1]; sys.path.insert(0, str(V / 'picks'))
import importlib.util as iu
sp = iu.spec_from_file_location('m8_live', V / 'picks/m8_live.py'); L = iu.module_from_spec(sp); sp.loader.exec_module(L)
SRC = '/mnt/project-files/mlbbhub/2026-12-07/'
LG = {'ph': 'Philippines', 'id': 'Indonesia', 'my': 'Malaysia'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
core = lambda e, i: e['teams'][i].split('|')[-1]
S = {s['match_id']: s for s in csv.DictReader(open(SRC + 'series.csv', encoding='utf-8'))}
ROLL = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
idx = collections.defaultdict(list)
for e in events():
    if e['kind'] == 'domestic' and e['tournament'].startswith('MPL/'): idx[(e['tournament'].split('/')[1], str(e.get('season')))].append(e)
AC = {}
for s in S.values():   # alias table as in mlbbhub_check (unique same-day oriented scores)
    if s['region'] not in LG or s['score_a'] in ('', None): continue
    sa, sb = int(s['score_a']), int(s['score_b'])
    m = [e for e in idx[(LG[s['region']], s['season'])] if e['day'] == s['date'] and (e['s1'], e['s2']) in ((sa, sb), (sb, sa))]
    if len(m) == 1 and sa != sb:
        e = m[0]; fl = (e['s1'], e['s2']) != (sa, sb)
        AC.setdefault((s['region'], s['team_a']), collections.Counter())[core(e, 1 if fl else 0)] += 1
        AC.setdefault((s['region'], s['team_b']), collections.Counter())[core(e, 0 if fl else 1)] += 1
AL = {k: v.most_common(1)[0][0] for k, v in AC.items()}
close = lambda a, b: abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days) <= 1
f = lambda u, v: u == v or u in v or v in u


def pre_for(s):
    x, y = norm(AL.get((s['region'], s['team_a']), s['team_a'])), norm(AL.get((s['region'], s['team_b']), s['team_b']))
    for e in idx[(LG[s['region']], s['season'])]:
        if not close(e['day'], s['date']): continue
        if f(norm(core(e, 0)), x) and f(norm(core(e, 1)), y) and e['sid'] in ROLL: return ROLL[e['sid']]
        if f(norm(core(e, 0)), y) and f(norm(core(e, 1)), x) and e['sid'] in ROLL: return 1 - ROLL[e['sid']]
    return None


cov = collections.Counter(); edge = []; R = []; SER = []
for fn in sorted(glob.glob(SRC + '*/s18/matches/*.json')):
    cov['files'] += 1
    try:
        d = json.load(open(fn)); m = d.get('data', d)
    except Exception as ex: edge.append(('bad json', fn, str(ex))); continue
    s = S.get(m['id']); bo = int(m.get('bestOf') or 3); need = bo // 2 + 1
    if s is None: edge.append(('not in series.csv', m['id'])); continue
    games = sorted(m.get('games') or [], key=lambda g: g.get('gameNo', 0))
    views = []
    for g in games:
        try: views.append(L.game_view(m, g))
        except Exception as ex: edge.append(('game_view crash', m['id'], g.get('gameNo'), repr(ex)))
    done = [v for v in views if v[0] is not None]
    if len(done) < len(views): edge.append(('game without winner', m['id'], len(views) - len(done)))
    if not done: cov['no_games'] += 1; continue
    sa = sum(v[0] for v in done); sb = len(done) - sa
    if s['score_a'] not in ('', None) and (sa, sb) != (int(s['score_a']), int(s['score_b'])): edge.append(('score mismatch vs series.csv', m['id'], (sa, sb), (s['score_a'], s['score_b'])))
    if any(tid not in (L.tid(m['teamA']), L.tid(m['teamB'])) for g in games for tid in (L.tid(g.get('teamA')),) if tid): edge.append(('game team not in match', m['id']))
    swaps = sum(1 for g in games if L.tid(g.get('teamA')) not in (None, L.tid(m['teamA']))); cov['games_teamA_swapped'] += swaps
    pre = pre_for(s); cov['linked' if pre is not None else 'unlinked'] += 1; pre = 0.5 if pre is None else pre
    cov['matches'] += 1
    if max(sa, sb) > need or (sa != sb and max(sa, sb) < need and m.get('status') == 'completed'):
        edge.append(('bestOf inferred from maps', m['id'], bo, (sa, sb), m.get('formatSource'))); bo = 2 * max(sa, sb) - 1; need = bo // 2 + 1
    a = b = 0; prev = None
    for k, (aw, side, A, B, mins) in enumerate(done):
        if a >= need or b >= need: edge.append(('map after series decided', m['id'], bo, k)); break
        cov['maps'] += 1; cov['draft_5v5'] += (len(A) == 5 and len(B) == 5); cov['duration'] += mins is not None; cov['side_known'] += side != 0
        pm, last = (prev[4], 'A' if prev[0] else 'B') if prev and prev[4] is not None else (None, None)
        p_ref = L.live_odds(pre, bo, a, b, 0)[0]
        p0, s0, _, _ = L.live_odds(pre, bo, a, b, side, None, None, pm, last)
        dr = len(A) == 5 and len(B) == 5
        try: p1, s1, _, _ = L.live_odds(pre, bo, a, b, side, A if dr else None, B if dr else None, pm, last)
        except Exception as ex: edge.append(('draft crash', m['id'], k, repr(ex))); p1, s1 = p0, s0
        R.append(dict(region=s['region'], bo=bo, k=k, y=int(aw), ref=p_ref, pre=p0, post=p1, draft=dr, stomp=pm is not None))
        SER.append(dict(p=s1, y=int(sa > sb), k=k, bo=bo))
        a += aw; b += 1 - aw; prev = (aw, side, A, B, mins)
ll = lambda rows, key: -sum(math.log(r[key] if r['y'] else 1 - r[key]) for r in rows) / len(rows)
acc = lambda rows, key: sum((r[key] > .5) == r['y'] for r in rows) / len(rows)
def block(rows):
    if not rows: return {}
    return dict(n=len(rows), **{f'{k}_ll': round(ll(rows, k), 4) for k in ('ref', 'pre', 'post')}, **{f'{k}_acc': round(acc(rows, k), 3) for k in ('ref', 'pre', 'post')})
cal = collections.defaultdict(lambda: [0, 0, 0.])
for r in SER:
    b_ = min(9, int(r['p'] * 10)); cal[b_][0] += 1; cal[b_][1] += r['y']; cal[b_][2] += r['p']
res = dict(coverage=dict(cov), maps_all=block(R), maps_with_draft=block([r for r in R if r['draft']]),
           by_region={g: block([r for r in R if r['region'] == g]) for g in LG},
           maps_after_g1=block([r for r in R if r['k'] > 0]),
           series_calibration=[dict(bin=f'{10*k}-{10*k+10}%', n=v[0], pred=round(v[2] / v[0], 3), won=round(v[1] / v[0], 3)) for k, v in sorted(cal.items())],
           series_ll_live=round(-sum(math.log(r['p'] if r['y'] else 1 - r['p']) for r in SER) / len(SER), 4),
           edge_cases=edge[:30], n_edge=len(edge),
           note='S18 is inside the live model fit window (fitted on 6,600+ MPL maps up to 2026) and hero stats use maps up to the last core day, so this is a pipeline check, not an out-of-sample test.')
(HERE / 'out_m8_live_replay.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(res, indent=1, default=str))
