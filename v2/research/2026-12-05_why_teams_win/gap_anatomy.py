"""Round 213: anatomy of the model-vs-hindsight gap (PH/MY/SG headroom; ID for contrast), domestic 2023-26.
Hindsight oracle as ceiling_ci.py (BT on all other maps of the tournament, leave-one-series-out). Per series:
accuracy difference (hindsight correct - model correct; primary, as ceilings are accuracy) and LL difference (secondary:
the unregularised leave-one-out BT gives extreme probabilities in small tournaments, so its LL is unreliable, esp. SG). Each series is charged to both team-seasons (half each).
Cuts: team's series index in the tournament (1-5, 6-10, 11+); new team (key absent from the league's previous
tournament); final strength tier (hindsight theta tercile); 'misjudged' teams (|mean hindsight p - mean model p| top
quartile); concentration of the total gap over team-seasons (top-10% share, Gini) by accuracy gap.
'Misjudged' is defined with hindsight, so it is descriptive only (where the misses sit), not a usable feature."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events
import backtest as bt
from hindsight import bt_fit
ev = events(); ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
ll = lambda p, y: -math.log(p if y else 1 - p)
out = {}
for lg in LEAGUES:
    by_t = collections.OrderedDict()
    for e in ev:
        if e['league'] == lg and e['kind'] == 'domestic': by_t.setdefault(e['tournament'], []).append(e)
    tl = list(by_t); rows = []; ts_stats = collections.defaultdict(lambda: dict(gap=0., n=0, ph=[], pm=[]))
    for ti, t in enumerate(tl):
        ss = by_t[t]
        if ss[0]['day'][:4] < '2023': continue
        prev = {x.split('|')[-1] for e in by_t[tl[ti - 1]] for x in e['teams']} if ti else set()
        teams = sorted({x for e in ss for x in e['teams']})
        full = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss for w in o['maps']], teams)
        order = sorted(teams, key=lambda x: full[x]); tier = {x: min(2, 3 * i // len(order)) for i, x in enumerate(order)}
        idx = collections.Counter()
        for e in ss:
            a, b = e['teams']; idx[a] += 1; idx[b] += 1
            if e['s1'] == e['s2'] or e['sid'] not in ens: continue
            th = bt_fit([(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']], teams)
            q = min(max(bt.series_p(1 / (1 + math.exp(-(th[a] - th[b]))), e['bo']), 1e-4), 1 - 1e-4)
            p = min(max(ens[e['sid']], 1e-4), 1 - 1e-4); y = e['s1'] > e['s2']
            g = ll(p, y) - ll(q, y); ga = int((q > .5) == y) - int((p > .5) == y)
            for x, ix, ph, pm in ((a, idx[a], q, p), (b, idx[b], 1 - q, 1 - p)):
                k = (t, x); st = ts_stats[k]; st['gap'] += ga / 2; st['gll'] = st.get('gll', 0) + g / 2; st['n'] += 1; st['ph'].append(ph); st['pm'].append(pm)
                rows.append(dict(ts=k, g=g / 2, ga=ga / 2, ix='1-5' if ix <= 5 else '6-10' if ix <= 10 else '11+',
                                 new=x.split('|')[-1] not in prev, tier=['bottom', 'middle', 'top'][tier[x]]))
    mis = {k: abs(np.mean(v['ph']) - np.mean(v['pm'])) for k, v in ts_stats.items()}
    cut = np.quantile(list(mis.values()), .75)
    for r in rows: r['mis'] = mis[r['ts']] >= cut
    tot = sum(r['ga'] for r in rows)
    def summ(f):
        sel = [r for r in rows if f(r)]
        return dict(n_team_series=len(sel), gap_ll_per=round(sum(r['g'] for r in sel) / max(1, len(sel)) * 2, 4),
                    acc_gap_pts=round(100 * sum(r['ga'] for r in sel) / max(1, len(sel)) * 2, 1), share_of_acc_gap=round(sum(r['ga'] for r in sel) / tot, 3))
    gaps = np.sort(np.array([v['gap'] for v in ts_stats.values()]))[::-1]
    pos = np.clip(gaps, 0, None); top10 = pos[:max(1, len(pos) // 10)].sum() / pos.sum()
    srt = np.sort(pos); n = len(srt); gini = (2 * np.arange(1, n + 1) - n - 1).dot(srt) / (n * srt.sum())
    out[lg] = dict(team_seasons=len(ts_stats), total_acc_gap_series=round(tot, 1), n_series=len(rows) // 2,
                   by_index={k: summ(lambda r, k=k: r['ix'] == k) for k in ['1-5', '6-10', '11+']},
                   new_team=summ(lambda r: r['new']), returning_team=summ(lambda r: not r['new']),
                   by_tier={k: summ(lambda r, k=k: r['tier'] == k) for k in ['top', 'middle', 'bottom']},
                   misjudged_top_quartile=summ(lambda r: r['mis']), others=summ(lambda r: not r['mis']),
                   top10pct_share_of_positive_gap=round(float(top10), 3), gini_positive_gap=round(float(gini), 3),
                   worst_team_seasons=[dict(tournament=k[0], team=k[1], gap=round(v['gap'], 2), mean_hind=round(float(np.mean(v['ph'])), 2), mean_model=round(float(np.mean(v['pm'])), 2))
                                       for k, v in sorted(ts_stats.items(), key=lambda kv: -kv[1]['gap'])[:6]])
(HERE / 'out_gap_anatomy.json').write_text(json.dumps(out, indent=1))
for lg, o in out.items():
    print(lg, o['team_seasons'], 'tot', o['total_acc_gap_series'], 'top10%', o['top10pct_share_of_positive_gap'], 'gini', o['gini_positive_gap'])
    for k in ['by_index', 'by_tier']:
        print('  ', k, {kk: (v['gap_ll_per'], v['acc_gap_pts'], v['share_of_acc_gap']) for kk, v in o[k].items()})
    for k in ['new_team', 'returning_team', 'misjudged_top_quartile', 'others']:
        print('  ', k, o[k])
    print('   worst', [(w['team'], w['tournament'][-12:], w['gap'], w['mean_hind'], w['mean_model']) for w in o['worst_team_seasons'][:4]])
