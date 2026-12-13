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
out_rolling_predictions.csv, same PASS rule (first-5 = either team < 5 series this tournament).
Round 412 adds key s4: the pre-registered season-start stack (PREREGISTERED_S19.md S4, season_start_stack.py md5
3bd85855, column 's12+r384' vs plain ensemble), early series only (main) + all series, same PASS rule. Steps on a new
snapshot, from research/2026-12-05_why_teams_win/: (1) python3 -I rolling_eval.py; (2) python3 -I rolling_eval_transfer.py
/tmp/r88 && cp /tmp/r88/out_rolling_predictions.csv out_rolling_predictions_transfer_r88.csv (S1); (3) nothing for S2
(two_season.py is re-run inside season_start_stack.py); then this script. If the transfer csv lacks new sids, s4 says so.
Round 448 adds key a441_live (A441 as live map prior, late-series maps).
Round 468 adds EXPLORATORY key a441b (w .25, never a pass criterion).
Round 443 adds key a441: persistent prior anchor (PREREGISTERED_S19.md A441), late series vs S4 and vs ensemble.
Round 421 adds key s4_live: S4 as the prior of the simple live map model (live_stack.py, frozen b = 0.15 score coef):
map log loss on maps of early series (main) and all maps (secondary), S4 prior vs ensemble prior, same PASS rule
(>= 60 maps).
Round 476 (audit fix): every item uses tools/prospective_test.py: tournaments are the independent units (>= 5 needed,
else 'insufficient evidence'), cluster t-test AND tournament bootstrap (larger p), Holm across all confirmatory items
of the run, and results only read PASS / not passed with --checkpoint (dates in PREREGISTERED_S19.md "Evaluation
schedule"); otherwise 'interim'. a441b is exploratory and never passes."""
import sys, os, argparse, json, math, random, collections, csv
from pathlib import Path
RD = Path(__file__).resolve().parents[1] / 'research' / '2026-12-05_why_teams_win'
sys.path.insert(0, str(RD)); sys.path.insert(0, str(Path(__file__).resolve().parent))
import prospective_test as pt
ap = argparse.ArgumentParser(); ap.add_argument('--after', default='2026-12-07'); ap.add_argument('--pseudo-after')
ap.add_argument('--checkpoint', help='name of a scheduled checkpoint from PREREGISTERED_S19.md; without it results are interim')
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
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(r['new'], r['y']) - ll(r['old'], r['y']))
    out_ = pt.cluster_test(by, minimum)
    if V: out_.update(acc_old=round(sum((r['old'] > .5) == r['y'] for r in V) / len(V), 4), acc_new=round(sum((r['new'] > .5) == r['y'] for r in V) / len(V), 4))
    return out_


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
# Round 412: S4 season-start stack. Execute season_start_stack.py up to its scoring section (no re-tuning, no output).
src4 = (RD / 'season_start_stack.py').read_text(); src4 = src4[:src4.index('def boot(')]
g4 = {'__file__': str(RD / 'season_start_stack.py'), '__name__': 'watch_s4'}
os.chdir(RD)
try: exec(compile(src4, 'season_start_stack.py', 'exec'), g4)
finally: os.chdir(cwd)
day = {e['sid']: e['day'] for e in ev}
V4 = [dict(t=r['t'], y=r['y'], old=sg(r['ens']), new=sg(r['s12+r384']), early=r['early']) for s, r in g4['rows'].items() if day.get(s, '') >= AFTER]
miss = sum(1 for s in R if day.get(s, '') >= AFTER) - len(V4)
out['s4'] = dict(item='S4 season-start stack (transfer priors + two-season memory + R384), frozen', missing_in_transfer_or_two_season=miss,
                 early=verdict([r for r in V4 if r['early']], 30), all_series=verdict(V4, 60))
# Round 421: S4-live (frozen live_stack.py form, b = 0.15)
srm = (RD / 'residual_margin.py').read_text(); gm = {'__name__': 'rm', '__file__': str(RD / 'residual_margin.py')}
os.chdir(RD)
try: exec(srm[:srm.index('rows = []; last = {}')], gm)
finally: os.chdir(cwd)
inv = gm['inv']; ST4 = g4['rows']; ML = []
for e in ev:
    s = e['sid']
    if s not in ST4 or e['day'] < AFTER or e['s1'] == e['s2'] or not e['maps']: continue
    n = max(e['s1'], e['s2']); qe = inv(round(sg(ST4[s]['ens']), 4), n); qs = inv(round(sg(ST4[s]['s12+r384']), 4), n); sd = 0
    for w in e['maps']:
        if w not in (1, 2): break
        ML.append(dict(t=R[s]['tournament'], y=int(w == 1), old=sg(lg(qe) + .15 * sd), new=sg(lg(qs) + .15 * sd), early=ST4[s]['early'])); sd += 1 if w == 1 else -1
out['s4_live'] = dict(item='S4 stack as live map prior (frozen)', early_maps=verdict([r for r in ML if r['early']], 60), all_maps=verdict(ML, 120))
# Round 443: A441 persistent prior anchor (frozen persistent_anchor.py md5 98f5d8cf: w 0.1 once both teams have >= 10
# series in the tournament). Late series only; scored vs S4 and vs the plain ensemble.
spa = (RD / 'persistent_anchor.py').read_text().split('out = dict(')[0]
spa = spa.replace("V.append(dict(t=r['t'],", "V.append(dict(sid=s, ens=r['ens'], t=r['t'],")
g5 = {'__file__': str(RD / 'persistent_anchor.py'), '__name__': 'watch_a441'}
os.chdir(RD)
try: exec(compile(spa, 'persistent_anchor.py', 'exec'), g5)
finally: os.chdir(cwd)
VA = [r for r in g5['V'] if day.get(r['sid'], '') >= AFTER and r['n'] >= 10]
anc = lambda r: .9 * r['s4'] + .1 * r['pr']
out['a441'] = dict(item='A441 persistent prior anchor (w .1 from 10 series, frozen), late series',
                   vs_s4=verdict([dict(t=r['t'], y=r['y'], old=sg(r['s4']), new=sg(anc(r))) for r in VA], 40),
                   vs_ensemble=verdict([dict(t=r['t'], y=r['y'], old=sg(r['ens']), new=sg(anc(r))) for r in VA], 40))
# Round 448: A441-live (A441 anchored S4 as live map prior, frozen live_anchor.py form, b 0.15), late-series maps.
SA = {r['sid']: r for r in g5['V']}; MLA = []
for e in ev:
    s = e['sid']; r = SA.get(s)
    if r is None or e['day'] < AFTER or r['n'] < 10 or e['s1'] == e['s2'] or not e['maps']: continue
    n = max(e['s1'], e['s2']); qs = inv(round(sg(r['s4']), 4), n); qa = inv(round(sg(anc(r)), 4), n); sd = 0
    for w in e['maps']:
        if w not in (1, 2): break
        MLA.append(dict(t=r['t'], y=int(w == 1), old=sg(lg(qs) + .15 * sd), new=sg(lg(qa) + .15 * sd))); sd += 1 if w == 1 else -1
out['a441_live'] = dict(item='A441 as live map prior (frozen), late-series maps vs S4 prior', late_maps=verdict(MLA, 120))
# Round 468: EXPLORATORY key a441b (w .25). Chosen after seeing 2022-26 (R466: test years liked a larger weight), so it
# is never a pass criterion; reported only next to the frozen A441. Caveat R467: the anchor did not replicate on MDL.
anc_b = lambda r: .75 * r['s4'] + .25 * r['pr']
_vb = verdict([dict(t=r['t'], y=r['y'], old=sg(r['s4']), new=sg(anc_b(r))) for r in VA], 40)
_vb['exploratory'] = True
out['a441b'] = dict(item='EXPLORATORY a441b: anchor w .25 from 10 series, chosen after seeing 2022-26 (R466), never a pass criterion; '
                    'anchor did not replicate on MDL (R467)', vs_s4=_vb)
# Round 476: Holm across all confirmatory items of this run, then wording (interim unless --checkpoint).
def _items(o, path=()):
    if isinstance(o, dict):
        if 'status' in o: yield path, o
        else:
            for k_, v_ in o.items(): yield from _items(v_, path + (k_,))
_all = list(_items(out))
# Primary (pass-deciding) slices, one per pre-registered item; Holm runs over these. Secondary slices get their own
# Holm family and are reported for context only.
PRIMARY = {'first5', 'r384/first5', 's4/early', 's4_live/early_maps', 'a441/vs_s4', 'a441_live/late_maps'}
conf = {'/'.join(p_): r_ for p_, r_ in _all if '/'.join(p_) in PRIMARY}
sec = {'/'.join(p_): r_ for p_, r_ in _all if '/'.join(p_) not in PRIMARY and not (p_ and p_[0] == 'a441b')}
pt.holm(conf); pt.holm(sec)
for r_ in sec.values(): r_['secondary'] = True
for p_, r_ in _all:
    r_['result'] = pt.label(r_, checkpoint=a.checkpoint, pseudo=PSEUDO, exploratory=bool(r_.get('exploratory')) or (p_ and p_[0] == 'a441b'))
    if r_.get('secondary'): r_['result'] += ' [secondary slice, context only]'
out['_test'] = dict(rule='tools/prospective_test.py (>= 5 tournaments, cluster t + bootstrap, Holm over %d primary items; secondary slices separate, context only)' % len(conf),
                    checkpoint=a.checkpoint or 'none (interim)')
(RD / 'out_watch_first5.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
