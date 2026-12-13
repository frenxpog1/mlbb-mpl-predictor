"""Round 458: why does the pre-season prior help at 10-14 series but not 5-9 / 15+? Series 2019-26 with n >= 5 (n = the
smaller series count of the two teams in the tournament). Tags: rematch (pair met earlier in this tournament), long gap
(>= 10 days since either team's previous series in it), patch since previous series (research/2026-11-29/MLBB-
continuation/source/patches.csv), playoff (sid code endswith 'PL'), bucket 5-9 / 10-14 / 15+. Per tag: anchor (w .1)
dLL vs S4 with tournament bootstrap, and 'toward prior' = mean of (y - p_S4) x sign(prior logit - S4 logit): positive
means results fall on the prior's side of S4 (S4 has moved too far from the prior)."""
import bisect, collections, csv, datetime as dt, json, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'g458'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
V, sg, E = g['V'], g['sg'], g['E']
P = sorted(r['release_timestamp'][:10] for r in csv.DictReader(open(HERE.parents[1] / 'research/2026-11-29/MLBB-continuation/source/patches.csv')))
VS = {r['sid']: r for r in V}
met = collections.defaultdict(int); last = {}; start = {}; tag = {}
d = lambda s: dt.date.fromisoformat(s[:10])
for e in g['ev']:
    s = e['sid']; T = e['tournament']; a, b = e['teams']; start.setdefault(T, e['day'])
    if s in VS:
        pair = (T, frozenset((a, b))); prevs = [last.get(a), last.get(b)]
        gap = max((d(e['day']) - d(p)).days for p in prevs if p) if all(prevs) else 0
        patch = any(p and bisect.bisect_right(P, e['day'][:10]) > bisect.bisect_right(P, p[:10]) for p in prevs)
        tag[s] = dict(rematch=met[pair] > 0, long_gap=gap >= 10, patch=patch, playoff=s.split('-')[1].endswith('PL'))
    met[(T, frozenset((a, b)))] += 1; last[a] = last[b] = e['day']
W = [r for r in V if r['n'] >= 5 and r['sid'] in tag]
bk = lambda n: '5-9' if n < 10 else '10-14' if n < 15 else '15+'
def stat(S, seed=458):
    if len(S) < 30: return dict(n=len(S))
    by = collections.defaultdict(list); tw = []
    for r in S:
        a = .9 * r['s4'] + .1 * r['pr']; by[r['t']].append(ll(sg(a), r['y']) - ll(sg(r['s4']), r['y']))
        sgn = 1 if r['pr'] > r['s4'] else -1; tw.append((r['y'] - sg(r['s4'])) * sgn)
    ts = list(by); dd = sum(map(sum, by.values())) / len(S); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(S), anchor_dll=round(dd, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], toward_prior=round(sum(tw) / len(tw), 4))
out = {'by_bucket': {b: stat([r for r in W if bk(r['n']) == b]) for b in ('5-9', '10-14', '15+')}}
for k in ('rematch', 'long_gap', 'patch', 'playoff'):
    out[k] = {f'{b}_{v}': stat([r for r in W if bk(r['n']) == b and tag[r['sid']][k] == v]) for b in ('5-9', '10-14', '15+') for v in (True, False)}
out['share_rematch_by_bucket'] = {b: round(sum(tag[r['sid']]['rematch'] for r in W if bk(r['n']) == b) / max(1, sum(bk(r['n']) == b for r in W)), 3) for b in ('5-9', '10-14', '15+')}
out['share_playoff_by_bucket'] = {b: round(sum(tag[r['sid']]['playoff'] for r in W if bk(r['n']) == b) / max(1, sum(bk(r['n']) == b for r in W)), 3) for b in ('5-9', '10-14', '15+')}
(HERE / 'out_anchor_why.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
