"""Round 183 (Frenx-style): import coaches. rosters.csv staff rows (role contains 'coach' but not 'assistant'),
flag = nationality. Team-season coach status: 'import' if any head coach flag differs from the league country,
'local' if all known flags match, unknown if blank. Also 'ph_coach_abroad' = Filipino coach on a non-PH team.
Domestic: residual vs rolling ensemble (describe + term, rolling 2023-26). Internationals 2019-26: residual vs NL
engine series p for teams with a Filipino coach (non-PH teams) and import coaches generally. Earlier coach rounds
(R5 coach history/changes, R147 coach draft style) found nothing; this is the nationality angle."""
import collections, csv, json, math, itertools
from math import comb
import numpy as np
from common import HERE, events
from draft_features import SNAP
from rivalry import fit1, cmp
from intl_name_link import NL
CTRY = {'MPL PH': 'ph', 'MPL ID': 'id', 'MPL MY': 'my', 'MPL SG': 'sg', 'MPL MYSG': 'my', 'MPL KH': 'kh', 'MPL MM': 'mm'}
coach = collections.defaultdict(set)
for r in csv.DictReader(open(SNAP / 'rosters.csv', encoding='utf-8')):
    ro = r['role'].lower()
    if r['group'] == 'staff' and 'coach' in ro and 'assistant' not in ro and r['flag']:
        coach[(r['tournament'], r['team'].strip().lower())].add(r['flag'].lower())
EV = events()
def status(e, i):
    t, name = e['teams'][i].split('|', 1)
    fl = coach.get((e['tournament'], name.strip().lower()))
    if not fl: return None
    home = CTRY.get(e['homes'][i]) if e.get('homes') else None
    return dict(fl=fl, imp=(home is not None and any(f != home for f in fl)), ph_abroad=('ph' in fl and home != 'ph'))
ROLL = {r['sid']: (float(r['ensemble']), int(r['y']), int(r['year'])) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
def sp(q, bo):
    n = bo // 2 + 1; return sum(comb(n - 1 + k, k) * q ** n * (1 - q) ** k for k in range(n))
D = []; I = []; eng = NL(scope='pooled', k=32, regress=0.9, k_off=16)
for _, g in itertools.groupby(EV, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['s1'] == e['s2']: continue
        sa, sb = status(e, 0), status(e, 1)
        if e['sid'] in ROLL:
            p, y, yr = ROLL[e['sid']]; p = min(max(p, 1e-4), 1 - 1e-4)
            D.append(dict(sid=e['sid'], y=y, year=yr, p=p, o=math.log(p / (1 - p)), a=sa, b=sb))
        elif e['kind'] == 'international' and e['day'] >= '2019' and e['bo'] in (1, 3, 5, 7):
            q = min(max(eng.predict(e), 1e-4), 1 - 1e-4); p = sp(q, e['bo']) if e['bo'] > 1 else q
            I.append(dict(sid=e['sid'], y=int(e['s1'] > e['s2']), p=p, a=sa, b=sb))
    for e in g: eng.update(e)
def flag(x, key):
    fa = bool(x['a'] and x['a'][key]); fb = bool(x['b'] and x['b'][key]); return fa - fb
def desc(rows, key):
    rs = [x for x in rows if flag(x, key)]
    if not rs: return None
    a = np.array([(x['y'] if flag(x, key) > 0 else 1 - x['y'], x['p'] if flag(x, key) > 0 else 1 - x['p']) for x in rs]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), flagged_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
def roll(key, years):
    o = []
    for yr in years:
        b = fit1([x for x in D if x['year'] < yr], lambda x: flag(x, key))
        o += [(x, 1 / (1 + math.exp(-(x['o'] + b * flag(x, key))))) for x in D if x['year'] == yr]
    return o
team_seasons = collections.Counter()
for (t, n), fl in coach.items(): team_seasons['with_coach_flag'] += 1
out = {'coach_flagged_team_seasons': len(coach), 'domestic_series_with_both_known': sum(1 for x in D if x['a'] and x['b']),
       'domestic': {k: desc(D, k) for k in ('imp', 'ph_abroad')}, 'international': {k: desc(I, k) for k in ('imp', 'ph_abroad')},
       'rolling_2023_26': {k: cmp(roll(k, range(2023, 2027))) for k in ('imp', 'ph_abroad')}}
(HERE / 'out_import_coach.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
