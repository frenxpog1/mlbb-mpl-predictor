"""Round 193: exact-score sheet. Pre-match chance of each final score from the favourite's view, by favourite band,
using the live tool's exact-score method at 0-0 (map chance q from the series chance; Bo3 Beta urn kappa 10,
Bo5/Bo7 independent maps). Backtest: rolling ensemble 2023-26 domestic series (out_rolling_predictions.csv):
predicted vs actual frequency per band, plus exact-score log loss vs independent maps."""
import collections, csv, json, math, sys
from pathlib import Path
from common import HERE, events
from live_states import map_p
sys.path.insert(0, str(HERE.parents[1] / 'picks'))
from live_model import exact_scores
ev = {e['sid']: e for e in events()}
BANDS = [(.50, .55), (.55, .60), (.60, .65), (.65, .70), (.70, .75), (.75, .80), (.80, .85), (.85, 1.01)]
def dist(pf, bo, urn=True):
    need = bo // 2 + 1; q = map_p(pf, bo)
    return exact_scores(q, q, 0, 0, need, 10 if (bo == 3 and urn) else None)
rows = collections.defaultdict(list); LL = collections.defaultdict(lambda: [0., 0., 0])
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]; bo = e['bo']
    if bo not in (3, 5, 7) or int(r['year']) < 2023 or e['s1'] == e['s2']: continue
    p = float(r['ensemble']); fav_a = p >= .5; pf = p if fav_a else 1 - p
    sc = (e['s1'], e['s2']) if fav_a else (e['s2'], e['s1'])
    band = next(i for i, (lo, hi) in enumerate(BANDS) if lo <= pf < hi)
    rows[(bo, band)].append((pf, sc))
    d1, d0 = dist(pf, bo), dist(pf, bo, urn=False)
    LL[bo][0] += -math.log(max(d1.get(sc, 1e-9), 1e-9)); LL[bo][1] += -math.log(max(d0.get(sc, 1e-9), 1e-9)); LL[bo][2] += 1
out = {'exact_LL': {bo: dict(n=v[2], method=round(v[0] / v[2], 4), independent=round(v[1] / v[2], 4)) for bo, v in LL.items()}, 'table': {}}
md = ['# Exact-score sheet (round 193, 2026-12-07)', '',
      'Pre-match chance of each final score, from the **favourite\'s** view, by the model\'s series chance for the favourite.',
      'Method = the live tool\'s `--exact` (Bo3: the map chance is uncertain and learned from maps played, so sweeps are',
      'more common than independent maps say; Bo5/Bo7: independent maps). "Actual" = what happened in 2023-26 domestic',
      'MPL series (ID/MY/PH/SG) with the rolling model, no hindsight. Small n bands are noisy.', '']
for bo in (3, 5, 7):
    need = bo // 2 + 1
    scores = [(need, j) for j in range(need)] + [(j, need) for j in range(need - 1, -1, -1)]
    md += [f'## Bo{bo}', '', '| Favourite chance | n | ' + ' | '.join(f'{a}-{b}' for a, b in scores) + ' |', '|' + '---|' * (len(scores) + 2)]
    for i, (lo, hi) in enumerate(BANDS):
        rs = rows.get((bo, i), []); mid = (lo + min(hi, .9)) / 2 if hi > 1 else (lo + hi) / 2
        pf = sum(x[0] for x in rs) / len(rs) if rs else mid; d = dist(pf, bo)
        act = collections.Counter(x[1] for x in rs)
        cells = [f'{100 * d.get(s, 0):.0f}%' + (f' ({100 * act[s] / len(rs):.0f}%)' if rs else '') for s in scores]
        lab = f'{int(lo * 100)}-{int(min(hi, 1) * 100)}%' if hi <= 1 else f'{int(lo * 100)}%+'
        md.append(f'| {lab} | {len(rs)} | ' + ' | '.join(cells) + ' |')
        out['table'][f'bo{bo}_{lab}'] = dict(n=len(rs), pred={f'{a}-{b}': round(d.get((a, b), 0), 3) for a, b in scores}, actual={f'{a}-{b}': round(act[(a, b)] / len(rs), 3) if rs else None for a, b in scores})
    md.append('')
md += ['Cells: predicted % (actual % in brackets). Exact-score log loss 2023-26: ' + ', '.join(f"Bo{bo} {v['method']} vs independent {v['independent']} (n {v['n']})" for bo, v in sorted(out['exact_LL'].items())) + '.', '',
       'How to use: for a specific match, run `python -I picks/live_model.py --pre <chance> --bo 3 --exact` for the exact numbers.']
txt = '\n'.join(md)
(HERE / 'out_exact_sheet.json').write_text(json.dumps(out, indent=1)); (HERE.parents[1] / 'notes/exact_score_sheet.md').write_text(txt); print(txt)
