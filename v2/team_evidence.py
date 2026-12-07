"""Latest descriptive scouting evidence; map labels retain their secondary provenance."""
import json,math
import pandas as pd
from pipeline import ROOT

V=ROOT/'v2'


def interval(w,n):
    p=w/n;z=1.96;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return f'{c-h:.0%}–{c+h:.0%}'


def run():
    fixtures=pd.read_csv(V/'data/curated/verified_series.csv');fixtures=fixtures[fixtures.season==18]
    maps=pd.read_csv(V/'data/curated/map_results.csv');maps=maps[maps.season==18]
    drafts=pd.read_csv(V/'data/curated/s18_draft_crosscheck.csv')
    slots=pd.read_csv(V/'data/curated/player_hero_observations.csv');slots=slots[slots.season==18]
    names=dict(zip(fixtures.team_a_code,fixtures.team_a_name));names.update(zip(fixtures.team_b_code,fixtures.team_b_name))
    lines=['# Season 18 team evidence through October 25, 2026','',
        'Series scores reconcile with the official schedule. Map winners, sides and bans come from the attributed secondary archive, with all 344 team-map pick sets either matching by formatting (311) or explicit alias candidates (33). These are historical descriptions, not current roster forecasts or causal weaknesses.','',
        '| Team | Series wins / played | Maps won / played | Map win interval | Blue wins / played | Red wins / played |','| --- | ---: | ---: | --- | ---: | ---: |']
    sections=[];stats=[]
    for team in sorted(names):
        f=fixtures[(fixtures.team_a_code==team)|(fixtures.team_b_code==team)]
        wins=sum((r.score_a>r.score_b) if r.team_a_code==team else (r.score_b>r.score_a) for r in f.itertuples())
        d=drafts[drafts.team_code==team].merge(maps[['source_fixture_id','game_number','winner']],on=['source_fixture_id','game_number'],validate='one_to_one')
        w=int(d.winner.eq(team).sum());blue=d[d.side=='blue'];red=d[d.side=='red']
        lines.append(f'| {names[team]} | {wins}/{len(f)} | {w}/{len(d)} | {interval(w,len(d))} | {blue.winner.eq(team).sum()}/{len(blue)} | {red.winner.eq(team).sum()}/{len(red)} |')
        stats.append(dict(team_code=team,series_wins=wins,series_played=len(f),map_wins=w,map_played=len(d)))
        matchups=[]
        for r in f.itertuples():
            opponent=r.team_b_code if r.team_a_code==team else r.team_a_code
            won=(r.score_a>r.score_b) if r.team_a_code==team else (r.score_b>r.score_a)
            matchups.append((opponent,int(won)))
        matchup=pd.DataFrame(matchups,columns=['opponent','won']).groupby('opponent').won.agg(['sum','count'])
        matchup['rate']=matchup['sum']/matchup['count'];low=matchup.sort_values(['rate','count'],ascending=[True,False]).iloc[0];op=low.name
        recent=slots[slots.team_code==team];last=recent.date.max();participants=sorted(recent[recent.date==last].player.unique())
        sections.extend(['',f'## {names[team]}','',
            f'Lowest recorded series matchup: {int(low["sum"])}/{int(low["count"])} wins against {names.get(op,op)}. This is a small historical matchup sample, affected by opponent strength, format and roster changes.',
            f'Observed participants on the last recorded date ({last}): '+', '.join(participants)+'. This can combine substitutes across a date and does not establish a future starting five.',
            'Scouting question: inspect the relevant VODs for draft constraints, objective setup and decision errors before naming a repeatable weakness. Side splits are unadjusted for opponent strength and side selection.'])
    lines+=sections+['','Map intervals use Wilson binomial intervals as a descriptive approximation; within-team and within-series dependence means they are not exact uncertainty estimates. No psychological trait or patch effect is inferred.']
    out=V/'outputs/series_research';(out/'TEAM_EVIDENCE_S18.md').write_text('\n'.join(lines)+'\n')
    pd.DataFrame(stats).to_csv(out/'team_summary_s18.csv',index=False)
    print('Saved evidence for',len(stats),'teams')


if __name__=='__main__':run()
