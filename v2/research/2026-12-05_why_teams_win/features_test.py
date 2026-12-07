"""Round 3b: does any information beyond rating add predictive power? (2026-12-05)
Offset design: the round-3 ensemble's series probability is the baseline; each candidate feature (team A minus team
B, all computed walk-forward from data before the series' day) enters a logistic regression with that baseline logit
as an offset. Coefficients for test year Y are fitted on years Y-3..Y-1 only. Pooled over 2019-26 and four leagues.
Candidates: meta_fit (share of a team's recent picks among the most-contested heroes of the last 30 days, all leagues),
meta_wr (recent all-league win rate of the heroes the team plays), pool (distinct heroes in last 15 maps),
rest (log days since last series), b2b (played the previous day), form (map results vs expectation, last 3 series),
intl_exp (international maps played by the roster), and all together. Holm over 8.
"""
import collections, datetime as dt, itertools, json, math, random, csv
import numpy as np
from common import HERE, LEAGUES, OWN, events, ll
import backtest as bt
import build

FEATS = ['meta_fit', 'meta_wr', 'pool', 'rest', 'b2b', 'form', 'intl_exp']


def compute(ev):
    raw = {s['series_id']: s for s in build.load()}
    D = lambda s: dt.date.fromisoformat(s)
    engines = {lg: bt.Engine(scope='league', league=lg, **OWN[lg]) for lg in LEAGUES}
    hero_log = collections.deque()          # (day, hero, won, contested-weight)
    team_picks = collections.defaultdict(list)  # team -> list of hero lists
    last_day = {}; form = collections.defaultdict(list); intl_maps = collections.Counter()
    feats = {}
    for day, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g); d0 = D(day)
        while hero_log and (d0 - hero_log[0][0]).days > 60: hero_log.popleft()
        pres = collections.Counter(); wins = collections.Counter(); games = collections.Counter()
        for d, h, w, kind in hero_log:
            if kind == 'pick':
                games[h] += 1; wins[h] += w
            if (d0 - d).days <= 30: pres[h] += 1
        top = {h for h, _ in pres.most_common(25)}
        wr = lambda h: (wins[h] + 5) / (games[h] + 10)
        for e in g:
            if e['league'] not in LEAGUES: continue
            f = {}
            for i, side in ((0, 'a'), (1, 'b')):
                t = e['teams'][i]; recent = team_picks[t][-10:]; heroes = [h for m in recent for h in m]
                f[f'meta_fit_{side}'] = sum(h in top for h in heroes) / len(heroes) if heroes else 0.5
                f[f'meta_wr_{side}'] = sum(wr(h) for h in heroes) / len(heroes) if heroes else 0.5
                f[f'pool_{side}'] = len(set(h for m in team_picks[t][-15:] for h in m)) / 30 if team_picks[t] else 0.5
                gap = (d0 - last_day[t]).days if t in last_day else 14
                f[f'rest_{side}'] = math.log1p(min(gap, 30)); f[f'b2b_{side}'] = float(gap == 1)
                fr = form[t][-3:]; f[f'form_{side}'] = sum(fr) / len(fr) if fr else 0.
                ps = e['players'][i]; f[f'intl_exp_{side}'] = math.log1p(sum(intl_maps[p] for p in ps) / max(1, len(ps)))
            feats[e['sid']] = {k: f[k + '_a'] - f[k + '_b'] for k in FEATS}
        # updates after the whole day
        for e in g:
            pre = engines[e['league']].predict(e) if e['league'] in LEAGUES else None
            if e['league'] in LEAGUES:
                engines[e['league']].update(e)
            s = raw.get(e['sid'])
            for m in (s['maps'] if s else []):
                if m['winner'] not in ('1', '2'): continue
                for i, col in ((0, 'team1_picks'), (1, 'team2_picks')):
                    hs = [h for h in m[col].split('|') if h]
                    team_picks[e['teams'][i]].append(hs)
                    for h in hs: hero_log.append((d0, h, int(m['winner'] == str(i + 1)), 'pick'))
                for col in ('team1_bans', 'team2_bans'):
                    for h in m[col].split('|'):
                        if h: hero_log.append((d0, h, 0, 'ban'))
            for i in (0, 1):
                last_day[e['teams'][i]] = d0
                if pre is not None and e['maps']:
                    exp = pre if i == 0 else 1 - pre
                    form[e['teams'][i]].append(sum((w == i + 1) - exp for w in e['maps']) / len(e['maps']))
                if e['kind'] == 'international':
                    for p in e['players'][i]: intl_maps[p] += len(e['maps'])
    return feats


def fit_offset(X, off, y, lam=1.0):
    b = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-(off + X @ b))); g = X.T @ (y - p) - lam * b
        H = (X * (p * (1 - p))[:, None]).T @ X + lam * np.eye(X.shape[1]); s = np.linalg.solve(H, g); b += s
        if np.abs(s).max() < 1e-9: break
    return b


def main():
    ev = events(); feats = compute(ev)
    P = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
    for r in P:
        r['base'] = float(r['ensemble']); r['y'] = int(r['y'])
    P = [r for r in P if r['sid'] in feats]
    # standardise features using pre-2019 rows? use all-train robust scale: std over rows < test year inside fit
    years = sorted({r['year'] for r in P}); sets = {f: [f] for f in FEATS}; sets['all'] = FEATS
    lg = lambda p: math.log(p / (1 - p))
    preds = collections.defaultdict(dict); coefs = collections.defaultdict(dict)
    pool = [r for r in P]
    for name, cols in sets.items():
        for Y in years:
            tr = [r for r in pool if str(int(Y) - 3) <= r['year'] < Y]; te = [r for r in pool if r['year'] == Y]
            if len(tr) < 200:
                for r in te: preds[name][r['sid']] = r['base']
                continue
            Xtr = np.array([[feats[r['sid']][c] for c in cols] for r in tr]); sd = Xtr.std(0) + 1e-9
            b = fit_offset(Xtr / sd, np.array([lg(r['base']) for r in tr]), np.array([r['y'] for r in tr]))
            coefs[name][Y] = [round(float(x), 3) for x in b]
            for r in te:
                x = np.array([feats[r['sid']][c] for c in cols]) / sd
                preds[name][r['sid']] = 1 / (1 + math.exp(-(lg(r['base']) + x @ b)))
    test = [r for r in pool if r['sid'] in preds['all']]
    by_t = collections.defaultdict(list)
    for r in test: by_t[r['tournament']].append(r)
    tours = sorted(by_t); rng = random.Random(7); out = dict(n=len(test), base=dict(acc=round(sum((r['base'] > .5) == r['y'] for r in test) / len(test), 4),
                                                                                    ll=round(sum(ll(r['base'], r['y']) for r in test) / len(test), 4)), features={})
    for name in sets:
        d = {t: [ll(preds[name][r['sid']], r['y']) - ll(r['base'], r['y']) for r in by_t[t]] for t in tours}
        bs = []
        for _ in range(2000):
            pk = [rng.choice(tours) for _ in tours]; bs.append(sum(sum(d[t]) for t in pk) / sum(len(d[t]) for t in pk))
        bs.sort(); mean = sum(map(sum, d.values())) / len(test)
        acc = sum((preds[name][r['sid']] > .5) == r['y'] for r in test) / len(test)
        out['features'][name] = dict(d_ll=round(mean, 4), ci95=[round(bs[49], 4), round(bs[1949], 4)],
                                     p=round(2 * min(sum(x >= 0 for x in bs), sum(x <= 0 for x in bs)) / 2000, 4),
                                     acc=round(acc, 4), coef_by_year=coefs[name])
    order = sorted(out['features'], key=lambda k: out['features'][k]['p']); rm = 0
    for i, k in enumerate(order):
        rm = max(rm, min(1, (len(order) - i) * out['features'][k]['p'])); out['features'][k]['p_holm'] = round(rm, 4)
    (HERE / 'out_features_test.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: (v if k != 'features' else {n: {x: y for x, y in f.items() if x != 'coef_by_year'} for n, f in v.items()}) for k, v in out.items()}, indent=1))
    print({n: f['coef_by_year'] for n, f in out['features'].items() if n != 'all'})


if __name__ == '__main__':
    main()
