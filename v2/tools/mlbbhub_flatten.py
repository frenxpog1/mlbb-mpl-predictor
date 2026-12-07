"""Flatten a tools/mlbbhub_fetch.py folder into CSVs (series.csv, games.csv, players.csv) next to the raw JSON.
Data: MLBBHub (mpl.mlbbhub.com), used with permission; drafts/sides partly Liquipedia (CC BY-SA 3.0).
Picks/bans are in wiki slot order, not pick order. Usage: python3 -I tools/mlbbhub_flatten.py /mnt/project-files/mlbbhub/2026-12-07"""
import csv, json, sys
from pathlib import Path
root = Path(sys.argv[1]); S, G, P = [], [], []
nm = lambda t: (t or {}).get('name') or (t or {}).get('label')
for mf in sorted(root.glob('*/s*/matches/*.json')):
    d = json.loads(mf.read_text()).get('data') or {}
    m = d.get('match') or d
    if not m: continue
    reg, sea = m['region'], m['season']
    S.append(dict(match_id=m['id'], region=reg, season=sea, stage=(m.get('stage') or {}).get('name'), round=(m.get('round') or {}).get('label'),
                  date=m.get('localDate'), team_a=nm(m.get('teamA')), team_b=nm(m.get('teamB')), score_a=m.get('scoreA'), score_b=m.get('scoreB'), best_of=m.get('bestOf')))
    for g in d.get('games', []):
        dr = g.get('draft') or {}; sm = {x['label']: (x['teamA'], x['teamB']) for x in g.get('summary') or []}
        row = dict(match_id=m['id'], region=reg, season=sea, date=m.get('localDate'), game=g['gameNo'], team_a=nm(g.get('teamA')), team_b=nm(g.get('teamB')),
                   winner_side=g.get('winnerSide'), winner_source=g.get('winnerSource'), duration_sec=g.get('durationSec'),
                   kills_a=g.get('teamAKills'), kills_b=g.get('teamBKills'), side_a=(g.get('sides') or {}).get('teamA'),
                   picks_a='|'.join((h or {}).get('id', '') for h in dr.get('picksA') or []), picks_b='|'.join((h or {}).get('id', '') for h in dr.get('picksB') or []),
                   bans_a='|'.join((h or {}).get('id', '') for h in dr.get('bansA') or []), bans_b='|'.join((h or {}).get('id', '') for h in dr.get('bansB') or []),
                   n_players=len(g.get('players') or []))
        # PH game summaries are listed blue side first (checked 2026-12-07: with team A on red, the 'teamA' summary
        # matches the loser 97% of the time), so swap them when team A played red; unknown side = left as is.
        swap = (g.get('sides') or {}).get('teamA') == 'red'
        row['summary_swapped_for_red'] = int(swap and bool(sm))
        for lab in ('Total Gold', 'Gold / Min', 'Lord Kill', 'Tortoise Kill', 'Tower Destroy', 'Total Damage'):
            k = lab.lower().replace(' / ', '_per_').replace(' ', '_')
            va, vb = sm.get(lab, (None, None))
            row[k + '_a'], row[k + '_b'] = (vb, va) if swap else (va, vb)
        G.append(row)
        for p in g.get('players') or []:
            P.append(dict(match_id=m['id'], region=reg, season=sea, date=m.get('localDate'), game=g['gameNo'], side=p['side'], slot=p['slot'],
                          team=nm(p.get('team')), player=(p.get('player') or {}).get('name'), player_id=(p.get('player') or {}).get('id'),
                          hero=(p.get('hero') or {}).get('id'), lane=p.get('lane'), kills=p.get('kills'), deaths=p.get('deaths'), assists=p.get('assists'),
                          gold=p.get('gold'), hero_damage=p.get('heroDamage'), damage_taken=p.get('damageTaken'), tower_damage=p.get('towerDamage')))
for name, rows in (('series', S), ('games', G), ('players', P)):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(root / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print(name, len(rows))
