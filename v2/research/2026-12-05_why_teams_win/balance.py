"""Round 167: competitive balance and predictability. Per domestic league-season (tournament) in the rolling
predictions: model accuracy and log loss; Noll-Scully ratio = SD of teams' series win% / ideal coin-flip SD
(0.5/sqrt(mean series per team)); and the model's own expected accuracy (mean max(p, 1-p)). Questions: does last
season's balance (known before the season) predict next season's accuracy? Is PH more predictable because it is
less balanced? Expected accuracy band for S19 per league from the S18 Noll-Scully ratio (leave-one-season-out
regression, residual SD as the band; plus the binomial noise of ~60-80 series)."""
import collections, csv, json, math
import numpy as np
from common import HERE, events
ev = {e['sid']: e for e in events()}
T = collections.defaultdict(list)
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    T[(r['league'], r['tournament'])].append((float(r['ensemble']), int(r['y']), ev[r['sid']]['teams'], ev[r['sid']]['day']))
rows = []
for (lg, t), L in T.items():
    if len(L) < 20: continue
    wins = collections.Counter(); games = collections.Counter()
    for p, y, (a, b), d in L:
        games[a] += 1; games[b] += 1; wins[a if y == 1 else b] += 1
    wp = np.array([wins[k] / games[k] for k in games]); ng = np.mean(list(games.values()))
    ns = float(wp.std() / (0.5 / math.sqrt(ng)))
    acc = float(np.mean([(p >= .5) == (y == 1) for p, y, _, _ in L]))
    llv = float(np.mean([-math.log(p if y else 1 - p) for p, y, _, _ in L]))
    exp_acc = float(np.mean([max(p, 1 - p) for p, *_ in L]))
    rows.append(dict(league=lg, tournament=t, start=min(d for *_, d in L), n=len(L), ns=round(ns, 3), acc=round(acc, 3), ll=round(llv, 4), exp_acc=round(exp_acc, 3)))
rows.sort(key=lambda r: (r['league'], r['start']))
prev = {}
for r in rows:
    r['ns_prev'] = prev.get(r['league']); prev[r['league']] = r['ns']
A = np.array([[r['ns'], r['acc'], r['exp_acc']] for r in rows])
out = {'n_seasons': len(rows), 'corr_ns_acc_same_season': round(float(np.corrcoef(A[:, 0], A[:, 1])[0, 1]), 3),
       'corr_expacc_acc': round(float(np.corrcoef(A[:, 2], A[:, 1])[0, 1]), 3)}
P = [r for r in rows if r['ns_prev'] is not None]
x = np.array([r['ns_prev'] for r in P]); y = np.array([r['acc'] for r in P])
out['corr_prev_ns_next_acc'] = round(float(np.corrcoef(x, y)[0, 1]), 3); out['n_pairs'] = len(P)
# leave-one-out prediction error: prev-NS regression vs constant mean
e1 = []; e0 = []
for i in range(len(P)):
    m = np.ones(len(P), bool); m[i] = False; b = np.polyfit(x[m], y[m], 1)
    e1.append(y[i] - np.polyval(b, x[i])); e0.append(y[i] - y[m].mean())
out['loo_rmse_prev_ns'] = round(float(np.sqrt(np.mean(np.square(e1)))), 4); out['loo_rmse_mean_only'] = round(float(np.sqrt(np.mean(np.square(e0)))), 4)
# league means and balance
out['by_league'] = {lg: dict(seasons=sum(r['league'] == lg for r in rows), mean_acc=round(float(np.mean([r['acc'] for r in rows if r['league'] == lg])), 3),
                             mean_ns=round(float(np.mean([r['ns'] for r in rows if r['league'] == lg])), 3),
                             mean_exp_acc=round(float(np.mean([r['exp_acc'] for r in rows if r['league'] == lg])), 3)) for lg in sorted({r['league'] for r in rows})}
# PH effect controlling for same-season NS
X = np.array([[1, r['ns'], r['league'] == 'MPL PH'] for r in rows], float); Y = np.array([r['acc'] for r in rows])
b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b; s2 = res @ res / (len(Y) - 3); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
out['acc_on_ns_and_PH'] = dict(coef_ns=round(float(b[1]), 3), se_ns=round(float(se[1]), 3), coef_PH=round(float(b[2]), 3), se_PH=round(float(se[2]), 3))
X0 = np.array([[1, r['league'] == 'MPL PH'] for r in rows], float); b0, *_ = np.linalg.lstsq(X0, Y, rcond=None)
out['PH_gap_raw'] = round(float(b0[1]), 3)
# S19 band from the latest season's NS per league
bfull = np.polyfit(x, y, 1); rs = float(np.std(y - np.polyval(bfull, x), ddof=2))
last = {}
for r in rows: last[r['league']] = r
out['next_season_band'] = {lg: dict(last_tournament=r['tournament'], last_ns=r['ns'], last_acc=r['acc'],
    expected_acc=round(float(np.polyval(bfull, r['ns'])), 3), band_68=[round(float(np.polyval(bfull, r['ns']) - rs), 3), round(float(np.polyval(bfull, r['ns']) + rs), 3)])
    for lg, r in last.items()}
out['seasons'] = rows
(HERE / 'out_balance.json').write_text(json.dumps(out, indent=1, default=str))
print(json.dumps({k: v for k, v in out.items() if k != 'seasons'}, indent=1))
