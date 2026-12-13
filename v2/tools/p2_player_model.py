"""Round 481 (new priority 1, step B): H-P1, one simple shrunk player model vs the official ensemble. Spec fixed in
notes/PREREG_NEW_PRIORITIES_R481.md before this was run; one run, no tuning. Development data only.
Player Elo (400 scale, k 16 per map, start 0, no regression), updated from dated per-map lineups linked to core series
(tools/p2_player_audit.link). Forecast-time team strength = mean of the last observed lineup's shrunk ratings
(raw x n/(n+20)), lineup observed on an earlier day. logit p = logit(p_ens) + beta x, x = strength diff x ln10/400,
beta fitted on eligible series of earlier calendar years only (pooled). Same eligible series for both models.
Usage (from v2/): python3 tools/p2_player_model.py"""
import collections, csv, json, math, random, sys
from pathlib import Path
V2 = Path(__file__).resolve().parents[1]; R = V2 / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(V2 / 'tools')); sys.path.insert(0, str(R))
import p2_player_audit as A
K, M, YEARS = 16.0, 20.0, range(2023, 2027)
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
ll = lambda p, y: -math.log(p if y else 1 - p)

def fit_beta(rows):
    b = 0.0
    for _ in range(50):
        g = h = 0.0
        for z0, x, y in rows:
            p = sg(z0 + b * x); g += (y - p) * x; h += p * (1 - p) * x * x
        if h < 1e-9: break
        b += g / h
    return b

def slope(ps, ys):
    b = 1.0; zs = [lg(min(max(p, 1e-6), 1 - 1e-6)) for p in ps]
    for _ in range(50):
        g = sum((y - sg(b * z)) * z for z, y in zip(zs, ys)); h = sum(sg(b * z) * (1 - sg(b * z)) * z * z for z in zs); b += g / h
    return round(b, 3)

def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--lineups', default=A.LINEUPS); ap.add_argument('--out', default=str(V2 / 'research/2026-12-13_p2_lineups')); a = ap.parse_args()
    E, rows = A.load(a.lineups); L, stat = A.link(E, rows)
    P = {r['sid']: r for r in csv.DictReader(open(R / 'out_rolling_predictions.csv'))}
    E.sort(key=lambda e: (e['day'], e['order']))
    rt = collections.defaultdict(float); n = collections.Counter(); last = {}
    feats = []; dom_total = collections.Counter()
    days = collections.defaultdict(list)
    for e in E: days[e['day']].append(e)
    for day in sorted(days):  # cutoff: only maps and lineups from EARLIER days are used (same-day rule, R477)
        for e in days[day]:
            pr = P.get(e['sid']); yr = int(day[:4])
            if pr and yr in YEARS and e['league'] in ('MPL ID', 'MPL PH', 'MPL MY', 'MPL SG'): dom_total[(e['league'], yr)] += 1
            sides = [L.get((e['sid'], s)) for s in (0, 1)]
            if pr and yr in YEARS and all(sides) and all(v['team'] in last for v in sides):
                S = [sum(rt[p] * n[p] / (n[p] + M) for p in last[v['team']]) / 5 for v in sides]
                feats.append(dict(sid=e['sid'], league=e['league'], year=yr, tour=e['tournament'], y=int(pr['y']), ens=float(pr['ensemble']),
                                  elo=float(pr['elo']), x=(S[0] - S[1]) * math.log(10) / 400))
        for e in days[day]:
            sides = [L.get((e['sid'], s)) for s in (0, 1)]
            if not all(sides): continue
            for v in sides: last[v['team']] = sorted(v['maps'][max(v['maps'])])
            if not e.get('maps_known'): continue
            for gi, w in enumerate(e['maps']):
                a, b = sides[0]['maps'].get(gi + 1), sides[1]['maps'].get(gi + 1)
                if not a or not b or len(a) != 5 or len(b) != 5: continue
                Ra, Rb = sum(rt[p] for p in a) / 5, sum(rt[p] for p in b) / 5; ex = 1 / (1 + 10 ** (-(Ra - Rb) / 400)); y = int(w == 1)
                for p in a: rt[p] += K * (y - ex); n[p] += 1
                for p in b: rt[p] -= K * (y - ex); n[p] += 1
    # check orientation of y against the core score
    Ev = {e['sid']: e for e in E}; bad = sum(1 for f in feats if f['y'] != int(Ev[f['sid']]['s1'] > Ev[f['sid']]['s2']))
    betas = {}; scored = []
    for yr in YEARS:
        tr = [(lg(f['ens']), f['x'], f['y']) for f in feats if f['year'] < yr]
        if len(tr) < 100: continue
        betas[yr] = round(fit_beta(tr), 4)
        for f in feats:
            if f['year'] == yr: scored.append({**f, 'cand': sg(lg(f['ens']) + betas[yr] * f['x'])})
    def summ(rs):
        if not rs: return None
        t = collections.defaultdict(list)
        for r in rs: t[r['tour']].append(ll(r['cand'], r['y']) - ll(r['ens'], r['y']))
        keys = list(t); random.seed(481); bs = []
        for _ in range(2000):
            s = [random.choice(keys) for _ in keys]; v = [d for k in s for d in t[k]]; bs.append(sum(v) / len(v))
        bs.sort(); d = sum(ll(r['cand'], r['y']) - ll(r['ens'], r['y']) for r in rs) / len(rs)
        return dict(n=len(rs), tournaments=len(keys), acc_ens=round(100 * sum((r['ens'] > .5) == r['y'] for r in rs) / len(rs), 2),
                    acc_cand=round(100 * sum((r['cand'] > .5) == r['y'] for r in rs) / len(rs), 2),
                    acc_elo=round(100 * sum((r['elo'] > .5) == r['y'] for r in rs) / len(rs), 2),
                    ll_ens=round(sum(ll(r['ens'], r['y']) for r in rs) / len(rs), 4), ll_cand=round(sum(ll(r['cand'], r['y']) for r in rs) / len(rs), 4),
                    ll_elo=round(sum(ll(r['elo'], r['y']) for r in rs) / len(rs), 4),
                    dLL=round(d, 5), ci95=[round(bs[50], 5), round(bs[1949], 5)],
                    calib_slope_ens=slope([r['ens'] for r in rs], [r['y'] for r in rs]), calib_slope_cand=slope([r['cand'] for r in rs], [r['y'] for r in rs]))
    elig = collections.Counter((r['league'], r['year']) for r in scored)
    cov = {f'{l} {y}': f'{elig[(l, y)]}/{dom_total[(l, y)]}' for (l, y) in sorted(dom_total)}
    out = dict(round=481, hypothesis='H-P1 (notes/PREREG_NEW_PRIORITIES_R481.md)', label='DEVELOPMENT DATA - not a prospective test',
               spec=dict(k=K, shrink_m=M, years=list(YEARS)), link_stats=dict(stat), y_orientation_mismatches=bad, betas=betas,
               coverage_eligible_over_all=cov, primary=summ(scored),
               by_league={l: summ([r for r in scored if r['league'] == l]) for l in ('MPL ID', 'MPL PH', 'MPL MY')},
               by_year={y: summ([r for r in scored if r['year'] == y]) for y in YEARS})
    p = out['primary']; out['verdict'] = ('development candidate (CI below 0)' if p and p['ci95'][1] < 0 else 'negative: CI includes 0 or worse; recorded, no adoption')
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True); (o / 'out_player_model_hp1.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))

if __name__ == '__main__':
    main()
