"""Round 212: M8 viewing pack. Round 480: exact scores rescaled to the printed Bo3/Bo5 odds (audit P1, one distribution). One line per matchup among the top-N teams by m8_sim.csv title odds:
map chance, Bo3/Bo5 series odds (plain and with sd75 rating noise from m8_matrix.csv), Bo3 exact scores from the
beta urn (kappa 10, live_model.exact_scores) and Bo5 exact scores (independent maps, as live_model).
Inputs are whatever m8_model.py / m8_sim.py last wrote - rerun those first when M8 rosters land (M8_RUNBOOK.md).
Usage: python picks/m8_viewing_pack.py [--top 8] [--out ../../frenx_vs_model/M8_VIEWING_PACK.md]
"""
import argparse, csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_model import exact_scores
H = os.path.dirname(os.path.abspath(__file__))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--top', type=int, default=8)
    ap.add_argument('--out', default=os.path.join(H, 'M8_VIEWING_PACK.md')); a = ap.parse_args()
    sim = list(csv.DictReader(open(os.path.join(H, 'm8_sim.csv'))))
    sim.sort(key=lambda r: -float(r['title'])); top = sim[:a.top]
    teams = {r['team']: r for r in csv.DictReader(open(os.path.join(H, 'm8_teams.csv')))}
    M = {(r['team_a'], r['team_b']): r for r in csv.DictReader(open(os.path.join(H, 'm8_matrix.csv')))}
    names = [r['team'] for r in top]
    lines = ['# M8 viewing pack (odds per likely knockout matchup)', '',
             'Model: m8_model.py ratings (team-name fallback while Liquipedia M8 player slots are blank, so treat as',
             'provisional; rosters add ~5 pts at internationals, round 90). Rerun `python picks/m8_model.py`,',
             '`python picks/m8_sim.py`, then this script, once rosters land (M8_RUNBOOK.md).', '',
             'Title odds (m8_sim, sd 150): ' + ', '.join(f"{r['team']} {float(r['title']):.0%}" for r in top), '',
             'Reading: "Bo3" = series win chance for the first team; "noise" = same with rating noise sd 75 (round 59,',
             'better for group/Swiss; knockouts were calibrated without it, round 85). Bo3 exact scores use the beta urn',
             '(more 2-0s, round 111/127). Knockout first round is Bo3, later rounds Bo5, final Bo7.', '',
             '| Matchup (A vs B) | Map A | Bo3 A (noise) | Bo3 2-0 / 2-1 / 1-2 / 0-2 | Bo5 A (noise) | Bo5 3-0 / 3-1 / 3-2 / 2-3 / 1-3 / 0-3 |',
             '|---|---|---|---|---|---|']
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            r = M[(x, y)]; q = float(r['map_p_a'])
            e3 = exact_scores(q, q, 0, 0, 2, 10, series=float(r['bo3_p_a']))  # R480: exact scores sum to the printed series odds
            e5 = exact_scores(q, q, 0, 0, 3, None, series=float(r['bo5_p_a']))
            s3 = '/'.join(f'{e3[k]:.0%}' for k in [(2, 0), (2, 1), (1, 2), (0, 2)])
            s5 = '/'.join(f'{e5[k]:.0%}' for k in [(3, 0), (3, 1), (3, 2), (2, 3), (1, 3), (0, 3)])
            lines.append(f"| {x} vs {y} | {q:.0%} | {float(r['bo3_p_a']):.0%} ({float(r['bo3_p_a_sd75']):.0%}) | {s3} | "
                         f"{float(r['bo5_p_a']):.0%} ({float(r['bo5_p_a_sd75']):.0%}) | {s5} |")
    lines += ['', 'Ratings used: ' + ', '.join(f"{n} {float(teams[n]['rating']):.0f}" for n in names),
              '', 'Live during a series: `python picks/live_model.py` (score, previous map minutes, draft) beats these',
              'pre-series lines once map 1 is played (round 54: ~79% after G1).',
              '', '## Reading a draft (rounds 177, 243, 281, 288, 294)',
              '- The draft is a small edge on top of team strength: about 1 point per map on average, about 5 points in a',
              '  decider (1-1 in Bo3, 2-2 in Bo5), where it matters most.',
              '- Favourite (70%+) whose draft also looks better won 83.5% of domestic maps; with a worse-looking draft',
              '  64.9% (draft_agreement_cheatsheet.md).',
              '- The last two bans of each team usually hit a role the opponent has not filled yet (75% vs 42% by chance):',
              '  they tell you what each side fears for the final picks.',
              "- The final counter pick (red's last) weighed most in older draft-only data, but this was not confirmed once",
              '  team strength is included (too few maps). Treat it as colour, not a signal.']
    open(a.out, 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines[:20])); print('...', len(lines), 'lines ->', a.out)

if __name__ == '__main__':
    main()
