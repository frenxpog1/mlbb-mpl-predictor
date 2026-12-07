"""Strict patch admission. A public release date never proves tournament deployment."""
import json
import re
import pandas as pd
from pipeline import ROOT, write_json
from input_validation import aware_utc, https_source

PATCH_DIR=ROOT/'v2/data/patches'


def resolve_patch(fixture_id, assignments, prediction_time=None):
    rows=assignments[assignments.source_fixture_id.eq(fixture_id)]
    rows=rows[rows.verification.eq('tournament_patch_confirmed')]
    if len(rows)!=1:return None
    row=rows.iloc[0]
    version=str(row.patch_version).strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+[a-zA-Z]?',version):return None
    if not https_source(row.source_url):return None
    if prediction_time is not None:
        try:
            known,cutoff=aware_utc(row.get('known_at')),aware_utc(prediction_time)
        except ValueError:return None
        if known>cutoff:return None
    return version


def eligible_changes(changes, patch, prediction_time):
    if patch is None:return changes.iloc[:0]
    required={'patch_version','mode','verification','known_at','source_url'}
    if not required.issubset(changes.columns):return changes.iloc[:0]
    try:cutoff=aware_utc(prediction_time)
    except ValueError:return changes.iloc[:0]
    def available(value):
        try:return aware_utc(value)<=cutoff
        except ValueError:return False
    return changes[(changes.patch_version==patch)&(changes['mode']=='tournament_5v5')
                   &(changes.verification=='verified_change')
                   &changes.known_at.map(available)&changes.source_url.map(https_source)]


def exposure(previous_pick_shares, changes):
    """Separate change facets; no invented universal buff=+1/nerf=-1 team-strength score."""
    values={}
    for x in changes.itertuples():
        if x.unit not in ['percent','seconds','points','gold','hp','damage']:continue
        if pd.isna(x.old_value) or pd.isna(x.new_value) or x.old_value==0:continue
        key=f'{x.entity_type}_{x.attribute}_{x.unit}'
        values[key]=values.get(key,0)+previous_pick_shares.get(x.entity_key,0)*(x.new_value-x.old_value)/abs(x.old_value)
    return values


def main():
    old=pd.read_csv(ROOT/'csv_data/patches.csv').fillna('')
    reviewed=pd.read_csv(PATCH_DIR/'official_review_inventory.csv')
    inventory=[]
    for x in old.itertuples():
        try:hero=json.loads(x.hero_adjustments)
        except (ValueError,TypeError):hero={}
        found=reviewed[reviewed.patch_version.astype(str).str.lower()==str(x.patch_version).lower()]
        status=found.status.iloc[0] if len(found) else 'full_text_not_verified'
        inventory.append(dict(patch_version=x.patch_version,legacy_release_timestamp=x.release_timestamp,
            release_date_status='legacy_unverified_not_tournament_effective_date',
            legacy_hero_entries=len(hero),legacy_item_data_present=bool(x.item_adjustments),
            review_status=status,source_url=found.source_url.iloc[0] if len(found) else '',
            competitive_assignment_status='unresolved',notes='Legacy scalar labels and automatic heading counts are not validated feature weights.'))
    for x in reviewed.itertuples():
        if not any(str(r['patch_version']).lower()==str(x.patch_version).lower() for r in inventory):
            inventory.append(dict(patch_version=x.patch_version,legacy_release_timestamp='',release_date_status='not_in_legacy_index',
                legacy_hero_entries=0,legacy_item_data_present=False,review_status=x.status,
                source_url=x.source_url,competitive_assignment_status='unresolved',notes='Official article reviewed; no tournament deployment inferred.'))
    pd.DataFrame(inventory).to_csv(PATCH_DIR/'coverage_inventory.csv',index=False)
    matches=pd.read_csv(ROOT/'csv_data/matches.csv')
    ranges=matches.groupby('season',dropna=False).patch_version.agg(lambda s:'; '.join(sorted(set(s.dropna())))).reset_index()
    ranges['assignment_status']='season_range_or_missing_not_exact_fixture_patch'
    ranges.to_csv(PATCH_DIR/'season_patch_gaps.csv',index=False)
    columns=['source_fixture_id','patch_version','verification','source_url','known_at']
    p=PATCH_DIR/'tournament_assignments.csv'
    if not p.exists():pd.DataFrame(columns=columns).to_csv(p,index=False)
    change_columns=['patch_version','entity_type','entity_key','attribute','old_value','new_value','unit','mode','verification','known_at','source_url']
    p=PATCH_DIR/'verified_numeric_changes.csv'
    if not p.exists():pd.DataFrame(columns=change_columns).to_csv(p,index=False)
    summary=dict(legacy_patch_rows=len(old),indexed_versions=len(inventory),
        official_full_articles=int((reviewed.status=='full_article_inspected').sum()),
        official_empty_articles=int((reviewed.status=='article_body_unavailable').sum()),
        exact_tournament_assignments=sum(resolve_patch(k, pd.read_csv(PATCH_DIR/'tournament_assignments.csv')) is not None
            for k in pd.read_csv(PATCH_DIR/'tournament_assignments.csv').source_fixture_id.unique()),
        training_status='requires_both_tournament_patch_and_change_scope_verification',
        reading_limit='All legacy rows inspected; full historical text is not complete. Ten official full articles were inspected. Mode-specific and cosmetic sections must not be pooled into competitive balance signals.')
    write_json(PATCH_DIR/'coverage.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
