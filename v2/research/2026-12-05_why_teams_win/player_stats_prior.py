"""Round 8b: do players' individual box-score stats from last season predict next season's team strength
better than their old team's strength alone? (2026-12-05)
Data: official MPL ID per-game stats (data/multi_league/idmpl_2026-12-05), S9-S18, linked to Liquipedia.
Target: hindsight Bradley-Terry strength of each team in season s (maps of that season).
Each team's core = its 5 most-played players in s. Features are means over the core of what those players did in
season s-1 (only MPL ID; players without an MPL ID season s-1 count as 'new', filled with the new-player mean):
  base:  old team strength, share of new players
  +margin: old team's gold difference per minute
  +indiv: kill participation, death share, damage share, gold share (each relative to their own team)
Leave-one-season-out cross-validated R2. If individual stats carry skill that team strength hides, R2 should rise.
"""
import collections, csv, json
import numpy as np
from common import HERE
from hindsight import bt_fit

D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'


def rd(n):
    with open(D / n, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def main():
    G, P, L = rd('games.csv'), rd('players.csv'), rd('links.csv')
    link = {l['match_id']: l for l in L if l['series_id']}
    season = lambda mid: int(link[mid]['tournament'].rsplit(' ', 1)[1])
    pl = collections.defaultdict(list)
    for p in P: pl[(p['match_id'], p['game'])].append(p)
    pairs = collections.defaultdict(list)            # season -> (winner, loser) maps
    tg = collections.defaultdict(lambda: collections.defaultdict(list))   # season -> team -> per-game gold diff/min
    ps = collections.defaultdict(lambda: collections.defaultdict(list))   # season -> player -> per-game dict
    games_played = collections.defaultdict(collections.Counter)           # (season, team) -> player counts
    for g in G:
        mid = g['match_id']
        if mid not in link or not g['winner_side']: continue
        s = season(mid); mins = max(int(g['duration_s'] or 0), 60) / 60
        side = {x: [p for p in pl[(mid, g['game'])] if p['side'] == x] for x in ('left', 'right')}
        if len(side['left']) != 5 or len(side['right']) != 5: continue
        tl, tr = g['team_left'], g['team_right']
        w, l = (tl, tr) if g['winner_side'] == 'left' else (tr, tl)
        pairs[s].append((w, l, 1))
        tot = {x: {k: sum(int(p[k] or 0) for p in side[x]) for k in ('kills', 'deaths', 'damage', 'gold')} for x in side}
        for x, o, t in (('left', 'right', tl), ('right', 'left', tr)):
            tg[s][t].append((tot[x]['gold'] - tot[o]['gold']) / mins)
            for p in side[x]:
                name = p['player'].casefold().replace(' ', '')
                games_played[(s, t)][name] += 1
                k, d, a = (int(p[c] or 0) for c in ('kills', 'deaths', 'assists'))
                ps[s][name].append(dict(team=t, kp=(k + a) / max(tot[x]['kills'], 1), ds=d / max(tot[x]['deaths'], 1),
                                        dmg=int(p['damage'] or 0) / max(tot[x]['damage'], 1), gold=int(p['gold'] or 0) / max(tot[x]['gold'], 1)))
    strength = {s: bt_fit(pairs[s], sorted({t for a, b, _ in pairs[s] for t in (a, b)})) for s in pairs}
    margin = {s: {t: float(np.mean(v)) for t, v in tg[s].items()} for s in tg}

    rows = []
    for (s, t), cnt in games_played.items():
        if s - 1 not in strength: continue
        core = [n for n, _ in cnt.most_common(5)]
        feats = []
        for n in core:
            prev = ps[s - 1].get(n)
            if not prev:
                feats.append(None); continue
            oldteam = collections.Counter(x['team'] for x in prev).most_common(1)[0][0]
            feats.append([strength[s - 1][oldteam], margin[s - 1][oldteam]] + [float(np.mean([x[c] for x in prev])) for c in ('kp', 'ds', 'dmg', 'gold')])
        rows.append(dict(season=s, team=t, y=strength[s][t], feats=feats))
    # fill new players with the mean of all known player-feature vectors (per season, past-only is not needed for R2 on hindsight targets)
    known = np.array([f for r in rows for f in r['feats'] if f is not None])
    fill = known.mean(0)
    X = np.array([np.mean([f if f is not None else fill for f in r['feats']], 0) for r in rows])
    new = np.array([[sum(f is None for f in r['feats']) / 5] for r in rows])
    y = np.array([r['y'] for r in rows]); S = np.array([r['season'] for r in rows])
    # individual stats measured relative to role: a player's share depends on role, so centre each by its value on old team
    sets = {'base (old team strength + new share)': np.hstack([X[:, [0]], new]),
            '+ old team gold margin': np.hstack([X[:, [0, 1]], new]),
            '+ individual shares (kp, deaths, dmg, gold)': np.hstack([X[:, [0]], new, X[:, 2:]]),
            'margin only (old team gold margin + new share)': np.hstack([X[:, [1]], new]),
            'all': np.hstack([X, new])}
    out = dict(n_team_seasons=len(rows), seasons=sorted(set(S.tolist())), results={}); err = {}
    for name, Z in sets.items():
        pred = np.zeros(len(y))
        for s in set(S.tolist()):
            tr, te = S != s, S == s
            A = np.hstack([np.ones((tr.sum(), 1)), Z[tr]])
            beta = np.linalg.lstsq(A, y[tr], rcond=None)[0]
            pred[te] = np.hstack([np.ones((te.sum(), 1)), Z[te]]) @ beta
        err[name] = (y - pred) ** 2
        r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        A = np.hstack([np.ones((len(y), 1)), Z]); beta = np.linalg.lstsq(A, y, rcond=None)[0]
        out['results'][name] = dict(cv_r2=round(float(r2), 3), coefs=[round(float(b), 3) for b in beta])
    # season-block bootstrap of the R2 gain over base
    rng = np.random.default_rng(7); seas = sorted(set(S.tolist())); base = list(sets)[0]
    for name in list(sets)[1:]:
        g = []
        for _ in range(4000):
            pick = rng.choice(seas, len(seas)); idx = np.concatenate([np.where(S == q)[0] for q in pick])
            g.append((err[base][idx].sum() - err[name][idx].sum()) / ((y[idx] - y[idx].mean()) ** 2).sum())
        out['results'][name]['r2_gain_vs_base_ci95'] = [round(float(np.percentile(g, 2.5)), 3), round(float(np.percentile(g, 97.5)), 3)]
    (HERE / 'out_player_stats_prior.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
