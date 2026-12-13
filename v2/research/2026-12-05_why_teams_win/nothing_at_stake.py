"""Round 465 (Frenx's idea, 2026-12-13): do teams with nothing at stake play differently? MPL PH/ID/MY regular seasons
2019-26 (round-150 rules; SG skipped for group formats). Before each regular-season series, each team is tagged from the
results so far and the remaining schedule (series wins only, ties ignored, so the tags are approximate):
eliminated = even winning all its remaining series cannot reach the current wins of the team now in the last playoff
place; clinched = fewer than nq other teams can still reach its current wins. 'Dead' = eliminated or clinched.
Test: in series where exactly one team is dead, does the dead team do worse than the pre-match model (rolling ensemble
of out_rolling_predictions.csv) says? Mean residual (actual - predicted win chance, from the dead team's side), log-loss
check of a fitted shift (one logit coefficient, cross-validated by year), tournament bootstrap. Also eliminated vs
clinched separately, and dead-vs-dead series."""
import collections, csv, json, math, random
from common import HERE, events, ll
ev = events(); R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))
code = lambda e: e['sid'].split('-')[1]
seasons = collections.defaultdict(list)
for e in ev:
    if e['kind'] == 'domestic' and e['league'] in ('MPL PH', 'MPL ID', 'MPL MY') and e['maps']: seasons[e['tournament']].append(e)
rows = []; skipped = 0
for tour, E in seasons.items():
    reg = [e for e in E if not code(e).endswith('PL')]; po = [e for e in E if code(e).endswith('PL')]
    if not po or len(reg) < 20: continue
    teams = {t for e in reg for t in e['teams']}; qual = {t for e in po for t in e['teams']}
    if not qual <= teams: skipped += 1; continue
    nq = len(qual); W = collections.Counter(); left = collections.Counter(t for e in reg for t in e['teams'])
    for e in reg:
        a, b = e['teams']
        if e['sid'] in R:
            cur = sorted(teams, key=lambda t: -W[t]); line = W[cur[nq - 1]]
            tagd = {}
            for t in (a, b):
                elim = W[t] + left[t] < line
                reach = sum(1 for u in teams if u != t and W[u] + left[u] >= W[t])
                clin = reach < nq
                tagd[t] = 'elim' if elim else 'clin' if clin else 'live'
            p = float(R[e['sid']]['ensemble']); y = int(e['s1'] > e['s2'])
            rows.append(dict(t=tour, yr=R[e['sid']]['year'], p=p, y=y, ta=tagd[a], tb=tagd[b], lg=e['league']))
        w = e['s1'] > e['s2']; W[a if w else b] += 1; left[a] -= 1; left[b] -= 1
def side(r):  # orient to the dead team when exactly one is dead
    da, db = r['ta'] != 'live', r['tb'] != 'live'
    if da == db: return None
    return (r['p'], r['y'], r['ta']) if da else (1 - r['p'], 1 - r['y'], r['tb'])
def boot(S, seed=465):
    by = collections.defaultdict(list)
    for t, x in S: by[t].append(x)
    ts = list(by); n = len(S); m = sum(x for _, x in S) / n; rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(ts) for _ in ts] for _ in range(2000)))
    return dict(n=n, mean_resid=round(m, 4), ci=[round(bs[50], 4), round(bs[1949], 4)])
one = [(r['t'], side(r), r) for r in rows if side(r)]
out = dict(n_series_tagged=len(rows), seasons_skipped=skipped,
           tag_counts=dict(collections.Counter(r['ta'] for r in rows) + collections.Counter(r['tb'] for r in rows)))
out['one_dead'] = boot([(t, s[1] - s[0]) for t, s, _ in one])
out['eliminated_vs_live'] = boot([(t, s[1] - s[0]) for t, s, _ in one if s[2] == 'elim'])
out['clinched_vs_live'] = boot([(t, s[1] - s[0]) for t, s, _ in one if s[2] == 'clin'])
out['one_dead_acc'] = dict(model=round(sum((s[0] > .5) == s[1] for _, s, _ in one) / max(1, len(one)), 4))
# cross-validated logit shift by year: fit c on other years, apply to held-out year
yrs = sorted({r['yr'] for _, _, r in one}); dl = []
for y in yrs:
    tr = [s for _, s, r in one if r['yr'] != y]; te = [s for _, s, r in one if r['yr'] == y]
    c = min((x / 20 for x in range(-20, 21)), key=lambda c: sum(ll(sg(lg(p) + c), yy) for p, yy, _ in tr))
    dl += [ll(sg(lg(p) + c), yy) - ll(p, yy) for p, yy, _ in te]
out['cv_shift_dll'] = round(sum(dl) / max(1, len(dl)), 5)
out['full_sample_shift'] = min((x / 20 for x in range(-20, 21)), key=lambda c: sum(ll(sg(lg(p) + c), yy) for _, (p, yy, _), _r in one))
both = [r for r in rows if r['ta'] != 'live' and r['tb'] != 'live']
out['both_dead'] = dict(n=len(both), model_acc=round(sum((r['p'] > .5) == r['y'] for r in both) / max(1, len(both)), 4),
                        mean_abs_resid=round(sum(abs(r['y'] - r['p']) for r in both) / max(1, len(both)), 4))
live = [r for r in rows if r['ta'] == 'live' and r['tb'] == 'live']
out['both_live'] = dict(n=len(live), model_acc=round(sum((r['p'] > .5) == r['y'] for r in live) / max(1, len(live)), 4),
                        mean_abs_resid=round(sum(abs(r['y'] - r['p']) for r in live) / max(1, len(live)), 4))
(HERE / 'out_nothing_at_stake.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
