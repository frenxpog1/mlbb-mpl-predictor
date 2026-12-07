"""Round 37: dated mid-season roster and staff moves (2026-12-06, new data: Liquipedia Player Transfers, r78 snapshot).
Moves = transfer rows whose from_team or to_team matches an MPL team (name, casefold, suffixes like esports/gaming
removed) and whose date falls strictly inside that team's tournament (after its first series day, before its last).
Kinds: player (exp/jgl/roam/mid/gold/sub or unknown) and staff (coach/analyst/manager...).
Tests (pre-registered): (1) team's residual vs the ensemble in its next 5 series after a move vs its residual before;
(2) offset feature 'move in the last 21 days' (team1 minus team2), fitted on earlier years, rolling 2019-26.
"""
import collections, csv, json, math, random, re, datetime as dt
from common import HERE, events, ll
TR = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/transfers/transfers.csv'
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
STAFF = {'coach', 'analyst', 'manager', 'headcoach', 'assistant coach', 'strategic coach', 'staff'}
def norm(s):
    s = re.sub(r'\(.*?\)', '', s.casefold()); s = re.sub(r'\b(esports?|e-sports|gaming|team|club|ph|id|my|sg)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', '', s)
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
span = {}; tseries = collections.defaultdict(list)
for e in ev:
    if e['kind'] != 'domestic': continue
    for i, t in enumerate(e['teams']):
        d = e['day']; a, b = span.get(t, (d, d)); span[t] = (min(a, d), max(b, d))
        if e['sid'] in R and e['s1'] != e['s2']:
            p = float(R[e['sid']]['ensemble']); y = int(e['s1'] > e['s2'])
            tseries[t].append((d, (y - p) if i == 0 else (p - y)))
byname = collections.defaultdict(list)
for t in span: byname[norm(t.split('|', 1)[1])].append(t)
moves = collections.defaultdict(list); nrow = nmatch = 0
for r in csv.DictReader(open(TR, encoding='utf-8')):
    if not r['date']: continue
    nrow += 1
    try: pos = json.loads(r['params']).get('pos', '').casefold()
    except Exception: pos = ''
    kind = 'staff' if pos in STAFF or 'coach' in pos or 'analyst' in pos else 'player'
    hit = False
    for side in ('from_team', 'to_team'):
        for t in byname.get(norm(r[side]), []) if r[side] else []:
            a, b = span[t]
            if a < r['date'] < b: moves[t].append((r['date'], kind)); hit = True
    nmatch += hit
out = dict(transfer_rows=nrow, rows_matched_midseason=nmatch, teams_with_moves=len(moves),
           by_kind=dict(collections.Counter(k for v in moves.values() for _, k in v)))
# (1) before/after residual around the first move of each kind per team-tournament
for kind in ('player', 'staff'):
    diffs = []
    for t, mv in moves.items():
        ds = sorted(d for d, k in mv if k == kind)
        if not ds: continue
        s = tseries[t]; pre = [x for d, x in s if d <= ds[0]]; post = [x for d, x in s if d > ds[0]][:5]
        if len(pre) >= 3 and len(post) >= 3: diffs.append((sum(post) / len(post), sum(pre) / len(pre)))
    if diffs:
        rng = random.Random(37); bs = sorted(sum(rng.choice(diffs)[0] for _ in diffs) / len(diffs) for _ in range(2000))
        out[f'{kind}_after_move'] = dict(n_team_seasons=len(diffs), resid_before=round(sum(b for _, b in diffs) / len(diffs), 3),
                                         resid_next5=round(sum(a for a, _ in diffs) / len(diffs), 3), ci95_next5=[round(bs[50], 3), round(bs[1950], 3)])
# (2) offset feature
rows = []
for e in ev:
    if e['sid'] in R and e['s1'] != e['s2'] and e['kind'] == 'domestic':
        day = dt.date.fromisoformat(e['day'])
        def recent(t, kind):
            return int(any(k == kind and 0 < (day - dt.date.fromisoformat(d)).days <= 21 for d, k in moves.get(t, [])))
        rows.append(dict(t=e['tournament'], yr=int(e['day'][:4]), y=int(e['s1'] > e['s2']), o=lg(float(R[e['sid']]['ensemble'])),
                         x=[recent(e['teams'][0], k) - recent(e['teams'][1], k) for k in ('player', 'staff')]))
def fit(V, j):
    b = 0.
    for _ in range(25):
        gr = h = 0.
        for r in V:
            q = sg(r['o'] + b * r['x'][j]); gr += (r['y'] - q) * r['x'][j]; h += q * (1 - q) * r['x'][j] ** 2
        b += gr / (h + 1e-9)
    return b
for j, nm in enumerate(('player', 'staff')):
    res = []
    for yr in range(2019, 2027):
        b = fit([r for r in rows if r['yr'] < yr], j)
        res += [dict(t=r['t'], d=ll(sg(r['o'] + b * r['x'][j]), r['y']) - ll(sg(r['o']), r['y'])) for r in rows if r['yr'] == yr]
    by = collections.defaultdict(list)
    for r in res: by[r['t']].append(r['d'])
    rng = random.Random(37); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    out[f'offset_recent21_{nm}'] = dict(n=len(res), n_nonzero=sum(r['x'][j] != 0 for r in rows), b_all=round(fit(rows, j), 3),
                                        d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_transfers_midseason.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
