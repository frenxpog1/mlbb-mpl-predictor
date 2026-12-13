"""Round 417: anatomy of the R411 season-start stack (S4). Runs the frozen season_start_stack.py up to its scoring
section (no edits) and breaks down early-series (either team < 5 series in the tournament) log-loss change vs the plain
ensemble, for the stack ('s12+r384') and each part (s1 transfer priors, s2 two-season memory, ens+r384), by subgroup:
transfer fill strength (|Elo_TP - Elo| in the r88 csv), roster continuity (min 'known' share of the two teams from
season_start.rows_with_end), league, favourite won vs upset, first vs second tournament of the year. 2022-26."""
import collections, csv, json, math, os, random
from common import HERE, events, ll
from season_start import rows_with_end

src = (HERE / 'season_start_stack.py').read_text(); src = src[:src.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'anat'}; exec(compile(src, 'season_start_stack.py', 'exec'), g)
rows, B, sg = g['rows'], g['B'], g['sg']; ev = g['ev']
T88 = {r['sid']: float(r['elo']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions_transfer_r88.csv'))}
prow = rows_with_end(ev); teams = {e['sid']: e['teams'] for e in ev}
tour_rank = {}
by_ly = collections.defaultdict(list)
for e in ev:
    if e['tournament'] not in tour_rank: by_ly[(e['league'], e['day'][:4])].append(e['tournament']); tour_rank[e['tournament']] = len(by_ly[(e['league'], e['day'][:4])])
lgt = lambda p: math.log(p / (1 - p))
V = []
for s, r in rows.items():
    if not r['early']: continue
    tp = abs(lgt(T88[s]) - lgt(float(B[s]['elo'])))
    kn = min(prow.get(t, {}).get('known', 0.) for t in teams[s])
    fav_won = (r['ens'] > 0) == bool(r['y'])
    V.append(dict(r, tp=tp, known=kn, lgu=B[s]['league'], fav_won=fav_won, split=min(tour_rank[B[s]['tournament']], 2)))
parts = ['s12+r384', 's1', 's2', 'ens+r384']
def boot(W, m, seed=417):
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']))
    if len(by) < 2: return dict(n=len(W))
    ts = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=len(W), d_ll=round(sum(map(sum, by.values())) / len(W), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def share(W, m):  # share of the total early gain contributed by this subgroup
    tot = sum(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']) for r in V)
    return round(sum(ll(sg(r[m]), r['y']) - ll(sg(r['ens']), r['y']) for r in W) / tot, 3)
tq = sorted(r['tp'] for r in V); kq = sorted(r['known'] for r in V)
groups = {
    'tp_fill_top20pct': lambda r: r['tp'] >= tq[int(.8 * len(tq))], 'tp_fill_rest': lambda r: r['tp'] < tq[int(.8 * len(tq))],
    'continuity_low_known<.6': lambda r: r['known'] < .6, 'continuity_high_known>=.6': lambda r: r['known'] >= .6,
    'fav_won': lambda r: r['fav_won'], 'upset': lambda r: not r['fav_won'],
    'first_tournament_of_year': lambda r: r['split'] == 1, 'second_tournament_of_year': lambda r: r['split'] == 2}
for L in sorted({r['lgu'] for r in V}): groups['league_' + L] = (lambda r, L=L: r['lgu'] == L)
out = dict(n_early=len(V), tp_p80=round(tq[int(.8 * len(tq))], 3), known_median=round(kq[len(kq) // 2], 3), groups={})
for name, f in groups.items():
    W = [r for r in V if f(r)]
    out['groups'][name] = {m: dict(boot(W, m), share=share(W, m)) for m in parts}
(HERE / 'out_stack_anatomy.json').write_text(json.dumps(out, indent=1))
print('n', len(V), 'tp_p80', out['tp_p80'], 'known_med', out['known_median'])
for name, d in out['groups'].items():
    print(f"{name:32s} n={d['s12+r384']['n']:4d} " + '  '.join(f"{m}:{d[m].get('d_ll')} {d[m].get('ci')} sh{d[m]['share']}" for m in parts))
