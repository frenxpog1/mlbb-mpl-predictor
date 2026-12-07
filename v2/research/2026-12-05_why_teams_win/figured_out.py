"""Round 31: do teams get 'figured out' during a season? (2026-12-05; idea from coach Ynot, ONIC PH)
For each team-tournament (domestic, 8+ series), residual = mean(actual - ensemble predicted series result) in the first
half of its series vs the second half. If opponents adapt to teams that over-perform, first-half over-performers
should under-perform later (negative correlation). Also: teams with the best first half (top quarter of residual).
Pre-registered: correlation and top-quarter second-half residual, with team-season bootstrap.
"""
import collections, csv, json, random, statistics as stt
from common import HERE, events
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
seq = collections.defaultdict(list)
for e in ev:
    if e['sid'] in R and e['kind'] == 'domestic' and e['s1'] != e['s2']:
        p = float(R[e['sid']]['ensemble']); y = int(e['s1'] > e['s2'])
        seq[e['teams'][0]].append(y - p); seq[e['teams'][1]].append(p - y)
P = []
for t, v in seq.items():
    if len(v) >= 8:
        h = len(v) // 2; P.append((t, stt.mean(v[:h]), stt.mean(v[h:])))
def corr(P):
    a = [x[1] for x in P]; b = [x[2] for x in P]; return stt.correlation(a, b)
rng = random.Random(31)
bs = sorted(corr([rng.choice(P) for _ in P]) for _ in range(2000))
q = sorted(x[1] for x in P)[int(.75 * len(P))]
top = [x for x in P if x[1] >= q]
bt2 = sorted(stt.mean(rng.choice(top)[2] for _ in top) for _ in range(2000))
low = [x for x in P if x[1] <= sorted(x[1] for x in P)[int(.25 * len(P))]]
out = dict(n_team_seasons=len(P), corr_first_vs_second=round(corr(P), 3), ci95=[round(bs[50], 3), round(bs[1950], 3)],
           top_quarter=dict(n=len(top), first_half=round(stt.mean(x[1] for x in top), 3), second_half=round(stt.mean(x[2] for x in top), 3),
                            ci95=[round(bt2[50], 3), round(bt2[1950], 3)]),
           bottom_quarter=dict(n=len(low), first_half=round(stt.mean(x[1] for x in low), 3), second_half=round(stt.mean(x[2] for x in low), 3)))
(HERE / 'out_figured_out.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
