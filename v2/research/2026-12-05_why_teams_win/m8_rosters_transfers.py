"""Round 90: rosters from dated transfers for internationals with blank Liquipedia rosters (M8).
Transfer roster of team T at date D = players with a carried rating whose latest dated move before D goes to norm(T).
Backtest on past internationals (2025-26) with real roster cards: precision/recall vs the card, and series LL under
(a) card players' carry (the real-roster case), (b) team-name fallback (latest rating of the same team name, as
m8_model does now), (c) transfer roster carry (>= 3 players, else (b)). Pooled engine k32 r0.9 off16 frozen the day
before each event. Then the same for M8 now."""
import bisect, collections, csv, json, math, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from transfer_prior import load_moves, pkey, norm  # noqa: E402
KW = dict(scope='pooled', k=32, regress=0.9, k_off=16)
def troster(eng, mv, name, day):
    n = norm(name); out = []
    for p in eng.carry:
        m = mv.get(pkey(p))
        if not m: continue
        k = bisect.bisect_left(m, (day,)) - 1
        if k >= 0 and m[k][1] == n: out.append(p)
    return out
def carry_rating(eng, ps, home=None):
    known = [eng.carry[p] for p in ps if p in eng.carry]
    if len(known) < 3: return None
    h = home or collections.Counter(x[1] for x in known).most_common(1)[0][0]
    vals = [v + eng.off[hh] - eng.off[h] for v, hh in known]
    return KW['regress'] * sum(vals) / len(vals) + eng.off[h]
def main():
    mv = load_moves(); ev = bt.load()
    events = sorted({e['tournament'] for e in ev if e['kind'] == 'international' and e['day'] >= '2025-01-01'})
    res = {}; allrows = []
    for T in events:
        S = [e for e in ev if e['tournament'] == T and e['maps'] and e['s1'] != e['s2']]
        if len(S) < 10: continue
        start = min(e['day'] for e in S); eng = bt.Engine(**KW); last = {}
        for e in ev:
            if e['day'] >= start: break
            eng.update(e)
            for i in (0, 1): last[e['teams'][i].split('|', 1)[1]] = e['teams'][i]
        card = collections.defaultdict(set)
        for e in S:
            for i in (0, 1): card[e['teams'][i]].update(p for p in e['players'][i] if p)
        rat = {}; pr = []
        for t, ps in card.items():
            name = t.split('|', 1)[1]; tr = troster(eng, mv, name, start)
            inter = len(set(tr) & ps); pr.append((len(tr), len(ps), inter))
            a = carry_rating(eng, ps); key = last.get(name)
            b = KW['regress'] * eng.base[key] + eng.off[eng.home[key]] if key else None
            c = carry_rating(eng, tr)
            rat[t] = dict(a=a, b=b, c=c if c is not None else b, d=b if b is not None else c, tr=len(tr))
        rows = []
        for e in S:
            y = int(e['s1'] > e['s2']); bo = max(e['bo'], 1); r = [rat[t] for t in e['teams']]; row = dict(t=T, y=y)
            for k in ('a', 'b', 'c', 'd'):
                x0, x1 = (r[0][k] if r[0][k] is not None else 0.), (r[1][k] if r[1][k] is not None else 0.)
                p = min(max(bt.series_p(1 / (1 + 10 ** (-(x0 - x1) / 400)), bo), 1e-6), 1 - 1e-6)
                row[k] = -math.log(p if y else 1 - p); row['acc_' + k] = int((p > .5) == y)
            row['c_used'] = any(x['c'] != x['b'] for x in r); row['d_used'] = any(x['d'] != x['b'] for x in r); rows.append(row)
        allrows += rows
        tp = sum(x[2] for x in pr); res[T] = dict(series=len(rows), teams=len(card), teams_with_transfer_roster3=sum(x[0] >= 3 for x in pr),
            precision=round(tp / max(1, sum(x[0] for x in pr)), 3), recall=round(tp / max(1, sum(x[1] for x in pr)), 3),
            ll={k: round(sum(r[k] for r in rows) / len(rows), 4) for k in 'abcd'}, acc={k: round(sum(r['acc_' + k] for r in rows) / len(rows), 3) for k in 'abcd'})
    tot = dict(series=len(allrows), ll={k: round(sum(r[k] for r in allrows) / len(allrows), 4) for k in 'abcd'},
               acc={k: round(sum(r['acc_' + k] for r in allrows) / len(allrows), 4) for k in 'abcd'},
               series_where_c_differs=sum(r['c_used'] for r in allrows), series_where_d_differs=sum(r['d_used'] for r in allrows),
               d_only_rows={k: round(sum(r[k] for r in allrows if r['d_used']) / max(1, sum(r['d_used'] for r in allrows)), 4) for k in 'abd'})
    # M8 now
    eng = bt.Engine(**KW); last = {}
    for e in ev:
        eng.update(e)
        for i in (0, 1): last[e['teams'][i].split('|', 1)[1]] = (e['day'], e['teams'][i])
    m8 = []
    for r in csv.DictReader(open(V / 'picks/m8_participants.csv', encoding='utf-8')):
        t = r['team']; tr = troster(eng, mv, t, '2026-12-17'); c = carry_rating(eng, tr)
        cur = {x['team']: x for x in csv.DictReader(open(V / 'picks/m8_teams.csv', encoding='utf-8'))}.get(t, {})
        m8.append(dict(team=t, stage=r['stage'], transfer_players=[p.split(':', 1)[-1] for p in tr], transfer_rating=None if c is None else round(c, 1),
                       current_rating=cur.get('rating'), current_source=cur.get('confidence')))
    out = dict(by_event=res, total=tot, m8=m8)
    (H / 'out_m8_rosters_transfers.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
