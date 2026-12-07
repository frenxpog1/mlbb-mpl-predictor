"""Round 116: experienced-core index (pre-registered for S19/M8). Per team: champion share c (round 106: share of card
players who were on a title-winning card before) and familiarity f = log1p(mean shared maps over card pairs) (round
114). Each z-scored with mean/sd from 2019-21 series; index = (z_c + z_f)/2; term = index_A - index_B next to the
rolling ensemble logit, coefficients fitted on 2019-23 only; test 2024-26 (tournament bootstrap, one-sided p)."""
import collections, json, math, random
import numpy as np
from scipy.stats import norm
import veterans as VT
import familiarity as FM
from live_calibration import fit
from common import HERE
fam = {x_sid: v for x_sid, v in FM.F.items()}
X = []
for x in VT.X:
    f = fam.get(x['sid'])
    if not f or None in f: continue
    X.append(dict(sid=x['sid'], t=x['t'], year=x['year'], y=x['y'], z=x['z'], ca=x['fa'][2], cb=x['fb'][2], fa=math.log1p(f[0][0]), fb=math.log1p(f[1][0])))
tr0 = [x for x in X if x['year'] <= 2021]
mc, sc = np.mean([v for x in tr0 for v in (x['ca'], x['cb'])]), np.std([v for x in tr0 for v in (x['ca'], x['cb'])])
mf, sf = np.mean([v for x in tr0 for v in (x['fa'], x['fb'])]), np.std([v for x in tr0 for v in (x['fa'], x['fb'])])
idx = lambda c, f: ((c - mc) / sc + (f - mf) / sf) / 2
for x in X: x['i'] = idx(x['ca'], x['fa']) - idx(x['cb'], x['fb'])
tr = [x for x in X if x['year'] <= 2023]; te = [x for x in X if x['year'] >= 2024]
b0 = fit(np.array([[x['z']] for x in tr]), np.array([x['y'] for x in tr])); b1 = fit(np.array([[x['z'], x['i']] for x in tr]), np.array([x['y'] for x in tr]))
sg = lambda v: 1 / (1 + math.exp(-v)); ll = lambda p, y: -math.log(p if y else 1 - p)
by = collections.defaultdict(list)
for x in te:
    pa = sg(b0[0] + b0[1] * x['z']); pb = sg(b1[0] + b1[1] * x['z'] + b1[2] * x['i']); by[x['t']].append(ll(pb, x['y']) - ll(pa, x['y']))
n = sum(map(len, by.values())); d = sum(map(sum, by.values())) / n; T = list(by); rnd = random.Random(116)
bs = np.array([sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(4000))])
yrs = collections.defaultdict(list)
for x in te: yrs[x['year']].append(ll(sg(b1[0] + b1[1] * x['z'] + b1[2] * x['i']), x['y']) - ll(sg(b0[0] + b0[1] * x['z']), x['y']))
out = dict(definition=dict(champ_mean=round(float(mc), 4), champ_sd=round(float(sc), 4), fam_mean=round(float(mf), 4), fam_sd=round(float(sf), 4)),
           coefs_2019_23=dict(base=[round(float(v), 4) for v in b0], with_index=[round(float(v), 4) for v in b1]),
           test_2024_26=dict(n=n, dLL=round(d, 5), ci=[round(float(np.percentile(bs, 2.5)), 5), round(float(np.percentile(bs, 97.5)), 5)],
                             p_one_sided=round(float((bs >= 0).mean()), 3), by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())}))
(HERE / 'out_core_index.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
