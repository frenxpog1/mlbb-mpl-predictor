"""M8 tournament simulation (round 57, 2026-12-06). Monte Carlo from picks/m8_teams.csv ratings (frozen international
Elo; map chance = 1/(1+10^(-diff/400)), maps independent).
Format (GosuGamers/TheLoadout, Dec 2026): Wildcard 10 teams, two Bo1 round-robin groups of 5, winners advance, 2nd/3rd
go to a Bo5 single-elimination bracket whose winner advances (3 spots). Main stage 16 teams: Swiss, 5 rounds, Bo1
except Bo3 when a team can advance or be eliminated (as at M7), 3 wins advance / 3 losses out. Knockout 8 teams double
elimination, Bo5, grand final Bo7.
Who plays the wildcard is not known yet: by default the 13 highest-rated teams go straight to the main stage and the
rest (plus placeholder teams at the weakest rating, to make 10) play the wildcard. Put the real split in
picks/m8_participants.csv (team,stage with stage = main|wildcard) once Liquipedia lists it.
Round 58 (backtest on M4-M7, MSC 2023-26, research/2026-12-05_why_teams_win/sim_backtest.py): raw frozen ratings are
overconfident for title chances (knockout favourite averaged 63% title chance, won 2 of 8; champion log score 1.94-2.01
vs 2.24 uniform). Adding per-simulation rating noise (each team's rating + N(0, sd) once per tournament, sd 150) gives
1.70, about as good as halving rating gaps (1.67) while leaving single-series odds untouched. Default --sd 150 (chosen
on those 8 events, in-sample); --sd 0 gives the old raw numbers.
2026-12-06: picks/m8_participants.csv from esports.info.bd (11 main-stage teams, 8 of 10 wildcard teams named; 2 main and
2 wildcard slots unconfirmed, filled at the league-average default and the weakest rating). Knockout first round Bo3
(--ko-first-bo 3) per the same source.
Usage (from v2/): python -I picks/m8_sim.py [--sims 20000] [--sd 150] [--shrink 1.0]
"""
import argparse, collections, csv, random
from pathlib import Path
V = Path(__file__).resolve().parents[1]
def series(pa, bo, rng):
    if bo not in (1, 3, 5, 7) or not 0 <= pa <= 1: raise ValueError(f'bad series input p={pa!r} bo={bo!r}')  # round 483
    need = bo // 2 + 1; a = b = 0
    while a < need and b < need:
        if rng.random() < pa: a += 1
        else: b += 1
    return a == need
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sims', type=int, default=20000); ap.add_argument('--sd', type=float, default=150.)
    ap.add_argument('--shrink', type=float, default=1.0); ap.add_argument('--ko-first-bo', type=int, default=3)
    a = ap.parse_args()
    R0 = {r['team']: float(r['rating']) for r in csv.DictReader(open(V / 'picks/m8_teams.csv', encoding='utf-8'))}
    R = dict(R0)
    pf = V / 'picks/m8_participants.csv'
    if pf.exists():
        P = list(csv.DictReader(open(pf, encoding='utf-8'))); main_t = [p['team'] for p in P if p['stage'] == 'main']; wild = [p['team'] for p in P if p['stage'] == 'wildcard']
        provisional = False
    else:
        order = sorted(R, key=lambda t: -R[t]); main_t = order[:13]; wild = order[13:]; provisional = True
    low = min(R.values())
    while len(main_t) < 13: main_t.append(f'tbd main {len(main_t)}'); R0[main_t[-1]] = 0.  # unconfirmed main-stage slots: league-average default, like unrated teams
    while len(wild) < 10: wild.append(f'placeholder {len(wild)}'); R0[wild[-1]] = low
    pm = lambda x, y: 1 / (1 + 10 ** (a.shrink * (R[y] - R[x]) / 400))
    rng = random.Random(8); cnt = collections.defaultdict(collections.Counter)
    for _ in range(a.sims):
        for t in R0: R[t] = R0[t] + (rng.gauss(0, a.sd) if a.sd else 0.)
        # wildcard
        adv = []; ko = []
        for grp in (wild[0::2], wild[1::2]):
            w = collections.Counter({t: 0 for t in grp})
            for i, x in enumerate(grp):
                for y in grp[i + 1:]:
                    w[x if series(pm(x, y), 1, rng) else y] += 1
            st = sorted(grp, key=lambda t: (-w[t], rng.random())); adv.append(st[0]); ko += st[1:3]
        s1 = ko[0] if series(pm(ko[0], ko[3]), 5, rng) else ko[3]; s2 = ko[2] if series(pm(ko[2], ko[1]), 5, rng) else ko[1]
        adv.append(s1 if series(pm(s1, s2), 5, rng) else s2)
        field = main_t + adv
        for t in field: cnt[t]['main'] += 1
        # swiss
        rec = {t: [0, 0] for t in field}; out_ = []
        while any(r[0] < 3 and r[1] < 3 for r in rec.values()):
            groups = collections.defaultdict(list)
            for t, r in rec.items():
                if r[0] < 3 and r[1] < 3: groups[tuple(r)].append(t)
            for k, g in groups.items():
                rng.shuffle(g)
                for i in range(0, len(g) - 1, 2):
                    x, y = g[i], g[i + 1]; bo = 3 if 2 in k else 1
                    wx = series(pm(x, y), bo, rng); rec[x][0 if wx else 1] += 1; rec[y][1 if wx else 0] += 1
                if len(g) % 2: rec[g[-1]][0] += 1
        q = sorted([t for t, r in rec.items() if r[0] >= 3], key=lambda t: rec[t][1])[:8]
        for t in q: cnt[t]['playoffs'] += 1
        # double elimination, 8 teams, Bo5, final Bo7
        rng.shuffle(q)
        m = lambda x, y, bo=5: (x, y) if series(pm(x, y), bo, rng) else (y, x)
        ub1 = [m(q[i], q[i + 1], a.ko_first_bo) for i in range(0, 8, 2)]
        ub2 = [m(ub1[0][0], ub1[1][0]), m(ub1[2][0], ub1[3][0])]
        lb1 = [m(ub1[0][1], ub1[1][1]), m(ub1[2][1], ub1[3][1])]
        lb2 = [m(lb1[0][0], ub2[1][1]), m(lb1[1][0], ub2[0][1])]
        ubf = m(ub2[0][0], ub2[1][0]); lb3 = m(lb2[0][0], lb2[1][0]); lbf = m(lb3[0], ubf[1])
        for t in (ubf[0], lbf[0]): cnt[t]['final'] += 1
        for t in (ubf[0], ubf[1], lbf[0], lb3[1]): cnt[t]['top4'] += 1
        champ = m(ubf[0], lbf[0], 7)[0]; cnt[champ]['title'] += 1
    rows = sorted(R0, key=lambda t: -cnt[t]['title'])
    with open(V / 'picks/m8_sim.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['team', 'rating', 'main_stage', 'playoffs', 'top4', 'final', 'title', 'provisional_split', 'sd', 'shrink'])
        for t in rows:
            if t.startswith('placeholder') or t.startswith('tbd'): continue
            w.writerow([t, R0[t]] + [round(cnt[t][k] / a.sims, 3) for k in ('main', 'playoffs', 'top4', 'final', 'title')] + [provisional, a.sd, a.shrink])
    print(open(V / 'picks/m8_sim.csv').read())
if __name__ == '__main__': main()
