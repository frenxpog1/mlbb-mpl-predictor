"""Round 326: score live-map WATCH items (found after the S19 freeze, see frenx_vs_model/S19_M8_watchlist.md) on maps
dated on/after --after, with coefficients fitted only on maps before that date (2021+). No refitting on new maps.
Run AFTER rolling_eval.py has been re-run on the new snapshot (score_preregistered.py steps 1-2), from v2/:
    python3 -I tools/watch_score.py --after 2026-12-07          -> research/.../out_watch_score.json
    python3 -I tools/watch_score.py --pseudo-after 2026-06-01   -> code-path check on OLD data, labelled NOT A TEST
Automated item: adjusted hero stats (R317-R320, variant B: credit 0.5 + y - p, ensemble map p where available,
in-layer logit Elo elsewhere) replacing raw form/counters in the adopted live map model.
Round 476 audit fix: tested with tools/prospective_test.py (tournament clusters, >= 5 tournaments and >= 60 maps, cluster
t + bootstrap, Holm, 'interim' unless --checkpoint). Unknown-order series are skipped.
Manual items (scripts already exist; rerun with a date split, see notes/M8_RUNBOOK.md): R171 slot counters
(slot_counters*.py), R173 champion hangover, R174 intl re-pick after loss, R165 lower bracket, R179 intl Bo1 blue side,
R241 underdog hero uncertainty, R145 intl k_off 8 (intl_alias_rerun.py)."""
import sys, os, argparse, json, math, random, collections
from pathlib import Path
RD = Path(__file__).resolve().parents[1] / 'research' / '2026-12-05_why_teams_win'
sys.path.insert(0, str(RD)); sys.path.insert(0, str(Path(__file__).resolve().parent))
import prospective_test as pt
ap = argparse.ArgumentParser(); ap.add_argument('--after', default='2026-12-07'); ap.add_argument('--pseudo-after'); ap.add_argument('--checkpoint')
a = ap.parse_args(); AFTER = a.pseudo_after or a.after; PSEUDO = bool(a.pseudo_after) or (a.pseudo_after or a.after) < pt.PROSPECTIVE_START  # R482: earlier windows are development data
sys.path.insert(0, str(RD.parents[1])); import mlbbpred as mp   # round 479: md5-pinned, no ad-hoc exec
g = mp.run_frozen('hero_adjusted_all.py', '\ndef roll_t', name='watch')   # builds X rows (live map states), no output
np, fit, ll, X = g['np'], g['fit'], g['ll'], g['X']
pt.validate_checkpoint(a.checkpoint, AFTER, PSEUDO, list(g['E'].values()))  # round 482
X = [dict(x, day=g['E'][x['sid']]['day'], t=g['E'][x['sid']]['tournament']) for x in X if x['year'] >= 2021 and g['E'][x['sid']].get('maps_known', True)]
tr = [x for x in X if x['day'] < AFTER]; te = [x for x in X if x['day'] >= AFTER]
out = dict(after=AFTER, label='PSEUDO - NOT A TEST (old data shaped the item)' if PSEUDO else 'confirmatory', n_train=len(tr), n_test=len(te), items={})
def score(Zb, Zv, name):
    P = []
    if len(te) < 60: out['items'][name] = dict(status='insufficient evidence', n=len(te)); return
    for Z in (Zb, Zv):
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P.append([1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x))))) for x in te])
    by = collections.defaultdict(list)
    for x, p0, p1 in zip(te, *P): by[x['t']].append(ll(p1, x['y']) - ll(p0, x['y']))
    out['items'][name] = pt.cluster_test(by, 60)
score(lambda x: x['z'], lambda x: x['z'][:3] + [x['pr'][2], x['pr'][3]] + x['z'][5:], 'R317-R320 adjusted hero stats (variant B, replace)')
out['manual_items'] = ['R171 slot counters', 'R173 champion hangover', 'R174 intl re-pick after loss', 'R165 lower bracket',
                       'R179 intl Bo1 blue side', 'R241 underdog hero uncertainty', 'R145 intl k_off 8']
conf = {k_: v for k_, v in out['items'].items() if 'status' in v}; pt.holm(conf)
for v in conf.values(): v['result'] = pt.label(v, checkpoint=a.checkpoint, pseudo=PSEUDO)
name = 'out_watch_score_PSEUDO_NOT_A_TEST.json' if PSEUDO else 'out_watch_score.json'
(RD / name).write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
