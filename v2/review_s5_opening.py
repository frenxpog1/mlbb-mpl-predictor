"""Compare attributed opening-week claims with raw rows; never repair them silently."""
import csv,hashlib,json
from collections import Counter
from pathlib import Path
from input_validation import calendar_day,nonnegative_integer,https_source

V=Path(__file__).resolve().parent;ROOT=V.parent;OUT=V/'outputs/s5_opening'


def read(p):
    with Path(p).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))


def review(claims,matches,games,disputes):
    rows=[]
    def add(kind,status,url,match_id='',game_number='',team='',reported='',raw='',notes=''):
        rows.append(dict(claim_type=kind,review_status=status,source_url=url,legacy_match_id=match_id,
                         evidence_grade='contemporary_announced_window_not_actual_time' if kind=='date_window' else 'contemporary_report_partial_narrative',
                         game_number=game_number,team=team,reported_value=reported,raw_value=raw,
                         note=notes,training_admitted=False,exact_event_date_verified=False))
    for c in claims['series']:
        if not https_source(c['source_url']):raise ValueError('Invalid report source')
        winners=c['winner_sequence'];a,b=c['team_a'],c['team_b']
        score=[nonnegative_integer(c[k],k) for k in ['score_a','score_b']]
        if a==b or set(winners)-{a,b} or [winners.count(a),winners.count(b)]!=score:raise ValueError('Invalid narrative winner sequence')
        if max(score)!=2 or min(score)>1:raise ValueError('Scoped opening series must be BO3')
        if any(Counter(winners[:i])[max(set(winners[:i]),key=winners[:i].count)]>=2 for i in range(1,len(winners))):
            raise ValueError('Sequence continues after BO3 was won')
        candidates=[r for r in matches if r['season']=='5' and r['stage']=='Regular Season'
                    and {r['team_a_name'],r['team_b_name']}=={a,b}
                    and '2020-02-28'<=r['match_timestamp'][:10]<='2020-03-01']
        if len(candidates)!=1:raise ValueError('Narrative must identify exactly one fixture without score matching')
        fixture=candidates[0];mid=fixture['match_id'];linked=[g for g in games if g['match_id']==mid]
        for i,winner in enumerate(winners,1):
            found=[g for g in linked if g['game_number']==str(i)]
            raw=found[0]['map_winner'] if len(found)==1 else ''
            status='map_winner_corroborated' if len(found)==1 and raw==winner else 'map_winner_conflict_or_missing'
            add('map_winner',status,c['source_url'],mid,i,reported=winner,raw=raw,
                notes='Secondary narrative evidence; existing map, not an additional independent outcome.')
        for d in c['partial_draft_mentions']:
            if d['team'] not in {a,b}:raise ValueError('Draft team does not participate')
            number=nonnegative_integer(d['game_number'],'game_number')
            if not 1<=number<=len(winners):raise ValueError('Draft game number outside narrative')
            if not d['heroes'] or len(set(d['heroes']))!=len(d['heroes']):raise ValueError('Invalid partial draft mentions')
            found=[g for g in linked if g['game_number']==str(number)]
            observed=[]
            if len(found)==1:
                g=found[0]
                if d['team']==g['blue_side_team']:side='blue'
                elif d['team']==g['red_side_team']:side='red'
                else:side=None
                if side:observed=json.loads(g['picks']).get(side,[])
            agrees=bool(observed) and set(d['heroes']).issubset(observed)
            add('partial_draft','partial_mentions_corroborated' if agrees else 'partial_draft_conflict_or_missing',
                c['source_url'],mid,number,d['team'],json.dumps(d['heroes']),json.dumps(observed),
                'Partial mentions only; disagreement does not identify which source is wrong. No player/side certification.')
    announcement=claims['announcement'];start=calendar_day(announcement['planned_window_start']);end=calendar_day(announcement['planned_window_end'])
    if start>end or not https_source(announcement['source_url']):raise ValueError('Invalid announced window/source')
    for d in disputes:
        found=[m for m in matches if m['match_id']==d['match_id']]
        if len(found)!=1:raise ValueError('Date dispute must identify one raw fixture')
        raw=calendar_day(found[0]['match_timestamp'][:10])
        add('date_window','raw_date_outside_announced_window' if not start<=raw<=end else 'exact_date_still_disputed',
            announcement['source_url'],d['match_id'],reported=f'{start}/{end}',raw=str(raw),
            notes='Announced weekend is not an actual fixture timestamp. Secondary candidate '+d['candidate_date']+' remains unpromoted.')
    return rows


def main():
    paths=[ROOT/'csv_data/matches.csv',ROOT/'csv_data/games.csv',V/'data/evidence/s5_opening_narratives.json',V/'data/evidence/s5_opening_date_disagreements.csv']
    digest=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before=digest();claims=json.loads(paths[2].read_text());rows=review(claims,read(paths[0]),read(paths[1]),read(paths[3]))
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/'opening_review.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(checked_on=claims['checked_on'],review_rows=len(rows),statuses=dict(Counter(r['review_status'] for r in rows)),
                 newly_corroborated_series_scores=0,s5_contemporary_score_coverage='52/55_unchanged',
                 exact_fixture_dates_certified=0,new_training_rows=0,protected_sha256=before,inputs_unchanged=digest()==before)
    if not summary['inputs_unchanged']:raise RuntimeError('Research input changed')
    (OUT/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
