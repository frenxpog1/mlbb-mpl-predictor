"""Round 93: international team keys with an empty roster card (no players) start unrated (0) with home 'unknown',
even when they are a known MPL team under a shorter/longer name (e.g. MSC/2024 'bren' = MPL PH S13 'falcons ap.bren').
Fix: such a team inherits the rating and home of the most recent team key (last 270 days, any kind) whose normalised
name equals it or contains it as a whole token sequence (or vice versa). Pooled engine; 2022-26 internationals LL,
tournament bootstrap; list of linked teams."""
import collections, datetime as dt, itertools, json, math, random, re, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KW = dict(scope='pooled', k=32, regress=0.9, k_off=16)
tok = lambda s: [w for w in re.split(r'[^a-z0-9]+', s.casefold()) if w]
def contains(a, b):
    a, b = tok(a), tok(b)
    if not a or not b: return False
    if len(a) < len(b): a, b = b, a
    return any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))
class NL(bt.Engine):
    def __init__(self, **kw): super().__init__(**kw); self.lastseen = {}; self.links = []
    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base and e['kind'] == 'international' and not [p for p in e['players'][i] if p]:
            n = t.split('|', 1)[1]; d0 = dt.date.fromisoformat(e['day']); best = None
            for k, day in self.lastseen.items():
                if k.split('|', 1)[0] == t.split('|', 1)[0]: continue
                if (d0 - dt.date.fromisoformat(day)).days > 270: continue
                if contains(k.split('|', 1)[1], n) and (best is None or day > best[1]): best = (k, day)
            if best:
                k = best[0]; self.base[t], self.home[t] = self.base[k], self.home[k]; self.links.append((t, k, round(self.base[k], 1)))
        return super().team(e, i)
    def update(self, e):
        super().update(e)
        for t in e['teams']: self.lastseen[t] = e['day']
def run(ev, eng):
    rows = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                rows.append(dict(t=e['tournament'], year=e['day'][:4], y=y, p=p, l=-math.log(p if y else 1 - p)))
        for e in g: eng.update(e)
    return rows
def main():
    ev = bt.load(); A = run(ev, bt.Engine(**KW)); nl = NL(**KW); B = run(ev, nl)
    out = dict(links=nl.links)
    for per, sel in (('all', lambda r: True), ('2022_26', lambda r: r['year'] >= '2022')):
        I = [i for i, r in enumerate(A) if sel(r)]; d = [B[i]['l'] - A[i]['l'] for i in I]; by = collections.defaultdict(list)
        for j, i in enumerate(I): by[A[i]['t']].append(j)
        T = sorted(by); rnd = random.Random(93)
        bs = sorted(sum(d[j] for t in ts for j in by[t]) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
        out[per] = dict(n=len(I), ll_base=round(sum(A[i]['l'] for i in I) / len(I), 5), ll_new=round(sum(B[i]['l'] for i in I) / len(I), 5),
                        dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                        acc=[round(sum((A[i]['p'] > .5) == A[i]['y'] for i in I) / len(I), 4), round(sum((B[i]['p'] > .5) == B[i]['y'] for i in I) / len(I), 4)],
                        changed=sum(abs(B[i]['p'] - A[i]['p']) > 1e-6 for i in I))
    (H / 'out_intl_name_link.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
