"""Round 12: bans, first pick, and the draft inside the live series model (2026-12-05).
Same walk-forward draft features as round 11 (draft_test.py; only earlier days), plus:
  ban_comfort: mean log(1 + times the opponent picked each hero I banned, past year), team1 minus team2
               (did a team take away the other side's comfort picks?)
  ban_form   : sum of logit(recent win rate) of the heroes I banned, team1 minus team2 (did it ban in-form heroes?)
  first pick : blue side picks first in MLBB, so side = first pick; tested as side x draft-quality interaction
Live series: at every state where the next map's draft is known, P(team1 wins series) =
  p_next * P(win from score after a win) + (1 - p_next) * P(win from score after a loss),
later maps from the pre-series map probability (independent maps). p_next with and without draft features.
Rolling refit per test year (2023-26), tournament-bootstrap CIs.
"""
import csv, collections, json, math, random
import datetime as dt
import numpy as np
from common import HERE, ll, events, END_YEAR
from live_states import map_p, win_from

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
        ba = [h for h in m['team1_bans'].split('|') if h]; bb = [h for h in m['team2_bans'].split('|') if h]
        maps.append(dict(sid=m['series_id'], g=int(m['game_number']), ba=ba, bb=bb, day=dt.date.fromisoformat(s['date'][:10]).toordinal(),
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
                                    sum(lg((w + 3) / (g + 6)) for w, g in cnt) / 25,
                                    (comfort(m['tb'], m['ba']) * 5 / max(1, len(m['ba'])) if m['ba'] else 0.) - (comfort(m['ta'], m['bb']) * 5 / max(1, len(m['bb'])) if m['bb'] else 0.),
                                    form(m['ba']) - form(m['bb']), int(bool(m['ba']) and bool(m['bb']))]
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
        need = e['bo'] // 2 + 1; sa = sb = 0
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
        for i, w in enumerate(e['maps']):
            f = feat.get((r['sid'], i + 1))
            if f is not None and sa < need and sb < need:
                X.append(dict(year=int(r['year']), t=r['tournament'], lg=r['league'], y=int(w == 1), base=[mp, diff, side[(r['sid'], i + 1)]], draft=f,
                              sy=int(r['y']), pm=1 / (1 + math.exp(-mp)), na=need - sa, nb=need - sb))
            diff += 1 if w == 1 else -1; sa += w == 1; sb += w != 1

    def fit(Z, y, lam=1e-2):
        Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
        for _ in range(40):
            p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
            b += np.linalg.solve(H, g)
        return b
    fc = lambda x: [x['draft'][0], x['draft'][3]]
    sets = {'base': lambda x: x['base'], '+form+counter': lambda x: x['base'] + fc(x),
            '+bans': lambda x: x['base'] + fc(x) + [x['draft'][4] * x['draft'][6], x['draft'][5] * x['draft'][6]],
            '+first pick x draft': lambda x: x['base'] + fc(x) + [x['base'][2] * x['draft'][0], x['base'][2] * x['draft'][3]]}
    res = collections.defaultdict(list); coefs = {}
    for yr in range(2023, END_YEAR + 1):  # R476: was 2027
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        for name, f in sets.items():
            b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr])); coefs[name] = [round(float(v), 3) for v in b]
            for x in te:
                p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x)))))
                ps = p * win_from(x['pm'], x['na'] - 1, x['nb']) + (1 - p) * win_from(x['pm'], x['na'], x['nb'] - 1)
                res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y'], year=yr, lg=x['lg'],
                                      sl=ll(min(max(ps, 1e-6), 1 - 1e-6), x['sy']), sa=(ps > .5) == x['sy']))
    out = dict(maps_with_draft=len(maps), eval_maps=len(X), test_maps=len(res['base']), models={})
    for name, rows in res.items():
        o = dict(ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4), coefs_last_fit=coefs[name],
                 series_ll=round(float(np.mean([r['sl'] for r in rows])), 4), series_acc=round(float(np.mean([r['sa'] for r in rows])), 4))
        if name != 'base':
            by = collections.defaultdict(list)
            for a, b in zip(res['base'], rows): by[a['t']].append(b['l'] - a['l'])
            rng = random.Random(6); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            sby = collections.defaultdict(list)
            for a, b in zip(res['base'], rows): sby[a['t']].append(b['sl'] - a['sl'])
            sbs = sorted(sum(sum(sby[t]) for t in s_) / sum(len(sby[t]) for t in s_) for s_ in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o['series_d_ll'] = round(float(np.mean([b['sl'] - a['sl'] for a, b in zip(res['base'], rows)])), 4); o['series_ci95'] = [round(sbs[50], 4), round(sbs[1950], 4)]
            o['d_ll'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(res['base'], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out['models'][name] = o
    (HERE / 'out_draft_live.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
