"""Round 210 (D2): power table for the frozen S19/M8 tests and watch items.

For each item: observed effect d and its 95% CI on n_orig units (from the README round that found it), per-unit sd
backed out of the CI width (sd = (hi-lo)/3.92*sqrt(n)), units needed for one-sided p<.05 at 80% power
n = ((1.645+0.842)*sd/|d|)^2, and the same at half the effect (winner's curse: effects found by search are usually
overstated). Compared with expected new units from S19 (4 MPL regular seasons + playoffs) and M8.
Rate items (proportions) use sd from z: se = |d|/|z|.
No data is read; inputs are copied from README entries (numbers cited per row).
"""
import json, math
ZA, ZB = 1.645, 0.842
# expected new units (estimates): S19 ~290 domestic series (PH 64+ID 80+MY 64+SG ~40 regular + ~40 playoff),
# ~250 Bo3+ series, ~700 maps, ~450 maps after map 1; M8 ~60 series (M7: 61/137), ~140 maps, ~80 later maps, ~30 Bo1.
NEW = {'dom_series': 290, 'dom_reg_series': 250, 'bo3plus_series': 300, 'live_maps_after_g1': 530,
       'dom_maps_2023plus': 700, 'intl_series': 60, 'intl_maps': 140, 'intl_bo1_maps': 30,
       'hot_underdog_cases': 17, 'intl_champ_early_series': 10, 'lower_vs_unbeaten': 8}
ITEMS = [  # name, kind, d, lo, hi or z, n_orig, unit, source
 ('F1 experienced-core index', 'll', -0.0030, -0.0063, 0.0004, 1347, 'dom_series', 'R116'),
 ('F2 stomp term (live maps)', 'll', -0.0020, -0.0032, -0.0006, 3000, 'live_maps_after_g1', 'R102 (n approx)'),
 ('F3 team1 intercept', 'll', -0.0013, -0.0028, 0.0002, 2339, 'dom_reg_series', 'R109'),
 ('F4 newcomer discount', 'll', -0.0003, -0.0011, 0.0004, 2339, 'dom_series', 'R100'),
 ('F5 hot underdog (+8 pts)', 'rate', 0.08, None, 1.9, 140, 'hot_underdog_cases', 'R110'),
 ('F6 beta exact scores', 'll', -0.0041, -0.0094, 0.0010, 2052, 'bo3plus_series', 'R111'),
 ('F7a intl sd75', 'll', -0.0046, -0.0129, 0.0039, 394, 'intl_series', 'R59'),
 ('F7b intl KE32/16+sd75', 'll', -0.0078, -0.024, 0.007, 394, 'intl_series', 'R85'),
 ('W slot counters', 'll', -0.0005, -0.0010, -0.0001, 3500, 'dom_maps_2023plus', 'R171 (n approx)'),
 ('W intl champ early dip (-16 pts)', 'rate', 0.16, None, 2.4, 47, 'intl_champ_early_series', 'R173'),
 ('W intl re-pick after loss', 'll', -0.0016, -0.0030, 0.0000, 900, 'intl_maps', 'R174 (n approx)'),
 ('W lower bracket (+2.9 pts)', 'rate', 0.029, None, 0.4, 36, 'lower_vs_unbeaten', 'R165'),
 ('W intl Bo1 blue (+3.1 pts)', 'rate', 0.031, None, None, 93, 'intl_bo1_maps', 'R179 (sd .5)'),
]
out = []
for name, kind, d, lo, hi, n0, unit, src in ITEMS:
    if kind == 'll':
        sd = (hi - lo) / 3.92 * math.sqrt(n0)
    else:
        sd = (abs(d) / hi * math.sqrt(n0)) if hi else 0.5
    need = ((ZA + ZB) * sd / abs(d)) ** 2
    new = NEW[unit]
    # power the new data gives at the observed effect
    pw = 1 - 0.5 * (1 + math.erf((ZA - abs(d) * math.sqrt(new) / sd) / math.sqrt(2)))
    out.append(dict(item=name, source=src, effect=d, per_unit_sd=round(sd, 4), unit=unit,
                    n_needed=int(round(need)), n_needed_half_effect=int(round(4 * need)),
                    expected_new=new, power_on_new=round(pw, 2),
                    seasons_like_s19_m8=round(need / new, 1)))
for r in out:
    print(f"{r['item']:34s} need {r['n_needed']:6d} (half-effect {r['n_needed_half_effect']:6d}) {r['unit']:22s} new ~{r['expected_new']:4d}  power {r['power_on_new']:.2f}  x{r['seasons_like_s19_m8']}")
json.dump(dict(assumptions=NEW, items=out), open('out_power_table.json', 'w'), indent=1)
