"""Fixed assumption changes; never select a model from these retrospective comparisons."""
import pandas as pd
from pipeline import ROOT
from series_research import build_features,GROUPS
from validation_controls import predict
from pipeline import metrics

V=ROOT/'v2';OUT=V/'outputs/validation_controls'


def run():
    fixtures=pd.read_csv(V/'data/curated/verified_series.csv');extended=pd.read_csv(V/'data/curated/verified_series_extended.csv')
    obs=pd.read_csv(V/'data/curated/player_hero_observations.csv',keep_default_na=False)
    frames={'original_s7_s18':build_features(fixtures,obs),
        'include_corroborated_s6':build_features(extended,obs),
        'reset_all_history_each_season':pd.concat([build_features(g,obs) for _,g in fixtures.groupby('season')],ignore_index=True),
        'all_roster_observations_missing':build_features(fixtures,obs.iloc[:0])}
    rows=[]
    for setting,frame in frames.items():
        for season in range(12,19):
            train=frame[frame.season<season];test=frame[frame.season==season]
            for model in ['rating_only','plus_past_roster_exploratory']:
                p=predict(train,test,GROUPS[model]);rows.append(dict(setting=setting,season=season,model=model,**metrics(test.target,p)))
    results=pd.DataFrame(rows);results.to_csv(OUT/'assumption_sensitivity.csv',index=False)
    lines=['# Sensitivity to historical identity and coverage assumptions','',
        'All variants keep the same model settings and evaluation fixtures. These are alternative assumptions, not competing verified identity graphs. No variant is selected from its Season 18 score.','',
        'Resetting history each season removes carryover around rebrands but also discards valid continuity. Adding Season 6 uses 67 results reconciled with the official schedule plus six contemporary-report resolutions of archive errors. Removing all roster observations checks how much the exploratory roster model depends on coverage. None measures the effect of an actual player transfer.','',
        '| Assumption | Model | S18 accuracy | S18 log loss |','| --- | --- | ---: | ---: |']
    for x in results[results.season==18].itertuples():lines.append(f'| {x.setting} | {x.model} | {x.accuracy:.2%} | {x.log_loss:.4f} |')
    lines+=['','Every rolling-season result is in assumption_sensitivity.csv. These scenarios address selected coverage/continuity assumptions; a validated roster and franchise identity graph is still missing.']
    (OUT/'SENSITIVITY.md').write_text('\n'.join(lines)+'\n')
    print(results[results.season==18].to_string(index=False))


if __name__=='__main__':run()
