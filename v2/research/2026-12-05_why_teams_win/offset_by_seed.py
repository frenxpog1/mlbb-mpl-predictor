"""Round 63: does one league offset fit all its teams? Seed = rank of a team within its home league at an
international event, by rating at its first series of the event (as walked). Residuals of cross-region series by seed;
variant: offset applied x (1 - s) to seeds 2+ (s tuned pre-2022 on cross-region series), tested 2022-26."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); rows = []
    first = collections.defaultdict(dict)  # tournament -> team -> (home, rating)
    allteams = collections.defaultdict(list)
    for e in ev:
        if e['kind'] == 'international':
            for t, h in zip(e['teams'], e['homes']): allteams[e['tournament']].append((t, h))
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2'] and e['homes'][0] != e['homes'][1]:
            F = first[e['tournament']]
            for i in (0, 1):
                if e['teams'][i] not in F: F[e['teams'][i]] = (e['homes'][i], eng.team(e, i))
            seeds = []
            for i in (0, 1):
                h = e['homes'][i]; same = [r for t, (hh, r) in F.items() if hh == h]
                # seed among teams of same league already seen at this event (ties -> 1); later arrivals don't change it
                seeds.append(1 + sum(r > F[e['teams'][i]][1] for r in same))
            oa, ob = eng.off[eng.home[e['teams'][0]]], eng.off[eng.home[e['teams'][1]]]
            rows.append(dict(year=e['day'][:4], t=e['tournament'], y=int(e['s1'] > e['s2']), bo=max(e['bo'], 1),
                             d=eng.team(e, 0) - eng.team(e, 1), x=oa * (seeds[0] > 1) - ob * (seeds[1] > 1), seeds=seeds,
                             strong=[oa > ob, ob > oa]))
        eng.update(e)
    cl = lambda p: min(max(p, 1e-6), 1 - 1e-6)
    P = lambda r, s: cl(bt.series_p(1 / (1 + 10 ** (-(r['d'] - s * r['x']) / 400)), r['bo']))
    nll = lambda r, s: -(r['y'] * math.log(P(r, s)) + (1 - r['y']) * math.log(1 - P(r, s)))
    # residuals: team from the stronger-offset league, by its seed
    res = {}
    for name, f in (('strong_seed1', lambda r, i: r['strong'][i] and r['seeds'][i] == 1), ('strong_seed2+', lambda r, i: r['strong'][i] and r['seeds'][i] > 1)):
        pr = []; w = []
        for r in rows:
            for i in (0, 1):
                if f(r, i):
                    p = P(r, 0); pr.append(p if i == 0 else 1 - p); w.append(r['y'] if i == 0 else 1 - r['y'])
        res[name] = dict(n=len(pr), mean_p=round(sum(pr) / len(pr), 3), win=round(sum(w) / len(w), 3))
    tune = [r for r in rows if r['year'] < '2022']; test = [r for r in rows if r['year'] >= '2022']
    S = [-.5, -.25, 0, .25, .5, .75, 1.]
    s = min(S, key=lambda s: sum(nll(r, s) for r in tune))
    by = collections.defaultdict(list)
    for r in test: by[r['t']].append(nll(r, s) - nll(r, 0))
    T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(7); bs = []
    for _ in range(2000):
        x = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(x) / len(x))
    bs.sort()
    out = dict(n_tune=len(tune), n_test=len(test), residuals_all_years=res,
               residuals_test={k: v for k, v in res.items()}, tune_ll={s_: round(sum(nll(r, s_) for r in tune) / len(tune), 4) for s_ in S},
               test_ll={s_: round(sum(nll(r, s_) for r in test) / len(test), 4) for s_ in S}, chosen=s, d_ll=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)],
               acc0=round(sum((P(r, 0) > .5) == r['y'] for r in test) / len(test), 4), acc_s=round(sum((P(r, s) > .5) == r['y'] for r in test) / len(test), 4))
    (H / 'out_offset_by_seed.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
