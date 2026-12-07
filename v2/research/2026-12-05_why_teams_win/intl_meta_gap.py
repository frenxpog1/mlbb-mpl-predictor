"""Round 260: do international favourites lose more often when the two teams' home leagues have played different hero
metas? (R164 covered own-league meta comfort, R187 hero-pool overlap of the two orgs; this is the league-level meta
gap.) For each international series 2022-26 between teams from two different leagues: Jensen-Shannon divergence of
the two leagues' domestic pick distributions over the 120 days before the series (60 left too few: internationals fall in off-seasons) (core maps, hero_alias.canon).
Pre-series p = pooled NL engine (k32, regress 0.9, k_off 16), walk-forward. Report: favourite residual by JS tercile;
series term logit(p)*(1 + b*(js - mean)) with b fitted leave-one-tournament-out. Report only (2026-12-07)."""
import collections, datetime as dt, json, math, sys
from pathlib import Path
H = Path('.').resolve(); sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / '2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from intl_name_link import NL  # noqa: E402
from common import events  # noqa: E402
from draft_features import load_maps  # noqa: E402
from hero_alias import canon  # noqa: E402
LG = {e['sid']: e['league'] for e in events() if e['kind'] == 'domestic'}
picks = collections.defaultdict(list)  # league -> [(day, hero)]
for m in load_maps():
    L = LG.get(m['sid'])
    if L:
        for h in m['a'] + m['b']: picks[L].append((m['day'], canon(h)))
WIN = 120
def dist(L, day):
    c = collections.Counter(h for d, h in picks[L] if day - WIN <= d < day); n = sum(c.values())
    return {h: v / n for h, v in c.items()} if n >= 50 else None
def js(p, q):
    ks = set(p) | set(q); m = {k: (p.get(k, 0) + q.get(k, 0)) / 2 for k in ks}
    kl = lambda a: sum(a[k] * math.log(a[k] / m[k]) for k in ks if a.get(k, 0) > 0)
    return (kl(p) + kl(q)) / 2
ev = bt.load(); eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); rows = []
for _, g in __import__('itertools').groupby(ev, key=lambda e: e['day']):
    g = list(g)
    for e in g:
        if e['kind'] == 'international' and e['day'] >= '2022' and e['maps'] and e['s1'] != e['s2']:
            h = [eng.home[t] if t in eng.home else None for t in e['teams']]
            h = e.get('homes', h)
            if h[0] and h[1] and h[0] != h[1] and h[0] in picks and h[1] in picks:
                day = dt.date.fromisoformat(e['day']).toordinal(); a, b = dist(h[0], day), dist(h[1], day)
                if a and b:
                    p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-4), 1 - 1e-4)
                    rows.append(dict(t=e['tournament'], p=p, y=int(e['s1'] > e['s2']), js=js(a, b)))
    for e in g: eng.update(e)
n = len(rows); mu = sum(r['js'] for r in rows) / n
srt = sorted(r['js'] for r in rows); cut = [srt[n // 3], srt[2 * n // 3]]
terc = collections.defaultdict(lambda: [0, 0., 0])
for r in rows:
    k = 'low' if r['js'] < cut[0] else 'mid' if r['js'] < cut[1] else 'high'
    fav = r['p'] >= .5; terc[k][0] += 1; terc[k][1] += r['p'] if fav else 1 - r['p']; terc[k][2] += r['y'] == fav
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
def fitb(rs):
    best = min((sum(-math.log(sg(lg(r['p']) * (1 + b * (r['js'] - mu))) if r['y'] else 1 - sg(lg(r['p']) * (1 + b * (r['js'] - mu)))) for r in rs), b)
               for b in [x / 2 for x in range(-40, 41)])
    return best[1]
ts = sorted({r['t'] for r in rows}); d = []
for t in ts:
    b = fitb([r for r in rows if r['t'] != t])
    for r in rows:
        if r['t'] == t:
            q = sg(lg(r['p']) * (1 + b * (r['js'] - mu)))
            d.append((-math.log(q if r['y'] else 1 - q)) - (-math.log(r['p'] if r['y'] else 1 - r['p'])))
out = dict(n_series=n, n_tournaments=len(ts), js_mean=round(mu, 4), js_terciles=[round(c, 4) for c in cut], b_full=fitb(rows),
           favourites={k: dict(n=v[0], pred=round(v[1] / v[0], 3), won=round(v[2] / v[0], 3)) for k, v in terc.items()},
           loto_d_ll=round(sum(d) / len(d), 5))
(H / 'out_intl_meta_gap.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
