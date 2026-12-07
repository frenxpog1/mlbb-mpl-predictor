"""Round 50: selective picking — how confident must a pick be to hit 75%? (2026-12-06)
(a) pre-match ensemble, rolling 2019-26 (3,492 series); (b) series chance after the game-1 draft (round 49, 2023-26).
Curve: accuracy and share of series with max(p, 1-p) >= t, t = 0.50..0.80. No-hindsight rule: for test year Y the
threshold is the lowest t whose accuracy on all earlier years is >= 75% (needs >= 100 earlier picks); report pooled
test accuracy and coverage. Per league for (a).
"""
import csv, json, io, contextlib
from common import HERE
R = [dict(y=int(r['y']), p=float(r['ensemble']), yr=int(r['year']), L=r['league']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
with contextlib.redirect_stdout(io.StringIO()):
    import g1_draft_value as g
yr_of = {r['sid'] if False else None: None}
ev_year = {r['sid']: int(r['year']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
ev_lg = {r['sid']: r['league'] for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
G = [dict(y=r['y'], p=r['g1'], yr=ev_year[r['sid']], L=ev_lg[r['sid']]) for r in g.rows]
T = [.5, .55, .6, .65, .7, .75, .8]
conf = lambda r: max(r['p'], 1 - r['p'])
right = lambda r: (r['p'] > .5) == r['y']
def curve(V):
    out = {}
    for t in T:
        S = [r for r in V if conf(r) >= t]
        out[str(t)] = dict(coverage=round(len(S) / len(V), 3), acc=round(sum(map(right, S)) / max(1, len(S)), 3), n=len(S))
    return out
def rule(V, years):
    picks = []; chosen = {}
    for Y in years:
        past = [r for r in V if r['yr'] < Y]
        t = next((t for t in T if sum(conf(r) >= t for r in past) >= 100 and
                  sum(right(r) for r in past if conf(r) >= t) / sum(conf(r) >= t for r in past) >= .75), None)
        chosen[Y] = t
        if t is None: continue
        picks += [r for r in V if r['yr'] == Y and conf(r) >= t]
    test = [r for r in V if r['yr'] in years and chosen.get(r['yr']) is not None]
    return dict(threshold_by_year=chosen, test_acc=round(sum(map(right, picks)) / max(1, len(picks)), 3), coverage=round(len(picks) / max(1, len(test)), 3), n=len(picks))
out = dict(prematch=dict(curve=curve(R), rule=rule(R, range(2020, 2027)), by_league={L: curve([r for r in R if r['L'] == L]) for L in sorted({r['L'] for r in R})}),
           after_g1_draft=dict(curve=curve(G), rule=rule(G + [r for r in R if r['yr'] < 2023], range(2024, 2027))))
(HERE / 'out_selective.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: dict(curve=v['curve'], rule=v['rule']) for k, v in out.items()}, indent=1))
