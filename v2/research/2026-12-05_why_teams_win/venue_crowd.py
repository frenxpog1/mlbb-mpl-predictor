"""Round 121: venue and crowd. Sourced season table (README 169): MPL PH S5-S9 no live audience (COVID; S8 finale and S9
offline studio, no fans), live crowds S3-S4 and from S10 (Aug 2022). MPL ID S5-S8 no audience (S5 playoffs online, S7
offline without fans), S9 audience only from week 8 (excluded as mixed), crowds S3-S4 and S10+. MY/SG not classified.
Tests (rolling ensemble, domestic): favourite residual by venue type; 'big fanbase' orgs (PH: Bren/AP Bren, Blacklist,
ONIC PH, Echo/Team Liquid PH; ID: RRQ, EVOS, ONIC) residual by venue; expected vs actual log loss (upset excess).
Tournament-clustered z, BH across tests."""
import collections, csv, json, math, re
import numpy as np
from scipy.stats import norm
from common import HERE, events
E = {e['sid']: e for e in events()}
R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
def venue(r):
    m = re.search(r'Season (\d+)', r['tournament']); s = int(m.group(1)) if m else None
    if s is None: return None
    if r['league'] == 'MPL PH': return 'none' if 5 <= s <= 9 else 'crowd'
    if r['league'] == 'MPL ID': return 'none' if 5 <= s <= 8 else (None if s == 9 else 'crowd')
    return None
BIG = ('bren', 'blacklist', 'onic ph', 'onic philippines', 'echo', 'liquid', 'rrq', 'evos', 'onic')
def big(t):
    n = t.split('|', 1)[1]; L = t.split('/')[1]
    return any(b in n for b in BIG) and not (L == 'Philippines' and n.strip() == 'onic') 
rows = []
for r in R:
    v = venue(r)
    if not v: continue
    e = E[r['sid']]; p = float(r['ensemble']); y = int(r['y']); f = 0 if p >= .5 else 1
    pf = p if f == 0 else 1 - p; yf = y if f == 0 else 1 - y
    exp_ll = -(p * math.log(p) + (1 - p) * math.log(1 - p)); act_ll = -math.log(p if y else 1 - p)
    rows.append(dict(t=r['tournament'], v=v, L=r['league'], pf=pf, yf=yf, ex=act_ll - exp_ll,
                     bigs=[(big(e['teams'][i]), (y if i == 0 else 1 - y) - (p if i == 0 else 1 - p)) for i in (0, 1)]))
def z(vals):
    by = collections.defaultdict(list)
    for t, v in vals: by[t].append(v)
    n = sum(map(len, by.values())); m = sum(map(sum, by.values())) / n
    c = np.array([sum(v) - m * len(v) for v in by.values()]); se = math.sqrt((c ** 2).sum() * len(c) / max(len(c) - 1, 1)) / n
    return n, m, m / se if se else 0.
out = {}; tests = {}
for L in ('MPL PH', 'MPL ID', 'both'):
    for v in ('none', 'crowd'):
        S = [x for x in rows if x['v'] == v and (L == 'both' or x['L'] == L)]
        n, m, zz = z([(x['t'], x['yf'] - x['pf']) for x in S]); tests[f'fav_resid/{L}/{v}'] = (n, m, zz)
        n, m, zz = z([(x['t'], x['ex']) for x in S]); tests[f'upset_excess_ll/{L}/{v}'] = (n, m, zz)
        n, m, zz = z([(x['t'], rr) for x in S for b, rr in x['bigs'] if b]); tests[f'big_fanbase_resid/{L}/{v}'] = (n, m, zz)
ps = sorted((2 * norm.sf(abs(t[2])), k) for k, t in tests.items()); M = len(ps); passed = set()
for i, (p, k) in enumerate(ps):
    if p <= 0.05 * (i + 1) / M: passed = {kk for _, kk in ps[:i + 1]}
out = {k: dict(n=t[0], mean=round(t[1] * (100 if 'resid' in k else 1), 3 if 'excess' in k else 1), z=round(t[2], 2), bh=k in passed) for k, t in tests.items()}
(HERE / 'out_venue_crowd.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, v)
