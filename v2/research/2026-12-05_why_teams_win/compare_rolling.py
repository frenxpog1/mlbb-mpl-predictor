"""Compare two out_rolling_predictions.csv files (base, new): LL and accuracy difference per model, tournament bootstrap,
by year and league."""
import collections, csv, json, math, random, sys
b = {r['sid']: r for r in csv.DictReader(open(sys.argv[1]))}; n = {r['sid']: r for r in csv.DictReader(open(sys.argv[2]))}
S = sorted(set(b) & set(n)); L = lambda p, y: -math.log(max(1e-9, p if y else 1 - p))
out = {}
for m in ('elo', 'ensemble', 'eb_calibrated'):
    d = {s: L(float(n[s][m]), int(n[s]['y'])) - L(float(b[s][m]), int(b[s]['y'])) for s in S}
    by = collections.defaultdict(list)
    for s in S: by[b[s]['tournament']].append(d[s])
    T = sorted(by); rnd = random.Random(88); bs = sorted(sum(sum(by[t]) for t in ts) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    acc = lambda R, s: int((float(R[s][m]) > .5) == int(R[s]['y']))
    out[m] = dict(n=len(S), d_ll=round(sum(d.values()) / len(S), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                  acc=[round(sum(acc(b, s) for s in S) / len(S), 4), round(sum(acc(n, s) for s in S) / len(S), 4)],
                  by_year={y: round(sum(d[s] for s in S if b[s]['year'] == y) / sum(b[s]['year'] == y for s in S), 5) for y in sorted({b[s]['year'] for s in S})},
                  by_league={l: round(sum(d[s] for s in S if b[s]['league'] == l) / sum(b[s]['league'] == l for s in S), 5) for l in sorted({b[s]['league'] for s in S})},
                  changed=sum(abs(float(n[s][m]) - float(b[s][m])) > 1e-5 for s in S))
print(json.dumps(out, indent=1))
