"""Round 152: what are the model's picks worth? No odds archive exists, so 'value' is measured three ways on 2023-26
out-of-sample series (out_rolling_predictions.csv): (1) accuracy/coverage when picking only when the favourite chance is
at least t; (2) Kelly log-growth per series betting the ensemble against a fair 'market' priced by a simpler model
(own-league Elo alone, and a coin flip), stake capped at 25% of bankroll; (3) after game 1 of Bo3/Bo5/Bo7: model
(pre-series map chance updated by the score, independent maps) vs the 'game-1 winner' rule on the confident subset."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events
from live_states import map_p
E = {e['sid']: e for e in events()}
R = [r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv')) if r['year'] >= '2023']
out = {'n_series': len(R)}
cov = {}
for t in (.5, .55, .6, .65, .7, .75, .8):
    s = [r for r in R if max(float(r['ensemble']), 1 - float(r['ensemble'])) >= t]
    cov[f'{int(t*100)}%+'] = dict(share=round(100 * len(s) / len(R), 1), n=len(s), acc=round(100 * np.mean([(float(r['ensemble']) > .5) == (r['y'] == '1') for r in s]), 1))
out['coverage_curve'] = cov
def kelly(p, q, y, cap=.25):
    # bet on A if p>q at decimal odds 1/q, on B if p<q at odds 1/(1-q)
    if abs(p - q) < 1e-9: return 0.
    if p > q: f = min(cap, (p - q) / (1 - q)); return math.log(1 + f * ((1 / q - 1) if y else -1))
    f = min(cap, (q - p) / q); return math.log(1 + f * ((1 / (1 - q) - 1) if not y else -1))
g = collections.defaultdict(list)
for r in R:
    p, y = float(r['ensemble']), r['y'] == '1'
    g['vs_elo_market'].append((r['tournament'], kelly(p, float(r['elo']), y)))
    g['vs_coinflip_market'].append((r['tournament'], kelly(p, .5, y)))
    g['elo_vs_ensemble_market (reverse)'].append((r['tournament'], kelly(float(r['elo']), p, y)))
def summ(v):
    by = collections.defaultdict(float); [by.__setitem__(t, by[t] + x) for t, x in v]; T = list(by); rng = random.Random(152)
    bs = sorted(sum(by[t] for t in (rng.choice(T) for _ in T)) / len(v) for _ in range(2000))
    return dict(mean_log_growth=round(sum(x for _, x in v) / len(v), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                growth_per_100_series_pct=round(100 * (math.exp(100 * sum(x for _, x in v) / len(v)) - 1), 1))
out['kelly'] = {k: summ(v) for k, v in g.items()}
rows = []
for r in R:
    e = E[r['sid']]
    if e['bo'] not in (3, 5, 7) or not e['maps']: continue
    q = map_p(float(r['ensemble']), e['bo']); need = e['bo'] // 2 + 1; w1 = e['maps'][0] == 1
    sa, sb = (1, 0) if w1 else (0, 1)
    def P(a, b):
        if a == need: return 1.
        if b == need: return 0.
        return q * P(a + 1, b) + (1 - q) * P(a, b + 1)
    p = P(sa, sb); rows.append(dict(p=p, y=r['y'] == '1', g1=w1, bo=e['bo']))
def acc(s, f): return round(100 * np.mean([f(x) == x['y'] for x in s]), 1) if s else None
after = {}
for t in (.5, .65, .75, .85):
    s = [x for x in rows if max(x['p'], 1 - x['p']) >= t]
    after[f'{int(t*100)}%+'] = dict(share=round(100 * len(s) / len(rows), 1), model=acc(s, lambda x: x['p'] > .5), g1_winner=acc(s, lambda x: x['g1']),
                                    disagree=sum((x['p'] > .5) != x['g1'] for x in s))
out['after_game1'] = after
d = [x for x in rows if (x['p'] > .5) != x['g1']]
out['after_game1_when_model_backs_g1_loser'] = dict(n=len(d), model_right=round(100 * np.mean([(x['p'] > .5) == x['y'] for x in d]), 1) if d else None)
(HERE / 'out_decision_value.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
