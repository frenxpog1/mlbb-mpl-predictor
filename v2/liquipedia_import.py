"""Multi-league import (step 2): Liquipedia api.php cache (fetched on Frenx's Mac) -> normalized layer.

Created 2026-12-05. Input: the folder made by liquipedia_slow_fetch.py (pages/*.json, state.json), e.g. unzipped
liquipedia_cache_2026-12-04.zip. Output (new files only): data/multi_league/liquipedia_2026-12-05/.
Nothing is admitted to training.

Same row schema as multi_league_import.py (the MLBBDex layer), so the two can be compared row by row.
Every row keeps its page title, revision id and URL. Checks are recorded, never silently fixed:
  * score source: opponent scores, or map winners when scores are blank; both present -> must agree
  * winner reached ceil(best_of/2) (draws allowed only in Bo2); game numbers 1..n; 5 picks per side
  * duplicate series across pages (same tournament, date, team pair, score)
  * date readable; timezone known (ambiguous CST/AST/PST counted)
  * independent check: MPL PH S6-S18 vs our official ph-mpl.com fixture set (date + score, and a
    one-to-one Liquipedia team key <-> official team code mapping per season)
  * parser check: MPL ID/MY/PH S18, MSC 2026, M7 vs the MLBBDex layer (same lineage, different parser)

Usage: python -I liquipedia_import.py /path/to/liquipedia_cache
"""
import collections
import csv
import datetime
import json
import math
import re
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
sys.path.insert(0, str(V))
import liquipedia_wikitext as lw  # noqa: E402

OUT = V / 'data/multi_league/liquipedia_2026-12-05'
DEX = V / 'data/multi_league/dex_2026-12-04'
LP = 'https://liquipedia.net/mobilelegends/'
MANILA = datetime.timezone(datetime.timedelta(hours=8))
LEAGUES = {'Indonesia': 'MPL ID', 'Malaysia': 'MPL MY', 'Philippines': 'MPL PH', 'Singapore': 'MPL SG',
           'MYSG': 'MPL MY/SG', 'Latam': 'MPL LATAM', 'LATAM': 'MPL LATAM'}  # Liquipedia spells LATAM both ways
MAIN_STAGES = {'', 'regular season', 'playoffs', 'wild card', 'wildcard', 'group stage', 'knockout stage',
               'swiss stage', 'play-ins'}


def classify(title):
    """-> dict(tournament, league, kind, season, stage, stage_type) or None for pages outside scope."""
    p = title.split('/')
    if p[0] == 'MPL' and len(p) >= 3:
        m = re.fullmatch(r'Season (\d+)', p[2])  # other regions may use e.g. 'Spring 2024': kept, season blank
        stage = '/'.join(p[3:])
        st = 'main' if stage.lower() in MAIN_STAGES else 'qualifier' if 'qualifier' in stage.lower() else 'other_stage'
        return dict(tournament='/'.join(p[:3]), league=LEAGUES.get(p[1], f'MPL {p[1]}'), kind='domestic', season=int(m.group(1)) if m else '',
                    stage=stage, stage_type=st)
    m = re.fullmatch(r'M(\d) World Championship', p[0])
    if m or (p[0] == 'MSC' and len(p) >= 2 and p[1].isdigit()):
        base = p[0] if m else '/'.join(p[:2])
        rest = p[1:] if m else p[2:]
        stage = '/'.join(rest)
        st = 'main' if (not rest or rest[0].lower() in MAIN_STAGES) else 'regional_qualifier'
        return dict(tournament=base, league='International', kind='international', season='', stage=stage,
                    stage_type=st)
    return None


def load_pages(cache):
    pages = {}
    for f in sorted((Path(cache) / 'pages').glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        pages[d['title']] = d
    return pages


class Run:
    def __init__(self, pages):
        self.pages = pages
        self.series, self.maps, self.rosters, self.checks = [], [], [], []
        self.flag_counts = collections.Counter()

    def check(self, name, scope, ok, detail='', keep_pass=True):
        if ok and not keep_pass:
            self.flag_counts[(name, 'pass')] += 1
            return ok
        self.flag_counts[(name, 'pass' if ok else 'FLAG')] += 1
        self.checks.append(dict(check=name, scope=scope, status='pass' if ok else 'FLAG', detail=detail))
        return ok

    def run(self):
        skipped = []
        for title, d in sorted(self.pages.items()):
            meta = classify(title)
            text = d.get('wikitext') or ''
            if meta is None:
                if lw.page_matches(text)[0]:
                    skipped.append(title)
                continue
            self.read_rosters(title, d, meta)
            matches, stray = lw.page_matches(text)
            self.check('every_match_in_a_container', title, stray == 0, f'{stray} stray', keep_pass=False)
            for kind, cid, ctitle, slot, m in matches:
                self.add(title, d, meta, kind, cid, ctitle, slot, m)
        self.check('pages_outside_scope_with_matches', 'all', True, '|'.join(skipped))
        self.duplicates()

    def read_rosters(self, title, d, meta):
        text = lw.strip_comments(d.get('wikitext') or '')
        self.read_participants(title, d, meta, text)
        for s, e, body in lw.spans(text):
            name, n, _ = lw.split_params(body)
            if name.strip().lower() != 'teamcard':
                continue
            for k, v in n.items():
                m = re.fullmatch(r'(t[23])?p(\d+)', k)
                if not m or not v:
                    continue
                pre = m.group(1) or ''
                role = n.get(f'{pre}pos{m.group(2)}', '')
                self.rosters.append(dict(tournament=meta['tournament'], page=title, team=n.get('team', ''),
                                         player=v, player_link=n.get(f'{pre}p{m.group(2)}link', ''),
                                         flag=n.get(f'{pre}p{m.group(2)}flag', ''),
                                         group={'': 'main', 't2': 'substitute', 't3': 'staff'}[pre], role=role,
                                         left=n.get(f'{pre}p{m.group(2)}leave', ''), revid=d.get('revid'),
                                         semantics='registered_roster_not_lineup'))

    def read_participants(self, title, d, meta, text):
        """Newer pages (e.g. MPL PH S16+): {{TeamParticipants|{{Opponent|Team|players={{Persons|{{Person|Name|role=..}}}}}}}}."""
        for s, e, body in lw.spans(text):
            name, _, pos = lw.split_params(body)
            if name.strip().lower() != 'teamparticipants':
                continue
            for raw in pos:
                ob = lw.outer(raw)
                if not ob or lw.split_params(ob)[0].strip().lower() != 'opponent':
                    continue
                _, on, opos = lw.split_params(ob)
                team = (opos[0] if opos else on.get('1', '')).strip()
                pb = lw.outer(on.get('players', ''))
                if not pb:
                    continue
                for praw in lw.split_params(pb)[2]:
                    person = lw.outer(praw)
                    if not person:
                        continue
                    _, pn, ppos = lw.split_params(person)
                    st = pn.get('status', '').lower()
                    group = 'staff' if pn.get('type', '').lower() == 'staff' else \
                        'substitute' if st in ('sub', 'substitute') else 'former' if st in ('former', 'left', 'inactive') \
                        else 'main'
                    self.rosters.append(dict(tournament=meta['tournament'], page=title, team=team,
                                             player=(ppos[0] if ppos else '').strip(), player_link=pn.get('link', ''),
                                             flag=pn.get('flag', ''), group=group, role=pn.get('role', ''),
                                             left=pn.get('status', '') if pn.get('status', '').lower() not in ('sub', 'substitute') else '',
                                             revid=d.get('revid'), semantics='registered_roster_not_lineup'))

    def add(self, title, d, meta, kind, cid, ctitle, slot, m):
        o1, o2 = m['opp']
        scope = f'{title} {cid}:{slot} {o1["team"]} v {o2["team"]}'
        wins = collections.Counter(g['winner'] for g in m['maps'])
        s1, s2 = o1['score'], o2['score']
        walk = [o['status'] for o in (o1, o2) if o['status'].startswith('walkover')]
        if walk or m['walkover']:
            score_from, status = 'walkover', 'walkover'
            winner = 1 if o1['status'] == 'walkover_W' or m['walkover'] == '1' else \
                2 if o2['status'] == 'walkover_W' or m['walkover'] == '2' else ''
            s1 = s2 = None
        elif s1 is not None and s2 is not None:
            score_from = 'opponent_score'
            if m['maps'] and all(g['winner'] for g in m['maps']):
                self.check('opponent_score_equals_map_wins', scope, (wins[1], wins[2]) == (s1, s2),
                           f'maps {wins[1]}-{wins[2]} vs score {s1}-{s2}', keep_pass=False)
        elif m['maps'] and all(g['winner'] for g in m['maps']):
            score_from, s1, s2 = 'map_winners', wins[1], wins[2]
        else:
            score_from = 'none'
        if score_from in ('opponent_score', 'map_winners'):
            status = 'played' if (s1 + s2) > 0 else 'not_played'
            winner = 1 if s1 > s2 else 2 if s2 > s1 else 'draw'
        elif score_from == 'none':
            status, winner = 'no_result', ''
        bo = m['bestOf']
        if status == 'played' and bo:
            need = bo // 2 + 1  # Bo3 -> 2, Bo5 -> 3, Bo2 -> 2 (or a 1-1 draw)
            ok = max(s1, s2) == need or (bo % 2 == 0 and s1 == s2 == bo // 2)
            self.check('winner_reached_majority', scope, ok, f'bo{bo} {s1}-{s2}', keep_pass=False)
        if status == 'played':
            self.check('date_readable', scope, m['date_precision'] != 'unknown', m['date_flag'], keep_pass=False)
            if m['date_flag'].startswith('ambiguous'):
                self.check('timezone_unambiguous', scope, False, m['date_flag'])
        sid = f'lp{d.get("pageid")}-{cid or "x"}-{slot}'
        self.series.append(dict(series_id=sid, tournament=meta['tournament'], league=meta['league'], kind=meta['kind'],
                                season=meta['season'], stage=meta['stage'], stage_type=meta['stage_type'],
                                stage_page=title, container=f'{kind}:{cid}:{ctitle}', slot=slot,
                                date=m['date'], date_precision=m['date_precision'], date_flag=m['date_flag'],
                                best_of=bo or '', team1_key=o1['team'] or '', team2_key=o2['team'] or '',
                                score1='' if s1 is None else s1, score2='' if s2 is None else s2, winner=winner,
                                score_from=score_from, games_listed=len(m['maps']), mvp=m['mvp'],
                                source_url=LP + title.replace(' ', '_'), revid=d.get('revid'),
                                revision_ts=d.get('rev_timestamp'), status=status))
        for g in m['maps']:
            for side in (0, 1):
                n = sum(1 for h in g['picks'][side] if h)
                if n:  # no draft at all is a coverage gap (counted in coverage.csv), a partial draft is an error
                    self.check('draft_complete_when_present', f'{scope} g{g["number"]}', n == 5,
                               str(g['picks'][side]), keep_pass=False)
            self.maps.append(dict(series_id=sid, game_number=g['number'], winner=g['winner'] or '',
                                  team1_side=g['team1Side'], duration=g['duration'], mapmode=g['mapmode'],
                                  team1_picks='|'.join(g['picks'][0]), team2_picks='|'.join(g['picks'][1]),
                                  team1_bans='|'.join(g['bans'][0]), team2_bans='|'.join(g['bans'][1])))
        if m['maps']:
            nums = [g['number'] for g in m['maps']]
            self.check('game_numbers_contiguous', scope, nums == list(range(1, len(nums) + 1)), str(nums),
                       keep_pass=False)

    def duplicates(self):
        key = collections.defaultdict(list)
        for s in self.series:
            if s['status'] == 'played' and s['date']:
                k = (s['tournament'], s['date'][:10], frozenset([(s['team1_key'].casefold(), s['score1']),
                                                                  (s['team2_key'].casefold(), s['score2'])]))
                key[k].append(s['series_id'])
        dups = {k: v for k, v in key.items() if len(v) > 1}
        for k, v in dups.items():
            self.check('no_duplicate_series', f'{k[0]} {k[1]}', False, '|'.join(v))
        self.check('no_duplicate_series', 'all played dated series', not dups, f'{len(dups)} duplicate groups')

    # -- independent check against official PH results -------------------------------------------------
    def ph_crosscheck(self):
        with (V / 'data/curated/verified_series_extended.csv').open(newline='', encoding='utf-8') as f:
            official = list(csv.DictReader(f))
        rows = []
        for season in sorted({int(r['season']) for r in official}):
            off = [r for r in official if int(r['season']) == season]
            lp = [s for s in self.series if s['league'] == 'MPL PH' and s['season'] == season
                  and s['stage_type'] == 'main' and s['status'] == 'played']
            pool = collections.defaultdict(list)
            for r in off:
                pool[(r['date'], tuple(sorted([int(r['score_a']), int(r['score_b'])])))].append(r)
            votes = collections.defaultdict(collections.Counter)
            matched, unmatched_lp = 0, []
            for s in lp:
                day = s['date'][:10]
                if s['date_precision'] == 'minute_utc':
                    day = datetime.datetime.fromisoformat(s['date'].replace('Z', '+00:00')).astimezone(MANILA).date().isoformat()
                k = (day, tuple(sorted([int(s['score1']), int(s['score2'])])))
                cands = pool.get(k, [])
                if not cands:
                    unmatched_lp.append(f'{day} {s["team1_key"]} {s["score1"]}-{s["score2"]} {s["team2_key"]}')
                    continue
                matched += 1
                # Unique (day, scoreline) candidates vote strongly; ambiguous ones only break ties for unseen keys.
                weight = 1.0 if len(cands) == 1 else 0.001 / len(cands)
                for r in cands:
                    for key, sc in ((s['team1_key'].casefold(), int(s['score1'])), (s['team2_key'].casefold(), int(s['score2']))):
                        if sc == int(r['score_a']) == int(r['score_b']):
                            continue  # drawn scoreline can't tell sides apart
                        code = r['team_a_code'] if int(r['score_a']) == sc else r['team_b_code']
                        votes[key][code] += weight
            mapping = {k: c.most_common(1)[0][0] for k, c in votes.items()}
            # Now strict: each Liquipedia row must match an official row with the same day, mapped teams and score.
            exact, left = 0, collections.Counter((r['date'], frozenset([(r['team_a_code'], int(r['score_a'])),
                                                                        (r['team_b_code'], int(r['score_b']))])) for r in off)
            def day_of(s):
                if s['date_precision'] == 'minute_utc':
                    return datetime.datetime.fromisoformat(s['date'].replace('Z', '+00:00')).astimezone(MANILA).date().isoformat()
                return s['date'][:10]

            def sides(s):
                return [(mapping.get(s['team1_key'].casefold()), int(s['score1'])),
                        (mapping.get(s['team2_key'].casefold()), int(s['score2']))]

            def fits(s, k, strict):
                if s['date'] and k[0] != day_of(s):
                    return False
                want = sides(s)
                have = sorted(k[1], key=lambda x: x[1])
                for perm in (have, have[::-1]):
                    if all(w[1] == h[1] and (w[0] == h[0] or (not strict and w[0] is None)) for w, h in zip(want, perm)):
                        return True
                return False

            # Pass 1: mapped teams + score (+ day when dated). Pass 2: one team key never seen in a dated
            # unique match (e.g. a team appearing only in undated playoffs) may be unmapped. Then report the rest.
            exact, loose, pending = 0, 0, list(lp)
            for strict in (True, False):
                rest = []
                for s in pending:
                    hit = [k for k in left if left[k] > 0 and fits(s, k, strict)]
                    if len(hit) >= 1 and (strict or len(hit) == 1):
                        left[hit[0]] -= 1
                        if strict: exact += 1
                        else: loose += 1
                    else:
                        rest.append(s)
                pending = rest
            # Pass 3: same day and scoreline, team keys unresolved (two same-day series with the same score let the
            # key vote pick the wrong code). Listed for review, not counted as exact.
            day_only, rest = [], []
            for s in pending:
                sc = sorted([int(s['score1']), int(s['score2'])])
                hit = [k for k in left if left[k] > 0 and s['date'] and k[0] == day_of(s)
                       and sorted(x[1] for x in k[1]) == sc]
                if hit:
                    left[hit[0]] -= 1
                    day_only.append(f'{day_of(s)} {s["team1_key"]} {s["score1"]}-{s["score2"]} {s["team2_key"]} ~ '
                                    + ' v '.join(f'{c}:{n}' for c, n in sorted(hit[0][1], key=str)))
                else:
                    rest.append(s)
            pending = rest
            undated = [s for s in lp if not s['date']]
            mismatches = [f'{day_of(s) or "(undated)"} {s["team1_key"]} {s["score1"]}-{s["score2"]} {s["team2_key"]}'
                          for s in pending]
            inverse = collections.defaultdict(set)
            for k, c in mapping.items():
                inverse[c].add(k)
            many = {c: sorted(ks) for c, ks in inverse.items() if len(ks) > 1}
            off_only = sum(left.values())
            rows.append(dict(season=season, official_series=len(off), liquipedia_series=len(lp), matched=exact, matched_one_team_unmapped=loose,
                             matched_day_score_only=len(day_only), day_score_only_rows=' ; '.join(day_only),
                             liquipedia_undated=len(undated),
                             liquipedia_only=len(mismatches), official_only=off_only,
                             team_keys_sharing_a_code=json.dumps(many), key_to_code=json.dumps(mapping, sort_keys=True),
                             liquipedia_only_rows=' ; '.join(mismatches[:10])))
            self.check('ph_matches_official', f'MPL PH S{season}', not mismatches and not off_only and not day_only,
                       f'official {len(off)}, liquipedia {len(lp)} ({len(undated)} undated), matched {exact}+{loose} one-side-unmapped+{len(day_only)} day-score-only, lp-only {len(mismatches)}, official-only {off_only}')
        return rows

    # -- parser check against the dex layer ------------------------------------------------------------
    def dex_crosscheck(self):
        path = DEX / 'series.csv'
        if not path.exists():
            return []
        with path.open(newline='', encoding='utf-8') as f:
            dex = [r for r in csv.DictReader(f) if r['status'] == 'played']
        rows = []
        for t in sorted({r['tournament'] for r in dex}):
            a = collections.Counter((r['date_utc'][:16], tuple(sorted([int(r['score1']), int(r['score2'])]))) for r in dex
                                    if r['tournament'] == t)
            b = collections.Counter((s['date'][:16] if s['date_precision'] == 'minute_utc' else '',
                                     tuple(sorted([int(s['score1']), int(s['score2'])]))) for s in self.series
                                    if s['tournament'] == t and s['status'] == 'played' and s['stage_type'] == 'main')
            # dex drops some dates; compare its undated rows by scoreline only
            a_dated = collections.Counter({k: v for k, v in a.items() if k[0]})
            only_dex = a_dated - b
            und_dex = collections.Counter(k[1] for k, v in a.items() if not k[0] for _ in range(v))
            rest_lp = collections.Counter(k[1] for k in (b - a_dated).elements())
            only_dex_undated = und_dex - rest_lp
            rows.append(dict(tournament=t, dex_series=sum(a.values()), liquipedia_series=sum(b.values()),
                             dex_only=sum(only_dex.values()) + sum(only_dex_undated.values()),
                             liquipedia_only=sum((rest_lp - und_dex).values())))
            self.check('agrees_with_dex_layer', t, rows[-1]['dex_only'] == 0 and rows[-1]['liquipedia_only'] == 0,
                       json.dumps(rows[-1]))
        return rows


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def coverage(series, maps):
    by = collections.defaultdict(lambda: collections.Counter())
    with_maps = {m['series_id'] for m in maps}
    with_draft = {m['series_id'] for m in maps if m['team1_picks'].replace('|', '')}
    for s in series:
        if s['stage_type'] != 'main':
            continue
        k = (s['league'], s['tournament'])
        c = by[k]
        c['series_listed'] += 1
        c[s['status']] += 1
        if s['status'] == 'played':
            c['with_map_winners'] += s['series_id'] in with_maps
            c['with_drafts'] += s['series_id'] in with_draft
            c['dated_to_minute'] += s['date_precision'] == 'minute_utc'
    rows = []
    for (league, t), c in sorted(by.items()):
        rows.append(dict(league=league, tournament=t, series_listed=c['series_listed'], played=c['played'],
                         walkover=c['walkover'], no_result=c['no_result'] + c['not_played'],
                         with_map_winners=c['with_map_winners'], with_drafts=c['with_drafts'],
                         dated_to_minute=c['dated_to_minute']))
    return rows


def main(cache):
    pages = load_pages(cache)
    r = Run(pages)
    r.run()
    ph = r.ph_crosscheck()
    dex = r.dex_crosscheck()
    cov = coverage(r.series, r.maps)
    write_csv(OUT / 'series.csv', r.series)
    write_csv(OUT / 'maps.csv', r.maps)
    write_csv(OUT / 'rosters.csv', r.rosters)
    write_csv(OUT / 'checks.csv', r.checks)
    write_csv(OUT / 'coverage.csv', cov)
    write_csv(OUT / 'ph_official_crosscheck.csv', ph)
    write_csv(OUT / 'dex_crosscheck.csv', dex)
    state = json.loads((Path(cache) / 'state.json').read_text(encoding='utf-8'))
    summary = dict(created='2026-12-05', source='Liquipedia api.php (CC BY-SA 3.0), fetched on Frenx\'s Mac',
                   pages=len(pages), queue_left=len(state.get('queue', [])),
                   not_returned=[t for t, v in state.get('done', {}).items() if v.get('not_returned')],
                   series_rows=len(r.series), played=sum(s['status'] == 'played' for s in r.series),
                   maps=len(r.maps), roster_rows=len(r.rosters),
                   checks={f'{k[0]}:{k[1]}': v for k, v in sorted(r.flag_counts.items())},
                   admitted_to_training=False)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')
    return summary, cov, ph, dex


if __name__ == '__main__':
    s, cov, ph, dex = main(sys.argv[1])
    print(json.dumps(s, indent=1))
    for row in ph: print({k: v for k, v in row.items() if k not in ('key_to_code',)})
    for row in dex: print(row)
