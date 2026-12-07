"""R346: what do pre-season experts use? For the ranked team-seasons in preseason_rankings.csv (R343-344), within-season
standardise expert (-rank), our EB prior mean, hindsight truth y, and public proxies known before the season starts:
  org_last  = hindsight S of the same team name in the league's previous domestic tournament (0 if absent)
  top_carry = max over the roster of each player's latest earlier team-season S (any domestic league)
  intl_off  = shrunk map-win share (k 10) of the team name in international events between the previous domestic
              tournament's end and this start
  known     = share of roster with earlier domestic history (season_start 'known')
Then: R2 of expert on prior, and on prior + proxies (partial R2); expert residual (after prior + proxies) vs truth
residual (after prior + proxies), Spearman with season-block bootstrap. Proxies explaining experts => public info;
leftover expert-truth link => private information. Out: out_expert_decomp.json. Research only."""
import collections, csv, json, random
import numpy as np
from common import HERE, events
from season_start import rows_with_end
from rolling_eval import fit_prior_before
from portability import strengths
ev = events(); rows = rows_with_end(ev); S, start, league, roster = strengths(ev)
end = collections.defaultdict(str)
for e in ev:
    if e['kind'] == 'domestic': end[e['tournament']] = max(end[e['tournament']], e['day'])
tt = lambda x: x.split('|')[0]; nm = lambda x: x.split('|')[1]
LGP = {'MPL PH': 'Philippines', 'MPL ID': 'Indonesia', 'MPL MY': 'Malaysia'}
hist = collections.defaultdict(list)
for x in sorted(S, key=lambda x: start[tt(x)]):
    for p in roster[x]:
        if p: hist[p].append(x)
intl = [e for e in ev if e['kind'] != 'domestic']
rk = collections.defaultdict(dict)
for r in csv.DictReader(open(HERE / 'preseason_rankings.csv')): rk[(r['league'], r['season'])][r['team_key']] = float(r['rank'])
D = []
for (lg, sea), m in rk.items():
    t = f'MPL/{LGP[lg]}/{sea}'; st = start[t]; b, *_ = fit_prior_before(rows, st[:4])
    prev = max((u for u in start if league[u] == lg and start[u] < st), key=lambda u: start[u])
    for team, rank in m.items():
        x = f'{t}|{team}'; r = rows[x]
        pr = float(b @ [r['core'], r['mover'], r['imp'], 1.]) - b[3]
        org = S.get(f'{prev}|{team}', 0.)
        car = [S[y] for p in roster[x] if p for y in [next((z for z in reversed(hist[p]) if end[tt(z)] < st), None)] if y]
        w = n = 0
        for e in intl:
            if end[prev] < e['day'] < st and team in (nm(e['teams'][0]), nm(e['teams'][1])):
                i = 0 if nm(e['teams'][0]) == team else 1
                for v in e['maps']: n += 1; w += (v == 1) == (i == 0)
        D.append(dict(season=f'{lg} {sea}', team=team, expert=-rank, prior=pr, y=r['y'], org_last=org, top_carry=max(car) if car else 0.,
                      intl_off=(w + 5) / (n + 10) - .5, intl_maps=n, known=r['known']))
def z(key):
    out = np.zeros(len(D))
    for s in {d['season'] for d in D}:
        ii = [i for i, d in enumerate(D) if d['season'] == s]; v = np.array([D[i][key] for i in ii], float)
        out[ii] = (v - v.mean()) / (v.std() or 1)
    return out
Z = {k: z(k) for k in ('expert', 'prior', 'y', 'org_last', 'top_carry', 'intl_off', 'known')}
def r2(yv, cols):
    X = np.column_stack([Z[c] for c in cols] + [np.ones(len(D))]); b, *_ = np.linalg.lstsq(X, yv, rcond=None); res = yv - X @ b
    return 1 - res.var() / yv.var(), res, b
P = ['org_last', 'top_carry', 'intl_off', 'known']
r2p, _, _ = r2(Z['expert'], ['prior']); r2a, eres, bexp = r2(Z['expert'], ['prior'] + P)
_, tres, _ = r2(Z['y'], ['prior'] + P); _, tres0, _ = r2(Z['y'], ['prior']); _, eres0, _ = r2(Z['expert'], ['prior'])
rd = lambda v: np.argsort(np.argsort(v)).astype(float); sp = lambda a, b: float(np.corrcoef(rd(a), rd(b))[0, 1])
def sboot(a, b):
    idx = collections.defaultdict(list)
    for i, d in enumerate(D): idx[d['season']].append(i)
    Sx = list(idx); rng = random.Random(346); bs = []
    for _ in range(2000):
        ii = [i for s in (rng.choice(Sx) for _ in Sx) for i in idx[s]]; bs.append(sp(a[ii], b[ii]))
    bs.sort(); return [round(bs[50], 3), round(bs[1949], 3)]
out = dict(n=len(D), seasons=len({d['season'] for d in D}), intl_coverage=sum(d['intl_maps'] > 0 for d in D),
           expert_r2_on_prior=round(r2p, 3), expert_r2_on_prior_plus_proxies=round(r2a, 3), partial_r2_proxies=round((r2a - r2p) / (1 - r2p), 3),
           expert_coefs=dict(zip(['prior'] + P + ['const'], [round(float(v), 3) for v in bexp])),
           proxy_vs_truth_resid={c: round(sp(Z[c], tres0), 3) for c in P},
           expert_resid_vs_truth_resid_after_prior=[round(sp(eres0, tres0), 3), sboot(eres0, tres0)],
           expert_resid_vs_truth_resid_after_prior_and_proxies=[round(sp(eres, tres), 3), sboot(eres, tres)])
(HERE / 'out_expert_decomp.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
