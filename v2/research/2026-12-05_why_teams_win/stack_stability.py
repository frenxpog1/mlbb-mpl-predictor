"""Round 418: stability of the S4 season-start stack. Executes the frozen season_start_stack.py up to its scoring
section with one in-memory change (year filter '2022' -> '2019', file untouched) so rows also cover 2019-21. Note:
R384's c was tuned on 2019-21, so 2019-21 is in-sample for that part. Reports dLL ('s12+r384' vs 'ens') per year,
league-year, leave-one-league-out and leave-one-year-out (2022-26), early series and all series, tournament bootstrap."""
import collections, json, random
from common import HERE, ll

src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
assert src.count("r['year'] < '2022'") == 1; src = src.replace("r['year'] < '2022'", "r['year'] < '2019'")
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'stab'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']
V = [dict(r, yr=B[s]['year'], lgu=B[s]['league']) for s, r in rows.items()]
def boot(W, m='s12+r384', seed=418):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']))
    if not W: return None
    d = round(sum(map(sum, by.values())) / len(W), 5)
    if len(by) < 3: return dict(n=len(W), d_ll=d)
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=d, ci=[round(bs[50], 5), round(bs[1949], 5)])
out = {}
for sub, f in (('early', lambda r: r['early']), ('all', lambda r: True)):
    W = [r for r in V if f(r)]; W22 = [r for r in W if r['yr'] >= '2022']
    yrs = sorted({r['yr'] for r in W}); lgs = sorted({r['lgu'] for r in W})
    o = dict(by_year={y: boot([r for r in W if r['yr'] == y]) for y in yrs},
             by_league_2022_26={L: boot([r for r in W22 if r['lgu'] == L]) for L in lgs},
             by_league_year={f'{L} {y}': boot([r for r in W if r['lgu'] == L and r['yr'] == y]) for L in lgs for y in yrs if any(r['lgu'] == L and r['yr'] == y for r in W)},
             leave_one_league_out_2022_26={L: boot([r for r in W22 if r['lgu'] != L]) for L in lgs},
             leave_one_year_out_2022_26={y: boot([r for r in W22 if r['yr'] != y]) for y in yrs if y >= '2022'},
             pre_selection_2019_21=boot([r for r in W if r['yr'] < '2022']))
    ly = [v['d_ll'] for v in o['by_league_year'].values() if v and v['n'] >= 10 and v.get('d_ll') is not None]
    o['league_year_cells_negative'] = f"{sum(x < 0 for x in ly)}/{len(ly)}"
    o['years_negative_2022_26'] = f"{sum(o['by_year'][y]['d_ll'] < 0 for y in yrs if y >= '2022')}/{sum(y >= '2022' for y in yrs)}"
    out[sub] = o
(HERE / 'out_stack_stability.json').write_text(json.dumps(out, indent=1))
for sub in out:
    o = out[sub]; print(sub, 'years', {y: (v['d_ll'], v.get('ci')) for y, v in o['by_year'].items()})
    print(' LOLO', {k: (v['d_ll'], v.get('ci')) for k, v in o['leave_one_league_out_2022_26'].items()})
    print(' LOYO', {k: (v['d_ll'], v.get('ci')) for k, v in o['leave_one_year_out_2022_26'].items()})
    print(' pre', o['pre_selection_2019_21'], 'cells', o['league_year_cells_negative'], 'yrs', o['years_negative_2022_26'])
