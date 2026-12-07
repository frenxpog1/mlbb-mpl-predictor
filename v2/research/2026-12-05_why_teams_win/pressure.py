"""Round 98: choking under pressure (cf. Vasiliev et al., JEBO 2024: CS:GO overtime lowers player rating ~2%, accuracy
~7%). Map-level live model on domestic Bo3/5/7 (rolling ensemble pre-series map chance, score diff, side) plus pressure
terms: dec_z = decider map (both one win from the series) x pre-series map logit (does the favourite's edge shrink?);
mp = +1 if team A is one win from the series and B isn't, -1 the reverse (closing out vs facing elimination);
late_z = last third of a season (incl. playoffs) x map logit. Rolling refit by year, test 2022-26, series bootstrap.
Also internationals (pooled Elo + name link) descriptive: favourite map win rate in deciders vs other maps."""
import collections, csv, itertools, json, math, random, sys
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import lg
from live_calibration import fit
import backtest as bt
from intl_name_link import NL
ev = {e['sid']: e for e in events()}; R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
core_side = {}
try:
    from draft_features import load_maps
    core_side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in load_maps()}
except Exception: pass
def rows():
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            if sa >= need or sb >= need: break
            dec = int(sa == sb == need - 1); m = int(sa == need - 1 and sb < need - 1) - int(sb == need - 1 and sa < need - 1)
            X.append(dict(sid=(r['sid'], r['year']), year=int(r['year']), y=int(w == 1), mp=mp, dec=dec, m=m, late=int(r['phase'] == 'late'),
                          base=[mp, sa - sb, core_side.get((r['sid'], i + 1), 0)]))
            sa += w == 1; sb += w != 1
    return X
def roll(X, extra):
    P = []
    for yr in range(2022, 2027):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        Z = lambda x: x['base'] + [f(x) for f in extra]
        b = fit(np.array([Z(x) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x))))), x['y']) for x in te]
    full = fit(np.array([x['base'] + [f(x) for f in extra] for x in X]), np.array([x['y'] for x in X]))
    return P, [round(float(v), 4) for v in full]
def cmp(A, B):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(A, B): by[s].append(ll(pb, y) - ll(pa, y))
    ids = list(by); rng = random.Random(98); d = sum(sum(v) for v in by.values()) / len(A)
    bs = sorted(sum(sum(by[i]) for i in s) / sum(len(by[i]) for i in s) for s in ([rng.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(dLL=round(d, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def main():
    X = rows(); base, cb = roll(X, [])
    V = {'dec_z': [lambda x: x['dec'] * x['mp']], 'matchpoint': [lambda x: x['m']], 'late_z': [lambda x: x['late'] * x['mp']],
         'all3': [lambda x: x['dec'] * x['mp'], lambda x: x['m'], lambda x: x['late'] * x['mp']]}
    out = dict(n_maps=len(X), n_test=len(base), base_coefs=cb, base_ll=round(sum(ll(p, y) for _, p, y in base) / len(base), 5))
    for k, f in V.items():
        P, c = roll(X, f); out[k] = dict(coefs_full=c, **cmp(base, P))
    # descriptive: favourite (pre-series) map win rate by state, domestic 2022-26
    def fav(S):
        S = list(S); return dict(n=len(S), fav_p=round(sum(1 / (1 + math.exp(-abs(x['mp']))) for x in S) / max(1, len(S)), 3),
                                 fav_won=round(sum((x['y'] == 1) == (x['mp'] > 0) for x in S) / max(1, len(S)), 3))
    D = [x for x in X if x['year'] >= 2022]
    out['domestic_desc'] = dict(decider=fav(x for x in D if x['dec']), other=fav(x for x in D if not x['dec']),
                                fav_on_matchpoint=fav(x for x in D if x['m'] != 0 and (x['m'] > 0) == (x['mp'] > 0)),
                                fav_facing_elim=fav(x for x in D if x['m'] != 0 and (x['m'] > 0) != (x['mp'] > 0)))
    # internationals descriptive
    E = bt.load(); eng = NL(scope='pooled', k=32, regress=0.9, k_off=16); I = []
    for _, g in itertools.groupby(E, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] == 'international' and e['maps'] and e['bo'] in (3, 5, 7) and e['day'] >= '2022':
                pm = eng.predict(e); need = e['bo'] // 2 + 1; sa = sb = 0
                for w in e['maps']:
                    if sa >= need or sb >= need: break
                    I.append(dict(mp=lg(min(max(pm, 1e-4), 1 - 1e-4)), y=int(w == 1), dec=int(sa == sb == need - 1)))
                    sa += w == 1; sb += w != 1
        for e in g: eng.update(e)
    out['intl_desc_2022_26'] = dict(decider=fav(x for x in I if x['dec']), other=fav(x for x in I if not x['dec']))
    (HERE / 'out_pressure.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
