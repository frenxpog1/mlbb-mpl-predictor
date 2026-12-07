"""Round 69: fatigue. For each series: maps each team played earlier the same day or the previous day (m1) and in the
previous 2 days (m2), and whether its previous series (within 2 days) went the distance (dist). Domestic p = rolling
ensemble (out_rolling_predictions.csv); internationals p = pooled intl Elo. Offset-logistic on the series logit,
w per feature fitted on years before 2023, tested 2023-26; tournament bootstrap."""
import collections, csv, json, math, random, sys
from datetime import date
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
def main():
    ev = bt.load(); dom = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(H / 'out_rolling_predictions.csv'))}
    eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); hist = collections.defaultdict(list); rows = []
    D = lambda s: date.fromisoformat(s).toordinal()
    for e in ev:
        if e['maps'] and e['s1'] != e['s2']:
            p = dom.get(e['sid']) if e['kind'] == 'domestic' else (bt.series_p(eng.predict(e), max(e['bo'], 1)) if e['kind'] == 'international' else None)
            if p is not None:
                d = D(e['day']); f = []
                for t in e['teams']:
                    H_ = hist[t]; m1 = sum(n for dd, n, _ in H_ if d - dd <= 1); m2 = sum(n for dd, n, _ in H_ if d - dd <= 2)
                    dist = int(bool(H_) and d - H_[-1][0] <= 2 and H_[-1][2]); f.append((m1, m2, dist))
                p = min(max(p, 1e-4), 1 - 1e-4)
                rows.append(dict(t=e['tournament'], year=e['day'][:4], kind=e['kind'], y=int(e['s1'] > e['s2']), z=math.log(p / (1 - p)),
                                 m1=f[0][0] - f[1][0], m2=f[0][1] - f[1][1], dist=f[0][2] - f[1][2], fa=f))
            need = max(e['bo'], 1) // 2 + 1
            for t in e['teams']: hist[t].append((D(e['day']), len(e['maps']), e['bo'] >= 3 and min(e['s1'], e['s2']) == need - 1))
        if e['kind'] == 'international' or True: eng.update(e)
    nll = lambda R, w, k: -sum(r['y'] * math.log(1 / (1 + math.exp(-(r['z'] + w * r[k])))) + (1 - r['y']) * math.log(1 - 1 / (1 + math.exp(-(r['z'] + w * r[k])))) for r in R)
    W = [x / 50 for x in range(-25, 26)]; out = dict(n=len(rows), share_m1_nonzero=round(sum(r['m1'] != 0 for r in rows) / len(rows), 3))
    # descriptive: the side that played more maps in last day, win rate vs expected
    for k in ('m1', 'dist'):
        R = [r for r in rows if r[k] != 0]
        out[f'desc_{k}'] = dict(n=len(R), tired_expected=round(sum((1 / (1 + math.exp(-r['z']))) if r[k] > 0 else 1 - 1 / (1 + math.exp(-r['z'])) for r in R) / len(R), 3),
                                tired_won=round(sum(r['y'] if r[k] > 0 else 1 - r['y'] for r in R) / len(R), 3))
    tune = [r for r in rows if r['year'] < '2023']; test = [r for r in rows if r['year'] >= '2023']
    for k in ('m1', 'm2', 'dist'):
        w = min(W, key=lambda w: nll(tune, w, k)); by = collections.defaultdict(list)
        for r in test: by[r['t']].append(nll([r], w, k) - nll([r], 0, k))
        T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(12); bs = []
        for _ in range(2000):
            xx = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(xx) / len(xx))
        bs.sort(); out[k] = dict(w=w, d_ll=round(obs, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
    (H / 'out_fatigue.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
