"""Round 76: results between MPL teams outside MPL (third layer, tiers S/A/B, dated) as extra evidence in the own-league
Elo. A third-layer series counts only if both teams map (normalised name) to keys of the same MPL seen in the last
240 days; each map result updates their ratings with k*w. w chosen on years before each test year; test 2023-26."""
import collections, csv, json, math, random, re, sys
from datetime import date
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
MORE = V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
def norm(n):
    n = n.casefold(); n = re.sub(r'\b(esports?|e-sports|gaming|team|club|official|ph|id|my|sg)\b', ' ', n)
    return re.sub(r'[^a-z0-9]', '', n)
D = lambda s: date.fromisoformat(s[:10]).toordinal()
def run(w):
    LS = sorted((s for s in csv.DictReader(open(MORE / 'series.csv', encoding='utf-8')) if s['date'] and s['tier'][:1] in 'SAB' and s['score1'].isdigit() and s['score2'].isdigit()), key=lambda s: s['date'])
    ev = bt.load(); own = {lg: bt.Engine(scope='league', league=lg, **s) for lg, s in SET.items()}
    cur = {lg: {} for lg in SET}; j = 0; seen = collections.Counter(); rows = []; used = collections.Counter()
    for e in ev:
        while j < len(LS) and LS[j]['date'][:10] < e['day']:
            s = LS[j]; j += 1; a, b = norm(s['team1_key']), norm(s['team2_key']); d = D(s['date'])
            for lg, C in cur.items():
                if a in C and b in C and C[a][0] != C[b][0] and d - C[a][1] <= 240 and d - C[b][1] <= 240:
                    used[s['date'][:4]] += 1
                    if w:
                        eng = own[lg]; ka, kb = C[a][0], C[b][0]
                        for win in [1] * int(s['score1']) + [0] * int(s['score2']):
                            res = win - bt.expect(eng.base[ka], eng.base[kb]); eng.base[ka] += eng.k * w * res; eng.base[kb] -= eng.k * w * res
                    break
        lg = e['league']
        if lg in own and e['kind'] == 'domestic' and e['s1'] != e['s2'] and e['maps']:
            p = min(max(bt.series_p(own[lg].predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
            rows.append(dict(sid=e['sid'], t=e['tournament'], year=e['day'][:4], early=min(seen[e['teams'][0]], seen[e['teams'][1]]) < 5,
                             nll=-(y * math.log(p) + (1 - y) * math.log(1 - p)), hit=(p > .5) == y))
            for t in e['teams']: seen[t] += 1
        for eng in own.values(): eng.update(e)
        if lg in own and e['kind'] == 'domestic':
            for t in e['teams']: cur[lg][norm(t.split('|', 1)[1])] = (t, D(e['day']))
    return {r['sid']: r for r in rows}, dict(used)
def main():
    WS = (0, .25, .5, 1.); res = {}; used = None
    for w in WS: res[w], u = run(w); used = used or u
    base = res[0]; test = []; chosen = {}
    for yr in ('2023', '2024', '2025', '2026'):
        w = min(WS, key=lambda w: sum(r['nll'] for r in res[w].values() if '2019' <= r['year'] < yr)); chosen[yr] = w
        test += [(res[w][s], base[s]) for s in base if base[s]['year'] == yr]
    def cmp(T):
        by = collections.defaultdict(list)
        for a, b in T: by[a['t']].append(a['nll'] - b['nll'])
        K = sorted(by); obs = sum(sum(v) for v in by.values()) / len(T); rng = random.Random(76); bs = []
        for _ in range(2000):
            x = [v for t in (rng.choice(K) for _ in K) for v in by[t]]; bs.append(sum(x) / len(x))
        bs.sort(); return dict(n=len(T), d_ll=round(obs, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], acc=[round(sum(b['hit'] for _, b in T) / len(T), 4), round(sum(a['hit'] for a, _ in T) / len(T), 4)])
    out = dict(outside_series_matched_by_year=dict(sorted(used.items())), chosen=chosen, all=cmp(test), early=cmp([t for t in test if t[1]['early']]),
               ll_2023_26_by_w={w: round(sum(r['nll'] for r in res[w].values() if r['year'] >= '2023') / sum(1 for r in res[w].values() if r['year'] >= '2023'), 5) for w in WS})
    (H / 'out_outside_results.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
