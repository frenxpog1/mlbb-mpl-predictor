"""R343: do expert pre-season power rankings (preseason_rankings.csv; R343 PH S10/S15/S17 + R344 ID S10/S12, MY
S10/S11/S17 - rankings published before week 1) explain season strength beyond our season-start (EB) prior?
Season strength = hindsight BT (portability.strengths via season_start.rows_with_end); prior mean = rolling_eval
fit_prior_before(year) coefficients on [core, mover, imp, 1], relative (minus const). Spearman of -rank with y, prior,
and residual y - prior; pooled within-season ranks; season-block bootstrap is impossible with 3 seasons, so a
team-level bootstrap CI is reported (optimistic). Research only: opinion data, adoption needs Frenx's OK."""
import csv, json, random, collections
import numpy as np
from common import HERE, events
from season_start import rows_with_end
from rolling_eval import fit_prior_before
ev = events(); rows = rows_with_end(ev)
LGP = {'MPL PH': 'Philippines', 'MPL ID': 'Indonesia', 'MPL MY': 'Malaysia'}
rk = collections.defaultdict(dict)
for r in csv.DictReader(open(HERE / 'preseason_rankings.csv')): rk[(r['league'], r['season'])][r['team_key']] = float(r['rank'])
D = []
for s, m in rk.items():
    keys = {k.split('|')[1]: k for k in rows if k.startswith(f'MPL/{LGP[s[0]]}/{s[1]}|')}
    yr = rows[next(iter(keys.values()))]['start'][:4]; b, *_ = fit_prior_before(rows, yr)
    for t, rank in m.items():
        r = rows[keys[t]]; pr = float(b @ [r['core'], r['mover'], r['imp'], 1.]) - b[3]
        D.append(dict(league=s[0], season=s, team=t, rank=rank, y=r['y'], prior=pr))
def zs(v): v = np.array(v, float); return (v - v.mean()) / (v.std() or 1)
def within(key):  # within-season standardised, then pooled
    out = []
    for s in rk: out += list(zs([d[key] for d in D if d['season'] == s]))
    return np.array(out)
order = [d for s in rk for d in D if d['season'] == s]; D = order
def rankdata(v): return np.argsort(np.argsort(v)).astype(float)
def spear(a, b): return float(np.corrcoef(rankdata(a), rankdata(b))[0, 1])
neg_rank = -within('rank'); y = within('y'); prior = within('prior'); res = y - np.polyfit(prior, y, 1)[0] * prior
def sboot(a, b):  # season-block bootstrap
    idx = collections.defaultdict(list)
    for i, d in enumerate(D): idx[d['season']].append(i)
    S = list(idx); rng = random.Random(344); bs = []
    for _ in range(2000):
        ii = [i for s in (rng.choice(S) for _ in S) for i in idx[s]]; bs.append(spear([a[i] for i in ii], [b[i] for i in ii]))
    bs.sort(); return [round(bs[50], 3), round(bs[1949], 3)]
def boot(a, b):
    rng = random.Random(343); n = len(a); bs = sorted(spear(*zip(*[(a[i], b[i]) for i in [rng.randrange(n) for _ in range(n)]])) for _ in range(2000))
    return [round(bs[50], 3), round(bs[1949], 3)]
# per-season Spearman of expert vs truth, and of our prior vs truth
per = {' '.join(s): dict(expert_vs_truth=round(spear([-d['rank'] for d in D if d['season'] == s], [d['y'] for d in D if d['season'] == s]), 3),
               prior_vs_truth=round(spear([d['prior'] for d in D if d['season'] == s], [d['y'] for d in D if d['season'] == s]), 3),
               expert_vs_prior=round(spear([-d['rank'] for d in D if d['season'] == s], [d['prior'] for d in D if d['season'] == s]), 3)) for s in rk}
out = dict(n_team_seasons=len(D), seasons=[' '.join(s) for s in sorted(rk)], per_season=per,
           pooled=dict(expert_vs_truth=[round(spear(neg_rank, y), 3), boot(neg_rank, y)], prior_vs_truth=[round(spear(prior, y), 3), boot(prior, y)],
                       expert_vs_residual=[round(spear(neg_rank, res), 3), boot(neg_rank, res)], expert_vs_residual_season_block_ci=sboot(neg_rank, res)),
           by_league={lg: dict(n=int(sum(d['league'] == lg for d in D)), expert_vs_residual=round(spear([x for x, d in zip(neg_rank, D) if d['league'] == lg], [x for x, d in zip(res, D) if d['league'] == lg]), 3)) for lg in LGP},
           note='PH: S10/S15/S17 only (S11 unranked, S16 after week 1, S9 truncated). ID S10, S12 (tiers). MY S10, S11, S17. Season-block CI is the honest one.',
           rows=[{k: (round(v, 3) if isinstance(v, float) else (' '.join(v) if isinstance(v, tuple) else v)) for k, v in d.items()} for d in D])
(HERE / 'out_preseason_rank.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))
