"""Round 182 (Frenx-style): grand-final pedigree. Final = last decided series of each MPL/MSC/M tournament (2019-26
for scoring; history from all years). Experience before a final: player-level = mean number of earlier finals played
by the team's lineup players (events players), org-level = earlier finals of the org (rivalry.org). Expectation:
rolling ensemble for domestic finals; NL engine (pooled, k32, r0.9, off16) map p -> series p for international
finals. Describe: does the more-experienced side beat expectation? Leave-one-final-out offset term on player-level
experience difference (log1p). Overlap: R106 champion share (title winners on roster) was a weak candidate."""
import collections, csv, json, math, itertools
from math import comb
import numpy as np
from common import HERE, events, ll
from rivalry import org
from intl_name_link import NL
EV = events()
def sp(q, bo):
    n = bo // 2 + 1; return sum(comb(n - 1 + k, k) * q ** n * (1 - q) ** k for k in range(n))
last = {}
for e in EV:
    if e['s1'] != e['s2'] and (e['kind'] == 'international' or e['league'].startswith('MPL')): last[e['tournament']] = e['sid']
finals = set(last.values())
ROLL = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
eng = NL(scope='pooled', k=32, regress=0.9, k_off=16)
pf = collections.Counter(); of = collections.Counter(); rows = []
for _, g in itertools.groupby(EV, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['sid'] in finals and e['day'] >= '2019':
            if e['kind'] == 'domestic' and e['sid'] in ROLL: p = ROLL[e['sid']]
            elif e['kind'] == 'international': p = sp(min(max(eng.predict(e), 1e-4), 1 - 1e-4), e['bo'])
            else: p = None
            if p is not None:
                xa = np.mean([pf[x] for x in e['players'][0]]) if e['players'][0] else 0.; xb = np.mean([pf[x] for x in e['players'][1]]) if e['players'][1] else 0.
                rows.append(dict(sid=e['sid'], kind=e['kind'], t=e['tournament'], p=min(max(p, 1e-4), 1 - 1e-4), y=int(e['s1'] > e['s2']),
                                 px=math.log1p(xa) - math.log1p(xb), ox=of[org(e['teams'][0])] - of[org(e['teams'][1])], raw=(xa, xb)))
    for e in g:
        eng.update(e)
        if e['sid'] in finals:
            for ps in e['players']:
                for x in ps: pf[x] += 1
            for k in e['teams']: of[org(k)] += 1
def desc(key, rows):
    rs = [r for r in rows if r[key] != 0]
    if not rs: return None
    a = np.array([(r['y'] if r[key] > 0 else 1 - r['y'], r['p'] if r[key] > 0 else 1 - r['p']) for r in rs]); se = math.sqrt(np.sum(a[:, 1] * (1 - a[:, 1]))) / len(a)
    return dict(n=len(a), more_experienced_won=round(float(a[:, 0].mean()), 3), expected=round(float(a[:, 1].mean()), 3), excess_pts=round(100 * float(a[:, 0].mean() - a[:, 1].mean()), 1), z=round(float((a[:, 0].mean() - a[:, 1].mean()) / se), 2))
def loo(key):
    d = []; off = np.array([math.log(r['p'] / (1 - r['p'])) for r in rows]); X = np.array([r[key] for r in rows], float); Y = np.array([r['y'] for r in rows])
    def f(m):
        b = 0.
        for _ in range(30):
            q = 1 / (1 + np.exp(-(off[m] + b * X[m]))); b += (np.sum((Y[m] - q) * X[m]) - b) / (np.sum(q * (1 - q) * X[m] ** 2) + 1)
        return b
    for i in range(len(rows)):
        m = np.ones(len(rows), bool); m[i] = False; b = f(m); q = 1 / (1 + math.exp(-(off[i] + b * X[i]))); d.append(ll(q, Y[i]) - ll(rows[i]['p'], Y[i]))
    d = np.array(d); return dict(n=len(d), dLL=round(float(d.mean()), 4), se=round(float(d.std() / math.sqrt(len(d))), 4), full_coef=round(float(f(np.ones(len(rows), bool))), 3))
out = {'finals_scored': len(rows), 'domestic': sum(r['kind'] == 'domestic' for r in rows), 'international': sum(r['kind'] == 'international' for r in rows),
       'favourite_won': round(float(np.mean([(r['p'] >= .5) == (r['y'] == 1) for r in rows])), 3),
       'player_experience': {'all': desc('px', rows), 'domestic': desc('px', [r for r in rows if r['kind'] == 'domestic']), 'international': desc('px', [r for r in rows if r['kind'] == 'international'])},
       'org_experience': {'all': desc('ox', rows)}, 'loo_player_term': loo('px'), 'loo_org_term': loo('ox')}
(HERE / 'out_final_pedigree.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
