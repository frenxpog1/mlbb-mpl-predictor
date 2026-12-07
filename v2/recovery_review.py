"""Offline, attributed source comparisons; never overwrite outcome or participant data."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from input_validation import calendar_day, https_source, nonnegative_integer

V = Path(__file__).resolve().parent
E = V / 'data/evidence/recovery_2026-12-04'
OUT = V / 'outputs/recovery_2026-12-04'
URL = 'https://www.oneesports.gg/mobile-legends/mpl-ph-season-8-schedule-results/'
ALIASES = {'Nexplay EVOS': 'nxpe', 'RSG PH': 'rsg', 'Smart Omega': 'omg',
           'TNC': 'tnc', 'Bren Esports': 'bren', 'ECHO': 'tlph',
           'Blacklist International': 'blck', 'ONIC PH': 'onic'}


def parse_regular(html):
    rows = []
    for table in BeautifulSoup(html, 'html.parser').find_all('table'):
        trs = table.find_all('tr')
        if not trs:
            continue
        heading = trs[0].get_text(' ', strip=True)
        match = re.match(r'(AUGUST|SEPTEMBER|OCTOBER)\s+(\d+)\s*\(', heading)
        if not match:
            continue
        date = datetime.strptime('2021 ' + ' '.join(match.groups()), '%Y %B %d').date().isoformat()
        for tr in trs[1:]:
            cells = [x.get_text(' ', strip=True) for x in tr.find_all('td', recursive=False)]
            if len(cells) != 3:
                raise ValueError('Unexpected result row')
            a, score, b = cells
            m = re.fullmatch(r'(\d+)\s*[–−-]\s*(\d+)', score)
            if not m or a not in ALIASES or b not in ALIASES:
                raise ValueError('Unknown score or season-specific team label')
            sa, sb = map(int, m.groups())
            if sorted([sa, sb]) not in [[0, 2], [1, 2]] or a == b:
                raise ValueError('Invalid regular-season result')
            rows.append(dict(season=8, date=date, source_team_a=a, source_team_b=b,
                             team_a_code=ALIASES[a], team_b_code=ALIASES[b], score_a=sa, score_b=sb,
                             source_url=URL, observed_on='2026-12-04',
                             grade='secondary_report_corroboration_only', new_training_admitted=False))
    keys = [(r['date'], frozenset([r['team_a_code'], r['team_b_code']])) for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError('Repeated source fixture')
    return rows


def compare(rows, fixtures):
    result = []
    for r in rows:
        teams = {r['team_a_code'], r['team_b_code']}
        found = fixtures[(fixtures.season == 8) & (fixtures.date == r['date'])]
        found = found[found.apply(lambda x: {x.team_a_code, x.team_b_code} == teams, axis=1)]
        status = 'unmatched' if len(found) == 0 else 'ambiguous'
        fid = ''
        if len(found) == 1:
            f = found.iloc[0]
            fid = f.source_fixture_id
            status = 'agree' if {f.team_a_code: int(f.score_a), f.team_b_code: int(f.score_b)} == {
                r['team_a_code']: r['score_a'], r['team_b_code']: r['score_b']} else 'score_conflict'
        result.append(dict(**r, source_fixture_id=fid, comparison=status,
                           primary_recheck_complete=False))
    return result


def read_narratives(directory=E):
    """Claims are human-reviewed; validate their retained source anchors, not NLP guesses."""
    directory = Path(directory)
    claims = json.loads((directory / 's8_narrative_claims.json').read_text())
    seen = set()
    for r in claims:
        if r['claim_id'] in seen:
            raise ValueError('Duplicate narrative claim')
        seen.add(r['claim_id'])
        day = calendar_day(r['date'])
        if int(r['season']) != 8 or day.year != 2021 or not https_source(r['source_url']):
            raise ValueError('Invalid narrative attribution')
        if r['team_a_code'] not in ALIASES.values() or r['team_b_code'] not in ALIASES.values() or r['team_a_code'] == r['team_b_code']:
            raise ValueError('Invalid narrative teams')
        scores = [nonnegative_integer(r[k], k) for k in ['score_a', 'score_b']]
        target = 4 if day.isoformat() == '2021-10-24' and set([r['team_a_code'], r['team_b_code']]) == {'blck', 'onic'} else 3 if day.month == 10 and day.day >= 21 else 2
        if max(scores) != target or min(scores) >= target or r['new_training_admitted'] is not False:
            raise ValueError('Invalid narrative score or training claim')
        path = directory / r['snapshot']
        if path.resolve().parent != directory.resolve():
            raise ValueError('Snapshot outside evidence directory')
        soup = BeautifulSoup(path.read_text(), 'html.parser')
        heading = soup.find('h1')
        if heading is None:
            raise ValueError('Missing article heading')
        # Start at the actual h1, not the same title in the document's head.
        article = ' '.join(str(n).strip() for n in heading.next_elements
                           if isinstance(n, str) and n.parent.name not in {'script', 'style'})[:4500]
        date_label = f'{day.strftime("%B")} {day.day}, {day.year}'
        if not r['anchor_text'] or r['anchor_text'] not in article or date_label not in article:
            raise ValueError('Narrative anchor or same-day report date missing')
        r['grade'] = 'secondary_report_corroboration_only'
        r['source_snapshot_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        r['snapshot_anchor_checked'] = True
    return claims


def corroborate_series(table_rows, narratives, fixtures):
    claims = compare(table_rows + narratives, fixtures)
    supported = {}
    for r in claims:
        if r['comparison'] == 'agree':
            supported.setdefault(r['source_fixture_id'], []).append(r)
    ledger = []
    for f in fixtures[fixtures.season == 8].itertuples():
        support = supported.get(f.source_fixture_id, [])
        if support:
            # ONE table is one report, not 54 independent publishers. This is coverage only.
            ledger.append(dict(season=8, date=f.date, source_fixture_id=f.source_fixture_id,
                               canonical_key=f.canonical_key, team_a_code=f.team_a_code, team_b_code=f.team_b_code,
                               score_a=int(f.score_a), score_b=int(f.score_b),
                               source_url=';'.join(sorted({r['source_url'] for r in support})),
                               supporting_claim_ids=';'.join(r.get('claim_id', 'regular_table') for r in support),
                               evidence_grade='contemporary_reporting_corroboration_only',
                               historical_score_date_review_complete=True, primary_recheck_complete=False,
                               new_training_admitted=False))
    return claims, ledger


def run():
    protected = [V / 'data/curated/verified_series.csv', V / 'data/curated/player_hero_observations.csv',
                 V.parent / 'csv_data/matches.csv', V.parent / 'csv_data/games.csv']
    hashes = lambda: {str(p.relative_to(V.parent)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    before = hashes()
    rows = parse_regular((E / 's8_oneesports.html').read_text())
    if len(rows) != 56:
        raise ValueError('Expected complete 56-series regular-season table')
    fx = pd.read_csv(protected[0], keep_default_na=False)
    result = compare(rows, fx)
    narratives = read_narratives()
    all_claims, ledger = corroborate_series(rows, narratives, fx)
    playoffs = [r for r in narratives if '2021-10-21' <= r['date'] <= '2021-10-24']
    soup = BeautifulSoup((E / 'rora_twis.html').read_text(), 'html.parser')
    checks = []
    for node in soup.find_all(string=lambda t: t and t.strip() == 'Tracyy'):
        cells = node.find_parent('tr').find_all('td', recursive=False)
        hero = cells[1].get_text(' ', strip=True)
        image = cells[1].find('img')
        checks.append(dict(player='Tracyy', hero_text=hero, image_url=image.get('src', '') if image else '',
                           source_url='https://ph-mpl.com/s17/data/match/rora-twis-20260502',
                           observed_on='2026-12-04', resolution='still_blank_at_primary_source' if not hero else 'requires_review',
                           game_number_not_inferred_from_player_row=True))
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(result).to_csv(OUT / 's8_secondary_comparisons.csv', index=False)
    pd.DataFrame(all_claims).to_csv(OUT / 's8_all_claim_comparisons.csv', index=False)
    pd.DataFrame(ledger).to_csv(OUT / 's8_corroborated_series.csv', index=False)
    pd.DataFrame(compare(playoffs, fx)).to_csv(OUT / 's8_playoff_comparisons.csv', index=False)
    followup = json.loads((E / 's8_conflict_followup.json').read_text())
    conflicts = [r for r in result if r['comparison'] == 'score_conflict']
    reviewed = []
    for r in conflicts:
        claims = [c for c in followup['claims'] if c['date'] == r['date'] and
                  {c['team_a_code'], c['team_b_code']} == {r['team_a_code'], r['team_b_code']}]
        checks_for_claim = compare(claims, fx)
        if not claims or any(c['comparison'] != 'agree' for c in checks_for_claim):
            raise ValueError('Follow-up does not support stored score')
        reviewed.append(dict(**r, followup_status='retain_stored_score_supported_by_match_reporting',
                             supporting_urls=';'.join(c['source_url'] for c in claims)))
    pd.DataFrame(reviewed).to_csv(OUT / 's8_conflict_followup.csv', index=False)
    queue = pd.read_csv(V / 'outputs/quality_controls_2026-12-04/repair_queue.csv', keep_default_na=False)
    by_id = {r['source_fixture_id']: r['comparison'] for r in result}
    queue['secondary_recheck_status'] = [by_id.get(r.fixture_id, 'not_reviewed_in_this_pass')
                                       if r.kind == 'fixture_source_recheck' else 'not_applicable' for r in queue.itertuples()]
    queue['primary_evidence_task_closed_this_pass'] = False
    reviewed_ids = {r['source_fixture_id'] for r in ledger}
    queue['historical_score_date_review_complete'] = [r.kind == 'fixture_source_recheck' and r.fixture_id in reviewed_ids
                                                      for r in queue.itertuples()]
    queue['resolved'] = [str(r.resolved).lower() == 'true' or r.historical_score_date_review_complete for r in queue.itertuples()]
    queue['resolution_scope'] = ['attributable_contemporary_result_alternative;official_result_table_not_rechecked'
                                  if r.historical_score_date_review_complete else r.resolution_scope for r in queue.itertuples()]
    queue.to_csv(OUT / 'repair_queue_progress.csv', index=False)
    agreed = {r['source_fixture_id'] for r in result if r['comparison'] == 'agree'}
    fx[(fx.season == 8) & ~fx.source_fixture_id.isin(agreed)].to_csv(OUT / 's8_remaining_without_secondary_agreement.csv', index=False)
    (OUT / 'blank_hero_recheck.json').write_text(json.dumps(checks, indent=2) + '\n')
    summary = dict(source_rows=len(rows), comparisons=pd.Series([r['comparison'] for r in result]).value_counts().to_dict(),
                   narrative_claims=len(narratives), corroborated_s8_series=len(ledger),
                   playoff_comparisons=pd.Series([r['comparison'] for r in compare(playoffs, fx)]).value_counts().to_dict(),
                   unresolved_priority_tasks=int((~queue.resolved).sum()),
                   remaining_s8_without_secondary_agreement=int(((fx.season == 8) & ~fx.source_fixture_id.isin(agreed)).sum()),
                   primary_recheck_still_open=64, tracyy_rows=checks, protected_sha256=before,
                   protected_unchanged=hashes() == before,
                   snapshots={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in E.iterdir() if p.is_file()},
                   limits='Secondary reports are corroborations, not new fixtures. Team aliases apply only to S8 display reconciliation, not franchise continuity. No training data or scores changed.')
    assert summary['protected_unchanged']
    (OUT / 'manifest.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    run()
