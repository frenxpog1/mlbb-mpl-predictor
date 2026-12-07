"""Round 21: series format (Bo3/Bo5/Bo7) calibration and upset patterns (2026-12-05).
Round-3 rolling ensemble predictions (3,492 series 2019-26; series chance = Bo formula on a map chance, maps
independent). (a) per format: predicted vs actual favourite win rate, calibration slope; out-of-sample per-format
logit scale fitted on earlier years. (b) favourite win rate vs expectation by strength gap (predicted chance bins),
by league and by stage (regular / playoff). z = (won - expected) / sqrt(sum p(1-p)).
"""
import collections, csv, json, math, random
from common import HERE, events, ll

lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))


def slope(rows):
    a = 1.
    for _ in range(50):
        z = [lg(r['p']) for r in rows]; q = [sg(a * x) for x in z]
        g = sum(x * (r['y'] - qq) for x, r, qq in zip(z, rows, q)); h = sum(x * x * qq * (1 - qq) for x, qq in zip(z, q))
        a += g / max(h, 1e-9)
    return a


def cell(rows):
    pf = [max(r['p'], 1 - r['p']) for r in rows]; fw = [(r['y'] == 1) == (r['p'] >= .5) for r in rows]
    e, w, v = sum(pf), sum(fw), sum(p * (1 - p) for p in pf)
    return dict(n=len(rows), expected=round(e / len(rows), 3), won=round(w / len(rows), 3), excess_pts=round(100 * (w - e) / len(rows), 1), z=round((w - e) / math.sqrt(v), 2))


ev = {e['sid']: e for e in events()}
R = [dict(sid=r['sid'], t=r['tournament'], league=r['league'], year=int(r['year']), y=int(r['y']), p=float(r['ensemble']),
          bo=ev[r['sid']]['bo'], po='-r' in r['sid'].split('-', 1)[1]) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))]
out = dict(by_format={}, by_gap={}, by_league_stage={})
for bo in (3, 5, 7):
    S = [r for r in R if r['bo'] == bo]
    if S: out['by_format'][f'Bo{bo}'] = dict(cell(S), slope=round(slope(S), 2))
rows = []
for r in R:
    prev = [q for q in R if q['year'] < r['year'] and q['bo'] == r['bo']]
    if len(prev) < 60: continue
    a = slope(prev); p2 = sg(a * lg(r['p'])); rows.append(dict(t=r['t'], d=ll(p2, r['y']) - ll(r['p'], r['y'])))
by = collections.defaultdict(list)
for x in rows: by[x['t']].append(x['d'])
rng = random.Random(21); ts = list(by)
bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
out['per_format_scale_oos'] = dict(n=len(rows), d_ll=round(sum(x['d'] for x in rows) / len(rows), 4), ci95=[round(bs[50], 4), round(bs[1950], 4)])
for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
    S = [r for r in R if lo <= max(r['p'], 1 - r['p']) < hi]
    out['by_gap'][f'{int(lo * 100)}-{min(100, int(hi * 100))}%'] = cell(S)
for L in sorted({r['league'] for r in R}):
    for st in (False, True):
        S = [r for r in R if r['league'] == L and r['po'] == st]
        out['by_league_stage'][f"{L} {'playoff' if st else 'regular'}"] = cell(S)
(HERE / 'out_format_upsets.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
