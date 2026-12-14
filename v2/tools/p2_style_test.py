"""Round 486 (new priority 2, step B): continuous playstyle differences on top of the official ensemble. Spec fixed in
notes/PREREG_NEW_PRIORITIES_R481.md before running (clusters dropped: stability gate failed in round 485). One run.
Features: the 6 profiles of tools/p2_style_profiles.py at the series day (earlier days only), z-scaled across all
teams profiled that day; x = z(A) - z(B). logit p = logit(p_ens) + league intercept + beta . x, fitted (ridge 1.0,
offset logistic) on eligible series of earlier years only; scored 2023-26 domestic. Development data only.
Usage (from v2/): python3 tools/p2_style_test.py [--out DIR]"""
import argparse, collections, csv, json, math, random, sys, datetime as dt
from pathlib import Path
import numpy as np
V2 = Path(__file__).resolve().parents[1]; R = V2 / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(V2 / 'tools')); sys.path.insert(0, str(R))
import p2_style_profiles as S
LEAGUES = ['MPL PH', 'MPL ID', 'MPL MY', 'MPL SG']
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z)); ll = lambda p, y: -math.log(p if y else 1 - p)


def fit(Z0, X, y, ridge=1.0, iters=50):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z0 + X @ b))); g = X.T @ (y - p) - ridge * b
        H = (X * (p * (1 - p))[:, None]).T @ X + ridge * np.eye(X.shape[1]); step = np.linalg.solve(H, g); b += step
        if np.abs(step).max() < 1e-9: break
    return b


def slope(ps, ys):
    z = np.array([lg(p) for p in ps]); y = np.array(ys); b = 1.0
    for _ in range(50):
        p = 1 / (1 + np.exp(-b * z)); b += ((y - p) * z).sum() / ((p * (1 - p) * z * z).sum())
    return round(float(b), 3)


def summ(rs):
    if not rs: return None
    t = collections.defaultdict(list)
    for r in rs: t[r['tour']].append(ll(r['cand'], r['y']) - ll(r['ens'], r['y']))
    keys = list(t); rng = random.Random(486); bs = []
    for _ in range(2000):
        v = [d for k in (rng.choice(keys) for _ in keys) for d in t[k]]; bs.append(sum(v) / len(v))
    bs.sort(); n = len(rs)
    return dict(n=n, tournaments=len(keys), acc_ens=round(100 * sum((r['ens'] > .5) == r['y'] for r in rs) / n, 2),
                acc_cand=round(100 * sum((r['cand'] > .5) == r['y'] for r in rs) / n, 2),
                ll_ens=round(sum(ll(r['ens'], r['y']) for r in rs) / n, 4), ll_cand=round(sum(ll(r['cand'], r['y']) for r in rs) / n, 4),
                dLL=round(sum(ll(r['cand'], r['y']) - ll(r['ens'], r['y']) for r in rs) / n, 5), ci95=[round(bs[50], 5), round(bs[1949], 5)],
                calib_slope_ens=slope([r['ens'] for r in rs], [r['y'] for r in rs]), calib_slope_cand=slope([r['cand'] for r in rs], [r['y'] for r in rs]),
                insufficient=len(keys) < 5)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=str(V2 / 'research/2026-12-14_style')); a = ap.parse_args()
    from draft_features import SNAP, rd
    Sx = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
    P = [r for r in csv.DictReader(open(R / 'out_rolling_predictions.csv')) if r['league'] in LEAGUES and int(r['year']) >= 2021]
    rows = S.load(); byday = collections.defaultdict(list); total = collections.Counter()
    for r in P:
        s = Sx.get(r['sid'])
        if s and s['date']: byday[dt.date.fromisoformat(s['date'][:10]).toordinal()].append((r, s))
    feats = []
    for d in sorted(byday):
        prof = S.profiles(rows, d)
        if len(prof) >= 12:
            X = np.array(list(prof.values())); mu, sd = X.mean(0), X.std(0) + 1e-9
        for r, s in byday[d]:
            total[(r['league'], int(r['year']))] += 1
            a_, b_ = s['team1_key'].casefold(), s['team2_key'].casefold()
            if len(prof) < 12 or a_ not in prof or b_ not in prof: continue
            x = (np.array(prof[a_]) - mu) / sd - (np.array(prof[b_]) - mu) / sd
            feats.append(dict(sid=r['sid'], league=r['league'], year=int(r['year']), tour=r['tournament'], y=int(r['y']), ens=float(r['ensemble']), x=x))
    scored = []; coefs = {}
    for yr in range(2023, 2027):
        tr = [f for f in feats if f['year'] < yr]
        D = lambda fs: np.array([[f['league'] == l for l in LEAGUES] + list(f['x']) for f in fs], dtype=float)
        b = fit(np.array([lg(f['ens']) for f in tr]), D(tr), np.array([f['y'] for f in tr])); coefs[yr] = [round(float(v), 4) for v in b]
        te = [f for f in feats if f['year'] == yr]
        for f, z in zip(te, D(te) @ b): scored.append({**f, 'cand': sg(lg(f['ens']) + float(z)), 'x': None})
    cov = {f'{l} {y}': f"{sum(1 for r in scored if r['league'] == l and r['year'] == y)}/{total[(l, y)]}" for (l, y) in sorted(total) if y >= 2023}
    out = dict(round=486, hypothesis='NEW-2 step B (i) continuous style differences', label='DEVELOPMENT DATA - not a prospective test',
               features=S.FEATS, coef_order=LEAGUES + S.FEATS, coefs_by_year=coefs, coverage=cov, primary=summ(scored),
               by_league={l: summ([r for r in scored if r['league'] == l]) for l in LEAGUES},
               by_year={y: summ([r for r in scored if r['year'] == y]) for y in range(2023, 2027)})
    p = out['primary']; out['verdict'] = 'development candidate (CI below 0)' if p['ci95'][1] < 0 else 'negative: CI includes 0 or worse; recorded, no adoption'
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True); (o / 'out_style_test.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    main()
