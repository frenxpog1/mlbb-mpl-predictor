"""Round 100 (Frenx 2026-12-06): (a) teams new to an MPL with mostly unrated players (fewer than 3 carried players,
typically promoted from MDL/qualifiers) start at league average. Do they get crushed? Descriptive first-season results
vs the official ensemble, and an offset term (unrated-new-team indicator difference) fitted on earlier years, tested
2022-26, tournament bootstrap. (b) Lower tiers: does a team that adds a coach and/or a new mid between two MDL seasons
improve more than other MDL teams? Season win rate change, from transfers (pos coach/mid, dated between the seasons)."""
import collections, csv, json, math, random, re, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.casefold())
def part_a():
    ev = bt.load(); eng = {l: bt.Engine(scope='league', league=l, **s) for l, s in SET.items()}
    names = collections.defaultdict(set); flag = {}; nser = collections.Counter()
    for e in ev:
        if e['league'] in eng and e['kind'] == 'domestic':
            for i, t in enumerate(e['teams']):
                if t not in eng[e['league']].base:
                    kc = sum(p in eng[e['league']].carry for p in e['players'][i]); n = norm(t.split('|', 1)[1])
                    flag[t] = int(kc < 3 and n not in names[e['league']])
                    names[e['league']].add(n)
            f = [flag.get(t, 0) and nser[t] < 20 for t in e['teams']]
            if e['s1'] != e['s2']: flag[('sid', e['sid'])] = (int(f[0]) - int(f[1]))
            for t in e['teams']: nser[t] += 1
        for x in eng.values(): x.update(e)
    rows = []
    for r in csv.DictReader(open(H / 'out_rolling_predictions.csv', encoding='utf-8')):
        x = flag.get(('sid', r['sid']), 0); p = min(max(float(r['ensemble']), 1e-6), 1 - 1e-6)
        rows.append(dict(t=r['tournament'], year=int(r['year']), y=int(r['y']), z=math.log(p / (1 - p)), x=x, p=p))
    nll = lambda r, w: -math.log((lambda q: q if r['y'] else 1 - q)(1 / (1 + math.exp(-(r['z'] + w * r['x'])))))
    W = [i / 20 for i in range(-20, 11)]; test = []; chosen = {}
    for y in range(2022, 2027):
        w = min(W, key=lambda w: sum(nll(r, w) for r in rows if r['year'] < y)); chosen[y] = w; test += [(r, w) for r in rows if r['year'] == y]
    d = [nll(r, w) - nll(r, 0) for r, w in test]; by = collections.defaultdict(list)
    for i, (r, _) in enumerate(test): by[r['t']].append(i)
    T = sorted(by); rnd = random.Random(100)
    bs = sorted(sum(d[j] for t in ts for j in by[t]) / sum(len(by[t]) for t in ts) for ts in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    X = [r for r in rows if r['x'] != 0]
    desc = {}
    for per, sel in (('all', lambda r: True), ('2022_26', lambda r: r['year'] >= 2022)):
        S = [r for r in X if sel(r)]; exp = sum(r['p'] if r['x'] > 0 else 1 - r['p'] for r in S); won = sum(r['y'] if r['x'] > 0 else 1 - r['y'] for r in S)
        desc[per] = dict(n=len(S), newcomer_expected=round(exp / max(1, len(S)), 3), newcomer_won=round(won / max(1, len(S)), 3))
    return dict(newcomer_team_seasons=sum(1 for k, v in flag.items() if isinstance(k, str) and v), desc=desc, chosen_w=chosen,
                dLL=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)], n_test=len(test))
def part_b():
    S = list(csv.DictReader(open(V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra/series.csv', encoding='utf-8')))
    S = [s for s in S if s['tournament'].startswith('MDL/') and s['winner'] in ('1', '2') and s['date']]
    seasons = collections.defaultdict(list)
    for s in S: seasons[s['tournament']].append(s)
    rec = {}; span = {}
    for T, L in seasons.items():
        span[T] = (min(s['date'][:10] for s in L), max(s['date'][:10] for s in L))
        for s in L:
            for i, k in ((1, 'team1_key'), (2, 'team2_key')):
                x = rec.setdefault((T, norm(s[k])), [0, 0]); x[0 if s['winner'] == str(i) else 1] += 1
    TR = list(csv.DictReader(open(V / 'data/multi_league/mac_update_2026-12-06/transfers/transfers.csv', encoding='utf-8')))
    def moves(team, a, b):
        c = m = 0
        for r in TR:
            if norm(r['to_team']) == team and a < r['date'] <= b:
                pos = json.loads(r['params'] or '{}').get('pos', '')
                c |= 'coach' in pos; m |= pos == 'mid'
        return c, m
    league = lambda T: T.split('/')[1]
    order = collections.defaultdict(list)
    for T in seasons: order[league(T)].append(T)
    out = collections.defaultdict(list)
    for lg_, Ts in order.items():
        Ts = sorted(Ts, key=lambda T: span[T][0])
        for a, b in zip(Ts, Ts[1:]):
            for (T, team), (w, l) in list(rec.items()):
                if T != a or (b, team) not in rec or w + l < 4: continue
                w2, l2 = rec[(b, team)]
                if w2 + l2 < 4: continue
                c, m = moves(team, span[a][1], span[b][0])
                out['coach_and_mid' if c and m else 'coach_only' if c else 'mid_only' if m else 'neither'].append(
                    dict(team=team, from_s=a, to_s=b, wr1=w / (w + l), wr2=w2 / (w2 + l2)))
    summ = {k: dict(n=len(v), wr_before=round(sum(x['wr1'] for x in v) / len(v), 3), wr_after=round(sum(x['wr2'] for x in v) / len(v), 3),
                    change=round(sum(x['wr2'] - x['wr1'] for x in v) / len(v), 3),
                    change_if_below_half=round(sum(x['wr2'] - x['wr1'] for x in v if x['wr1'] < .5) / max(1, sum(x['wr1'] < .5 for x in v)), 3),
                    n_below_half=sum(x['wr1'] < .5 for x in v)) for k, v in out.items()}
    fuego = [x for v in out.values() for x in v if 'fuego' in x['team']]
    return dict(summary=summ, fuego=fuego)
if __name__ == '__main__':
    o = dict(a=part_a(), b=part_b()); (H / 'out_newcomers_mdl.json').write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
