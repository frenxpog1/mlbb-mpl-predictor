"""Round 236: player-hero comfort with MLBBHub per-map players (PH S17-18, MY S18, ID S17-18; credit: Data: MLBBHub
(mpl.mlbbhub.com)). Walk-forward over hub maps: per (player, hero) shrunk win rate vs the hero's own shrunk rate
(comfort = difference, pseudo-count 5), and first-time picks (player never seen on the hero in hub data).
Per map x = A's mean comfort - B's (and A first-time count - B's). Offset: live model before draft (pre + score + side +
stomp) [primary, no leakage]; secondary offset with the packaged draft stats (hero form/counters; in-sample for S17-18).
Effects: beta, series bootstrap CI, LL change. Compare R16 (ID official: null, no first-time penalty)."""
import collections, csv, json, math, random, re
src = open(__file__.replace('comfort_hub.py', 'lineup_hub.py')).read().split("if __name__ == '__subs__': raise SystemExit")[0]
g = {'__file__': __file__.replace('comfort_hub.py', 'lineup_hub.py'), '__name__': 'lineup_hub_part'}; exec(compile(src, 'lineup_hub.py', 'exec'), g)
SR, L, HERE, norm, SRC = g['SR'], g['L'], g['HERE'], g['norm'], g['SRC']
H = {}
for p in csv.DictReader(open(SRC + 'players.csv', encoding='utf-8')): H[(p['match_id'], p['game'], norm(p['player']))] = p['hero']
st, _ = L.draft_state(); n2 = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower()); HM = {}
for k in st.hero.v: HM.setdefault(n2(k), k)
sg = lambda z: 1 / (1 + math.exp(-z)); lg = lambda p: math.log(p / (1 - p))
ph = collections.defaultdict(lambda: [0, 0]); hh = collections.defaultdict(lambda: [0, 0])
R = []; cov = collections.Counter()
for x in sorted(SR, key=lambda x: (x['s']['date'] or '', x['s']['match_id'])):
    s = x['s']; bo = x['bo']; need = bo // 2 + 1; a = b = 0; prev = None
    games = sorted({k[1] for k in H if k[0] == s['match_id']}, key=int)
    for gi, row in enumerate(x['rows']):
        A, B = row['lu'].get('A'), row['lu'].get('B')
        gm = games[gi] if gi < len(games) else None
        ok = A and B and len(A) == 5 and len(B) == 5 and gm is not None
        if ok:
            hA = [H.get((s['match_id'], gm, p), '') for p in A]; hB = [H.get((s['match_id'], gm, p), '') for p in B]
            ok = all(hA) and all(hB)
        if not ok: cov['skipped_maps'] += 1
        if ok and x['pre'] is not None and a < need and b < need:
            def comf(pl, hs):
                c, ft = [], 0
                for p, h in zip(pl, hs):
                    w, n = ph[(p, h)]; W, G = hh[h]; hr = (W + 2.5) / (G + 5); c.append((w + 5 * hr) / (n + 5) - hr); ft += n == 0
                return sum(c) / 5, ft
            cA, fA = comf(A, hA); cB, fB = comf(B, hB)
            pm, last = (prev['mins'], 'A' if prev['y'] else 'B') if prev and prev['mins'] is not None else (None, None)
            p0 = L.live_odds(x['pre'], bo, a, b, row['side'], None, None, pm, last)[0]
            nA = [HM.get(n2(h)) for h in hA]; nB = [HM.get(n2(h)) for h in hB]
            p1 = L.live_odds(x['pre'], bo, a, b, row['side'], nA, nB, pm, last)[0] if all(nA) and all(nB) else p0
            R.append(dict(sid=s['match_id'], reg=s['region'], y=row['y'], p0=p0, p1=p1, comfort=cA - cB, first=fA - fB))
        if ok:
            for pl, hs, won in ((A, hA, row['y']), (B, hB, 1 - row['y'])):
                for p, h in zip(pl, hs): ph[(p, h)][0] += won; ph[(p, h)][1] += 1; hh[h][0] += won; hh[h][1] += 1
        a += row['y']; b += 1 - row['y']; prev = row
def fit(rows, off, xk):
    bb = 0.
    for _ in range(50):
        gg = hs = 0.
        for r in rows:
            q = sg(lg(min(max(r[off], 1e-6), 1 - 1e-6)) + bb * r[xk]); gg += (r['y'] - q) * r[xk]; hs += q * (1 - q) * r[xk] ** 2
        if hs == 0: return 0.
        bb += gg / (hs + 0.1)
    return bb
def ll(rows, off, xk, bb): return -sum(math.log(sg(lg(min(max(r[off], 1e-6), 1 - 1e-6)) + bb * r[xk]) if r['y'] else 1 - sg(lg(min(max(r[off], 1e-6), 1 - 1e-6)) + bb * r[xk])) for r in rows) / len(rows)
def test(rows, off, xk, n=1000):
    by = collections.defaultdict(list)
    for r in rows: by[r['sid']].append(r)
    ks = list(by); rnd = random.Random(3); bs = []
    for _ in range(n):
        rs = [r for k in (rnd.choice(ks) for _ in ks) for r in by[k]]; bs.append(fit(rs, off, xk))
    bs.sort(); bb = fit(rows, off, xk)
    # leave-one-series-out style honesty: fit on S17 maps? (few) -> report in-sample LL change and beta CI
    return dict(n=len(rows), beta=round(bb, 3), beta_ci=[round(bs[25], 3), round(bs[974], 3)], ll_change=round(ll(rows, off, xk, bb) - ll(rows, off, xk, 0.), 4))
sd = lambda v: (sum(x * x for x in v) / len(v) - (sum(v) / len(v)) ** 2) ** .5
res = dict(coverage=dict(cov, maps=len(R)), comfort_sd=round(sd([r['comfort'] for r in R]), 4), first_time_mean_abs=round(sum(abs(r['first']) for r in R) / len(R), 2),
           comfort_pre_draft_offset=test(R, 'p0', 'comfort'), first_time_pre_draft_offset=test(R, 'p0', 'first'),
           comfort_with_draft_offset=test(R, 'p1', 'comfort'), first_time_with_draft_offset=test(R, 'p1', 'first'),
           note='Positive beta on comfort = players on their proven heroes win more; negative beta on first = first-time picks lose. In-sample LL change, one parameter.')
(HERE / 'out_comfort_hub.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
