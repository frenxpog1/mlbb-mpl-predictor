"""R354: where does the live map model's error sit? Model = adopted live map model z=[map prior, score diff, side, form,
counter, stomp] walk-forward 2023-26 (meta_speed_stomp.py head, roll()). Oracle = same model but the map prior replaced by
the leave-one-series-out hindsight Bradley-Terry map probability of the same tournament (hindsight.bt_fit, as
gap_decomposition.py); coefficients refit with the same roll(). Gap per map = LL(model) - LL(oracle). Shares by map
number, score state, phase, draft-known, league; plus an oracle without draft terms. Out: out_live_gap.json."""
import collections, csv, json, math
src = open('meta_speed_stomp.py').read(); exec(src[:src.index('\nbase, b0 = roll(')])
from hindsight import bt_fit
by_t = collections.defaultdict(list)
for e in ev: by_t[e['tournament']].append(e)
Q = {}
for sid in {x['sid'] for x in X}:
    e = E[sid]; ss = by_t[e['tournament']]; teams = sorted({t for o in ss for t in o['teams']})
    th = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']], teams)
    Q[sid] = min(max(1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]]))), 1e-3), 1 - 1e-3)
for x in X: x['oz'] = [lg(Q[x['sid']])] + x['z'][1:]
phase = {r['sid']: r['phase'] for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
cnt = collections.Counter()
for x in X: cnt[x['sid']] += 1; x['mapno'] = cnt[x['sid']]
M, _ = roll(lambda x: x['z'], X); O, _ = roll(lambda x: x['oz'], X); O2, _ = roll(lambda x: x['oz'][:3] + [x['oz'][5]], X); M2, _ = roll(lambda x: x['z'][:3] + [x['z'][5]], X)
rows = []
for (x, pm), (_, po), (_, po2), (_, pm2) in zip(M, O, O2, M2):
    s = x['z'][1]
    rows.append(dict(g=ll(pm, x['y']) - ll(po, x['y']), g_nodraft=ll(pm2, x['y']) - ll(po2, x['y']), draft_gain_model=ll(pm, x['y']) - ll(pm2, x['y']), draft_gain_oracle=ll(po, x['y']) - ll(po2, x['y']),
                     mapno=str(min(x['mapno'], 3)) + ('+' if x['mapno'] >= 3 else ''), state='level' if s == 0 else 'ahead' if s > 0 else 'behind',
                     phase=phase.get(x['sid'], '?'), draft='known' if (x['z'][3] or x['z'][4]) else 'none', league=E[x['sid']]['league'], m=ll(pm, x['y']), o=ll(po, x['y'])))
tot = sum(r['g'] for r in rows); n = len(rows)
def cut(k):
    g = collections.defaultdict(list)
    for r in rows: g[r[k]].append(r)
    return {key: dict(n=len(v), model_ll=round(sum(r['m'] for r in v) / len(v), 4), oracle_ll=round(sum(r['o'] for r in v) / len(v), 4), gap=round(sum(r['g'] for r in v) / len(v), 4), share=round(sum(r['g'] for r in v) / tot, 3)) for key, v in sorted(g.items())}
out = dict(n_maps=n, model_ll=round(sum(r['m'] for r in rows) / n, 4), oracle_ll=round(sum(r['o'] for r in rows) / n, 4), gap=round(tot / n, 4),
           gap_without_draft_terms=round(sum(r['g_nodraft'] for r in rows) / n, 4),
           draft_gain_model=round(sum(r['draft_gain_model'] for r in rows) / n, 4), draft_gain_oracle=round(sum(r['draft_gain_oracle'] for r in rows) / n, 4),
           by_mapno=cut('mapno'), by_state=cut('state'), by_phase=cut('phase'), by_draft=cut('draft'), by_league=cut('league'),
           note='oracle prior uses other series of the same tournament incl. future ones: a ceiling for strength knowledge, not a model')
(HERE / 'out_live_gap.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
