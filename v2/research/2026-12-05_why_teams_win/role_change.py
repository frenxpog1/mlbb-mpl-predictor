"""Round 215: which role changed over the off-season, and does it predict a returning team's early residual?
Roles: player's most common 'pos' in dated Liquipedia transfers (mac_update_2026-12-06/transfers), normalised to
exp/jgl/mid/gold/roam; else roster-card slot (cards are in role order: slot agreement 85-95% where pos is known).
Returning team-season = same team key (suffix) as in the league's previous domestic tournament. Changed role = the
player in that role differs from last tournament's. Outcome: residual y - p (rolling ensemble) over the team's first
10 series; tournament-clustered z. Usable term (count of changed core roles jgl+roam vs others) fitted <=2022 tested
2023-26 on first-10 series."""
import collections, csv, json, math
import numpy as np
from common import HERE, LEAGUES, events
NORM = {'exp': 'exp', 'jgl': 'jgl', 'jungle': 'jgl', 'jungler': 'jgl', 'jg': 'jgl', 'mid': 'mid', 'gold': 'gold',
        'roam': 'roam', 'roamer': 'roam'}
SLOT = ['exp', 'jgl', 'mid', 'gold', 'roam']
T = list(csv.DictReader(open(HERE.parent.parent / 'data/multi_league/mac_update_2026-12-06/transfers/transfers.csv')))
pos = collections.defaultdict(collections.Counter)
for r in T:
    p = NORM.get(json.loads(r['params']).get('pos', '').lower())
    if p:
        for n in r['players'].split(';'): pos[n.strip().lower()][p] += 1
def roles(card):
    out = {}; nm = [p.split(':', 1)[-1].lower() for p in card[:5]]
    for i, n in enumerate(nm):
        r = pos[n].most_common(1)[0][0] if n in pos else SLOT[i] if i < 5 else None
        if r and r not in out: out[r] = n
    for i, n in enumerate(nm):   # fill missing roles by slot
        if SLOT[i] not in out and n not in out.values(): out[SLOT[i]] = n
    return out
ev = events(); ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline=''))}
recs = []   # per team first-10 series
for lg in LEAGUES:
    by_t = collections.OrderedDict()
    for e in ev:
        if e['league'] == lg and e['kind'] == 'domestic': by_t.setdefault(e['tournament'], []).append(e)
    tl = list(by_t); prevcards = {}
    for ti, t in enumerate(tl):
        cards = {}
        for e in by_t[t]:
            for x, c in zip(e['teams'], e['players']):
                if len(c) >= 5 and x.split('|')[-1] not in cards: cards[x.split('|')[-1]] = roles(c)
        cnt = collections.Counter()
        for e in by_t[t]:
            p = ens.get(e['sid'])
            if p is None or e['s1'] == e['s2']: continue
            y = int(e['s1'] > e['s2'])
            for x, px, yx in ((e['teams'][0], p, y), (e['teams'][1], 1 - p, 1 - y)):
                k = x.split('|')[-1]; cnt[k] += 1
                if cnt[k] > 10 or k not in prevcards or k not in cards: continue
                old, new = prevcards[k], cards[k]
                ch = {r: int(old.get(r) != new.get(r)) for r in SLOT}
                recs.append(dict(t=t, yr=int(e['day'][:4]), r=yx - px, p=px, y=yx, **ch, n=sum(ch.values())))
        prevcards = cards
def cz(R, f):
    """mean residual of rows with f true minus rows with f false; tournament-clustered z via residual regression"""
    x = np.array([float(f(r)) for r in R]); y = np.array([r['r'] for r in R]); x = x - x.mean()
    b = (x * y).sum() / (x * x).sum(); g = collections.defaultdict(float)
    for xi, yi, r in zip(x, y, R): g[r['t']] += xi * (yi - b * xi)
    se = math.sqrt(sum(v * v for v in g.values())) / (x * x).sum()
    return dict(n_flag=int(sum(f(r) for r in R)), diff_pts=round(100 * b, 1), z=round(b / se, 2))
res = {'n_team_series': len(recs), 'share_with_change': {r: round(np.mean([x[r] for x in recs]), 3) for r in SLOT}}
for per, sel in [('all', lambda r: True), ('<=2022', lambda r: r['yr'] <= 2022), ('2023-26', lambda r: r['yr'] >= 2023)]:
    R = [r for r in recs if sel(r)]
    res[per] = {r: cz(R, lambda x, r=r: x[r] == 1) for r in SLOT}
    res[per]['jgl_or_roam'] = cz(R, lambda x: x['jgl'] or x['roam'])
    res[per]['any_change'] = cz(R, lambda x: x['n'] > 0)
    res[per]['3plus_changes'] = cz(R, lambda x: x['n'] >= 3)
# usable term: logit p + b1*core + b2*other, fit <=2022, test 2023-26
L = lambda p: math.log(p / (1 - p))
def feats(r): return np.array([r['jgl'] + r['roam'], r['exp'] + r['mid'] + r['gold']], float)
def fit(R):
    b = np.zeros(2)
    for _ in range(30):
        g = np.zeros(2); H = np.eye(2)
        for r in R:
            x = feats(r); q = 1 / (1 + math.exp(-(L(min(max(r['p'], 1e-4), 1 - 1e-4)) + b @ x))); g += (r['y'] - q) * x; H += q * (1 - q) * np.outer(x, x)
        b = b + np.linalg.solve(H, g - b)
    return b
tr = [r for r in recs if r['yr'] <= 2022]; te = [r for r in recs if r['yr'] >= 2023]; b = fit(tr)
d = []
for r in te:
    p = min(max(r['p'], 1e-4), 1 - 1e-4); q = 1 / (1 + math.exp(-(L(p) + b @ feats(r))))
    d.append(-math.log(q if r['y'] else 1 - q) + math.log(p if r['y'] else 1 - p))
d = np.array(d) / 2   # each series appears from both sides
rng = np.random.default_rng(215); bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
res['term'] = dict(coef_core_jgl_roam=round(float(b[0]), 3), coef_other=round(float(b[1]), 3), n_train=len(tr), n_test=len(te),
                   dLL_per_team_series=round(float(d.mean() * 2), 5), ci95=[round(float(2 * np.quantile(bs, .025)), 5), round(float(2 * np.quantile(bs, .975)), 5)])
(HERE / 'out_role_change.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
