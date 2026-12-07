"""Loader for the Mac-updater snapshot (r22: data/multi_league/mac_update_2026-12-05): refreshed core layer plus the
extra layer (MDL development leagues, Snapdragon/ESL third-party, MCT circuit, SEA Games/SIBOL national).
Returns events in the same shape as ../2026-12-05_all_leagues/backtest.load(); extra events keep their own `kind`
and `league`. Extra team keys are linked to roster cards with liquipedia_identity.team_links (same rules as core).
Series without a date are dropped (513 extra, mostly open qualifiers). Only main stages, as in the core loader."""
import collections, csv, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
V = HERE.parents[1]; SNAP = V / 'data/multi_league/mac_update_2026-12-05'
sys.path.insert(0, str(V))
import liquipedia_identity as li  # noqa: E402


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def lg_of(h):
    return 'MPL MY' if h == 'MPL MY/SG' else h


def load(include_extra=True):
    P = rd(SNAP / 'identity_2026-12-05/player_identity.csv')
    ident = {((p['roster_link'] or p['roster_name']).strip(), p['roster_flag']): p['identity'] for p in P}
    out = []
    layers = [('core', SNAP / 'liquipedia_2026-12-05')] + ([('extra', SNAP / 'liquipedia_extra')] if include_extra else [])
    for name, d in layers:
        S, M, R = rd(d / 'series.csv'), rd(d / 'maps.csv'), rd(d / 'rosters.csv')
        L = rd(SNAP / 'identity_2026-12-05/team_key_links.csv') if name == 'core' else li.team_links(S, R)
        link = {(x['tournament'], x['team_key']): x['roster_card'] for x in L if x['roster_card']}
        roster = collections.defaultdict(list)
        for r in R:
            if r['group'] != 'main': continue
            pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag'])) or 'name:' + (r['player_link'] or r['player']).strip().casefold()
            roster[(r['tournament'], r['team'].strip())].append(pid)
        maps = collections.defaultdict(list)
        for m in M: maps[m['series_id']].append(m)
        for s in S:
            if s['status'] != 'played' or s['stage_type'] != 'main' or not s['date']: continue
            cards = [link.get((s['tournament'], s[f'team{i}_key'].strip()), '') for i in (1, 2)]
            ms = sorted(maps[s['series_id']], key=lambda m: int(m['game_number']))
            w = [int(m['winner']) for m in ms if m['winner'] in ('1', '2')] or [1] * int(s['score1'] or 0) + [2] * int(s['score2'] or 0)
            if not w: continue
            kind = s['kind']
            out.append(dict(day=s['date'][:10], sid=s['series_id'], tournament=s['tournament'], kind=kind,
                            league=lg_of(s['league']) if kind == 'domestic' else ('International' if kind == 'international' else s['league']),
                            season=s['season'], bo=int(s['best_of'] or 0), s1=int(s['score1'] or 0), s2=int(s['score2'] or 0), maps=w,
                            teams=[f"{s['tournament']}|{(c or k).casefold()}" for c, k in zip(cards, (s['team1_key'], s['team2_key']))],
                            players=[[p for p in roster.get((s['tournament'], c), []) if p][:5] if c else [] for c in cards],
                            homes=['?', '?'], layer=name))
    out.sort(key=lambda e: (e['day'], e['layer'] == 'extra', e['sid']))
    for i, e in enumerate(out): e['order'] = i
    return out


if __name__ == '__main__':
    ev = load()
    print(len(ev), collections.Counter((e['kind'], e['league']) for e in ev).most_common(25))
