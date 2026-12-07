"""Round 9b: are playoffs different? (2026-12-05)
Uses the round-3 rolling-origin predictions (out_rolling_predictions.csv: 3,492 PH/ID/MY/SG series 2019-26, every
prediction made walk-forward with settings frozen from earlier years). Playoff = bracket match (Liquipedia match id
'r<round>m<n>'), regular season = week/match-day ids. For the Elo+EB ensemble:
  accuracy and log loss by phase, and calibration slope (logistic regression of outcome on the model's logit).
  slope > 1: favourites win playoffs more than the model says (model too timid); < 1: upsets more common.
Also a simple out-of-sample fix: playoff logit scale fitted on years before Y, applied to Y.
"""
import collections, csv, json, math, random
from common import HERE, ll

lg = lambda p: math.log(p / (1 - p))


def slope(rows, key):
    a = 1.
    for _ in range(50):
        z = [lg(r[key]) for r in rows]; q = [1 / (1 + math.exp(-a * x)) for x in z]
        g = sum(x * (r['y'] - qq) for x, r, qq in zip(z, rows, q)); h = sum(x * x * qq * (1 - qq) for x, qq in zip(z, q))
        a += g / max(h, 1e-9)
    return a


def boot_slope(rows, key, n=1000):
    rng = random.Random(7); by = collections.defaultdict(list)
    for r in rows: by[r['tournament']].append(r)
    ts = list(by); out = []
    for _ in range(n):
        s = [r for t in (rng.choice(ts) for _ in ts) for r in by[t]]
        out.append(slope(s, key))
    out.sort(); return [round(out[int(.025 * n)], 2), round(out[int(.975 * n)], 2)]


def main():
    with open(HERE / 'out_rolling_predictions.csv', newline='') as f:
        R = [dict(r, y=int(r['y']), **{k: float(r[k]) for k in ('elo', 'kalman', 'eb_kalman', 'ensemble')}) for r in csv.DictReader(f)]
    for r in R: r['po'] = 'playoff' if '-r' in r['sid'].split('-', 1)[1] else 'regular'
    key = 'ensemble'; out = dict(model=key, by_phase={}, by_league={})
    for ph in ('regular', 'playoff'):
        S = [r for r in R if r['po'] == ph]
        out['by_phase'][ph] = dict(n=len(S), acc=round(sum((r[key] > .5) == r['y'] for r in S) / len(S), 4),
                                   ll=round(sum(ll(r[key], r['y']) for r in S) / len(S), 4),
                                   mean_conf=round(sum(max(r[key], 1 - r[key]) for r in S) / len(S), 4),
                                   slope=round(slope(S, key), 2), slope_ci95=boot_slope(S, key))
        for L in sorted({r['league'] for r in R}):
            T = [r for r in S if r['league'] == L]
            out['by_league'][f'{L} {ph}'] = dict(n=len(T), acc=round(sum((r[key] > .5) == r['y'] for r in T) / len(T), 4),
                                                 slope=round(slope(T, key), 2))
    # out-of-sample playoff scale: fitted on earlier years' playoffs (all leagues), applied to year Y playoffs
    gain = []
    for r in R:
        if r['po'] != 'playoff': continue
        prev = [q for q in R if q['po'] == 'playoff' and q['year'] < r['year']]
        if len(prev) < 60: continue
        a = slope(prev, key); p2 = 1 / (1 + math.exp(-a * lg(r[key])))
        gain.append(dict(t=r['tournament'], d=ll(p2, r['y']) - ll(r[key], r['y']), acc=((p2 > .5) == r['y']) - ((r[key] > .5) == r['y'])))
    if gain:
        rng = random.Random(3); by = collections.defaultdict(list)
        for g in gain: by[g['t']].append(g['d'])
        ts = list(by); bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        out['playoff_scale_oos'] = dict(n=len(gain), d_ll=round(sum(g['d'] for g in gain) / len(gain), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
    # generalisation: a separate scale per cell (regular early/mid/late third, playoff), each fitted on earlier years only
    cell = lambda r: 'playoff' if r['po'] == 'playoff' else 'regular_' + r['phase']
    for mode, cf in (('one_scale', lambda r: 'all'), ('per_cell', cell)):
        rows = []
        for yr in sorted({r['year'] for r in R}):
            prevs = collections.defaultdict(list)
            for q in R:
                if q['year'] < yr: prevs[cf(q)].append(q)
            sc = {c: slope(v, key) for c, v in prevs.items() if len(v) >= 60}
            for r in R:
                if r['year'] != yr or cf(r) not in sc: continue
                p2 = 1 / (1 + math.exp(-sc[cf(r)] * lg(r[key])))
                rows.append(dict(t=r['tournament'], d=ll(p2, r['y']) - ll(r[key], r['y']), a=((p2 > .5) == r['y']) - ((r[key] > .5) == r['y'])))
        rng = random.Random(5); by = collections.defaultdict(list)
        for g in rows: by[g['t']].append(g['d'])
        ts = list(by); bs = sorted(sum(sum(by[t]) for t in s_) / sum(len(by[t]) for t in s_) for s_ in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
        out['scale_oos_' + mode] = dict(n=len(rows), d_ll=round(sum(g['d'] for g in rows) / len(rows), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)],
                                        d_acc_pts=round(100 * sum(g['a'] for g in rows) / len(rows), 2))
    out['slope_by_cell'] = {c: round(slope([r for r in R if cell(r) == c], key), 2) for c in sorted({cell(r) for r in R})}
    (HERE / 'out_playoffs.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
