"""Model probabilities for M8 World Championship (2026-12-17 .. 2027-01-23) for the Frenx-vs-model pick log.

Frozen model (no tuning here): the international Elo with league offsets from
research/2026-12-05_all_leagues (settings k=32, regress=0.9, k_off=16, chosen on internationals before 2022;
tested 2022-26: 66.0% accuracy, 71.4% on cross-region series). It is run walk-forward through every played series
in the multi-league data. An M8 team's starting rating = regress x mean carried rating of its registered players
(each translated through his home league's offset), exactly as the engine does for any new team. Teams with fewer
than 3 known players start at 0 (league average) and are flagged LOW confidence.

Usage (from v2/):
  python -I picks/m8_model.py [--snapshot data/multi_league/mac_update_2026-12-05] [--fill path/to/frenx_picks.csv]
Writes picks/m8_teams.csv (rating, home league, known players) and picks/m8_matrix.csv (every pair: map, Bo3, Bo5,
Bo7 chance for team_a). --fill writes model_prob_a into rows of that pick file that have it empty and whose teams
are both found (by name, case-insensitive), and sets nothing else.
--sd (default 75, round 59 candidate) adds bo3/bo5/bo7_p_a_sd75 columns: series chance averaged over per-team rating
noise N(0, sd) (diff noise sd*sqrt2). Not adopted (2022-26 internationals LL -0.0046, CI incl 0); logged for the M8
prospective comparison. Original columns are unchanged and stay the pick-log default. Rerun after the Mac updater refreshes M8 rosters.
"""
import argparse, collections, csv, itertools, sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402

SETTINGS = dict(k=32, regress=0.9, k_off=16)


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def _norm(s): return ''.join(ch for ch in (s or '').casefold() if ch.isalnum())


def align(participants, roster_names):
    """Round 489: map official participant names (e.g. MLBBHub's) to snapshot roster team names. A roster name matches
    when the alphanumeric casefolded names are equal (checked first for all), or one starts with the other and the shorter has >= 6 characters
    ('leonesports' ~ 'leonesportsth'). Each roster name is used once. Returns (mapping participant -> roster name or
    None, roster names left unmatched)."""
    left = list(roster_names); out = {}
    for p in participants:                                    # pass 1: exact (normalised) names first
        hit = next((r for r in left if _norm(r) == _norm(p)), None)
        if hit is not None: out[p] = hit; left.remove(hit)
    for p in participants:                                    # pass 2: prefix matches for the rest
        if p in out: continue
        n = _norm(p)
        hit = next((r for r in left if min(len(_norm(r)), len(n)) >= 6 and (_norm(r).startswith(n) or n.startswith(_norm(r)))), None)
        out[p] = hit
        if hit is not None: left.remove(hit)
    out = {p: out[p] for p in participants}
    return out, left


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--snapshot', default=str(V / 'data/multi_league/mac_update_2026-12-05'))
    ap.add_argument('--fill'); ap.add_argument('--sd', type=float, default=75.)
    ap.add_argument('--participants', help='CSV with a team column (official names, e.g. MLBBHub); when given, the team list '
                    'is exactly these teams, matched to snapshot rosters by align()')
    a = ap.parse_args(); snap = Path(a.snapshot)
    ev = bt.load()
    eng = bt.Engine(scope='pooled', **SETTINGS)
    for e in ev:
        eng.update(e)
    ident = {((p['roster_link'] or p['roster_name']).strip(), p['roster_flag']): p['identity']
             for p in rd(snap / 'identity_2026-12-05/player_identity.csv')}
    roster = collections.defaultdict(list)
    for r in rd(snap / 'liquipedia_2026-12-05/rosters.csv'):
        if r['tournament'] != 'M8 World Championship' or r['group'] != 'main' or not r['team'].strip(): continue
        pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag'])) or 'name:' + (r['player_link'] or r['player']).strip().casefold()
        roster[r['team'].strip()].append(pid)
    # M8 rosters may still be empty placeholders: then fall back to the team's most recent rating under the same name
    last = {}
    for e in ev:
        for i in (0, 1):
            last[e['teams'][i].split('|', 1)[1]] = (e['day'], e['teams'][i])
    def by_name(t):
        n = t.casefold()
        for cand in (n, n.rsplit(' ', 1)[0], n.replace(' esports', ''), n.replace(' e-sports', ''), n.replace('team ', '')):
            if cand in last: return last[cand]
        return None
    for t in {r['team'].strip() for r in rd(snap / 'liquipedia_2026-12-05/rosters.csv') if r['tournament'] == 'M8 World Championship' and r['team'].strip()}:
        roster.setdefault(t, [])
    if a.participants:
        names = [r['team'].strip() for r in rd(Path(a.participants)) if r['team'].strip()]
        amap, unused = align(names, sorted(roster))
        print('participants matched:', {p: r for p, r in amap.items() if r and r != p}, '| no snapshot roster:',
              [p for p, r in amap.items() if r is None], '| snapshot teams dropped:', unused)
        roster = {p: (roster[r] if r else []) for p, r in amap.items()}
    teams = {}
    for t, ps in sorted(roster.items()):
        ps = [p for p in ps if p != 'name:']
        known = [eng.carry[p] for p in ps if p in eng.carry]
        if len(known) < 3 and by_name(t) and by_name(t)[0] >= '2025-09-01':  # stale names (older than ~15 months) not used
            day, key = by_name(t); home = eng.home[key]
            teams[t] = dict(team=t, rating=round(SETTINGS['regress'] * eng.base[key] + eng.off[home], 1), home=home, players=len(ps),
                            known_players=len(known), confidence=f'team name match ({key}, last played {day})')
            continue
        homes = collections.Counter(h for _, h in known)
        home = homes.most_common(1)[0][0] if homes else '?'
        if len(known) >= 3:
            vals = [v + eng.off[h] - eng.off[home] for v, h in known]
            rating = SETTINGS['regress'] * sum(vals) / len(vals) + eng.off[home]
        else:
            rating = eng.off[home] if home != '?' else 0.
        teams[t] = dict(team=t, rating=round(rating, 1), home=home, players=len(ps), known_players=len(known),
                        confidence='LOW' if len(known) < 3 else 'ok')
    out = V / 'picks'
    with open(out / 'm8_teams.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(next(iter(teams.values())))); w.writeheader()
        w.writerows(sorted(teams.values(), key=lambda x: -x['rating']))
    with open(out / 'm8_matrix.csv', 'w', newline='', encoding='utf-8') as f:
        import math, numpy as np
        X, Wt = np.polynomial.hermite_e.hermegauss(20); Wt = Wt / Wt.sum(); sdd = a.sd * math.sqrt(2)
        noisy = lambda d, b: float(sum(wt * bt.series_p(1 / (1 + 10 ** (-(d + sdd * x) / 400)), b) for x, wt in zip(X, Wt)))
        tag = f'sd{int(a.sd)}'
        w = csv.writer(f); w.writerow(['team_a', 'team_b', 'map_p_a', 'bo3_p_a', 'bo5_p_a', 'bo7_p_a', 'low_confidence']
                                      + [f'bo{b}_p_a_{tag}' for b in (3, 5, 7)])
        for x, y in itertools.permutations(sorted(teams), 2):
            p = bt.expect(teams[x]['rating'], teams[y]['rating'])
            w.writerow([x, y, round(p, 4)] + [round(bt.series_p(p, b), 3) for b in (3, 5, 7)]  # R483: map chance to 4 dp (Bo1 reads it)
                       + [int(teams[x]['confidence'] != 'ok' or teams[y]['confidence'] != 'ok')]
                       + [round(noisy(teams[x]['rating'] - teams[y]['rating'], b), 3) for b in (3, 5, 7)])
    print(f'{len(teams)} M8 teams; offsets', {k: round(v, 1) for k, v in sorted(eng.off.items(), key=lambda kv: -kv[1])})
    for t in sorted(teams.values(), key=lambda x: -x['rating']): print(t)
    if a.fill:
        rows = rd(a.fill); key = {t.casefold(): t for t in teams}; n = 0
        for r in rows:
            ta, tb = key.get(r['team_a'].strip().casefold()), key.get(r['team_b'].strip().casefold())
            if r['model_prob_a'] or not ta or not tb: continue
            p = bt.expect(teams[ta]['rating'], teams[tb]['rating'])
            r['model_prob_a'] = round(bt.series_p(p, int(r['best_of'] or 3)), 3); n += 1
        with open(a.fill, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows)
        print(f'filled model_prob_a in {n} rows')


if __name__ == '__main__':
    main()
