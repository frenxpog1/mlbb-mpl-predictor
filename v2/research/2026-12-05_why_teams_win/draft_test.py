"""Round 11: does the draft predict the map, once picks are locked? (2026-12-05)
Data: Liquipedia maps.csv of the r22 Mac snapshot (14,641 maps with 5 v 5 picks, every MPL region + internationals).
Walk-forward over all maps in date order; features use only maps from earlier days (exponential decay, no future info):
  form    : sum over the 5 picks of logit(hero's recent win rate), team1 minus team2 (half-life 90 days, shrunk)
  comfort : mean log(1 + times the team picked that hero in the past year), team1 minus team2
  team_hero: sum of logit(team's own win rate on that hero, shrunk to 50%), team1 minus team2
  counter : mean logit(win rate of each team1 hero against each team2 hero when they met), 25 pairs, shrunk
Evaluation maps = PH/ID/MY/SG maps of the round-3 rolling series (pre-series ensemble p, no draft knowledge).
Base = logit(map p implied by pre-series p) + score difference so far + team1-on-blue. Logistic coefficients
refitted each test year on earlier years (rolling); test 2023-26. Tournament-bootstrap CI vs base.
"""
import csv, collections, json, math, random
import datetime as dt
import numpy as np
from common import HERE, ll, events
from live_states import map_p

SNAP = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
lg = lambda p: math.log(p / (1 - p))


class Dec:
    """exponentially decayed sums, lazily decayed on access"""
    def __init__(self, half):
        self.k = math.log(2) / half; self.v = {}

    def get(self, key, day):
        if key not in self.v: return 0., 0.
        w, g, d = self.v[key]; f = math.exp(-self.k * (day - d)); return w * f, g * f

    def add(self, key, day, win):
        w, g = self.get(key, day); self.v[key] = (w + win, g + 1, day)


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def main():
    S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
    maps = []
    for m in rd(SNAP / 'maps.csv'):
        s = S.get(m['series_id'])
        a = [h for h in m['team1_picks'].split('|') if h]; b = [h for h in m['team2_picks'].split('|') if h]
        if not s or not s['date'] or m['winner'] not in ('1', '2') or len(a) != 5 or len(b) != 5: continue
        maps.append(dict(sid=m['series_id'], g=int(m['game_number']), day=dt.date.fromisoformat(s['date'][:10]).toordinal(),
                         a=a, b=b, y=int(m['winner'] == '1'), ta=s['team1_key'].casefold(), tb=s['team2_key'].casefold(),
                         side=m['team1_side'].lower()))
    maps.sort(key=lambda m: (m['day'], m['sid'], m['g']))
    hero, team, pair, teamcnt = Dec(90), Dec(365), Dec(365), Dec(365)
    feat = {}; pending = []; cur = None
    for m in maps:
        d = m['day']
        if d != cur:  # strict: a day's maps see only earlier days (no same-day results from other series)
            for upd in pending: upd()
            pending = []; cur = d
        def form(hs):
            return sum(lg((w + 5) / (g + 10)) for w, g in (hero.get(h, d) for h in hs))
        def comfort(t, hs):
            return sum(math.log1p(teamcnt.get((t, h), d)[1]) for h in hs) / 5
        def teamhero(t, hs):
            return sum(lg((w + 2) / (g + 4)) for w, g in (team.get((t, h), d) for h in hs))
        cnt = [pair.get((x, y), d) for x in m['a'] for y in m['b']]
        feat[(m['sid'], m['g'])] = [form(m['a']) - form(m['b']), comfort(m['ta'], m['a']) - comfort(m['tb'], m['b']),
                                    teamhero(m['ta'], m['a']) - teamhero(m['tb'], m['b']),
                                    sum(lg((w + 3) / (g + 6)) for w, g in cnt) / 25]
        def upd(m=m, d=d):
            for hs, t, win in ((m['a'], m['ta'], m['y']), (m['b'], m['tb'], 1 - m['y'])):
                for h in hs:
                    hero.add(h, d, win); team.add((t, h), d, win); teamcnt.add((t, h), d, win)
            for x in m['a']:
                for y in m['b']:
                    pair.add((x, y), d, m['y']); pair.add((y, x), d, 1 - m['y'])
        pending.append(upd)
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}
    X = []
    for r in rd(HERE / 'out_rolling_predictions.csv'):
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
        for i, w in enumerate(e['maps']):
            f = feat.get((r['sid'], i + 1))
            if f is not None:
                X.append(dict(year=int(r['year']), t=r['tournament'], lg=r['league'], y=int(w == 1), base=[mp, diff, side[(r['sid'], i + 1)]], draft=f))
            diff += 1 if w == 1 else -1

    def fit(Z, y, lam=1e-2):
        Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
        for _ in range(40):
            p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
            b += np.linalg.solve(H, g)
        return b
    sets = {'base': lambda x: x['base'], '+form': lambda x: x['base'] + x['draft'][:1], '+comfort': lambda x: x['base'] + x['draft'][1:2],
            '+team_hero': lambda x: x['base'] + x['draft'][2:3], '+counter': lambda x: x['base'] + x['draft'][3:],
            '+form+counter': lambda x: x['base'] + [x['draft'][0], x['draft'][3]], '+all draft': lambda x: x['base'] + x['draft'], 'draft only (no strength)': lambda x: x['draft'] + [x['base'][2]]}
    res = collections.defaultdict(list); coefs = {}
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        for name, f in sets.items():
            b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr])); coefs[name] = [round(float(v), 3) for v in b]
            for x in te:
                p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x)))))
                res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y'], year=yr, lg=x['lg']))
    out = dict(maps_with_draft=len(maps), eval_maps=len(X), test_maps=len(res['base']), models={})
    for name, rows in res.items():
        o = dict(ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4), coefs_last_fit=coefs[name])
        if name != 'base':
            by = collections.defaultdict(list)
            for a, b in zip(res['base'], rows): by[a['t']].append(b['l'] - a['l'])
            rng = random.Random(6); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o['d_ll'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(res['base'], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out['models'][name] = o
    split = collections.defaultdict(list)
    for a, b in zip(res['base'], res['+form+counter']):
        split[str(a['year'])].append(b['l'] - a['l']); split[a['lg']].append(b['l'] - a['l'])
    out['form_counter_d_ll_by_year_league'] = {k: dict(n=len(v), d_ll=round(float(np.mean(v)), 4)) for k, v in sorted(split.items())}
    (HERE / 'out_draft_test.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
