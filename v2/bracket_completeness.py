"""Audit source playoff rounds without collapsing same-day rematches."""
import json
from collections import Counter
from continue_research import ROOT, V2, read, write

OUT = V2/'outputs/continuation'


def compare_claim(claim, matches):
    aliases = {'Bren Esports': 'AP.Bren'}
    a, b = (aliases.get(claim[k], claim[k]) for k in ['team_a', 'team_b'])
    candidates = [m for m in matches if m['season'] == claim['season']
                  and m['stage'] == claim['stage']
                  and m['match_timestamp'][:10] == claim['event_date']
                  and {m['team_a_name'], m['team_b_name']} == {a, b}]
    exact = []
    for m in candidates:
        scores = [int(m['series_score_a']), int(m['series_score_b'])]
        if m['team_a_name'] != a:
            scores.reverse()
        if scores == [int(claim['score_a']), int(claim['score_b'])]:
            exact.append(m['match_id'])
    # Scores are compared only after collecting the full date/pair candidate group.
    # No row is relabeled or overwritten, and exact agreement does not certify its round.
    result = dict(claim)
    result.update(legacy_candidate_count=len(candidates),
                  legacy_candidate_ids=';'.join(m['match_id'] for m in candidates),
                  score_agreement_ids=';'.join(exact),
                  round_verified_in_legacy=False,
                  status='score_present_round_unlabelled' if exact else
                  ('no_score_representation_same_pair_date' if candidates else 'no_pair_date_representation'),
                  training_admitted=False)
    return result


def main():
    matches = read(ROOT/'csv_data/matches.csv')
    claims = read(V2/'data/evidence/early_playoff_round_claims.csv')
    keys = [(c['season'], c['event_date'], c['source_round']) for c in claims]
    if len(keys) != len(set(keys)):
        raise ValueError('Duplicate source round: do not count repeated reporting as another series')
    result = [compare_claim(c, matches) for c in claims]
    write(OUT/'early_playoff_round_review.csv', result)
    counts = {s: dict(source_rounds=sum(c['season']==s for c in claims),
                      legacy_playoff_rows=sum(m['season']==s and m['stage']=='Playoffs' for m in matches))
              for s in ['2','4']}
    summary = dict(scope=counts, review_status=dict(Counter(r['status'] for r in result)),
                   s2_primary_rounds=10, s4_claims_cover_full_playoffs=False,
                   original_rows_overwritten=0, training_rows_added=0,
                   caveat='S2 reports enumerate all ten playoff series versus nine CSV rows. S4 grand-final score is absent but omitted-versus-misrecorded round remains unresolved.')
    (OUT/'bracket_completeness.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
