"""Round 39: style clashes (fast vs slow teams) (2026-12-06).
Walk-forward by day, decayed (180-day half-life), team = name across seasons (casefold series team keys):
  pace     : mean game duration (minutes) of the team's maps
  fastwin  : share of the team's wins under 13 minutes (shrunk toward 0.25 with 5 pseudo-wins)
Pre-registered offsets on the ensemble logit (team1 minus team2):
  x1 = fastwin_a - fastwin_b ; x2 = pace_b - pace_a (positive = team1 faster) ;
  x3 = (fastwin_a - fastwin_b) * (pace_a + pace_b - 2*league-wide mean pace)  (does aggression pay more in slow matchups)
Rolling (fit on earlier years), test 2021-26, tournament bootstrap.
"""
import collections, csv, json, math, random, datetime as dt
from draft_features import SNAP, rd, HERE
from common import events, ll
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
K = math.log(2) / 180
st = {}  # team -> [sum_dur, n, fast_wins, wins, day]
def dec(t, d):
    if t not in st: return [0., 0., 0., 0.]
    a, n, f, w, d0 = st[t]; k = math.exp(-K * (d - d0)); return [a * k, n * k, f * k, w * k]
gm = [0., 0.]
def feats(t, d):
    a, n, f, w = dec(t, d); mean = gm[0] / gm[1] if gm[1] else 17.
    return (a + 3 * mean) / (n + 3), (f + 5 * .25) / (w + 5)
maps = collections.defaultdict(list)
for m in rd(SNAP / 'maps.csv'):
    if m['duration'] and ':' in m['duration'] and m['winner'] in ('1', '2'):
        mm, ss = m['duration'].split(':')[:2]
        try: maps[m['series_id']].append((float(mm) + float(ss) / 60, m['winner']))
        except ValueError: pass
team = lambda sid, i: S[sid][f'team{i}_key'].casefold()
by_day = collections.defaultdict(list)
for sid, s in S.items():
    if s['date']: by_day[dt.date.fromisoformat(s['date'][:10]).toordinal()].append(sid)
X = {}
for d in sorted(by_day):
    for sid in by_day[d]:
        if sid in R:
            (pa, fa), (pb, fb) = feats(team(sid, 1), d), feats(team(sid, 2), d); mean = gm[0] / gm[1] if gm[1] else 17.
            X[sid] = (fa - fb, pb - pa, (fa - fb) * (pa + pb - 2 * mean))
    for sid in by_day[d]:
        for dur, win in maps.get(sid, []):
            gm[0] += dur; gm[1] += 1
            for i in (1, 2):
                t = team(sid, i); a, n, f, w = dec(t, d); won = win == str(i)
                st[t] = [a + dur, n + 1, f + (won and dur < 13), w + won, d]
rows = [dict(t=e['tournament'], yr=int(e['day'][:4]), y=int(e['s1'] > e['s2']), o=lg(float(R[e['sid']]['ensemble'])), x=X[e['sid']])
        for e in events() if e['sid'] in X and e['s1'] != e['s2']]
def fit(V, j):
    b = 0.
    for _ in range(25):
        gr = h = 0.
        for r in V:
            q = sg(r['o'] + b * r['x'][j]); gr += (r['y'] - q) * r['x'][j]; h += q * (1 - q) * r['x'][j] ** 2
        b += gr / (h + 1e-9)
    return b
out = dict(maps_with_duration=sum(len(v) for v in maps.values()))
for j, nm in enumerate(('fastwin', 'pace', 'aggr_x_slow')):
    res = []
    for yr in range(2021, 2027):
        b = fit([r for r in rows if r['yr'] < yr], j)
        res += [dict(t=r['t'], d=ll(sg(r['o'] + b * r['x'][j]), r['y']) - ll(sg(r['o']), r['y'])) for r in rows if r['yr'] == yr]
    by = collections.defaultdict(list)
    for r in res: by[r['t']].append(r['d'])
    rng = random.Random(39); ts = list(by)
    bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
    out[nm] = dict(n=len(res), b_all=round(fit(rows, j), 3), d_ll=round(sum(r['d'] for r in res) / len(res), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
(HERE / 'out_style_clash.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
