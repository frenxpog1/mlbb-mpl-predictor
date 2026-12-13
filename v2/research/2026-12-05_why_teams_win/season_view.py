"""Round 449: S4 + A441 combined, season view 2022-26. Combined = A441-anchored S4 (S4 stack early, 0.9 S4 + 0.1 roster
prior once both teams have >= 10 series). Series log loss and accuracy by season phase (smaller series count of the two
teams in the tournament: 0-4, 5-9, 10-14, 15+) for the current default ensemble, S4 and combined; combined vs ensemble
with tournament bootstrap; per league. Writes out_season_view.json and site_r449/season_view.csv. Not adopted: both
items are pre-registered for S19."""
import collections, csv, json, random
from common import HERE, ll
src = (HERE / 'persistent_anchor.py').read_text().split('out = dict(')[0].replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, ens=r['ens'], t=r['t'],")
g = {'__file__': str(HERE / 'persistent_anchor.py'), '__name__': 'sv449'}; exec(compile(src, 'persistent_anchor.py', 'exec'), g)
TEST, sg = g['TEST'], g['sg']
PH = lambda n: '0-4' if n < 5 else '5-9' if n < 10 else '10-14' if n < 15 else '15+'
F = {'ensemble': lambda r: r['ens'], 's4': lambda r: r['s4'], 'combined': lambda r: .9 * r['s4'] + .1 * r['pr'] if r['n'] >= 10 else r['s4']}
def stats(W):
    o = {'n': len(W)}
    for k, f in F.items():
        o[k] = dict(ll=round(sum(ll(sg(f(r)), r['y']) for r in W) / len(W), 4), acc=round(sum((f(r) > 0) == bool(r['y']) for r in W) / len(W), 4))
    by = collections.defaultdict(list)
    for r in W: by[r['t']].append(ll(sg(F['combined'](r)), r['y']) - ll(sg(F['ensemble'](r)), r['y']))
    ts = list(by); d = sum(map(sum, by.values())) / len(W); rnd = random.Random(449)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    o['combined_vs_ens'] = dict(d_ll=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)]); return o
out = {'by_phase': {p: stats([r for r in TEST if PH(r['n']) == p]) for p in ('0-4', '5-9', '10-14', '15+')}, 'all': stats(TEST)}
out['by_league'] = {L: stats([r for r in TEST if r['t'].split('/')[1] == L]) for L in sorted({r['t'].split('/')[1] for r in TEST}) if sum(r['t'].split('/')[1] == L for r in TEST) >= 30}
(HERE / 'out_season_view.json').write_text(json.dumps(out, indent=1))
d = HERE / 'site_r449'; d.mkdir(exist_ok=True)
with open(d / 'season_view.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['phase', 'n', 'ens_acc', 's4_acc', 'combined_acc', 'ens_ll', 's4_ll', 'combined_ll'])
    for p, o in list(out['by_phase'].items()) + [('all', out['all'])]:
        w.writerow([p, o['n'], o['ensemble']['acc'], o['s4']['acc'], o['combined']['acc'], o['ensemble']['ll'], o['s4']['ll'], o['combined']['ll']])
print(json.dumps(out, indent=1))
