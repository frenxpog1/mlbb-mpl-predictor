"""Round 97 (Frenx 2026-12-06): multi-region organisations (Aurora, Liquid, ONIC, RSG, Falcons, EVOS, Geek Fam, ...).
Hypothesis: a team with a sister team in another region is stronger than its own results say (shared scrims/info),
and a strong sister helps more. Org key = known org token in the team name. For each series: has_sister (a sister
played in another league within 200 days before) and sister_strength (sister's current pooled rating with the round-93
name link, league offset included, regressed x0.5 toward its league mean). Tests: offset-logistic terms on (1) the
official domestic ensemble logit (out_rolling_predictions.csv), w fitted on years before each test year, test
2022-26; (2) the pooled international Elo logit, same scheme. Tournament bootstrap. Also descriptive calibration."""
import collections, csv, datetime as dt, itertools, json, math, random, re, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from intl_name_link import NL  # noqa: E402
ORGS = ['onic', 'liquid', 'rsg', 'aurora', 'falcons', 'rrq', 'evos', 'geek', 'bigetron', 'btr', 'flash', 'homebois', 'smg', 'louvre',
        'aura', 'forsaken', 'echo', 'blacklist', 'tnc', 'omega', 'todak', 'alter', 'fnatic', 'bren', 'nexplay', 'dewa', 'redbull', 'secret']
ALIAS = {'fnatic': 'onic', 'bren': 'falcons', 'btr': 'bigetron'}
def org(name):
    w = re.split(r'[^a-z0-9]+', name.casefold())
    for o in ORGS:
        if o in w: return ALIAS.get(o, o)
    return None
lg = lambda p: math.log(p / (1 - p))
def fit_w(R, k):
    w = 0.
    for _ in range(30):
        g = h = 0.
        for r in R:
            z = r['z'] + w * r[k]; p = 1 / (1 + math.exp(-z)); g += (p - r['y']) * r[k]; h += p * (1 - p) * r[k] ** 2
        if h == 0: break
        w -= g / (h + 1e-9)
    return w
def nll(r, w, k):
    p = 1 / (1 + math.exp(-(r['z'] + w * r[k]))); return -math.log(p if r['y'] else 1 - p)
def evaluate(rows, keys, first=2022):
    out = {}
    for k in keys:
        test = []
        for y in range(first, 2027):
            w = fit_w([r for r in rows if r['year'] < y], k); test += [(r, w) for r in rows if r['year'] == y]
        d = [nll(r, w, k) - nll(r, 0, k) for r, w in test]; by = collections.defaultdict(list)
        for i, (r, _) in enumerate(test): by[r['t']].append(i)
        T = sorted(by); rnd = random.Random(97)
        bs = sorted(sum(d[j] for t in ts for j in by[t]) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
        nz = [i for i, (r, _) in enumerate(test) if r[k] != 0]
        out[k] = dict(n=len(test), n_nonzero=len(nz), w_full=round(fit_w(rows, k), 4), dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
                      dLL_nonzero=round(sum(d[i] for i in nz) / max(1, len(nz)), 4))
    return out
def main():
    ev = bt.load(); eng = NL(scope='pooled', k=32, regress=0.9, k_off=16)
    seen = {}  # org -> {league: (day, team key)}
    feats = {}
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if not e['maps'] or e['s1'] == e['s2']: continue
            d0 = dt.date.fromisoformat(e['day']); f = []
            for i in (0, 1):
                n = e['teams'][i].split('|', 1)[1]; o = org(n); own = e['homes'][i]; sis = []
                if o:
                    for l, (day, key) in seen.get(o, {}).items():
                        if l != own and (d0 - dt.date.fromisoformat(day)).days <= 200 and key in eng.base:
                            sis.append(eng.base[key] * 0.5 + eng.off[eng.home[key]])
                f.append((1 if sis else 0, max(sis) if sis else 0., o))
            feats[e['sid']] = dict(has=f[0][0] - f[1][0], str=(f[0][1] - f[1][1]) / 100, orgs=(f[0][2], f[1][2]), anyh=f[0][0] + f[1][0])
        for e in g:
            eng.update(e)
            if e['kind'] == 'domestic':
                for t in e['teams']:
                    o = org(t.split('|', 1)[1])
                    if o: seen.setdefault(o, {})[e['league']] = (e['day'], t)
    # domestic on official ensemble
    dom = []
    for r in csv.DictReader(open(H / 'out_rolling_predictions.csv', encoding='utf-8')):
        f = feats.get(r['sid'])
        if not f: continue
        p = min(max(float(r['ensemble']), 1e-6), 1 - 1e-6)
        dom.append(dict(t=r['tournament'], year=int(r['year']), y=int(r['y']), z=lg(p), has=f['has'], str=f['str']))
    # internationals on pooled NL walk
    eng2 = NL(scope='pooled', k=32, regress=0.9, k_off=16); intl = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2'] and e['sid'] in feats:
                p = min(max(bt.series_p(eng2.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); f = feats[e['sid']]
                intl.append(dict(t=e['tournament'], year=int(e['day'][:4]), y=int(e['s1'] > e['s2']), z=lg(p), has=f['has'], str=f['str']))
        for e in g: eng2.update(e)
    def desc(R):
        X = [r for r in R if r['has'] != 0]; exp = sum((1 / (1 + math.exp(-r['z']))) if r['has'] > 0 else 1 - 1 / (1 + math.exp(-r['z'])) for r in X)
        won = sum(r['y'] if r['has'] > 0 else 1 - r['y'] for r in X); return dict(n=len(X), sister_team_expected=round(exp / max(1, len(X)), 3), sister_team_won=round(won / max(1, len(X)), 3))
    out = dict(domestic=evaluate(dom, ('has', 'str')), international=evaluate(intl, ('has', 'str')),
               desc_domestic_all=desc(dom), desc_domestic_2022=desc([r for r in dom if r['year'] >= 2022]),
               desc_intl_all=desc(intl), desc_intl_2022=desc([r for r in intl if r['year'] >= 2022]),
               org_counts=collections.Counter(o for f in feats.values() for o in f['orgs'] if o).most_common(25))
    (H / 'out_sister_orgs.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
