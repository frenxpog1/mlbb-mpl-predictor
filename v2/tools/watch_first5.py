"""Round 379: score the R364 WATCH item (stacked first-5 hints: two-season player start blend w=0.5 + duration-weighted
steps m=1.5 in a team's first n=6 maps of a tournament) on domestic MPL series dated on/after --after.
Frozen: w, m, n fixed from R364 (most chosen); k and regress per league chosen on the two calendar years before
--after (same grid and rule as first5_stack.py), for both the stacked Elo and plain Elo (w=1, m=0). Each Elo is paired
with EB-Kalman from out_rolling_predictions.csv (mean logit), so run rolling_eval.py on the new snapshot first.
Scored: the first-5 series slice (main), and all series (secondary). PASS = mean LL change < 0 with one-sided
tournament-bootstrap p < 0.05 and >= 30 first-5 series. From v2/:
    python3 -I tools/watch_first5.py --after 2026-12-07         -> research/.../out_watch_first5.json
    python3 -I tools/watch_first5.py --pseudo-after 2025-06-01  -> code-path check on OLD data, NOT A TEST
Round 385 adds a second item under key r384: R384 early residual feedback, c=0.1 frozen (no tuning), ensemble from
out_rolling_predictions.csv, same PASS rule (first-5 = either team < 5 series this tournament)."""
import sys, os, argparse, json, math, random, collections, csv
from pathlib import Path
RD = Path(__file__).resolve().parents[1] / 'research' / '2026-12-05_why_teams_win'
sys.path.insert(0, str(RD))
ap = argparse.ArgumentParser(); ap.add_argument('--after', default='2026-12-07'); ap.add_argument('--pseudo-after')
a = ap.parse_args(); AFTER = a.pseudo_after or a.after; PSEUDO = bool(a.pseudo_after)
src = (RD / 'first5_stack.py').read_text(); src = src[:src.index('ev = events()')]   # DUR + StackElo class only
g = {'__file__': str(RD / 'first5_stack.py'), '__name__': 'watch'}
cwd = os.getcwd(); os.chdir(RD)
try:
    exec(compile(src, 'first5_stack.py', 'exec'), g)
    from common import events, LEAGUES, ll
    import backtest as bt
    ev = events(); R = {r['sid']: r for r in csv.DictReader(open(RD / 'out_rolling_predictions.csv'))}
finally: os.chdir(cwd)
StackElo = g['StackElo']; sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
Y = int(AFTER[:4]); tune = (str(Y - 2), str(Y - 1)) if AFTER[5:] <= '06-30' else (str(Y - 1), str(Y))
tune_ok = lambda d: d[:4] in tune and d < AFTER
GRID = [(k, g_) for k in (16, 24, 32, 48) for g_ in (.5, .7, .9)]
rows = {}
for L in LEAGUES:
    want = lambda e, L=L: e['league'] == L
    best = {}
    for name, extra in (('stack', dict(w=.5, m=1.5, n=6)), ('plain', dict(w=1., m=0., n=6))):
        runs = {c: {r['sid']: r for r in bt.run(ev, StackElo(league=L, k=c[0], regress=c[1], **extra), want)} for c in GRID}
        sc = [(sum(ll(r['p'], r['y']) for r in rs.values() if tune_ok(r['day'])) / max(1, sum(tune_ok(r['day']) for r in rs.values())), c) for c, rs in runs.items()]
        best[name] = runs[min(sc)[1]]
    for sid, r in best['stack'].items():
        if r['day'] >= AFTER and sid in R:
            eb = lg(float(R[sid]['eb_kalman']))
            rows[sid] = dict(t=R[sid]['tournament'], y=r['y'], new=sg((lg(r['p']) + eb) / 2), old=sg((lg(best['plain'][sid]['p']) + eb) / 2))
cnt = collections.Counter(); F5 = set()
for e in ev:
    if min(cnt[(e['tournament'], e['teams'][0])], cnt[(e['tournament'], e['teams'][1])]) < 5: F5.add(e['sid'])
    for t in e['teams']: cnt[(e['tournament'], t)] += 1


def verdict(V, minimum):
    if len(V) < minimum: return dict(n=len(V), result='not enough data yet')
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r['new'], r['y']) - ll(r['old'], r['y']))
    T = list(by); rnd = random.Random(379); d = sum(map(sum, by.values())) / len(V)
    bs = [sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(4000))]
    p = sum(x >= 0 for x in bs) / len(bs)
    return dict(n=len(V), tournaments=len(T), dLL=round(d, 5), p_one_sided=round(p, 4),
                acc_old=round(sum((r['old'] > .5) == r['y'] for r in V) / len(V), 4), acc_new=round(sum((r['new'] > .5) == r['y'] for r in V) / len(V), 4),
                result='PASS' if d < 0 and p < .05 else 'fail')


V = list(rows.values())
# Round 385: second item, R384 early residual feedback (c frozen at 0.1, no tuning). Walk-forward over all events:
# residual of each team's previous series this tournament (ensemble), applied only when either team has < 5 series.
C384 = 0.1; last = {}; cnt2 = collections.Counter(); rows2 = {}
for e in ev:
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]
    early = min(cnt2[t0], cnt2[t1]) < 5; y = int(R[s]['y']); p = float(R[s]['ensemble'])
    if e['day'] >= AFTER:
        rows2[s] = dict(t=R[s]['tournament'], y=y, old=p, new=sg(lg(p) + (C384 * (last.get(t0, 0.) - last.get(t1, 0.)) if early else 0.)), early=early)
    last[t0] = y - p; last[t1] = -(y - p); cnt2[t0] += 1; cnt2[t1] += 1
V2 = list(rows2.values())
item384 = dict(item='R384 early residual feedback (c=0.1 frozen)', first5=verdict([r for r in V2 if r['early']], 30), all_series=verdict(V2, 60))
out = dict(item='R364 stacked first-5 hints', after=AFTER, tune_years=tune,
           label='PSEUDO - NOT A TEST (old data shaped the item)' if PSEUDO else 'confirmatory',
           first5=verdict([rows[s] for s in rows if s in F5], 30), all_series=verdict(V, 60), r384=item384)
(RD / 'out_watch_first5.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
