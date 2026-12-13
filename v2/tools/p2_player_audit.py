"""Round 481 (new priority 1, step A): forecast-time lineup availability audit. Descriptive only, no model.
Links every dated map lineup (research_state/p2_lineups/lineups.csv, tools/p2_lineups.py) to a core series (events()):
id-mpl.com rows by their Liquipedia series id; MLBBHub rows by league, day (+-1) and best overlap with the series'
roster cards. Then, per domestic series side in the league-seasons that have any per-map lineup source:
  card        = Liquipedia season roster card listed (known at season start; page revision time not stored)
  announced   = announced starters before game 1: no free source -> always 0
  prev        = last lineup of the same team observed on an EARLIER day (usable at forecast time)
  g1          = game-1 lineup (observed only after play began; NOT usable pre-match)
  prev_eq_g1  = the forecast-time proxy was exactly right; g1_in_card = all 5 game-1 starters on the roster card
Roles: MLBBHub 'lane' field coverage; Liquipedia cards list players in role order from ~2023 (R14), unverified per map.
Usage (from v2/): python3 tools/p2_player_audit.py [--lineups PATH] [--out DIR]"""
import argparse, collections, csv, datetime, json, re, sys
from pathlib import Path
V2 = Path(__file__).resolve().parents[1]; R = V2 / 'research/2026-12-05_why_teams_win'
sys.path.insert(0, str(R))
norm = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'^(page|name):', '', s.strip(), flags=re.I).lower())
D = lambda s: datetime.date.fromisoformat(s[:10])
import os
LINEUPS = os.environ.get('MLBB_LINEUPS', '/mnt/project-files/research_state/p2_lineups/lineups.csv')  # round 482: configurable
HUB_PLAYERS = Path(os.environ.get('MLBB_HUB_DIR', '/mnt/project-files/mlbbhub/2026-12-07')) / 'players.csv'
LEAGUE = {'MPL ID': 'MPL ID', 'MPL PH': 'MPL PH', 'MPL MY': 'MPL MY'}

def load(lineups):
    from common import events
    if not Path(lineups).exists(): raise SystemExit(f'missing {lineups}: build it with tools/p2_lineups.py --out DIR (needs MLBBHub + id-mpl.com data), or set MLBB_LINEUPS')
    E = [e for e in events() if e.get('kind') == 'domestic']
    rows = [r for r in csv.DictReader(open(lineups)) if r['date'] and r['status'] not in ('incomplete', 'undated', 'label_swap_suspect', 'foreign_lineup_suspect')]
    return E, rows

def link(E, rows):
    """Return {(sid, side): {'team': source team, 'source':..., 'maps': {game: [players]}}} and per-row link stats."""
    bysid = {e['sid']: e for e in E}; byday = collections.defaultdict(list)
    for e in E: byday[(e['league'], e['day'])].append(e)
    cards = {e['sid']: [{norm(p) for p in side} for side in e.get('players') or [[], []]] for e in E}
    out = collections.defaultdict(lambda: {'maps': {}}); stat = collections.Counter()
    for r in rows:
        ps = [norm(x) for x in r['players'].split('|')]; cand = []
        if r['source'] == 'idmpl' and r['series_ref'] in bysid: cand = [bysid[r['series_ref']]]
        else:
            d = D(r['date'])
            for dd in (0, -1, 1):
                cand += byday.get((r['league'], str(d + datetime.timedelta(days=dd))), [])
        best = None
        for e in cand:
            for side in (0, 1):
                ov = len(set(ps) & cards[e['sid']][side]) if len(cards[e['sid']]) == 2 else 0
                if best is None or ov > best[0]: best = (ov, e, side)
        if not best or best[0] < (3 if r['source'] == 'hub' else 1): stat[f"{r['source']}_unlinked"] += 1; continue
        ov, e, side = best; stat[f"{r['source']}_linked"] += 1
        k = (e['sid'], side); out[k].update(team=f"{r['source']}:{r['team']}", source=r['source'], day=e['day'])
        if r['source'] == 'hub' or int(r['game']) not in out[k]['maps']: out[k]['maps'][int(r['game'])] = ps
    return out, stat

def lane_coverage():
    if not HUB_PLAYERS.exists(): return 'unavailable (set MLBB_HUB_DIR)'
    P = list(csv.DictReader(open(HUB_PLAYERS)))
    c = collections.Counter((r['region'], r['season'], bool(r['lane'])) for r in P)
    return {f'{a} S{b}': round(c[(a, b, True)] / max(1, c[(a, b, True)] + c[(a, b, False)]), 3) for a, b in sorted({(a, b) for a, b, _ in c})}

def audit(E, L):
    team_hist = collections.defaultdict(list)   # source team -> [(day, lineup)]
    for (sid, side), v in L.items():
        for g, ps in sorted(v['maps'].items()): team_hist[v['team']].append((v['day'], sid, g, frozenset(ps)))
    for t in team_hist: team_hist[t].sort()
    covered = {(e['league'], e['season']) for e in E for side in (0, 1) if (e['sid'], side) in L}
    res = collections.defaultdict(collections.Counter); per = []
    for e in E:
        if (e['league'], e['season']) not in covered: continue
        key = f"{e['league']} S{e['season']}"
        for side in (0, 1):
            C = res[key]; C['sides'] += 1
            card = {norm(p) for p in (e.get('players') or [[], []])[side]}; C['card'] += len(card) >= 5
            v = L.get((e['sid'], side))
            if not v: continue
            C['observed'] += 1; g1 = frozenset(v['maps'][min(v['maps'])])
            prev = [h for h in team_hist[v['team']] if h[0] < e['day']]
            if prev:
                C['prev'] += 1; C['prev_eq_g1'] += prev[-1][3] == g1; C['prev_overlap'] += len(prev[-1][3] & g1)
                C['prev_days_sum'] += (D(e['day']) - D(prev[-1][0])).days
            C['g1_in_card'] += bool(card) and g1 <= card; C['g1_card_overlap'] += len(g1 & card)
            C['in_series_change'] += len({frozenset(m) for m in v['maps'].values()}) > 1
            per.append(dict(sid=e['sid'], league=e['league'], season=e['season'], day=e['day'], side=side, team=v['team'],
                            card=int(len(card) >= 5), prev_day=prev[-1][0] if prev else '', prev_eq_g1=int(bool(prev) and prev[-1][3] == g1),
                            g1='|'.join(sorted(g1)), announced=0))
    summ = {}
    for k, C in sorted(res.items()):
        s = C['sides']; o = C['observed']; p = C['prev']
        summ[k] = dict(series_sides=s, roster_card=round(C['card'] / s, 3), announced_starters=0.0, observed_after_play=round(o / s, 3),
                       forecast_time_prev_lineup=round(p / s, 3), prev_exactly_right=round(C['prev_eq_g1'] / p, 3) if p else None,
                       prev_mean_overlap_of_5=round(C['prev_overlap'] / p, 2) if p else None, mean_days_since_prev=round(C['prev_days_sum'] / p, 1) if p else None,
                       g1_all_on_card=round(C['g1_in_card'] / o, 3) if o else None, g1_mean_name_matches_on_card=round(C['g1_card_overlap'] / o, 2) if o else None, lineup_changed_inside_series=round(C['in_series_change'] / o, 3) if o else None)
    return summ, per

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lineups', default=LINEUPS)
    ap.add_argument('--out', default=str(V2 / 'research/2026-12-13_p2_lineups')); a = ap.parse_args()
    E, rows = load(a.lineups); L, stat = link(E, rows); summ, per = audit(E, L)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / 'availability_by_series.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(per[0])); w.writeheader(); w.writerows(per)
    res = dict(round=481, link_stats=dict(stat), by_league_season=summ, mlbbhub_lane_field_coverage=lane_coverage(),
               notes=['announced starters: no free source; every lineup is observed after play began',
                      'roster cards: Liquipedia season pages; revision timestamps not stored, so "known before the series" is assumed, not verified',
                      'forecast-time proxy = last lineup observed on an earlier day (same source team name)'])
    (out / 'availability_audit.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))

if __name__ == '__main__':
    main()
