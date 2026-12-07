"""Readable evidence, historical team patterns and evaluation slices from saved predictions."""
import json
from collections import Counter
import numpy as np
import pandas as pd
from scipy.stats import beta
from pipeline import OUT, ROOT, NAMES, audit_data, metrics


def rate(w,n):
    lo,hi=beta.ppf([.025,.975],w+2,n-w+2)
    return f'{int(w)}/{int(n)}; smoothed {(w+2)/(n+4):.0%} ({lo:.0%}–{hi:.0%})'


def main():
    pred=pd.read_csv(OUT/'predictions.csv')
    teams=pd.read_csv(OUT/'team_profiles.csv')
    official=pd.read_csv(ROOT/'v2/notes/official_s17_reference.csv')
    comparison=teams.merge(official,on='team',validate='one_to_one',suffixes=('_local','_official'))
    comparison['local_series_losses']=comparison.series-comparison.series_wins_local
    comparison['local_map_losses']=comparison.maps-comparison.map_wins_local
    comparison['matches_reference']=(comparison.series_wins_local.eq(comparison.series_wins_official)
        &comparison.local_series_losses.eq(comparison.series_losses)
        &comparison.map_wins_local.eq(comparison.map_wins_official)
        &comparison.local_map_losses.eq(comparison.map_losses))
    comparison.to_csv(OUT/'official_standings_comparison.csv',index=False)
    valid,_,_=audit_data()
    hero_rows=[]
    for x in valid[valid.season==17].itertuples():
        try:picks=json.loads(x.picks)
        except (ValueError,TypeError):continue
        for side,team in [('blue',x.blue_side_team),('red',x.red_side_team)]:
            for h in picks.get(side,[]):hero_rows.append(dict(team=team,hero=h,win=int(x.map_winner==team)))
    heroes=pd.DataFrame(hero_rows).groupby(['team','hero']).win.agg(['count','sum']).reset_index()
    heroes.to_csv(OUT/'team_hero_history.csv',index=False)
    lines=['# Historical team patterns: Season 17 regular season','',
        'Scope: the recorded regular season ending May 17, 2026. These are not current November scouting reports. Exact source team identities are retained.', '',
        f"All {int(comparison.matches_reference.sum())}/{len(comparison)} team totals match the season-specific official standings checked November 29: https://ph-mpl.com/s17/data . This verifies aggregate series/map totals, not every map, lineup, draft, duration or patch.", '',
        'The archive home page has a standings widget that differs from its season-specific data page. Use the data page and date-labelled schedule, not a generic homepage widget.', '',
        'Rates below use Beta(2,2) shrinkage and 95% posterior intervals under a simple independent-trial model. Shared opponents and maps in a series break independence, so these intervals are illustrative and may be too narrow. Counts are the primary evidence. “After loss” means winning the next map in that same series, not a measured psychological trait.','']
    for x in teams.sort_values('team').itertuples():
        h=heroes[heroes.team==x.team].sort_values(['count','hero'],ascending=[False,True])
        frequencies=h['count'].to_numpy();probs=frequencies/frequencies.sum()
        effective=float(np.exp(-np.sum(probs*np.log(probs))))
        observed=(h.head(5)['hero']+' ('+h.head(5)['count'].astype(str)+')').str.cat(sep=', ')
        lines += [f'## {x.team}', '',
            f'- Series wins: {x.series_wins}/{x.series}; maps: {x.map_wins}/{x.maps}; first-map wins: {x.first_map_wins}/{x.series}.',
            f'- Next-map wins after a loss: {rate(x.after_loss_wins,x.after_loss_trials)}.',
            f'- Blue side: {rate(x.blue_wins,x.blue_trials)}. Red side: {rate(x.red_wins,x.red_trials)}.',
            f'- Most frequent drafted heroes (pick counts): {observed}. Effective hero variety: {effective:.1f}.',
            '- Review questions: does the side difference persist against comparable opponents? Are losses associated with draft restrictions, patch changes or objective trades? Check VODs before explaining why.',
            '- What this cannot establish: tilt, confidence, coach quality, true hero counter effects, or a specific player weakness. Winning teams may pick a hero more often because it fits their style; that does not prove the hero caused wins.','']
    lines += ['## A useful scouting workflow','',
        '1. Pick a pattern with enough observations, e.g. losses after first-map defeat.',
        '2. Compare opponents, side, patch, roster and series format before giving it an explanation.',
        '3. Review several wins as well as losses. Record draft timing, first major mistake, objective trade and recovery decisions with VOD timestamps.',
        '4. Write a falsifiable hypothesis: “performance drops when two comfort picks are banned,” then test it on later fixtures.',
        '5. Keep evidence and interpretation in separate columns. Avoid permanent labels from a short bad run.']
    (OUT/'TEAM_PATTERNS.md').write_text('\n'.join(lines)+'\n')
    slices=[]
    for (season,stage),x in pred.assign(task=np.where(pred.game_number==1,'game_1','later_maps')).groupby(['season','task']):
        for n in NAMES+['ensemble']:slices.append(dict(season=int(season),task=stage,model=n,**metrics(x.target,x[n])))
    pd.DataFrame(slices).to_csv(OUT/'task_metrics.csv',index=False)
    calibration=[]
    for label,x in [('development',pred[pred.season<17]),('latest_diagnostic',pred[pred.season==17])]:
        for n in NAMES+['ensemble']:
            for lo in np.arange(0,1,.2):
                z=x[(x[n]>=lo)&(x[n]<lo+.2)]
                if len(z):calibration.append(dict(partition=label,model=n,lower=float(lo),upper=float(lo+.2),
                    n=len(z),mean_probability=float(z[n].mean()),observed_blue_rate=float(z.target.mean())))
    pd.DataFrame(calibration).to_csv(OUT/'calibration.csv',index=False)
    print(f'Official aggregate comparison: {comparison.matches_reference.sum()}/{len(comparison)} teams match')


if __name__=='__main__':main()
