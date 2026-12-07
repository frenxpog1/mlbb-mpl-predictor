"""Round 8: what official per-game MPL ID data (lineups, kills, gold) adds (2026-12-05).
Data: data/multi_league/idmpl_2026-12-05 (games, players, links to Liquipedia series).
Walk-forward by Liquipedia day (page ids are only roughly chronological). Three tests:
 A  Lineup changes: maps where a team fields players outside its usual five (from its earlier games this
    tournament) vs the expectation of a team-strength model (Elo on maps, own data).
 B  Margin as information: Elo updated on a blend of the win (0/1) and a gold-difference score
    Phi(gold_diff / tau), weight w; settings chosen on the first half of tournaments, tested on the second half.
 C  Player ratings from actual lineups: team strength = mean rating of the five who play; pre-series prediction uses
    each team's most recent lineup. Same split. Compared with team Elo on the same series.
"""
import collections, csv, json, math, random
from pathlib import Path
from common import HERE, ll
import backtest as bt

D = HERE.parents[1] / 'data/multi_league/idmpl_2026-12-05'


def rd(n):
    with open(D / n, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def build():
    G, P, L = rd('games.csv'), rd('players.csv'), rd('links.csv')
    link = {int(l['match_id']): l for l in L if l['series_id']}
    pl = collections.defaultdict(list)
    for p in P: pl[(int(p['match_id']), int(p['game']))].append(p)
    matches = collections.defaultdict(list)
    for g in G:
        mid = int(g['match_id'])
        if mid not in link or not g['winner_side']: continue
        ps = pl[(mid, int(g['game']))]
        teams = {}
        for side in ('left', 'right'):
            t = g['team_' + side]; q = [x for x in ps if x['side'] == side]
            teams[side] = dict(team=f"{link[mid]['tournament']}|{t}", players=[x['player'].casefold() for x in q],
                               gold=sum(int(x['gold'] or 0) for x in q), kills=int(g['kills_' + side] or 0))
        matches[mid].append(dict(game=int(g['game']), left=teams['left'], right=teams['right'], left_won=g['winner_side'] == 'left'))
    out = []
    for mid in sorted(matches):
        gs = sorted(matches[mid], key=lambda x: x['game']); l = link[mid]
        t1 = gs[0]['left']['team'] if l['left_is_team1'] == '1' else gs[0]['right']['team']
        t2 = gs[0]['right']['team'] if l['left_is_team1'] == '1' else gs[0]['left']['team']
        maps = []
        for g in gs:
            a, b = (g['left'], g['right']) if g['left']['team'] == t1 else (g['right'], g['left'])
            won = g['left_won'] if g['left']['team'] == t1 else not g['left_won']
            maps.append(dict(a=a, b=b, y=int(won)))
        out.append(dict(mid=mid, day=l['day'], tournament=l['tournament'], t1=t1, t2=t2, maps=maps,
                        y=int(sum(m['y'] for m in maps) > len(maps) / 2), bo=3 if len(maps) <= 3 and max(sum(m['y'] for m in maps), len(maps) - sum(m['y'] for m in maps)) == 2 else 5))
    return sorted(out, key=lambda s: (s['day'], s['mid']))  # page ids are only roughly chronological


def expect(a, b):
    return 1 / (1 + 10 ** ((b - a) / 400))


def run_team(S, k=24, w=0., tau=4000., regress=0.):
    R = collections.defaultdict(float); preds = {}
    for s in S:
        preds[s['mid']] = bt.series_p(expect(R[s['t1']], R[s['t2']]), s['bo'])
        for m in s['maps']:
            e = expect(R[s['t1']], R[s['t2']])
            gd = m['a']['gold'] - m['b']['gold']
            score = (1 - w) * m['y'] + w * 0.5 * (1 + math.erf(gd / tau / math.sqrt(2)))
            R[s['t1']] += k * (score - e); R[s['t2']] -= k * (score - e)
    return preds


def run_player(S, k=24, w=0.):
    R = collections.defaultdict(float); last = {}; preds = {}
    def st(ps): return sum(R[p] for p in ps) / max(1, len(ps))
    for s in S:
        la, lb = last.get(s['t1'], []), last.get(s['t2'], [])
        preds[s['mid']] = bt.series_p(expect(st(la), st(lb)), s['bo']) if la and lb else 0.5
        for m in s['maps']:
            pa, pb = m['a']['players'], m['b']['players']
            e = expect(st(pa), st(pb)); gd = m['a']['gold'] - m['b']['gold']
            score = (1 - w) * m['y'] + w * 0.5 * (1 + math.erf(gd / 4000 / math.sqrt(2)))
            for p in pa: R[p] += k * (score - e)
            for p in pb: R[p] -= k * (score - e)
            last[s['t1']], last[s['t2']] = pa, pb
    return preds


def lineup_test(S):
    seen = collections.defaultdict(collections.Counter); n = collections.Counter(); R = collections.defaultdict(float)
    agg = collections.defaultdict(lambda: [0, 0., 0., 0])
    for s in S:
        pre = expect(R[s['t1']], R[s['t2']])
        for m in s['maps']:
            for side, t, pe, y in (('a', s['t1'], pre, m['y']), ('b', s['t2'], 1 - pre, 1 - m['y'])):
                if n[t] >= 6:
                    usual = {x for x, _ in seen[t].most_common(5)}
                    dev = min(2, len(set(m[side]['players']) - usual))
                    a = agg[dev]; a[0] += y; a[1] += pe; a[2] += pe * (1 - pe); a[3] += 1
        for m in s['maps']:
            for side, t in (('a', s['t1']), ('b', s['t2'])):
                seen[t].update(m[side]['players']); n[t] += 1
            e = expect(R[s['t1']], R[s['t2']]); R[s['t1']] += 24 * (m['y'] - e); R[s['t2']] -= 24 * (m['y'] - e)
    return {f'outside_usual_five={k}{"+" if k == 2 else ""}': dict(maps=a[3], won=a[0], expected=round(a[1], 1),
            excess_pts=round(100 * (a[0] - a[1]) / a[3], 1), z=round((a[0] - a[1]) / math.sqrt(a[2]), 2)) for k, a in sorted(agg.items())}


def main():
    S = build(); tours = []
    for s in S:
        if s['tournament'] not in tours: tours.append(s['tournament'])
    half = set(tours[:len(tours) // 2]); tune = lambda s: s['tournament'] in half
    out = dict(series=len(S), tournaments=tours, lineups=lineup_test(S))
    def score(P, sel):
        R = [s for s in S if sel(s)]
        return dict(n=len(R), acc=round(sum((P[s['mid']] > .5) == s['y'] for s in R) / len(R), 4), ll=round(sum(ll(P[s['mid']], s['y']) for s in R) / len(R), 4))
    fams = {'team_win_only': [dict(k=k) for k in (16, 24, 32, 48)],
            'team_win_plus_gold': [dict(k=k, w=w, tau=t) for k in (16, 24, 32, 48) for w in (0.25, 0.5, 0.75, 1.0) for t in (2000, 4000, 8000)],
            'player_lineups_win_only': [dict(k=k) for k in (8, 16, 24, 32)],
            'player_lineups_plus_gold': [dict(k=k, w=w) for k in (8, 16, 24, 32) for w in (0.25, 0.5, 0.75)]}
    res = {}; preds = {}
    for name, grid in fams.items():
        fn = run_player if name.startswith('player') else run_team
        best = None
        for c in grid:
            P = fn(S, **c); t = score(P, tune)
            if best is None or t['ll'] < best[0]['ll']: best = (t, c, P)
        res[name] = dict(settings=best[1], tune=best[0], test=score(best[2], lambda s: not tune(s))); preds[name] = best[2]
    test = [s for s in S if not tune(s)]; rng = random.Random(8)
    for name in fams:
        if name == 'team_win_only': continue
        d = [ll(preds[name][s['mid']], s['y']) - ll(preds['team_win_only'][s['mid']], s['y']) for s in test]
        bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
        res[name]['vs_team_win_only'] = dict(d_ll=round(sum(d) / len(d), 4), ci95=[round(bs[49], 4), round(bs[1949], 4)])
    out['models'] = res
    (HERE / 'out_idmpl_tests.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
