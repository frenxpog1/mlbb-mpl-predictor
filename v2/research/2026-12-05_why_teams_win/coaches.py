"""Round 5: coaches and staff (Frenx, 2026-12-05).
Staff come from Liquipedia roster cards already in our cache (group 'staff': coach, head coach, analyst, ...),
so no new fetch was needed. Coaches are linked by Liquipedia page when the identity layer knows them, else by name.
Questions:
 1. Coverage: how many team-seasons list a coach?
 2. Do coaches carry strength? Add the head coach's previous team strength and a 'new head coach' flag to the
    season-start regression (players' previous strength), fitted on 2017-22, tested on 2023-26 (R^2 gain).
 3. Is there a persistent coach effect? Residual team strength (after the player prior) on a coach's consecutive
    stints, especially when he moves to a different team; permutation test.
"""
import collections, csv, json, random
import numpy as np
from common import HERE, events
from season_start import rows_with_end
from portability import strengths
import build

V = HERE.parents[1]


def staff_map():
    R = list(csv.DictReader(open(V / 'data/multi_league/liquipedia_2026-12-05/rosters.csv', encoding='utf-8')))
    P = list(csv.DictReader(open(V / 'data/multi_league/identity_2026-12-05/player_identity.csv', encoding='utf-8')))
    ident = {((p['roster_link'] or p['roster_name']).strip(), p['roster_flag']): p['identity'] for p in P}
    out = collections.defaultdict(list)
    for r in R:
        if r['group'] != 'staff': continue
        role = r['role'].casefold()
        pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag'])) or 'name:' + r['player'].strip().casefold()
        kind = 'head' if 'coach' in role and 'assist' not in role else ('assistant' if 'coach' in role else ('analyst' if 'analyst' in role else 'other'))
        out[(r['tournament'], r['team'].strip().casefold())].append((pid, kind))
    return out


def main():
    ev = events(); st = staff_map(); rows = rows_with_end(ev); S, start, league, roster = strengths(ev)
    teams = sorted(rows, key=lambda x: rows[x]['start'])
    cov = collections.Counter(); covn = collections.Counter()
    coach_hist = collections.defaultdict(list)  # coach -> [team ids]
    for x in teams:
        t, card = x.split('|', 1); staff = st.get((t, card), [])
        heads = [p for p, k in staff if k == 'head'] or [p for p, k in staff if k == 'assistant']
        r = rows[x]; y = r['start'][:4]
        covn[(r['league'], y)] += 1; cov[(r['league'], y)] += bool(heads)
        r['coach'] = heads[0] if heads else None
        r['n_staff'] = len(staff)
    # coach features (only earlier stints that ended before this season started)
    end = collections.defaultdict(str)
    for e in ev:
        if e['kind'] == 'domestic': end[e['tournament']] = max(end[e['tournament']], e['day'])
    prev_coach_of_core = {}
    for x in teams:
        r = rows[x]; c = r['coach']
        past = [y for y in coach_hist.get(c, []) if end[y.split('|')[0]] < r['start']] if c else []
        r['coach_prev'] = S[past[-1]] if past else 0.
        r['coach_known'] = float(bool(past))
        r['coach_moved'] = float(bool(past) and past[-1].split('|', 1)[1] != x.split('|', 1)[1])
        if c: coach_hist[c].append(x)
    cols_p = ['core', 'mover', 'imp']; cols_c = cols_p + ['coach_prev', 'coach_known']
    def fit(cols, tr):
        X = np.array([[r[c] for c in cols] + [1.] for r in tr]); Y = np.array([r['y'] for r in tr])
        return np.linalg.lstsq(X, Y, rcond=None)[0]
    def r2(b, cols, te):
        X = np.array([[r[c] for c in cols] + [1.] for r in te]); Y = np.array([r['y'] for r in te])
        return 1 - float(np.var(Y - X @ b)) / float(np.var(Y))
    tr = [rows[x] for x in teams if '2017' <= rows[x]['start'][:4] <= '2022']
    te = [rows[x] for x in teams if rows[x]['start'][:4] >= '2023']
    bp, bc = fit(cols_p, tr), fit(cols_c, tr)
    out = dict(coverage={f'{lg} {y}': f'{cov[(lg, y)]}/{covn[(lg, y)]}' for lg, y in sorted(covn) if y >= '2019'},
               r2_test_players_only=round(r2(bp, cols_p, te), 3), r2_test_players_plus_coach=round(r2(bc, cols_c, te), 3),
               coach_coefs=dict(zip(cols_c + ['const'], [round(float(v), 3) for v in bc])))
    # bootstrap the R2 gain over teams in test
    rng = random.Random(5); g = []
    for _ in range(1000):
        s = [rng.choice(te) for _ in te]; g.append(r2(bc, cols_c, s) - r2(bp, cols_p, s))
    g.sort(); out['r2_gain_ci95'] = [round(g[24], 3), round(g[974], 3)]
    # persistent coach effect: residuals after the player-only prior (fitted on everything, descriptive)
    allr = [rows[x] for x in teams if rows[x]['start'][:4] >= '2017']
    ba = fit(cols_p, allr)
    for r in allr: r['res'] = r['y'] - float(np.dot(ba, [r[c] for c in cols_p] + [1.]))
    stints = collections.defaultdict(list)
    for r in allr:
        if r['coach']: stints[r['coach']].append(r)
    def pairs(moved_only):
        a, b = [], []
        for c, ss in stints.items():
            for u, v in zip(ss, ss[1:]):
                if moved_only and u['team'].split('|', 1)[1] == v['team'].split('|', 1)[1]: continue
                a.append(u['res']); b.append(v['res'])
        return a, b
    for name, mo in (('consecutive_stints', False), ('stints_after_changing_team', True)):
        a, b = pairs(mo); r = float(np.corrcoef(a, b)[0, 1]) if len(a) > 3 else None
        null = []
        for _ in range(2000):
            bb = b[:]; rng.shuffle(bb); null.append(np.corrcoef(a, bb)[0, 1])
        out[name] = dict(pairs=len(a), corr=round(r, 3), perm_p=round(sum(abs(x) >= abs(r) for x in null) / len(null), 3))
    # player-only same comparison (team residual persistence when the coach stays vs changes, same core)
    out['coaches_with_2plus_stints'] = sum(len(v) >= 2 for v in stints.values())
    (HERE / 'out_coaches.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
