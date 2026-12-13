"""Shared loader for league-pattern analysis (2026-12-05): series + maps + each team's home league."""
import collections, csv, os
from pathlib import Path
# Audit fix (2026-12-13, round 476): home league of an international team now uses only domestic rosters of
# tournaments that STARTED BEFORE the international tournament started (no future roster information). Set
# MLBB_LEGACY=1 to reproduce the pre-audit behaviour (domestic rosters within +-1 calendar year, incl. the next year).
LEGACY = os.environ.get('MLBB_LEGACY') == '1'
V = Path(__file__).resolve().parents[2]; ML = V / 'data/multi_league'
def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
FLAG = {'ph': 'MPL PH', 'id': 'MPL ID', 'my': 'MPL MY', 'sg': 'MPL SG'}
def load():
    S = rd(ML/'liquipedia_2026-12-05/series.csv'); M = rd(ML/'liquipedia_2026-12-05/maps.csv')
    R = rd(ML/'liquipedia_2026-12-05/rosters.csv'); L = rd(ML/'identity_2026-12-05/team_key_links.csv')
    P = rd(ML/'identity_2026-12-05/player_identity.csv')
    ident = {((p['roster_link'] or p['roster_name']).strip(), p['roster_flag']): p['identity'] for p in P}
    link = {(x['tournament'], x['team_key']): x['roster_card'] for x in L if x['roster_card']}
    year = {}; start = {}
    for s in S:
        if s['date']: year.setdefault(s['tournament'], s['date'][:4]); start[s['tournament']] = min(start.get(s['tournament'], '9999'), s['date'][:10])
    # player -> leagues per year from domestic main rosters
    dom = collections.defaultdict(collections.Counter)
    roster = collections.defaultdict(list)
    for r in R:
        if r['group'] != 'main': continue
        pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag']))
        roster[(r['tournament'], r['team'].strip())].append((pid, r['flag'].casefold()))
        if r['tournament'].startswith('MPL/') and pid:
            reg = r['tournament'].split('/')[1]
            lg = {'Philippines': 'MPL PH', 'Indonesia': 'MPL ID', 'Malaysia': 'MPL MY', 'MYSG': 'MPL MY/SG', 'Singapore': 'MPL SG'}.get(reg, f'MPL {reg}')
            dom[pid][(lg, year.get(r['tournament'], ''), start.get(r['tournament'], ''))] += 1
    def home(t, card):
        """Majority home league of the card's main players from earlier domestic rosters (see LEGACY above); else flags."""
        y = year.get(t, ''); t0 = start.get(t, '')
        votes = collections.Counter()
        for pid, flag in roster.get((t, card), []):
            if LEGACY:
                near = [lg for (lg, yy) in dict.fromkeys((k[0], k[1]) for k in dom.get(pid, {})) if yy and y and abs(int(yy) - int(y)) <= 1]
            else:  # only domestic tournaments that started before this one, from the previous calendar year onwards
                near = [lg for (lg, yy) in dict.fromkeys((k[0], k[1]) for k in dom.get(pid, {}) if k[2] and t0 and k[2] < t0) if yy and y and int(y) - int(yy) <= 1]
            if near: votes[collections.Counter(near).most_common(1)[0][0]] += 1
            elif flag: votes[FLAG.get(flag, 'other:' + flag)] += 0.5
        if not votes: return 'unknown'
        lg, n = votes.most_common(1)[0]
        return lg if n >= 2.5 else 'unknown'
    maps = collections.defaultdict(list)
    for m in M: maps[m['series_id']].append(m)
    out = []
    for s in S:
        if s['status'] != 'played' or s['stage_type'] != 'main': continue
        cards = [link.get((s['tournament'], s[f'team{i}_key'].strip()), '') for i in (1, 2)]
        homes = [home(s['tournament'], c) if c else 'unknown' for c in cards] if s['kind'] == 'international' else [s['league']] * 2
        players = [[pid for pid, _ in roster.get((s['tournament'], c), []) if pid][:5] if c else [] for c in cards]
        out.append(dict(s, cards=cards, homes=homes, players=players, year=(s['date'][:4] or year.get(s['tournament'], '')),
                        maps=sorted(maps[s['series_id']], key=lambda m: int(m['game_number']))))
    return out
