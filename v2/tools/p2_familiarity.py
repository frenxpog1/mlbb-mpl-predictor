"""Round 484 (new priority 1, step C): H-P2 lineup familiarity vs the official ensemble. Spec fixed in
notes/PREREG_NEW_PRIORITIES_R481.md before running; one run. Same linking, cutoff, eligible series and beta fitting as
tools/p2_player_model.py (H-P1); the eligible set is asserted identical. Development data only.
Usage (from v2/): python3 tools/p2_familiarity.py [--lineups PATH] [--out DIR]"""
import argparse, collections, csv, itertools, json, math, sys
from pathlib import Path
V2 = Path(__file__).resolve().parents[1]; R = V2 / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(V2 / 'tools')); sys.path.insert(0, str(R))
import p2_player_audit as A
import p2_player_model as M


def familiarity(lineup, pairs, team):
    ps = list(itertools.combinations(sorted(lineup), 2))
    if len(ps) != 10: raise ValueError(f'lineup of {len(lineup)} players')
    return math.log1p(sum(pairs[(team, a, b)] for a, b in ps) / 10)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lineups', default=A.LINEUPS)
    ap.add_argument('--out', default=str(V2 / 'research/2026-12-13_p2_lineups')); a = ap.parse_args()
    E, rows = A.load(a.lineups); L, stat = A.link(E, rows)
    P = {r['sid']: r for r in csv.DictReader(open(R / 'out_rolling_predictions.csv'))}
    days = collections.defaultdict(list)
    for e in E: days[e['day']].append(e)
    pairs = collections.Counter(); last = {}; feats = []
    for day in sorted(days):
        for e in days[day]:
            pr = P.get(e['sid']); yr = int(day[:4]); sides = [L.get((e['sid'], s)) for s in (0, 1)]
            if pr and yr in M.YEARS and all(sides) and all(v['team'] in last for v in sides):
                f = [familiarity(last[v['team']], pairs, v['team']) for v in sides]
                feats.append(dict(sid=e['sid'], league=e['league'], year=yr, tour=e['tournament'], y=int(pr['y']), ens=float(pr['ensemble']),
                                  elo=float(pr['elo']), x=f[0] - f[1]))
        for e in days[day]:
            sides = [L.get((e['sid'], s)) for s in (0, 1)]
            if not all(sides): continue
            for v in sides:
                last[v['team']] = sorted(v['maps'][max(v['maps'])])
                for g, ps in v['maps'].items():
                    if len(ps) == 5:
                        for x, y in itertools.combinations(sorted(ps), 2): pairs[(v['team'], x, y)] += 1
    ref = json.loads((Path(a.out) / 'out_player_model_hp1.json').read_text())
    betas = {}; scored = []
    for yr in M.YEARS:
        tr = [(M.lg(f['ens']), f['x'], f['y']) for f in feats if f['year'] < yr]
        if len(tr) < 100: continue
        betas[yr] = round(M.fit_beta(tr), 4)
        scored += [{**f, 'cand': M.sg(M.lg(f['ens']) + betas[yr] * f['x'])} for f in feats if f['year'] == yr]
    assert len(scored) == ref['primary']['n'], (len(scored), ref['primary']['n'])
    summ = M.summarise if hasattr(M, 'summarise') else None
    out = dict(round=484, hypothesis='H-P2 lineup familiarity (notes/PREREG_NEW_PRIORITIES_R481.md)', label='DEVELOPMENT DATA - not a prospective test',
               betas=betas, eligible_same_as_hp1=True, primary=M.summ(scored),
               by_league={l: M.summ([r for r in scored if r['league'] == l]) for l in ('MPL ID', 'MPL PH', 'MPL MY')},
               by_year={y: M.summ([r for r in scored if r['year'] == y]) for y in M.YEARS},
               note='PH/MY rest on 1-2 tournaments: insufficient evidence (tools/prospective_test needs >= 5).')
    p = out['primary']; out['verdict'] = 'development candidate (CI below 0)' if p['ci95'][1] < 0 else 'negative: CI includes 0 or worse; recorded, no adoption'
    o = Path(a.out); (o / 'out_familiarity_hp2.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
