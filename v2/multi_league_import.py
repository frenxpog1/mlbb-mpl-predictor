"""Multi-league import (step 1): MLBBDex mirror of Liquipedia -> one normalized series/map/roster layer.

Created 2026-12-04 for Frenx's multi-league expansion (MPL ID, MY, SG, MSC, M-series).
Reads only files already in data/external/dex/ (hash-checked); writes new files only, under
data/multi_league/dex_2026-12-04/. Nothing here is admitted to training: the PH pipeline,
curated layers and model bundles are untouched.

The output schema is the one the Liquipedia api.php adapter (to be written once Frenx's Mac fetch
exists) must also produce, so both sources can be compared row by row.

Checks are recorded, never silently fixed:
  * series score == count of listed map winners; game numbers 1..n with no gaps
  * winner field agrees with score; winner reached ceil(best_of/2)
  * 5 picks per side per map; known hero names (dex hero table)
  * no duplicate series (same tournament, date, team pair)
  * both teams are registered participants of the tournament
  * dex tournament summary (esports.json) series/map totals and bracket scores agree with the pages
  * MPL PH S18 agrees with our official PH fixture set (an independent source) on date, teams, score

Usage: python -I multi_league_import.py  (from v2/)
"""
import collections
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path

V = Path(__file__).resolve().parent
EXT = V / 'data/external/dex'
OUT = V / 'data/multi_league/dex_2026-12-04'
BLOBS = {'esports.json': 'bc98645029d2c838f7c1bbafa083b59888032e32',
         'esports-cache.json': 'ccbd7a323df85263ee615000e49d7f5e0e727c6b'}
LP = 'https://liquipedia.net/mobilelegends/'
MANILA = datetime.timezone(datetime.timedelta(hours=8))

# Which tournament each cached page belongs to, and its league. International events link the leagues.
TOURNAMENTS = {
    'MPL/Indonesia/Season 18': dict(league='MPL ID', kind='domestic', season=18),
    'MPL/Malaysia/Season 18': dict(league='MPL MY', kind='domestic', season=18),
    'MPL/Philippines/Season 18': dict(league='MPL PH', kind='domestic', season=18),
    'MSC/2026': dict(league='International', kind='international', season=None),
    'M7 World Championship': dict(league='International', kind='international', season=None),
    'M8 World Championship': dict(league='International', kind='international', season=None),
}
# Official PH fixture codes -> Liquipedia display names (S18 participants only; checked, not guessed).
PH_CODES = {'rora': 'aurora gaming ph', 'onic': 'onic philippines', 'tlph': 'team liquid ph', 'flcn': 'team falcons ph',
            'apbr': 'ap.bren', 'twis': 'twisted minds ph', 'omg': 'omega esports', 'tnc': 'tnc pro team'}


def git_blob_sha(b):
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()


def load_dex():
    data = {}
    for name, sha in BLOBS.items():
        b = (EXT / name).read_bytes()
        if git_blob_sha(b) != sha:
            raise ValueError(f'dex file changed since provenance was recorded: {name}')
        data[name] = json.loads(b)
    return data['esports.json'], data['esports-cache.json']


def duration_s(text):
    if not text or ':' not in str(text):
        return ''
    parts = [int(p) for p in str(text).split(':')]
    return parts[0] * 60 + parts[1] if len(parts) == 2 else parts[0] * 3600 + parts[1] * 60 + parts[2]


class Importer:
    def __init__(self, summary, cache):
        self.summary, self.cache = summary, cache
        self.team_names = {k.casefold(): v for k, v in cache['teams'].items()}
        self.hero_table = cache['heroNames']['table']
        self.series, self.maps, self.rosters, self.subs, self.checks = [], [], [], [], []
        self.unknown_heroes = collections.Counter()

    # -- identity -------------------------------------------------------------------------------------
    def team_id(self, name):
        """Case-insensitive key through the dex team table. 'Team Falcons' and 'Team Falcons PH' stay distinct."""
        key = name.strip().casefold()
        return self.team_names.get(key, name.strip()).casefold()

    def hero(self, name):
        h = self.hero_table.get(str(name).strip().casefold())
        if h is None:
            self.unknown_heroes[name] += 1
            return f'UNKNOWN:{name}'
        return h

    def check(self, name, scope, ok, detail=''):
        self.checks.append(dict(check=name, scope=scope, status='pass' if ok else 'FLAG', detail=detail))
        return ok

    # -- pages ----------------------------------------------------------------------------------------
    def tournament_of(self, page):
        for t in sorted(TOURNAMENTS, key=len, reverse=True):
            if page == t or page.startswith(t + '/'):
                return t
        return None

    def run(self):
        pages = self.cache['pages']
        participants = {}
        for t in TOURNAMENTS:
            info = pages[t]
            for team in info['analysis']['participants']:
                tid = self.team_id(team['team'])
                participants.setdefault(t, set()).add(tid)
                for p in team['players']:
                    self.rosters.append(dict(tournament=t, team_id=tid, team_name=team['team'], player=p['name'],
                                             player_canonical=self.cache['players'].get(p['name']) or p['name'],
                                             role=p.get('role') or '', status=p.get('status') or 'starter',
                                             source_url=LP + t.replace(' ', '_'), revid=info['revid'],
                                             semantics='registered_roster_not_lineup'))
        for page, info in sorted(pages.items()):
            t = self.tournament_of(page)
            if t is None:
                self.check('page_belongs_to_known_tournament', page, False)
                continue
            if t == page and not info['analysis']['containers']:
                continue
            for ci, container in enumerate(info['analysis']['containers']):
                for mi, m in enumerate(container['matches']):
                    self.add_series(t, page, info, container, ci, mi, m, participants.get(t, set()))
        self.dedupe_check()
        self.summary_crosscheck()
        self.ph_official_crosscheck()
        self.check('all_hero_names_known', 'all maps', not self.unknown_heroes, json.dumps(dict(self.unknown_heroes)))

    def add_series(self, t, page, info, container, ci, mi, m, registered):
        meta = TOURNAMENTS[t]
        names = m['teams']
        sid = hashlib.sha1(f'{page}|{ci}|{mi}'.encode()).hexdigest()[:12]
        scope = f'{page} #{ci}.{mi} {names}'
        score = m.get('score') or [None, None]
        played = None not in names and None not in score and m.get('winner') in (1, 2)
        ids = [self.team_id(n) if n else '' for n in names]
        row = dict(series_id=sid, tournament=t, league=meta['league'], kind=meta['kind'], season=meta['season'] or '',
                   stage_page=page, container=container.get('title') or container.get('kind'),
                   date_utc=m.get('date') or '', best_of=m.get('bestOf') or '',
                   team1_name=names[0] or '', team2_name=names[1] or '', team1_id=ids[0], team2_id=ids[1],
                   score1=score[0] if score[0] is not None else '', score2=score[1] if score[1] is not None else '',
                   winner=m.get('winner') or '', games_listed=len(m.get('games') or []), mvp=m.get('mvp') or '',
                   source_url=LP + page.replace(' ', '_'), revid=info['revid'], revision_ts=info['timestamp'],
                   lineage='liquipedia_via_mlbbdex_mirror', status='played' if played else 'not_played_or_incomplete')
        self.series.append(row)
        if not played:
            return
        for tid in ids:
            self.check('team_is_registered_participant', scope, tid in registered, tid)
        s1, s2 = score
        need = math.ceil(row['best_of'] / 2) if row['best_of'] else None
        self.check('winner_matches_score', scope, (s1 > s2) == (m['winner'] == 1))
        if need:
            self.check('winner_reached_majority', scope, max(s1, s2) == need, f'bo{row["best_of"]} {s1}-{s2}')
        games = m.get('games') or []
        if not games:
            self.check('map_detail_present', scope, False, 'series score only')
            return
        nums = [g.get('number') for g in games]
        self.check('game_numbers_contiguous', scope, nums == list(range(1, len(games) + 1)), str(nums))
        wins = collections.Counter(g.get('winner') for g in games)
        self.check('series_score_equals_map_wins', scope, (wins[1], wins[2]) == (s1, s2) and len(games) == s1 + s2,
                   f'maps {wins[1]}-{wins[2]} vs score {s1}-{s2}')
        for sub_side, subs in enumerate(m.get('substitutions') or [[], []]):
            for s in subs:
                self.subs.append(dict(series_id=sid, team_id=ids[sub_side], player_in=s['in']['name'],
                                      player_out=s['out']['name'], games=json.dumps(s.get('games') or [])))
        for g in games:
            picks, bans = g.get('picks') or [[], []], g.get('bans') or [[], []]
            for side in (0, 1):
                self.check('five_picks_per_side', f'{scope} g{g.get("number")}', len(picks[side]) == 5, str(len(picks[side])))
            side1 = g.get('team1Side') or ''
            self.maps.append(dict(series_id=sid, game_number=g.get('number'),
                                  winner_team_id=ids[g['winner'] - 1] if g.get('winner') in (1, 2) else '',
                                  team1_side=side1, duration_s=duration_s(g.get('duration')),
                                  team1_picks='|'.join(self.hero(h) for h in picks[0]),
                                  team2_picks='|'.join(self.hero(h) for h in picks[1]),
                                  team1_bans='|'.join(self.hero(h) for h in bans[0]),
                                  team2_bans='|'.join(self.hero(h) for h in bans[1])))

    # -- cross-checks ---------------------------------------------------------------------------------
    def dedupe_check(self):
        # Undated rows can't be deduplicated by date (double round robins repeat pairings), so they are counted apart.
        played = [s for s in self.series if s['status'] == 'played']
        seen = collections.Counter((s['tournament'], s['date_utc'], frozenset((s['team1_id'], s['team2_id'])))
                                   for s in played if s['date_utc'])
        dup = [k for k, n in seen.items() if n > 1]
        self.check('no_duplicate_series', 'dated series', not dup, str(dup[:5]))
        for t in TOURNAMENTS:
            undated = [s for s in played if s['tournament'] == t and not s['date_utc']]
            n = sum(1 for s in played if s['tournament'] == t)
            if n:
                self.check('series_has_date', t, not undated, f'{len(undated)}/{n} undated (order known only by container)')

    def summary_crosscheck(self):
        """esports.json is built by the same project from the same pages: an internal-consistency check, not independent."""
        for t in self.summary['tournaments']:
            page = t['page']
            if page not in TOURNAMENTS:
                continue
            played = [s for s in self.series if s['tournament'] == page and s['status'] == 'played']
            maps = sum(int(s['score1']) + int(s['score2']) for s in played)
            self.check('dex_summary_series_total', page, len(played) == t['matches'], f'pages {len(played)} vs summary {t["matches"]}')
            self.check('dex_summary_map_total', page, maps == t['games'], f'pages {maps} vs summary {t["games"]}')
            bracket = collections.Counter()
            for st in t.get('stages', []):
                for b in st.get('brackets', []):
                    for r in b.get('rounds', []):
                        for m in r.get('matches', []):
                            if m.get('winner') in (1, 2) and None not in m['teams']:
                                bracket[(m.get('date'), frozenset(zip(map(self.team_id, m['teams']), m['score'])))] += 1
            pages = collections.Counter((s['date_utc'] or None, frozenset([(s['team1_id'], int(s['score1'])),
                                         (s['team2_id'], int(s['score2']))])) for s in played)
            if bracket:
                missing = bracket - pages
                self.check('dex_bracket_series_found_in_pages', page, not missing,
                           f'{sum(bracket.values())} bracket series, {sum(missing.values())} not found')

    def ph_official_crosscheck(self):
        """Independent check: MPL PH S18 from the Liquipedia mirror vs our official ph-mpl.com fixture set."""
        path = V / 'data/curated/verified_series_extended.csv'
        with path.open(newline='', encoding='utf-8') as f:
            official = [r for r in csv.DictReader(f) if r['season'] == '18']
        off = collections.Counter((r['date'], frozenset([(PH_CODES[r['team_a_code']], int(r['score_a'])),
                                                         (PH_CODES[r['team_b_code']], int(r['score_b']))])) for r in official)
        ours = collections.Counter()
        undated = []
        for s in self.series:
            if s['tournament'] != 'MPL/Philippines/Season 18' or s['status'] != 'played':
                continue
            pair = frozenset([(s['team1_id'], int(s['score1'])), (s['team2_id'], int(s['score2']))])
            if s['date_utc']:
                d = datetime.datetime.fromisoformat(s['date_utc'].replace('Z', '+00:00')).astimezone(MANILA).date().isoformat()
                ours[(d, pair)] += 1
            else:
                undated.append(pair)
        unmatched = ours - off
        rest = off - ours
        # Undated mirror rows are compared as a multiset of (team pair, score): this checks results, not dates.
        undated_ms = collections.Counter(undated)
        rest_ms = collections.Counter(k[1] for k in rest.elements())
        unique_dates = sum(1 for pair in undated_ms if rest_ms[pair] == 1)
        self.check('ph_s18_matches_official_fixture_set', 'MPL/Philippines/Season 18',
                   not unmatched and undated_ms == rest_ms,
                   f'official {len(official)}, mirror dated {sum(ours.values())} (all on official date), undated {len(undated)}; '
                   f'mirror-only {sum(unmatched.values())}, official-only {sum((rest_ms - undated_ms).values())}; '
                   f'undated pairings with a unique official date {unique_dates}/{len(undated_ms)}')

    # -- output ---------------------------------------------------------------------------------------
    def teams(self):
        seen = collections.defaultdict(lambda: dict(names=set(), tournaments=set(), home_league=set()))
        for s in self.series:
            for k in ('1', '2'):
                if s[f'team{k}_id']:
                    e = seen[s[f'team{k}_id']]
                    e['names'].add(s[f'team{k}_name']); e['tournaments'].add(s['tournament'])
                    if s['kind'] == 'domestic':
                        e['home_league'].add(s['league'])
        for r in self.rosters:
            seen[r['team_id']]['names'].add(r['team_name']); seen[r['team_id']]['tournaments'].add(r['tournament'])
        rows = []
        for tid, e in sorted(seen.items()):
            rows.append(dict(team_id=tid, names_seen='|'.join(sorted(e['names'])), tournaments='|'.join(sorted(e['tournaments'])),
                             home_league='|'.join(sorted(e['home_league'])) or 'not_in_imported_leagues'))
        return rows

    def player_links(self):
        """Players registered in 2+ imported tournaments: the links that carry ratings across leagues."""
        by = collections.defaultdict(list)
        for r in self.rosters:
            by[r['player_canonical'].casefold()].append(f"{r['tournament']}:{r['team_id']}")
        return [dict(player_key=p, appearances='|'.join(sorted(set(v))), n_tournaments=len({x.split(':')[0] for x in v}))
                for p, v in sorted(by.items()) if len({x.split(':')[0] for x in v}) > 1]


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        if not rows:
            f.write(''); return
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    summary, cache = load_dex()
    imp = Importer(summary, cache)
    imp.run()
    played = [s for s in imp.series if s['status'] == 'played']
    write_csv(OUT / 'series.csv', imp.series)
    write_csv(OUT / 'maps.csv', imp.maps)
    write_csv(OUT / 'rosters.csv', imp.rosters)
    write_csv(OUT / 'substitutions.csv', imp.subs)
    write_csv(OUT / 'teams.csv', imp.teams())
    write_csv(OUT / 'player_links.csv', imp.player_links())
    write_csv(OUT / 'checks.csv', imp.checks)
    flags = [c for c in imp.checks if c['status'] != 'pass']
    per_t = collections.OrderedDict()
    for t in TOURNAMENTS:
        ps = [s for s in played if s['tournament'] == t]
        per_t[t] = dict(series=len(ps), maps_by_score=sum(int(s['score1']) + int(s['score2']) for s in ps),
                        maps_with_detail=sum(1 for m in imp.maps if any(s['series_id'] == m['series_id'] for s in ps)))
    report = dict(created='2026-12-04', source='MLBBDex mirror of Liquipedia (CC BY-SA 3.0); not independent of Liquipedia',
                  per_tournament=per_t, played_series=len(played), maps=len(imp.maps), roster_rows=len(imp.rosters),
                  cross_tournament_players=len(imp.player_links()), checks=len(imp.checks),
                  checks_by_name={k: dict(collections.Counter(c['status'] for c in imp.checks if c['check'] == k))
                                  for k in sorted({c['check'] for c in imp.checks})},
                  flagged=flags[:50], admitted_to_training=False)
    (OUT / 'summary.json').write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
    return report


if __name__ == '__main__':
    r = main()
    print(json.dumps({k: v for k, v in r.items() if k != 'flagged'}, indent=1))
    print('flags:', len(r['flagged']))
    for f in r['flagged'][:30]: print(' ', f)
