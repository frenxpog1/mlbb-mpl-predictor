"""Round 480 (P2-L1/L2): verified per-map lineups and dated substitutions, with provenance. Read-only on raw data.
Sources (raw, untouched):
  hub  = MLBBHub API snapshot /mnt/project-files/mlbbhub/2026-12-07 (players.csv/games.csv; PH/ID S17-18, MY S18).
         Credit: Data: MLBBHub (mpl.mlbbhub.com).
  idmpl = id-mpl.com match pages, data/multi_league/idmpl_2026-12-05 (MPL ID S9-S18; links.csv gives date + Liquipedia id).
A lineup is the set of players listed for a team on one map. Status per row:
  verified    = 5 players, and a second independent source agrees (same date, team, game) - only ID S17-18 can have this
  single      = 5 players from one source, no second source (not contradicted)
  conflict    = both sources list the map but the 5-player sets differ (kept, both versions written, never merged)
  incomplete  = fewer than 5 players listed (unknown slot flagged, not filled)
  undated     = no date in the source (idmpl pages that did not link to Liquipedia)
  label_swap_suspect = the team is listed with the 5 players its opponent fields in the same series (source swapped
               the team labels on that map); kept, excluded from substitutions
  foreign_lineup_suspect = at most 1 of the 5 ever plays for this team in that season outside this match (e.g. MLBBHub
               TNC vs Twisted Minds 2026-04-18 game 1); kept, excluded from substitutions
Names are compared case/punctuation-insensitively only; different spellings are NOT merged (flagged in name_variants.csv).
Substitutions: a player who appears in a team's map lineup and was not in its previous map lineup (same source, same
team, ordered by date, series, game). within_series=1 when the change happened between maps of one series.
Draft order: neither source has pick order (MLBBHub: wiki slot order; id-mpl: role order) -> draft_order_known=0 always.
Usage (from v2/): python3 -I tools/p2_lineups.py [--out /mnt/project-files/research_state/p2_lineups]"""
import argparse, collections, csv, hashlib, json, re
from pathlib import Path
V2 = Path(__file__).resolve().parents[1]
import os
# Round 482 (audit 2 bug 8): paths are configurable. MLBBHub data: run tools/mlbbhub_fetch.py + mlbbhub_flatten.py
# (free API, credit 'Data: MLBBHub (mpl.mlbbhub.com)'); id-mpl.com pages: v2/idmpl_import.py. Neither is in the public repo.
HUB = Path(os.environ.get('MLBB_HUB_DIR', '/mnt/project-files/mlbbhub/2026-12-07'))
IDM = Path(os.environ.get('MLBB_IDMPL_DIR', str(V2 / 'data/multi_league/idmpl_2026-12-05')))
OUT_DEFAULT = os.environ.get('MLBB_LINEUPS_DIR', '/mnt/project-files/research_state/p2_lineups')


def need(path, how):
    if not Path(path).exists(): raise SystemExit(f'missing input {path}\n  {how}')
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def similar(a, b):
    """Possible rename/sponsor tag (e.g. 'superkyy' vs 'kyy', 'muezza' vs 'muezzaa'): flagged for review, never merged."""
    import difflib
    return (len(min(a, b, key=len)) >= 3 and (a in b or b in a)) or difflib.SequenceMatcher(None, a, b).ratio() >= .85
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]

def load_hub():
    G = {(r['match_id'], r['game']): r for r in csv.DictReader(open(HUB / 'games.csv'))}
    S = {r['match_id']: r for r in csv.DictReader(open(HUB / 'series.csv'))}
    by = collections.defaultdict(list)
    for r in csv.DictReader(open(HUB / 'players.csv')): by[(r['match_id'], r['game'], r['team'])].append(r)
    out = []
    for (m, g, t), ps in by.items():
        s = S.get(m, {}); gm = G.get((m, g), {})
        out.append(dict(source='hub', source_match=m, series_ref=m, league=f"MPL {ps[0]['region'].upper()}", season=ps[0]['season'],
                        stage=s.get('stage', ''), date=ps[0]['date'], date_source='mlbbhub match date', game=int(g), team=t,
                        opponent=(gm.get('team_b') if gm.get('team_a') == t else gm.get('team_a', '')),
                        players=[p['player'] for p in sorted(ps, key=lambda p: int(p['slot'] or 0))],
                        heroes=[p['hero'] for p in sorted(ps, key=lambda p: int(p['slot'] or 0))],
                        player_ids=[p['player_id'] for p in ps]))
    return out

def load_idmpl():
    L = {r['match_id']: r for r in csv.DictReader(open(IDM / 'links.csv'))}
    G = {(r['match_id'], r['game']): r for r in csv.DictReader(open(IDM / 'games.csv'))}
    by = collections.defaultdict(list)
    for r in csv.DictReader(open(IDM / 'players.csv')): by[(r['match_id'], r['game'], r['team'])].append(r)
    out = []
    for (m, g, t), ps in by.items():
        l = L.get(m, {}); gm = G.get((m, g), {}); sea = re.search(r'Season (\d+)', l.get('tournament', ''))
        opp = gm.get('team_right') if gm.get('team_left') == t else gm.get('team_left', '')
        out.append(dict(source='idmpl', source_match=m, series_ref=l.get('series_id', ''), league='MPL ID',
                        season=sea.group(1) if sea else '', stage='', date=l.get('day', ''),
                        date_source='Liquipedia series date via links.csv' if l.get('day') else '', game=int(g), team=t,
                        opponent=opp or '', players=[p['player'] for p in ps], heroes=[p['hero'] for p in ps], player_ids=[]))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=OUT_DEFAULT); a = ap.parse_args()
    need(HUB / 'players.csv', 'set MLBB_HUB_DIR to a flattened MLBBHub snapshot (tools/mlbbhub_fetch.py, tools/mlbbhub_flatten.py)')
    need(IDM / 'players.csv', 'set MLBB_IDMPL_DIR to the id-mpl.com import (v2/idmpl_import.py)')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = load_hub() + load_idmpl()
    key = lambda r: (r['date'], r['team'], r['opponent'], r['game'])
    idx = collections.defaultdict(dict)
    for r in rows:
        if r['date']: idx[key(r)][r['source']] = r
    for r in rows:
        other = idx.get(key(r), {}).get('idmpl' if r['source'] == 'hub' else 'hub') if r['date'] else None
        r['second_source'] = other['source_match'] if other else ''
        if len(r['players']) < 5: r['status'] = 'incomplete'
        elif not r['date']: r['status'] = 'undated'
        elif other and len(other['players']) == 5:
            r['status'] = 'verified' if {norm(x) for x in r['players']} == {norm(x) for x in other['players']} else 'conflict'
        else: r['status'] = 'single'
    # team-label swap check: a team listed on a map with the 5 players the opponent fields on other maps of the series
    ser = collections.defaultdict(list)
    for r in rows: ser[(r['source'], r['series_ref'] or r['source_match'])].append(r)
    for grp in ser.values():
        sets = collections.defaultdict(collections.Counter)
        for r in grp: sets[r['team']][frozenset(map(norm, r['players']))] += 1
        for r in grp:
            mine = frozenset(map(norm, r['players']))
            if any(t != r['team'] and c[mine] and c[mine] >= sets[r['team']][mine] for t, c in sets.items()):
                r['status'] = 'label_swap_suspect'
    # foreign lineup check: at most 1 of the 5 players ever plays for this team (same source, season) outside this match
    pool = collections.defaultdict(collections.Counter)
    for r in rows:
        for x in r['players']: pool[(r['source'], r['team'], r['season'])][(norm(x), r['source_match'])] += 1
    for r in rows:
        if r['status'] in ('incomplete', 'label_swap_suspect', 'undated') or not r['season']: continue
        P = pool[(r['source'], r['team'], r['season'])]
        seen = {n for (n, m) in P if m != r['source_match']}
        if seen and sum(norm(x) in seen for x in r['players']) <= 1: r['status'] = 'foreign_lineup_suspect'
    rows.sort(key=lambda r: (r['source'], r['date'] or '9999', r['series_ref'], r['team'], r['game']))
    cols = ['source', 'source_match', 'series_ref', 'league', 'season', 'stage', 'date', 'date_source', 'game', 'team', 'opponent',
            'status', 'n_players', 'players', 'heroes', 'second_source', 'draft_order_known']
    with open(out / 'lineups.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, cols); w.writeheader()
        for r in rows: w.writerow({**{c: r.get(c, '') for c in cols}, 'n_players': len(r['players']), 'players': '|'.join(r['players']),
                                   'heroes': '|'.join(r['heroes']), 'draft_order_known': 0})
    # conflicts in detail
    conf = [(r, idx[key(r)]['idmpl']) for r in rows if r['source'] == 'hub' and r['status'] == 'conflict']
    with open(out / 'conflicts.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['date', 'team', 'opponent', 'game', 'hub_match', 'idmpl_match', 'hub_only', 'idmpl_only'])
        for h, i in conf:
            hs, is_ = {norm(x): x for x in h['players']}, {norm(x): x for x in i['players']}
            w.writerow([h['date'], h['team'], h['opponent'], h['game'], h['source_match'], i['source_match'],
                        '|'.join(hs[k] for k in hs.keys() - is_.keys()), '|'.join(is_[k] for k in is_.keys() - hs.keys())])
    # spelling variants (same normalised name, different raw spelling) - flagged, not merged
    sp = collections.defaultdict(collections.Counter)
    for r in rows:
        for p in r['players']: sp[norm(p)][(r['source'], p)] += 1
    with open(out / 'name_variants.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['normalised', 'spellings (source:name x count)'])
        for k, c in sorted(sp.items()):
            if len({n for _, n in c}) > 1: w.writerow([k, '; '.join(f'{s}:{n} x{v}' for (s, n), v in c.most_common())])
    # substitutions per source/team, dated rows with 5 players only
    subs = []; seqs = collections.defaultdict(list)
    for r in rows:
        if r['status'] in ('incomplete', 'undated', 'label_swap_suspect', 'foreign_lineup_suspect'): continue
        seqs[(r['source'], r['team'])].append(r)
    for (src, t), seq in seqs.items():
        seq.sort(key=lambda r: (r['date'], r['series_ref'], r['game']))
        for prev, cur in zip(seq, seq[1:]):
            P, C = {norm(x): x for x in prev['players']}, {norm(x): x for x in cur['players']}
            if P.keys() == C.keys(): continue
            subs.append(dict(source=src, team=t, league=cur['league'], season=cur['season'], date=cur['date'], series_ref=cur['series_ref'],
                             game=cur['game'], within_series=int(prev['series_ref'] == cur['series_ref']),
                             new_season=int(prev['season'] != cur['season']), players_in='|'.join(C[k] for k in C.keys() - P.keys()),
                             players_out='|'.join(P[k] for k in P.keys() - C.keys()), prev_date=prev['date'],
                             prev_ref=f"{prev['series_ref']} g{prev['game']}", lineup_status=cur['status'],
                             possible_rename=int(any(similar(i, o) for i in C.keys() - P.keys() for o in P.keys() - C.keys()))))
    with open(out / 'substitutions.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(subs[0])); w.writeheader(); w.writerows(subs)
    st = collections.Counter((r['source'], r['status']) for r in rows)
    ov = [r for r in rows if r['source'] == 'hub' and r['league'] == 'MPL ID']
    summ = dict(round=480, inputs={str(p): sha(p) for p in [HUB / 'players.csv', HUB / 'games.csv', HUB / 'series.csv', IDM / 'players.csv', IDM / 'links.csv', IDM / 'games.csv']},
                map_team_rows=len(rows), by_source_status={f'{s}/{k}': v for (s, k), v in sorted(st.items())},
                coverage={s: sorted({f"{r['league']} S{r['season']}" for r in rows if r['source'] == s and r['season']}) for s in ('hub', 'idmpl')},
                cross_source_ID_S17_18=dict(hub_rows=len(ov), matched=sum(1 for r in ov if r['second_source']),
                                            agree=sum(1 for r in ov if r['status'] == 'verified'), conflict=len(conf)),
                substitutions=dict(total=len(subs), within_series=sum(s['within_series'] for s in subs),
                                   between_series_same_season=sum(1 for s in subs if not s['within_series'] and not s['new_season']),
                                   season_change=sum(s['new_season'] for s in subs), possible_rename=sum(s['possible_rename'] for s in subs),
                                   by_source={k: sum(1 for x in subs if x['source'] == k) for k in ('hub', 'idmpl')}),
                spelling_variant_groups=sum(1 for c in sp.values() if len({n for _, n in c}) > 1),
                draft_order='unknown in both sources (hub: wiki slot order; id-mpl: role order). No pick order is inferred.',
                not_covered='PH S1-S16, MY before S18, SG, internationals: no per-map player source (Liquipedia has roster cards only).')
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps(summ, indent=1))

if __name__ == '__main__':
    main()
