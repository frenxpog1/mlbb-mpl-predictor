"""Round 170: second meta-review, rounds 123-169 (hand-coded from README entries 171-217). Families as round 122.
Outcome: adopted / candidate / null / worse / descriptive / infra / parked."""
import collections, json
from common import HERE
R = {123: ('draft', 'null'), 124: ('external', 'parked'), 125: ('external', 'parked'), 126: ('descriptive', 'descriptive'),
     127: ('live', 'adopted'), 128: ('infra', 'infra'), 129: ('people', 'null'), 130: ('results', 'null'), 131: ('context', 'null'),
     132: ('live', 'descriptive'), 133: ('draft', 'worse'), 134: ('draft', 'null'), 135: ('draft', 'null'), 136: ('draft', 'null'),
     137: ('draft', 'null'), 138: ('draft', 'null'), 139: ('descriptive', 'descriptive'), 140: ('context', 'null'), 141: ('infra', 'infra'),
     142: ('draft', 'null'), 143: ('descriptive', 'descriptive'), 144: ('descriptive', 'descriptive'), 145: ('results', 'candidate'),
     146: ('draft', 'null'), 147: ('people', 'null'), 148: ('results', 'null'), 149: ('draft', 'null'), 150: ('descriptive', 'descriptive'),
     151: ('descriptive', 'descriptive'), 152: ('descriptive', 'descriptive'), 153: ('descriptive', 'descriptive'), 154: ('people', 'candidate'),
     155: ('descriptive', 'descriptive'), 156: ('descriptive', 'descriptive'), 157: ('results', 'null'), 158: ('external', 'parked'),
     159: ('draft', 'worse'), 160: ('draft', 'null'), 161: ('descriptive', 'descriptive'), 162: ('context', 'null'), 163: ('context', 'null'),
     164: ('draft', 'null'), 165: ('context', 'null'), 166: ('draft', 'null'), 167: ('descriptive', 'descriptive'), 168: ('results', 'null'),
     169: ('results', 'null')}
fam = collections.defaultdict(collections.Counter)
for f, o in R.values(): fam[f][o] += 1
tests = [o for f, o in R.values() if o in ('adopted', 'candidate', 'null', 'worse')]
out = {'rounds': len(R), 'by_family': {k: dict(v) for k, v in fam.items()}, 'tests': len(tests),
       'adopted': tests.count('adopted'), 'candidates': tests.count('candidate'),
       'yield_since_r122': round(tests.count('adopted') / len(tests), 3),
       'combined_with_r122_table': 'rounds 1-122: adopted 11 / 122 tests; 123-169: 1 adopted (live tool exact scores) / 29 tests',
       'open_candidates': ['R59 intl sd75 noise', 'R100 newcomer discount', 'R106 champion share', 'R109 team1 intercept',
                           'R114 familiarity', 'R116 experienced-core index', 'R145 k_off 8 intl', 'R154 MPL ID player Elo'],
       'holm_bh_view': 'none of the open candidates survives BH at q .10 across ~180 tests; all wait for S19/M8 prospective scoring (PREREGISTERED_S19.md, no refit)',
       'lessons': ['draft family: 16 tests since R123, 0 gains - current form+counter terms saturate the draft (R143: oracles add 0.005)',
                   'context/schedule/psychology hypotheses: 0/9 - results already priced in',
                   'descriptive work gave the most usable outputs (S19 accuracy bands, decision thresholds, leakage audit)',
                   'remaining real headroom: new information (lineups per map, pick order, S19/M8 prospective data)']}
(HERE / 'out_meta_review2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
