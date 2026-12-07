"""Round 15: is drafting well a persistent team skill, and does it help BEFORE the series? (2026-12-05)
Draft edge of a map (team1 view) = w_form * form + w_counter * counter (draft_features walk, strict by day). Weights:
default = fitted on PH/ID/MY/SG maps before 2023 (clean; counter weight came out negative there), 'form_only',
or 'live_weights' (picks/draft_model.json, fitted on all years; weights only, small leak). Arg selects the variant.
Team identity = Liquipedia team key (name), across tournaments.
(1) Persistence: per team-tournament mean draft edge, first half of its maps vs second half (within season), and
    tournament t vs the same team's next tournament (season to season). Pearson r with n.
(2) Pre-series: a team's decayed mean draft edge over earlier days (half-life 180 d, shrunk with 10 pseudo-maps at 0),
    team1 minus team2, added to logit(rolling ensemble p) in a rolling logistic (test 2023-26). Tournament bootstrap.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg, rd, SNAP, Dec


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def main():
    maps = load_maps(); feat, _ = walk(maps)
    S = {s['series_id']: s for s in rd(SNAP / 'series.csv')}
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}
    R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
    # weights for the draft edge from pre-2023 maps
    Xw = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7) or int(r['year']) >= 2023: continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat: Xw.append(([mp, diff, side[k]] + feat[k][:2], int(w == 1)))
            diff += 1 if w == 1 else -1
    b = fit(np.array([x for x, _ in Xw]), np.array([y for _, y in Xw])); wf, wc = float(b[4]), float(b[5])
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'live_weights':   # weights of picks/draft_model.json (fitted on all years)
        cf = json.loads((HERE.parents[1] / 'picks/draft_model.json').read_text())['coefs']; wf, wc = cf[4], cf[5]
    if len(sys.argv) > 1 and sys.argv[1] == 'form_only': wc = 0.
    edge = {k: wf * f[0] + wc * f[1] for k, f in feat.items()}
    # (1) persistence
    tt = collections.defaultdict(list)   # (team, tournament) -> [(day, edge)]
    for m in maps:
        s = S[m['sid']]; e1 = edge[(m['sid'], m['g'])]
        for key, e_ in ((s['team1_key'].casefold(), e1), (s['team2_key'].casefold(), -e1)):
            if key: tt[(key, s['tournament'])].append((m['day'], e_))
    h1, h2 = [], []
    for k, v in tt.items():
        if len(v) >= 12:
            v.sort(); n = len(v) // 2; h1.append(np.mean([x for _, x in v[:n]])); h2.append(np.mean([x for _, x in v[n:]]))
    seq = collections.defaultdict(list)
    for (team, tour), v in tt.items():
        if len(v) >= 8: seq[team].append((min(d for d, _ in v), np.mean([x for _, x in v])))
    a1, a2 = [], []
    for team, v in seq.items():
        v.sort()
        for (_, x), (_, y) in zip(v, v[1:]): a1.append(x); a2.append(y)
    out = dict(weights=dict(form=round(wf, 3), counter=round(wc, 3)),
               persistence=dict(within_tournament=dict(n=len(h1), r=round(float(np.corrcoef(h1, h2)[0, 1]), 3)),
                                next_tournament=dict(n=len(a1), r=round(float(np.corrcoef(a1, a2)[0, 1]), 3))))
    # (2) pre-series: decayed team draft edge from earlier days
    dec = Dec(180); te_day = {}
    by_day = collections.defaultdict(list)
    for m in maps: by_day[m['day']].append(m)
    team_feat = {}
    for d in sorted(by_day):
        for m in by_day[d]:
            s = S[m['sid']]
            if m['sid'] not in team_feat:
                val = []
                for key in (s['team1_key'].casefold(), s['team2_key'].casefold()):
                    w, g = dec.get(key, d); val.append(w / (g + 10))
                team_feat[m['sid']] = val[0] - val[1]
        for m in by_day[d]:
            s = S[m['sid']]; e1 = edge[(m['sid'], m['g'])]
            for key, e_ in ((s['team1_key'].casefold(), e1), (s['team2_key'].casefold(), -e1)):
                if key:
                    w, g = dec.get(key, d); dec.v[key] = (w + e_, g + 1, d)
    X = [dict(year=int(r['year']), t=r['tournament'], y=int(r['y']), z=lg(float(r['ensemble'])), dd=team_feat.get(r['sid'], 0.))
         for r in R]
    res = collections.defaultdict(list)
    for yr in range(2023, 2027):
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        for name, f in (('ensemble (recalibrated)', lambda x: [x['z']]), ('+team draft edge', lambda x: [x['z'], x['dd']])):
            bb = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr]))
            for x in te:
                p = 1 / (1 + math.exp(-(bb[0] + bb[1:] @ np.array(f(x))))); res[name].append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
        out['coef_last'] = [round(float(v), 3) for v in bb]
    raw = [dict(t=x['t'], l=ll(1 / (1 + math.exp(-x['z'])), x['y']), a=(x['z'] > 0) == x['y']) for x in X if x['year'] >= 2023]
    res['ensemble (raw)'] = raw
    ref = 'ensemble (recalibrated)'; out['pre_series'] = {}
    for name, rows in res.items():
        o = dict(n=len(rows), ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
        if name != ref:
            by = collections.defaultdict(list)
            for a_, b_ in zip(res[ref], rows): by[a_['t']].append(b_['l'] - a_['l'])
            rng = random.Random(15); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o['d_ll'] = round(float(np.mean([b_['l'] - a_['l'] for a_, b_ in zip(res[ref], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out['pre_series'][name] = o
    import sys
    tag = sys.argv[1] if len(sys.argv) > 1 else 'pre2023_weights'
    (HERE / f'out_draft_skill_{tag}.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
