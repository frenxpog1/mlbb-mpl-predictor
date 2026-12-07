"""Round 53 (shrink 40/10 added round 73): refit the live draft model's frozen coefficients with core + extra hero statistics (2026-12-06).
Same features as picks/draft_model.json (const, logit pre-series map p, score diff, team1 blue, form, counter), fitted
on all 4-MPL maps; writes picks/draft_model.json (old core-only file kept as draft_model_core_only_2026-12-05.json)."""
import csv, json
import numpy as np
from common import HERE, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
core = load_maps(); allm = sorted(core + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g']))
fb, _ = walk(allm, shrink=(40, 10, 3))
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}; Z, Y = [], []
for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
    e = ev[r['sid']]
    if e['bo'] not in (3, 5, 7): continue
    mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
    for i, w in enumerate(e['maps']):
        k = (r['sid'], i + 1)
        if k in fb and sa < need and sb < need:
            Z.append([mp, sa - sb, side.get(k, 0)] + fb[k][:2]); Y.append(int(w == 1))
        sa += w == 1; sb += w != 1
b = fit(np.array(Z), np.array(Y))
m = dict(features=['const', 'logit_map_p_pre', 'score_diff', 'team1_blue', 'form', 'counter'], coefs=[round(float(v), 4) for v in b],
         hero_half=90, pair_half=365, shrink=[40, 10, 3], fitted_maps=len(Z), hero_stats='core + extra layer (mac_update_2026-12-06)', created='2026-12-06',
         evidence='README 92, 94, 99 (core+extra stats) and 120-121 (shrink 40/10 chosen 2021-22, 2023-26 -0.0011 LL, CI -0.0018..-0.0004)')
(HERE.parents[1] / 'picks/draft_model.json').write_text(json.dumps(m, indent=1)); print(m)
