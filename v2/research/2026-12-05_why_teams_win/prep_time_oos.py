"""Round 4b: is the footage/break effect real new information or just early-season under-confidence?
(1) joint fit: favourite edge x [footage z, early-season flag, long break flag]; (2) out-of-sample: fit on years
Y-3..Y-1, predict year Y, compare log loss with the ensemble. Tournament-block bootstrap."""
import collections, csv, json, math, random
import numpy as np
from common import HERE, events, ll
from prep_time import measures


def fitX(X, y):
    b = np.zeros(X.shape[1]); b[0] = 1
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b)); g = X.T @ (y - p); H = (X * (p * (1 - p))[:, None]).T @ X + 1e-3 * np.eye(len(b))
        s = np.linalg.solve(H, g); b += s
        if np.abs(s).max() < 1e-10: break
    return b


def main():
    ev = events(); M = measures(ev)
    P = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv')))
    R = []
    for r in P:
        p = float(r['ensemble']); y = int(r['y']); m = M[r['sid']]; fa = p >= .5; f = 'a' if fa else 'b'
        pf = p if fa else 1 - p; lg = math.log(pf / (1 - pf))
        R.append(dict(t=r['tournament'], year=r['year'], y=y if fa else 1 - y, pf=pf, lg=lg,
                      foot=math.log1p(m[f'foot_{f}']), early=float(r['phase'] == 'early'),
                      brk=float((m['league_break'] or 0) >= 8 or (m[f'rest_{f}'] or 99) >= 15)))
    mu = np.mean([r['foot'] for r in R]); sd = np.std([r['foot'] for r in R])
    for r in R: r['fz'] = (r['foot'] - mu) / sd
    specs = {'footage': ['fz'], 'early': ['early'], 'break': ['brk'], 'footage+early+break': ['fz', 'early', 'brk']}
    X = lambda rows, cols: np.array([[r['lg']] + [r['lg'] * r[c] for c in cols] for r in rows])
    out = {'joint_in_sample': dict(zip(['slope'] + specs['footage+early+break'],
                                       [round(float(x), 3) for x in fitX(X(R, specs['footage+early+break']), np.array([r['y'] for r in R], float))]))}
    rng = random.Random(3); out['out_of_sample'] = {}
    years = sorted({r['year'] for r in R})
    for name, cols in specs.items():
        pred = {}
        for Y in years:
            tr = [r for r in R if str(int(Y) - 3) <= r['year'] < Y]; te = [r for r in R if r['year'] == Y]
            if len(tr) < 200:
                for r in te: pred[id(r)] = r['pf']
                continue
            b = fitX(X(tr, cols), np.array([r['y'] for r in tr], float))
            for r, z in zip(te, X(te, cols) @ b): pred[id(r)] = 1 / (1 + math.exp(-z))
        by_t = collections.defaultdict(list)
        for r in R: by_t[r['t']].append(ll(pred[id(r)], r['y']) - ll(r['pf'], r['y']))
        tours = sorted(by_t); bs = sorted(sum(sum(by_t[t]) for t in k) / sum(len(by_t[t]) for t in k)
                                          for k in ([rng.choice(tours) for _ in tours] for _ in range(2000)))
        out['out_of_sample'][name] = dict(d_ll=round(sum(map(sum, by_t.values())) / len(R), 4), ci95=[round(bs[49], 4), round(bs[1949], 4)],
                                          acc=round(sum((pred[id(r)] > .5) == r['y'] for r in R) / len(R), 4))
    out['base_acc'] = round(sum(r['y'] for r in R) / len(R), 4)
    (HERE / 'out_prep_time_oos.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
