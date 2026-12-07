"""Round 239: convert an MLBBHub folder (tools/mlbbhub_fetch.py + mlbbhub_flatten.py output; Data: MLBBHub
(mpl.mlbbhub.com), used with permission) into the core Liquipedia snapshot schema (series.csv / maps.csv), so new MPL
series (S19; M8 if the hub adds it) can be scored by score_preregistered.py / rolling_eval.py before the Mac snapshot
catches up. Team keys = core keys learned from same-day/same-score series (R222 alias approach); a hub team with no
learned alias is written as its lower-case hub name and listed under 'unmapped_teams' (fix by hand: add to --alias).

  python3 -I tools/hub_to_score.py HUBDIR --out OUTDIR [--after 2026-12-07] [--merge] [--alias extra.csv]
    --merge   OUTDIR gets core series/maps + hub rows for series the core snapshot does not have (dedupe by
              league, date +-1 day, team keys). Point the loaders at OUTDIR (copy over the snapshot folder, as the
              score_preregistered.py docstring says) and rerun rolling_eval.py, then score_preregistered.py.
  python3 -I tools/hub_to_score.py HUBDIR --out OUTDIR --pseudo-check --after 2026-09-20
    PSEUDO CHECK - NOT A TEST: converts S18 hub series after the date and compares them with the core rows that
    already exist (team keys, scores, per-map winners, sides, picks). Checks the code path only."""
import argparse, collections, csv, datetime, json, re, shutil, sys
from pathlib import Path
V = Path(__file__).resolve().parents[1]
SNAP = V / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
LG = {'ph': ('MPL PH', 'Philippines'), 'id': ('MPL ID', 'Indonesia'), 'my': ('MPL MY', 'Malaysia')}
n = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
D = lambda s: datetime.date.fromisoformat(s[:10])

def acro(x): return ''.join(w[0] for w in re.findall(r'[A-Za-z0-9]+', x or '')).lower()


def same(lab, name, region, key):
    """Game-level team (full name or a short label such as 'SRG') vs a series team; None if undecidable."""
    if not lab: return None
    a, b = n(lab), n(name)
    if a == b or a == n(key) or (len(a) >= 4 and (a in b or b in a)): return True
    if a == acro(name) or a == acro(key): return True
    return False if len(a) >= 2 else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('hub'); ap.add_argument('--out', required=True); ap.add_argument('--after', default='2026-12-07')
    ap.add_argument('--merge', action='store_true'); ap.add_argument('--pseudo-check', action='store_true'); ap.add_argument('--alias')
    a = ap.parse_args(); hub = Path(a.hub); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    CS = rd(SNAP / 'series.csv'); CMr = rd(SNAP / 'maps.csv'); CM = collections.defaultdict(dict)
    for m in CMr: CM[m['series_id']][int(m['game_number'])] = m
    HS = rd(hub / 'series.csv'); HG = collections.defaultdict(list)
    for g in rd(hub / 'games.csv'): HG[g['match_id']].append(g)
    HP = collections.defaultdict(lambda: collections.defaultdict(list))
    for p in rd(hub / 'players.csv'): HP[(p['match_id'], p['game'])][n(p['team'])].append(p['hero'])
    dom = collections.defaultdict(list)
    for s in CS:
        if s['kind'] == 'domestic' and s['tournament'].startswith('MPL/') and s['status'] == 'played': dom[s['league']].append(s)
    # learn aliases: (region, hub name) -> core key, from unique same-day same-score series
    AC = collections.defaultdict(collections.Counter)
    for s in HS:
        if s['region'] not in LG or not s['score_a'] or s['score_a'] == s['score_b']: continue
        sa, sb = int(s['score_a']), int(s['score_b'])
        m = [c for c in dom[LG[s['region']][0]] if c['date'][:10] == s['date'] and (int(c['score1'] or -1), int(c['score2'] or -1)) in ((sa, sb), (sb, sa))]
        if len(m) == 1:
            c = m[0]; fl = (int(c['score1']), int(c['score2'])) != (sa, sb)
            AC[(s['region'], s['team_a'])][c['team2_key' if fl else 'team1_key']] += 1; AC[(s['region'], s['team_b'])][c['team1_key' if fl else 'team2_key']] += 1
    CANON = collections.defaultdict(collections.Counter)   # core keys differ in case across pages ('alter ego'/'Alter Ego')
    for lst in dom.values():
        for c in lst: CANON[n(c['team1_key'])][c['team1_key']] += 1; CANON[n(c['team2_key'])][c['team2_key']] += 1
    cano = lambda k: CANON[n(k)].most_common(1)[0][0] if CANON.get(n(k)) else k
    AL = {k: cano(v.most_common(1)[0][0]) for k, v in AC.items()}
    ALL = {k: {n(x) for x in v} for k, v in AC.items()}   # core sometimes keys one team two ways in a season (Onic PH / ONIC Philippines)
    if a.alias:
        for r in rd(a.alias): AL[(r['region'], r['hub_name'])] = r['core_key']
    unm = collections.Counter(); NS, NM = [], []
    for s in HS:
        if s['region'] not in LG or not s['date'] or s['date'] < a.after or not HG.get(s['match_id']): continue
        lg_, place = LG[s['region']]
        k1 = AL.get((s['region'], s['team_a'])); k2 = AL.get((s['region'], s['team_b']))
        if not k1: unm[(s['region'], s['team_a'])] += 1; k1 = s['team_a'].lower()
        if not k2: unm[(s['region'], s['team_b'])] += 1; k2 = s['team_b'].lower()
        gs = sorted([g for g in HG[s['match_id']] if g['winner_side'] in ('a', 'b')], key=lambda g: int(g['game']))
        rows = []
        for g in gs:
            ga1 = same(g['team_a'], s['team_a'], s['region'], k1)
            if ga1 is None:
                gb = same(g['team_a'], s['team_b'], s['region'], k2); ga1 = (gb is False) if gb is not None else True
            w1 = (g['winner_side'] == 'a') == ga1
            side1 = g['side_a'] if ga1 else {'blue': 'red', 'red': 'blue'}.get(g['side_a'], '')
            t = HP.get((s['match_id'], g['game']), {}); tA = n(g['team_a'])
            hA = [h for k, v in t.items() if k == tA for h in v]; hB = [h for k, v in t.items() if k != tA for h in v]
            p1, p2 = (hA, hB) if ga1 else (hB, hA)
            dur = g.get('duration_sec'); dur = f'{int(float(dur)) // 60}:{int(float(dur)) % 60:02d}' if dur else ''
            rows.append(dict(series_id=f"hub-{s['match_id']}", game_number=g['game'], winner='1' if w1 else '2', team1_side=side1.capitalize() if side1 else '',
                             duration=dur, mapmode='', team1_picks='|'.join(h.replace('-', ' ') for h in p1), team2_picks='|'.join(h.replace('-', ' ') for h in p2),
                             team1_bans='', team2_bans=''))
        s1 = sum(r['winner'] == '1' for r in rows); s2 = len(rows) - s1
        NS.append(dict(series_id=f"hub-{s['match_id']}", tournament=f"MPL/{place}/Season {s['season']}", league=lg_, kind='domestic', season=s['season'],
                       stage=s['stage'] or '', stage_type='main', stage_page='', container='mlbbhub', slot=s['round'] or '', date=s['date'] + 'T00:00:00Z',
                       date_precision='day', date_flag='', best_of=s['best_of'], team1_key=k1, team2_key=k2, score1=s1, score2=s2,
                       winner='1' if s1 > s2 else '2', score_from='map_winners', games_listed=len(rows), mvp='', source_url='https://mpl.mlbbhub.com/',
                       revid='', revision_ts='', status='played', _hub=(s['region'], s['team_a'], s['team_b'])))
        NM += rows
    res = dict(hub_series_after=len(NS), hub_maps=len(NM), unmapped_teams=[f'{r}:{t}' for (r, t) in unm], credit='Data: MLBBHub (mpl.mlbbhub.com)')
    def core_match(ns):
        for c in dom[ns['league']]:
            if abs((D(c['date']) - D(ns['date'])).days) > 1: continue
            r_, ha, hb = ns['_hub']; A = ALL.get((r_, ha), set()) | {n(ns['team1_key'])}; B = ALL.get((r_, hb), set()) | {n(ns['team2_key'])}
            x, y = n(c['team1_key']), n(c['team2_key'])
            if (x in A and y in B) or (x in B and y in A): return c
    if a.pseudo_check:
        C = collections.Counter(); ex = []
        for ns in NS:
            c = core_match(ns)
            if not c: C['no_core_match'] += 1; ex.append(('no_core_match', ns['date'], ns['team1_key'], ns['team2_key'])); continue
            r_, ha, hb = ns['_hub']; fl = n(c['team1_key']) not in (ALL.get((r_, ha), set()) | {n(ns['team1_key'])}); C['series'] += 1
            sc = (int(c['score2']), int(c['score1'])) if fl else (int(c['score1']), int(c['score2']))
            C['score_agree'] += sc == (ns['score1'], ns['score2'])
            for r in [r for r in NM if r['series_id'] == ns['series_id']]:
                m = CM[c['series_id']].get(int(r['game_number']))
                if not m: C['core_map_missing'] += 1; continue
                C['maps'] += 1; w = ('2' if m['winner'] == '1' else '1') if fl else m['winner']; C['winner_agree'] += w == r['winner']
                if w != r['winner']: ex.append(('winner_differ', ns['date'], ns['team1_key'], ns['team2_key'], r['game_number']))
                cp = m['team2_picks' if fl else 'team1_picks']; C['picks_agree'] += {n(x) for x in cp.split('|')} == {n(x) for x in r['team1_picks'].split('|')}
        res['PSEUDO_CHECK'] = dict(label='PSEUDO CHECK - NOT A TEST (code path only; these series are already in the core snapshot)', counts=dict(C), examples=ex[:10])
    if a.merge:
        new = [ns for ns in NS if not core_match(ns)]; ids = {ns['series_id'] for ns in new}
        for name, base, add in (('series.csv', CS, new), ('maps.csv', CMr, [r for r in NM if r['series_id'] in ids])):
            with open(out / name, 'w', newline='', encoding='utf-8') as fh:
                w = csv.DictWriter(fh, fieldnames=list(base[0].keys()), extrasaction='ignore'); w.writeheader(); w.writerows(base); w.writerows(add)
        for extra in ('rosters.csv',):
            shutil.copy(SNAP / extra, out / extra)
        res['merged_new_series'] = len(new)
    else:
        for name, rows in (('hub_series.csv', NS), ('hub_maps.csv', NM)):
            if rows:
                with open(out / name, 'w', newline='', encoding='utf-8') as fh:
                    w = csv.DictWriter(fh, fieldnames=[k for k in rows[0] if k != '_hub'], extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    (out / 'hub_to_score.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
