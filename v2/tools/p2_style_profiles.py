"""Round 485 (new priority 2, step A): playstyle profiles and their stability. Descriptive: no match outcomes are
modelled. Spec in notes/PREREG_NEW_PRIORITIES_R481.md ("Priority 2"). Profiles use only maps from earlier days;
scaling and k-means are fitted separately at each cut-off (first day of each MPL season, 2021-26).
Usage (from v2/): python3 tools/p2_style_profiles.py [--out DIR]"""
import argparse, collections, json, math, random, sys, datetime as dt
from pathlib import Path
import numpy as np
V2 = Path(__file__).resolve().parents[1]; R = V2 / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(R))
HALF, MINMAPS, FAST, K, SEEDS = 180., 10., 13.3, 4, 20
FEATS = ['p1_duration', 'p2_fast_wins', 'p3_loss_minus_win_dur', 'p4_blue_minus_red', 'p5_pool_breadth', 'p6_meta_conformity']


def parse_dur(s):
    if not s or ':' not in s: return None
    try: mm, ss = s.split(':')[:2]; return float(mm) + float(ss) / 60
    except ValueError: return None


def load():
    from draft_features import SNAP, rd
    S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
    out = []
    for m in rd(SNAP / 'maps.csv'):
        s = S.get(m['series_id'])
        if not s or not s['date'] or m['winner'] not in ('1', '2') or 'MPL' not in s['tournament'] or s.get('kind', 'domestic') == 'international': continue
        d = parse_dur(m['duration']); side = (m['team1_side'] or '').casefold()
        for i in (1, 2):
            out.append(dict(day=dt.date.fromisoformat(s['date'][:10]).toordinal(), league=s['tournament'].split('/')[1], team=s[f'team{i}_key'].casefold(),
                            won=m['winner'] == str(i), dur=d, blue=(side == 'blue') == (i == 1) if side in ('blue', 'red') else None,
                            picks=[h.strip().casefold() for h in (m[f'team{i}_picks'] or '').split('|') if h.strip()]))
    out.sort(key=lambda r: r['day']); return out


def profiles(rows, cut, lo=None):
    """Profiles of every team at cut-off day `cut` from rows with lo <= day < cut (decayed)."""
    k = math.log(2) / HALF; T = collections.defaultdict(lambda: collections.defaultdict(float)); league_picks = collections.Counter(); lp_tot = 0.
    tp = collections.defaultdict(collections.Counter)
    for r in rows:
        if r['day'] >= cut: break
        if lo is not None and r['day'] < lo: continue
        w = math.exp(-k * (cut - r['day'])); t = T[r['team']]; t['n'] += w
        if r['dur'] is not None:
            t['dn'] += w; t['d'] += w * r['dur']
            if r['won']: t['wn'] += w; t['wd'] += w * r['dur']; t['fast'] += w * (r['dur'] < FAST)
            else: t['ln'] += w; t['ld'] += w * r['dur']
        if r['blue'] is not None:
            s = 'b' if r['blue'] else 'r'; t[s + 'n'] += w; t[s + 'w'] += w * r['won']
        for h in r['picks']: tp[r['team']][h] += w; league_picks[h] += w; lp_tot += w
    allw = sum(t['wn'] for t in T.values()); fast_share = sum(t['fast'] for t in T.values()) / allw if allw else .25
    out = {}
    for team, t in T.items():
        if t['n'] < MINMAPS or t['dn'] < 3 or t['wn'] < 1 or t['ln'] < 1: continue
        pc = tp[team]; tot = sum(pc.values())
        if not tot: continue
        ent = -sum(v / tot * math.log(v / tot) for v in pc.values() if v > 0)
        br = (t['bw'] + 5) / (t['bn'] + 10) - (t['rw'] + 5) / (t['rn'] + 10)
        out[team] = [t['d'] / t['dn'], (t['fast'] + 5 * fast_share) / (t['wn'] + 5), t['ld'] / t['ln'] - t['wd'] / t['wn'], br, math.exp(ent),
                     sum(v / tot * league_picks[h] / lp_tot for h, v in pc.items())]
    return out


def kmeans(X, k, seeds):
    best = None
    for s in range(seeds):
        rng = np.random.default_rng(485 + s); C = X[rng.choice(len(X), k, replace=False)]
        for _ in range(100):
            lab = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
            C2 = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
            if np.allclose(C2, C): break
            C = C2
        inertia = ((X - C[lab]) ** 2).sum()
        if best is None or inertia < best[0]: best = (inertia, lab, C)
    return best[1], best[2]


def ari(a, b):
    n = len(a); ct = collections.Counter(zip(a, b)); ca = collections.Counter(a); cb = collections.Counter(b)
    c2 = lambda x: x * (x - 1) / 2
    s = sum(c2(v) for v in ct.values()); sa = sum(c2(v) for v in ca.values()); sb = sum(c2(v) for v in cb.values()); e = sa * sb / c2(n) if n > 1 else 0
    return (s - e) / (0.5 * (sa + sb) - e) if (0.5 * (sa + sb) - e) else 0.


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=str(V2 / 'research/2026-12-14_style')); a = ap.parse_args()
    from draft_features import SNAP, rd
    rows = load()
    starts = collections.defaultdict(lambda: 10 ** 9)
    for s in rd(SNAP / 'series.csv'):
        if s['date'] and 'MPL' in s['tournament'] and '/Season ' in s['tournament'] and s['date'][:4] >= '2021':
            starts[(s['tournament'].split('/')[1], s['tournament'])] = min(starts[(s['tournament'].split('/')[1], s['tournament'])], dt.date.fromisoformat(s['date'][:10]).toordinal())
    # Stability on DISJOINT windows (round 485 correction made before any outcome was used: consecutive season
    # starts share most of a 180-day decayed window, which inflates persistence). For each cut-off c (>= 120 days
    # apart): profile A from maps in [c-180, c), profile B from maps in [c, c+180); scaling and k-means fitted
    # separately in each window.
    cuts = []
    for c in sorted(set(starts.values())):
        if not cuts or c - cuts[-1] >= 120: cuts.append(c)
    res = []; same_r, diff_r, aris = [], [], []; pers = collections.defaultdict(list)
    def fit(P):
        teams = sorted(P); X = np.array([P[t] for t in teams]); mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd
        lab, C = kmeans(Z, K, SEEDS); return teams, Z, dict(zip(teams, lab.tolist())), C
    for c in cuts:
        PA, PB = profiles(rows, c, c - 180), profiles(rows, c + 180, c)
        if len(PA) < 12 or len(PB) < 12: continue
        ta, Za, la, Ca = fit(PA); tb, Zb, lb, Cb = fit(PB); common = [t for t in ta if t in lb]
        if len(common) < 8: continue
        za = {t: Za[ta.index(t)] for t in common}; zb = {t: Zb[tb.index(t)] for t in common}; rng = random.Random(c)
        for t in common:
            same_r.append(float(np.corrcoef(za[t], zb[t])[0, 1])); u = rng.choice([x for x in common if x != t]); diff_r.append(float(np.corrcoef(za[t], zb[u])[0, 1]))
            for jx, f in enumerate(FEATS): pers[f].append((za[t][jx], zb[t][jx]))
        aris.append(ari([la[t] for t in common], [lb[t] for t in common]))
        res.append(dict(cut=dt.date.fromordinal(c).isoformat(), teams_before=len(ta), teams_after=len(tb), common=len(common),
                        cluster_sizes_before=collections.Counter(la.values()).most_common(), centroids_z_before=[[round(v, 2) for v in row] for row in Ca.tolist()]))
    gap = float(np.mean(same_r) - np.mean(diff_r)); med_ari = float(np.median(aris))
    out = dict(round=485, label='DESCRIPTIVE - no outcomes used', features=FEATS, k=K, cutoffs=len(res),
               stability=dict(same_team_r=round(float(np.mean(same_r)), 3), different_team_r=round(float(np.mean(diff_r)), 3), gap=round(gap, 3),
                              n_pairs=len(same_r), median_ari=round(med_ari, 3), ari_by_cut=[round(x, 3) for x in aris]),
               gate=dict(rule='gap >= 0.2 and median ARI >= 0.2', passed=bool(gap >= .2 and med_ari >= .2)),
               feature_persistence={}, cutoff_details=res)
    out['feature_persistence'] = {f: round(float(np.corrcoef(*zip(*v))[0, 1]), 3) for f, v in pers.items()}
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True); (o / 'out_style_profiles.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'cutoff_details'}, indent=1))


if __name__ == '__main__':
    main()
