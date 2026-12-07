"""R324: Ramadan as a league-level calendar factor (no team- or player-level religion data is used or inferred).
MPL ID / MY (mostly Muslim-majority countries) vs PH / SG controls. (1) favourite's actual minus predicted win rate
(ensemble, rolling) during Ramadan vs other days; (2) logistic calibration slope of logit(p) inside vs outside Ramadan;
(3) map length difference-in-differences (ID/MY vs PH/SG, Ramadan vs not, same years). Tournament bootstrap.
Out: out_ramadan.json."""
import csv, json, math, random, collections, datetime as dt
import numpy as np
from common import HERE, events
from draft_features import SNAP
RAM = {2019: ('2019-05-06', '2019-06-04'), 2020: ('2020-04-24', '2020-05-23'), 2021: ('2021-04-13', '2021-05-12'), 2022: ('2022-04-02', '2022-05-01'),
       2023: ('2023-03-23', '2023-04-21'), 2024: ('2024-03-11', '2024-04-09'), 2025: ('2025-03-01', '2025-03-30'), 2026: ('2026-02-18', '2026-03-19')}
inram = lambda d: (y := int(d[:4])) in RAM and RAM[y][0] <= d[:10] <= RAM[y][1]
E = {e['sid']: e for e in events()}; TREAT = {'MPL ID', 'MPL MY'}
R = []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')):
    e = E[r['sid']]; p = min(max(float(r['ensemble']), 1e-4), 1 - 1e-4); y = int(r['y'])
    fp = max(p, 1 - p); fw = int((p > .5) == (y == 1))
    R.append(dict(lg=r['league'], t=r['tournament'], ram=inram(e['day']), fp=fp, fw=fw, x=math.log(p / (1 - p)), y=y, yr=int(r['year'])))
def boot(S, f, n=2000, seed=324):
    by = collections.defaultdict(list)
    for s in S: by[s['t']].append(s)
    T = list(by); rng = random.Random(seed); v = []
    for _ in range(n):
        ss = [s for t in rng.choices(T, k=len(T)) for s in by[t]]
        try: v.append(f(ss))
        except Exception: pass
    v.sort(); return [round(v[int(.025 * len(v))], 4), round(v[int(.975 * len(v))], 4)]
def slope(S):
    X = np.array([[1, s['x']] for s in S]); yv = np.array([s['y'] for s in S], float); w = np.zeros(2)
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ w)); w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + 1e-6 * np.eye(2), X.T @ (yv - p))
    return float(w[1])
out = {}
for grp, L in (('ID_MY', TREAT), ('PH_SG', {'MPL PH', 'MPL SG'})):
    yrs = {s['yr'] for s in R if s['lg'] in L and s['ram']}
    A = [s for s in R if s['lg'] in L and s['ram']]; B = [s for s in R if s['lg'] in L and not s['ram'] and s['yr'] in yrs]
    edge = lambda S: float(np.mean([s['fw'] - s['fp'] for s in S]))
    out[grp] = dict(n_ramadan=len(A), n_other_same_years=len(B), ramadan_years=sorted(yrs),
                    fav_resid_ramadan_pts=round(100 * edge(A), 2), ci_ramadan=[round(100 * v, 2) for v in boot(A, edge)] if A else None,
                    fav_resid_other_pts=round(100 * edge(B), 2), acc_ramadan=round(float(np.mean([s['fw'] for s in A])), 4) if A else None,
                    acc_other=round(float(np.mean([s['fw'] for s in B])), 4), slope_ramadan=round(slope(A), 3) if len(A) > 30 else None, slope_other=round(slope(B), 3),
                    diff_resid_pts_ci=[round(100 * v, 2) for v in boot(A + B, lambda S: edge([s for s in S if s['ram']]) - edge([s for s in S if not s['ram']]))])
# map length DiD
LEN = collections.defaultdict(list)
for m in csv.DictReader(open(SNAP / 'maps.csv', encoding='utf-8')):
    e = E.get(m['series_id'])
    if not e or e['league'] not in ('MPL ID', 'MPL MY', 'MPL PH', 'MPL SG'): continue
    try: mm, ss = m['duration'].split(':')[-2:]; d = int(mm) + int(ss) / 60
    except (ValueError, AttributeError): continue
    if not 3 < d < 60 or int(e['day'][:4]) not in RAM: continue
    LEN[(e['league'] in TREAT, inram(e['day']), int(e['day'][:4]))].append((d, e['tournament']))
def did(rows):
    g = lambda tr, ra: [d for (t_, r_, y), v in rows.items() if t_ == tr and r_ == ra for d, _ in v]
    m = lambda v: float(np.mean(v)) if v else float('nan')
    return (m(g(True, True)) - m(g(True, False))) - (m(g(False, True)) - m(g(False, False)))
ram_years = {y for (t_, r_, y) in LEN if r_}
rows = {k: v for k, v in LEN.items() if k[2] in ram_years}
cells = {f"{'IDMY' if k[0] else 'PHSG'}_{'ram' if k[1] else 'other'}": 0 for k in rows}
for k, v in rows.items(): cells[f"{'IDMY' if k[0] else 'PHSG'}_{'ram' if k[1] else 'other'}"] += len(v)
mean = lambda tr, ra: round(float(np.mean([d for (t_, r_, y), v in rows.items() if t_ == tr and r_ == ra for d, _ in v])), 2)
# bootstrap by tournament for DiD
allr = [(k, d, t) for k, v in rows.items() for d, t in v]; byT = collections.defaultdict(list)
for k, d, t in allr: byT[t].append((k, d, t))
T = list(byT); rng = random.Random(3241); bs = []
for _ in range(1000):
    rr = collections.defaultdict(list)
    for t in rng.choices(T, k=len(T)):
        for k, d, _ in byT[t]: rr[k].append((d, t))
    v = did(rr)
    if not math.isnan(v): bs.append(v)
bs.sort()
out['map_length'] = dict(cells=cells, mean_min={'IDMY_ram': mean(True, True), 'IDMY_other': mean(True, False), 'PHSG_ram': mean(False, True), 'PHSG_other': mean(False, False)},
                         did_min=round(did(rows), 3), ci=[round(bs[int(.025 * len(bs))], 3), round(bs[int(.975 * len(bs))], 3)])
json.dump(out, open(HERE / 'out_ramadan.json', 'w'), indent=1); print(json.dumps(out, indent=1))
