"""Flatten a tools/mlbbhub_fetch.py folder into CSVs (series.csv, games.csv, players.csv) next to the raw JSON.
Data: MLBBHub (mpl.mlbbhub.com), used with permission; drafts/sides partly Liquipedia (CC BY-SA 3.0).
Picks/bans are in wiki slot order, not pick order. Usage: python3 -I tools/mlbbhub_flatten.py /mnt/project-files/mlbbhub/2026-12-07"""
import csv, json, sys
from pathlib import Path

nm = lambda t: (t or {}).get('name') or (t or {}).get('label')
LABELS = ('Total Gold', 'Gold / Min', 'Lord Kill', 'Tortoise Kill', 'Tower Destroy', 'Total Damage')


def swapped(g):
    """Are this game's team totals (kills and summary) listed team B first? Returns (True/False, how it was decided).
    MLBBHub's PH totals are blue side first even though they are labelled teamA/teamB, while player rows are by team.
    So compare the totals with each team's own player rows (gold, then kills). Only if those cannot decide, use the side:
    PH-style games (with a summary) and team A on red. The side label alone is wrong in 1 PH S18 game and missing in others."""
    sm = {x['label']: (x['teamA'], x['teamB']) for x in g.get('summary') or []}; pl = g.get('players') or []
    for lab, key, pair in (('gold', 'gold', sm.get('Total Gold')), ('kills', 'kills', (g.get('teamAKills'), g.get('teamBKills')))):
        v = {s: [p.get(key) for p in pl if p.get('side') == s] for s in 'ab'}
        if not pair or None in pair or any(len(x) != 5 or None in x for x in v.values()): continue
        a, b = sum(v['a']), sum(v['b']); keep = abs(pair[0] - a) + abs(pair[1] - b); swap = abs(pair[0] - b) + abs(pair[1] - a)
        if keep != swap: return swap < keep, 'player ' + lab
    side = (g.get('sides') or {}).get('teamA')
    return bool(sm) and side == 'red', 'side' if side else 'unknown'


def main(root):
    S, G, P = [], [], []
    for mf in sorted(root.glob('*/s*/matches/*.json')):
        d = json.loads(mf.read_text()).get('data') or {}
        m = d.get('match') or d
        if not m: continue
        reg, sea = m['region'], m['season']
        S.append(dict(match_id=m['id'], region=reg, season=sea, stage=(m.get('stage') or {}).get('name'), round=(m.get('round') or {}).get('label'),
                      date=m.get('localDate'), team_a=nm(m.get('teamA')), team_b=nm(m.get('teamB')), score_a=m.get('scoreA'), score_b=m.get('scoreB'), best_of=m.get('bestOf')))
        for g in d.get('games', []):
            dr = g.get('draft') or {}; sm = {x['label']: (x['teamA'], x['teamB']) for x in g.get('summary') or []}
            swap, how = swapped(g); ka, kb = g.get('teamAKills'), g.get('teamBKills')
            if swap: ka, kb = kb, ka
            row = dict(match_id=m['id'], region=reg, season=sea, date=m.get('localDate'), game=g['gameNo'], team_a=nm(g.get('teamA')), team_b=nm(g.get('teamB')),
                       winner_side=g.get('winnerSide'), winner_source=g.get('winnerSource'), duration_sec=g.get('durationSec'),
                       kills_a=ka, kills_b=kb, side_a=(g.get('sides') or {}).get('teamA'),
                       picks_a='|'.join((h or {}).get('id', '') for h in dr.get('picksA') or []), picks_b='|'.join((h or {}).get('id', '') for h in dr.get('picksB') or []),
                       bans_a='|'.join((h or {}).get('id', '') for h in dr.get('bansA') or []), bans_b='|'.join((h or {}).get('id', '') for h in dr.get('bansB') or []),
                       n_players=len(g.get('players') or []))
            row['summary_swapped_for_red'] = int(swap and bool(sm)); row['order_checked_with'] = how
            for lab in LABELS:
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


if __name__ == '__main__':
    main(Path(sys.argv[1]))
