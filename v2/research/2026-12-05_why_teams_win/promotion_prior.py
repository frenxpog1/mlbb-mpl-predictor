"""Round 74: promotion prior from the third layer (liquipedia_more). A lower-tier Elo (k 32, tier weight on k:
S/A 1.0, B 0.8, C 0.6, D 0.4) over all dated third-layer series keyed by normalised team name. MPL teams new to their
league (name never seen in an earlier season of that MPL) get x = their lower-tier rating just before the series
(0 if unmatched or not new). Offset-logistic on the own-league Elo logit for each team's first 5 series:
logit p + w*(x_a - x_b)/100, w chosen on years before each test year, tested 2023-26."""
import collections, csv, json, math, random, re, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
MORE = V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
TW = {'S': 1., 'A': 1., 'B': .8, 'C': .6, 'D': .4}
def norm(n):
    n = n.casefold(); n = re.sub(r'\b(esports?|e-sports|gaming|team|club|official|ph|id|my|sg)\b', ' ', n)
    return re.sub(r'[^a-z0-9]', '', n)
def main():
    LS = sorted((s for s in csv.DictReader(open(MORE / 'series.csv', encoding='utf-8')) if s['date'] and s['winner'] in ('1', '2')), key=lambda s: s['date'])
    ev = bt.load(); own = {lg: bt.Engine(scope='league', league=lg, **s) for lg, s in SET.items()}
    lt = collections.defaultdict(float); j = 0; seen = collections.Counter(); mpl_names = collections.defaultdict(dict); rows = []
    for e in ev:
        while j < len(LS) and LS[j]['date'][:10] < e['day']:
            s = LS[j]; j += 1; a, b = norm(s['team1_key']), norm(s['team2_key'])
            if not a or not b or a == b: continue
            k = 32 * TW.get(s['tier'][:1], .4); res = (s['winner'] == '1') - 1 / (1 + 10 ** ((lt[b] - lt[a]) / 400))
            lt[a] += k * res; lt[b] -= k * res
        lg = e['league']
        if lg in own and e['kind'] == 'domestic' and e['s1'] != e['s2'] and e['maps']:
            n = min(seen[e['teams'][0]], seen[e['teams'][1]])
            if n < 5:
                p = min(max(bt.series_p(own[lg].predict(e), max(e['bo'], 1)), 1e-4), 1 - 1e-4); xs = []; new = []
                for t in e['teams']:
                    nm = norm(t.split('|', 1)[1]); first = mpl_names[lg].get(nm)
                    isnew = first is None or first == e['tournament']; new.append(isnew)
                    xs.append(lt[nm] if isnew and nm in lt else 0.)
                rows.append(dict(t=e['tournament'], year=e['day'][:4], y=int(e['s1'] > e['s2']), z=math.log(p / (1 - p)), x=(xs[0] - xs[1]) / 100,
                                 new=any(new), matched=any(v != 0 for v in xs)))
            for t in e['teams']:
                seen[t] += 1; mpl_names[lg].setdefault(norm(t.split('|', 1)[1]), e['tournament'])
        for eng in own.values(): eng.update(e)
    nll = lambda R, w: -sum(r['y'] * math.log(1 / (1 + math.exp(-(r['z'] + w * r['x'])))) + (1 - r['y']) * math.log(1 - 1 / (1 + math.exp(-(r['z'] + w * r['x'])))) for r in R)
    W = [x / 20 for x in range(-10, 21)]; test = []; chosen = {}
    for yr in ('2023', '2024', '2025', '2026'):
        w = min(W, key=lambda w: nll([r for r in rows if r['year'] < yr], w)); chosen[yr] = w; test += [(r, w) for r in rows if r['year'] == yr]
    by = collections.defaultdict(list)
    for r, w in test: by[r['t']].append(nll([r], w) - nll([r], 0))
    T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(74); bs = []
    for _ in range(2000):
        xx = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(xx) / len(xx))
    bs.sort(); M = [(r, w) for r, w in test if r['matched']]
    out = dict(lower_tier_series=len(LS), rows=len(rows), rows_with_new_team=sum(r['new'] for r in rows), rows_matched=sum(r['matched'] for r in rows),
               test_rows_matched=len(M), chosen=chosen, d_ll_all=round(obs, 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
               d_ll_matched_only=round(sum(nll([r], w) - nll([r], 0) for r, w in M) / max(len(M), 1), 4),
               full_sample_w=min(W, key=lambda w: nll(rows, w)))
    (H / 'out_promotion_prior.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
