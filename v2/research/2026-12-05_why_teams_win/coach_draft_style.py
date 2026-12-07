"""Round 147: does a new head coach change a team's draft style, and does a style change predict a strength change?
Team-seasons keeping >=3 players from one previous team-season in the same league (as coach_change.py, 2019+, both
with a known head coach). Style = hero pick distribution of the team-season (core maps). Divergence = Jensen-Shannon
(base 2) between previous and new team-season, minus the same league's season-to-season JS (meta shift); 'early' uses
only the new season's first 10 maps. Tests: (1) excess divergence new coach vs same coach (bootstrap); (2) does early
excess divergence predict next-season strength change beyond mean reversion and the coach flag (regression, bootstrap),
and |change|."""
import collections, json, math, random
import numpy as np
from common import HERE, events
from portability import strengths
from coaches import staff_map
from draft_features import load_maps
def js(p, q):
    keys = set(p) | set(q); sp = sum(p.values()) or 1; sq = sum(q.values()) or 1; d = 0.
    for k in keys:
        a = p.get(k, 0) / sp; b = q.get(k, 0) / sq; m = (a + b) / 2
        if a: d += .5 * a * math.log2(a / m)
        if b: d += .5 * b * math.log2(b / m)
    return d
ev = events(); E = {e['sid']: e for e in ev}; S, start, league, roster = strengths(ev); st = staff_map()
picks = collections.defaultdict(collections.Counter); early = collections.defaultdict(collections.Counter); nmaps = collections.Counter()
lgp = collections.defaultdict(collections.Counter)
for m in load_maps():
    e = E.get(m['sid'])
    if not e: continue
    for i, hs in ((0, m['a']), (1, m['b'])):
        t = e['teams'][i]; picks[t].update(hs); nmaps[t] += 1
        if nmaps[t] <= 10: early[t].update(hs)
        lgp[t.split('|')[0]].update(hs)
def head(x):
    t, c = x.split('|', 1); s = st.get((t, c), [])
    h = [p for p, k in s if k == 'head'] or [p for p, k in s if k == 'assistant']
    return h[0] if h else None
order = sorted(S, key=lambda x: start[x.split('|')[0]]); last = {}; rows = []
for x in order:
    ps = [p for p in roster[x] if p]; prev = collections.Counter(last[p] for p in ps if p in last)
    if prev:
        y, n = prev.most_common(1)[0]; tx, ty = x.split('|')[0], y.split('|')[0]
        if (n >= 3 and league[tx] == league[ty] and head(x) and head(y) and start[tx][:4] >= '2019'
                and nmaps[x] >= 10 and nmaps[y] >= 10):
            meta = js(lgp[tx], lgp[ty])
            rows.append(dict(key=x, delta=S[x] - S[y], prev=S[y], changed=head(x) != head(y), ex=js(picks[x], picks[y]) - meta,
                             ex_early=js(early[x], picks[y]) - meta, meta=meta, year=start[tx][:4]))
    for p in ps: last[p] = x
rng = random.Random(147)
def boot(f, B=2000):
    v = sorted(f([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(B)); return [round(v[49], 4), round(v[1949], 4)]
diff = lambda R: np.mean([r['ex'] for r in R if r['changed']]) - np.mean([r['ex'] for r in R if not r['changed']])
diffe = lambda R: np.mean([r['ex_early'] for r in R if r['changed']]) - np.mean([r['ex_early'] for r in R if not r['changed']])
def reg(R, absval=False):
    X = np.array([[r['prev'], float(r['changed']), r['ex_early'], 1.] for r in R]); Y = np.array([abs(r['delta']) if absval else r['delta'] for r in R])
    return np.linalg.lstsq(X, Y, rcond=None)[0]
sd_ex = float(np.std([r['ex_early'] for r in rows]))
out = dict(team_seasons=len(rows), new_coach=sum(r['changed'] for r in rows),
           excess_js_new_coach=round(float(np.mean([r['ex'] for r in rows if r['changed']])), 4),
           excess_js_same_coach=round(float(np.mean([r['ex'] for r in rows if not r['changed']])), 4),
           diff_full_season=round(float(diff(rows)), 4), ci_full=boot(diff),
           diff_early10=round(float(diffe(rows)), 4), ci_early=boot(diffe),
           sd_ex_early=round(sd_ex, 4),
           strength_change_per_sd_early_divergence=round(float(reg(rows)[2] * sd_ex), 4), ci_change=[round(c * sd_ex, 4) for c in boot(lambda R: reg(R)[2])],
           abs_change_per_sd_early_divergence=round(float(reg(rows, True)[2] * sd_ex), 4), ci_abs=[round(c * sd_ex, 4) for c in boot(lambda R: reg(R, True)[2])],
           strength_sd=round(float(np.std([r['delta'] for r in rows])), 4))
(HERE / 'out_coach_draft_style.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
