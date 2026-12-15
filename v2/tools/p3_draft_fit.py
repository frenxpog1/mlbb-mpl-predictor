"""Round 488, priority 3 step B (spec: notes/PREREG_NEW_PRIORITIES_R481.md, "Priority 3" + step B note).
Draft-fit score of a locked draft = sum over team A's heroes of log p_M2(h | other 9) minus the same for team B, where
M2 is the self-supervised masked-hero embedding of tools/p3_masked_hero.py (map results never used to train it),
refit each quarter on maps strictly before the cut-off. Added as ONE term to the adopted live map model (pre-series map
logit, score, side, form, counter, stomp) on the round 159 rows; rolling by year 2023-26; series bootstrap; PH apart."""
import argparse, collections, contextlib, datetime, io, json, math, os, random, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[1]; R = V / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(V / 'tools')); sys.path.insert(0, str(R))
import p3_masked_hero as P3
SEED = 488


def side_fit(emb, own, opp):
    """Sum of log p(h | other 9) over own heroes; None if any of the 10 heroes is unknown to the model."""
    if not all(h in emb.H for h in own + opp): return None
    tot = 0.0
    for i, h in enumerate(own):
        mates = own[:i] + own[i + 1:]; ctx = set(mates + opp)
        cands = [x for x in emb.H if x not in ctx]
        tot += float(emb.logp(cands, mates, opp)[cands.index(h)])
    return tot


def draft_fit(emb, a, b):
    fa, fb = side_fit(emb, a, b), side_fit(emb, b, a)
    return None if fa is None or fb is None else fa - fb


def quarters(y0=2022, y1=2026):
    qs = [datetime.date(y, 3 * q - 2, 1).toordinal() for y in range(y0, y1 + 1) for q in (1, 2, 3, 4)]
    return list(zip(qs, qs[1:] + [datetime.date(y1 + 1, 1, 1).toordinal()]))


def live_rows():
    from common import HERE
    src = (HERE / 'side_meta.py').read_text().replace("cc=cc, sd=sd, co=co))", "cc=cc, sd=sd, co=co, k=k))")
    src = src.split("VARS = {")[0]
    with contextlib.redirect_stdout(io.StringIO()):
        g = {'__file__': str(HERE / 'side_meta.py'), '__name__': 'sm'}; exec(compile(src, 'side_meta_rows', 'exec'), g)
    return g['X'], g['E']


def roll(rows, fn, years=range(2023, 2027)):
    from live_calibration import fit
    out = []
    for yr in years:
        tr = [x for x in rows if x['year'] < yr]
        b = fit(np.array([fn(x) for x in tr]), np.array([x['y'] for x in tr]))
        out += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(fn(x)))))) for x in rows if x['year'] == yr]
    return out, b


nll = lambda y, p: -math.log(p if y else 1 - p)


def compare(A, B, seed=SEED, n=2000):
    """B vs A on the same rows: dLL = mean(nll_B - nll_A), series-cluster bootstrap CI, accuracy, calibration slope."""
    assert [id(x) for x, _ in A] == [id(x) for x, _ in B], 'rows differ'
    if not A: return None
    by = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(A, B): by[x['sid']].append(nll(x['y'], pb) - nll(x['y'], pa))
    ids = list(by); rr = random.Random(seed); tot = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rr.choice(ids) for _ in ids] for _ in range(n)))
    def slope(P):
        z = np.array([math.log(p / (1 - p)) for _, p in P]); y = np.array([x['y'] for x, _ in P]); s = 1.0
        for _ in range(50):
            p = 1 / (1 + np.exp(-s * z)); s += ((y - p) @ z) / max((p * (1 - p)) @ (z * z), 1e-9)
        return round(float(s), 3)
    acc = lambda P: round(100 * float(np.mean([(p > .5) == bool(x['y']) for x, p in P])), 2)
    return dict(n=tot, series=len(ids), dLL=round(sum(map(sum, by.values())) / tot, 5), ci=[round(bs[int(.025 * n)], 5), round(bs[int(.975 * n) - 1], 5)],
                acc=[acc(A), acc(B)], ll=[round(float(np.mean([nll(x['y'], p) for x, p in A])), 4), round(float(np.mean([nll(x['y'], p) for x, p in B])), 4)],
                slope=[slope(A), slope(B)])


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=os.environ.get('MLBB_P3_OUT', '/mnt/project-files/research_state/p3_draft'))
    args = ap.parse_args(argv)
    maps, _ = P3.load_all(); maps, dropped = P3.clean(maps); rng = np.random.default_rng(SEED)
    FIT = {}; missing = 0
    for c0, c1 in quarters():
        tr, w = P3.train_rows(maps, c0); te = [m for m in maps if m['layer'] == 'core' and c0 <= m['day'] < c1]
        if not te: continue
        emb = P3.Embed(sorted({h for m in tr for h in m['a'] + m['b']}), rng).fit(tr, w, rng)
        for m in te:
            f = draft_fit(emb, m['a'], m['b']); missing += f is None; FIT[(m['sid'], m['g'])] = 0.0 if f is None else f
        print(datetime.date.fromordinal(c0), len(tr), len(te), flush=True)
    X, E = live_rows(); rows = [x for x in X if x['k'] in FIT and x['year'] >= 2022]
    base, b0 = roll(rows, lambda x: x['z']); cand, b1 = roll(rows, lambda x: x['z'] + [FIT[x['k']]])
    lg = lambda x: E[x['sid']]['league']
    out = dict(round=488, spec='PREREG_NEW_PRIORITIES_R481.md Priority 3 step B', dropped_duplicate_hero_maps=dropped,
               maps_scored=len(FIT), fit_missing_set_to_0=missing, rows_2022_26=len(rows), all=compare(base, cand),
               last_coefs=dict(base=[round(float(v), 4) for v in b0], cand=[round(float(v), 4) for v in b1]),
               fit_only_acc=round(100 * float(np.mean([(FIT[x['k']] > 0) == bool(x['y']) for x, _ in base if FIT[x['k']] != 0])), 2))
    for L in sorted({lg(x) for x, _ in base}):
        ix = [i for i, (x, _) in enumerate(base) if lg(x) == L]; out[L] = compare([base[i] for i in ix], [cand[i] for i in ix])
    for yr in range(2023, 2027):
        ix = [i for i, (x, _) in enumerate(base) if x['year'] == yr]; out[str(yr)] = compare([base[i] for i in ix], [cand[i] for i in ix])
    c = out['all']['ci']; out['verdict'] = 'DEVELOPMENT CANDIDATE (CI below 0; not adopted)' if c[1] < 0 else 'NEGATIVE: priority 3 closes'
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / 'out_p3_draft_fit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
    return out


if __name__ == '__main__':
    main()
