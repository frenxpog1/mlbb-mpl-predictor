"""Round 78: rating teams with no international/MPL history from lower-tier results (for M8's unrated teams).
Lower-tier Elo (k 32 x tier weight) over dated liquipedia_more series by normalised name. For each international event
(kind 'international', 2019+): ratings frozen the day before (pooled intl engine, as m8_model). A team is unrated if
fewer than 3 of its listed players have a carried rating. Mapping international rating ~ a + b*LT fitted on RATED
teams of earlier events that have an LT rating; unrated teams get a + b*LT (if matched) instead of 0.
Scored on the event's series involving an unrated matched team (frozen ratings, series formula)."""
import collections, copy, csv, json, math, re, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
MORE = V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
TW = {'S': 1., 'A': 1., 'B': .8, 'C': .6, 'D': .4}
def norm(n):
    n = n.casefold(); n = re.sub(r'\b(esports?|e-sports|gaming|team|club|official|ph|id|my|sg|ar|br|tr|ru)\b', ' ', n)
    return re.sub(r'[^a-z0-9]', '', n)
def main():
    LS = sorted((s for s in csv.DictReader(open(MORE / 'series.csv', encoding='utf-8')) if s['date'] and s['winner'] in ('1', '2')), key=lambda s: s['date'])
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16)
    lt = collections.defaultdict(float); ltn = collections.Counter(); j = 0
    byT = collections.defaultdict(list)
    for e in ev:
        if e['kind'] == 'international' and e['s1'] != e['s2'] and e['maps']: byT[e['tournament']].append(e)
    starts = {T: min(x['day'] for x in E) for T, E in byT.items()}; done = set(); pairs = []; scored = []; i = 0
    for T in sorted(byT, key=lambda T: starts[T]):
        st = starts[T]
        while i < len(ev) and ev[i]['day'] < st: eng.update(ev[i]); i += 1
        while j < len(LS) and LS[j]['date'][:10] < st:
            s = LS[j]; j += 1; a, b = norm(s['team1_key']), norm(s['team2_key'])
            if not a or not b or a == b: continue
            k = 32 * TW.get(s['tier'][:1], .4); res = (s['winner'] == '1') - 1 / (1 + 10 ** ((lt[b] - lt[a]) / 400))
            lt[a] += k * res; lt[b] -= k * res; ltn[a] += 1; ltn[b] += 1
        fr = copy.deepcopy(eng); R = {}; unr = {}; L = {}
        for e in byT[T]:
            for q in (0, 1):
                t = e['teams'][q]
                if t in R: continue
                R[t] = fr.team(e, q); unr[t] = sum(p in eng.carry for p in e['players'][q]) < 3
                nm = norm(t.split('|', 1)[1]); L[t] = lt[nm] if ltn[nm] >= 5 else None
        ok = [(L[t], R[t]) for t in R if not unr[t] and L[t] is not None]
        if len(pairs) >= 15 and st >= '2019':
            A = np.array([[1, x] for x, _ in pairs]); y = np.array([r for _, r in pairs]); a, b = np.linalg.lstsq(A, y, rcond=None)[0]
            for e in byT[T]:
                if not any(unr[t] and L[t] is not None for t in e['teams']): continue
                r0 = [R[t] for t in e['teams']]; r1 = [a + b * L[t] if unr[t] and L[t] is not None else R[t] for t in e['teams']]
                y_ = int(e['s1'] > e['s2']); bo = max(e['bo'], 1)
                p0 = min(max(bt.series_p(bt.expect(*r0), bo), 1e-6), 1 - 1e-6); p1 = min(max(bt.series_p(bt.expect(*r1), bo), 1e-6), 1 - 1e-6)
                scored.append(dict(T=T, year=st[:4], y=y_, p0=p0, p1=p1, a=round(float(a), 1), b=round(float(b), 3)))
        pairs += ok
    ll = lambda p, y: -math.log(p if y else 1 - p)
    by = collections.defaultdict(list)
    for s in scored: by[s['T']].append(ll(s['p1'], s['y']) - ll(s['p0'], s['y']))
    Ts = sorted(by); import random; rng = random.Random(78); bs = []
    for _ in range(2000):
        x = [v for t in (rng.choice(Ts) for _ in Ts) for v in by[t]]; bs.append(sum(x) / len(x))
    bs.sort()
    out = dict(n_series=len(scored), n_events=len(Ts), pairs_total=len(pairs), last_map=[scored[-1]['a'], scored[-1]['b']] if scored else None,
               ll0=round(sum(ll(s['p0'], s['y']) for s in scored) / len(scored), 4), ll1=round(sum(ll(s['p1'], s['y']) for s in scored) / len(scored), 4),
               acc0=round(sum((s['p0'] > .5) == s['y'] for s in scored) / len(scored), 4), acc1=round(sum((s['p1'] > .5) == s['y'] for s in scored) / len(scored), 4),
               d_ll=round(sum(sum(v) for v in by.values()) / len(scored), 4), ci=[round(bs[50], 4), round(bs[1949], 4)],
               by_year=dict(collections.Counter(s['year'] for s in scored)))
    (H / 'out_unrated_from_lower.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
