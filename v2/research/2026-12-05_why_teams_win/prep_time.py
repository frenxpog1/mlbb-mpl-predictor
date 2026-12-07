"""Round 4: does preparation time shrink the favourite's edge? (Frenx's hypothesis, 2026-12-05)
Idea: in a packed calendar the dominant team keeps winning; after a long gap, underdogs can study the favourite's
games and catch up. Test on the rolling-origin out-of-sample probabilities (ensemble, 2019-26, 4 leagues).
Favourite = side the model makes > 50%. For each measure x, fit P(fav wins) = sigmoid((a + b*z) * logit(p_fav)) where
z is x standardised: b < 0 means the favourite's edge (over what the model already expects) shrinks as x grows.
Measures (all known before the series):
  fav_rest / dog_rest   : days since the favourite's / underdog's previous series (same tournament; first series = new)
  league_break          : days since any series was played in this tournament (week breaks, pre-playoff breaks)
  fav_footage_14d       : maps the favourite played in the previous 14 days in any event (more tape to study)
  fav_post_intl         : favourite's roster played an international event that ended within the last 30 days
  dog_post_intl         : same for the underdog
Plus binned tables (expected vs actual favourite wins). Tournament-block bootstrap, Holm over the 6 measures.
"""
import collections, csv, datetime as dt, itertools, json, math, random
import numpy as np
from common import HERE, events

D = dt.date.fromisoformat


def measures(ev):
    last = {}; tour_last = {}; maps_hist = collections.defaultdict(list); intl_end = {}; m = {}
    ends = collections.defaultdict(str)
    for e in ev:
        if e['kind'] == 'international': ends[e['tournament']] = max(ends[e['tournament']], e['day'])
    played_intl = collections.defaultdict(set)  # player -> intl tournaments
    for e in ev:
        if e['kind'] == 'international':
            for ps in e['players']:
                for p in ps: played_intl[p].add(e['tournament'])
    for day, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g); d0 = D(day)
        for e in g:
            row = {}
            for i, s in ((0, 'a'), (1, 'b')):
                t = e['teams'][i]
                row[f'rest_{s}'] = (d0 - last[t]).days if t in last else None
                key = tuple(sorted(e['players'][i]))
                row[f'foot_{s}'] = sum(n for d, n in maps_hist[key] if 0 < (d0 - d).days <= 14)
                recent = [ends[x] for p in e['players'][i] for x in played_intl[p] if ends[x] and 0 < (d0 - D(ends[x])).days <= 30]
                row[f'post_{s}'] = float(len(recent) >= 3)
            row['league_break'] = (d0 - tour_last[e['tournament']]).days if e['tournament'] in tour_last else None
            m[e['sid']] = row
        for e in g:
            for i in (0, 1):
                last[e['teams'][i]] = d0; maps_hist[tuple(sorted(e['players'][i]))].append((d0, len(e['maps'])))
            tour_last[e['tournament']] = d0
    return m


def fit(rows, zkey):
    X = np.array([[r['lg'], r['lg'] * r[zkey]] for r in rows]); y = np.array([r['y'] for r in rows], float)
    b = np.array([1., 0.])
    for _ in range(40):
        p = 1 / (1 + np.exp(-X @ b)); g = X.T @ (y - p); H = (X * (p * (1 - p))[:, None]).T @ X + 1e-6 * np.eye(2)
        s = np.linalg.solve(H, g); b += s
        if np.abs(s).max() < 1e-10: break
    return b


def main():
    ev = events(); M = measures(ev)
    P = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
    rows = []
    for r in P:
        p = float(r['ensemble']); y = int(r['y']); m = M[r['sid']]
        fa = p >= .5; pf = p if fa else 1 - p; yf = y if fa else 1 - y
        f, d = ('a', 'b') if fa else ('b', 'a')
        rows.append(dict(t=r['tournament'], league=r['league'], pf=pf, y=yf, lg=math.log(pf / (1 - pf)),
                         fav_rest=m[f'rest_{f}'], dog_rest=m[f'rest_{d}'], league_break=m['league_break'],
                         fav_footage_14d=m[f'foot_{f}'], fav_post_intl=m[f'post_{f}'], dog_post_intl=m[f'post_{d}']))
    keys = ['fav_rest', 'dog_rest', 'league_break', 'fav_footage_14d', 'fav_post_intl', 'dog_post_intl']
    out = dict(n=len(rows), fav_expected=round(sum(r['pf'] for r in rows) / len(rows), 4),
               fav_actual=round(sum(r['y'] for r in rows) / len(rows), 4), tests={}, bins={})
    rng = random.Random(11)
    for k in keys:
        R = [r for r in rows if r[k] is not None]
        xs = np.array([math.log1p(r[k]) if 'rest' in k or 'break' in k or 'foot' in k else r[k] for r in R])
        mu, sd = xs.mean(), xs.std() + 1e-9
        for r, x in zip(R, xs): r['z'] = (x - mu) / sd
        b = fit(R, 'z')
        by_t = collections.defaultdict(list)
        for r in R: by_t[r['t']].append(r)
        tours = sorted(by_t); bs = []
        for _ in range(1000):
            bs.append(fit([r for t in (rng.choice(tours) for _ in tours) for r in by_t[t]], 'z')[1])
        bs.sort()
        out['tests'][k] = dict(n=len(R), slope=round(float(b[0]), 3), interaction=round(float(b[1]), 3),
                               ci95=[round(bs[24], 3), round(bs[974], 3)],
                               p=round(2 * min(sum(x >= 0 for x in bs), sum(x <= 0 for x in bs)) / len(bs), 4))
        # bins
        cuts = {'fav_rest': [(0, 1), (2, 3), (4, 7), (8, 14), (15, 9999)], 'dog_rest': [(0, 1), (2, 3), (4, 7), (8, 14), (15, 9999)],
                'league_break': [(0, 1), (2, 3), (4, 7), (8, 14), (15, 9999)], 'fav_footage_14d': [(0, 0), (1, 3), (4, 6), (7, 9999)],
                'fav_post_intl': [(0, 0), (1, 1)], 'dog_post_intl': [(0, 0), (1, 1)]}[k]
        out['bins'][k] = {f'{lo}-{hi}': dict(n=len(S), expected=round(sum(r['pf'] for r in S) / len(S), 3), actual=round(sum(r['y'] for r in S) / len(S), 3))
                          for lo, hi in cuts for S in [[r for r in R if lo <= r[k] <= hi]] if S}
    o = sorted(out['tests'], key=lambda k: out['tests'][k]['p']); rm = 0
    for i, k in enumerate(o):
        rm = max(rm, min(1, (len(o) - i) * out['tests'][k]['p'])); out['tests'][k]['p_holm'] = round(rm, 4)
    (HERE / 'out_prep_time.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
