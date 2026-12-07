"""Parse official MPL ID match pages (id-mpl.com/match-detail/<id>, robots.txt allows all) into per-game lineups and
player stats, and link each match to the Liquipedia MPL ID series (2026-12-05).

Input: a folder of saved pages <id>.html. Output folder (data/multi_league/idmpl_2026-12-05/):
  games.csv        match_id, game, team_left, team_right, winner_side, duration_s, kills_left, kills_right
  players.csv      match_id, game, side, team, player, hero, kills, deaths, assists, damage, taken, turret, gold
  links.csv        match_id -> Liquipedia series_id (same score, best roster-name overlap, chronological order)
Damage/gold use '.' as thousands separator on the site. Nothing here is admitted to training.
Usage: python -I idmpl_import.py <pages folder>"""
import collections, csv, re, sys
from pathlib import Path
from bs4 import BeautifulSoup

V = Path(__file__).resolve().parent
OUT = V / 'data/multi_league/idmpl_2026-12-05'


def num(x):
    return int(x.replace('.', '').replace(',', '')) if re.fullmatch(r'[\d.,]+', x) else None


def secs(x):
    p = x.split(':')
    return int(p[0]) * 60 + int(p[1]) if len(p) == 2 and all(q.isdigit() for q in p) else None


def parse(path):
    b = BeautifulSoup(path.read_text(encoding='utf-8', errors='ignore'), 'html.parser')
    tabs = b.select('div.tab-content.match-detail')
    if not tabs: return None
    games, players = [], []
    for gi, g in enumerate(tabs, 1):
        head = g.find('div', class_='d-flex')
        sides = [d for d in head.find_all('div', recursive=False) if 'mb-2' in (d.get('class') or [])]
        if len(sides) != 2: continue
        names = [s.find('div', class_='mt-0').get_text(strip=True) if s.find('div', class_='mt-0') else '' for s in sides]
        win = [('victory' in (s.get('class') or [])) for s in sides]
        kills = []
        for s in sides:
            t = [x for x in s.stripped_strings if x.isdigit()]; kills.append(int(t[0]) if t else None)
        mid = [x for x in head.stripped_strings if re.fullmatch(r'\d+:\d\d', x)]
        games.append(dict(game=gi, team_left=names[0], team_right=names[1],
                          winner_side='left' if win[0] else ('right' if win[1] else ''),
                          duration_s=secs(mid[0]) if mid else '', kills_left=kills[0], kills_right=kills[1]))
        for side, col in zip(('left', 'right'), g.select('div.row > div.col-6')):
            for bl in col.find_all('div', class_='my-3'):
                t = list(bl.stripped_strings)
                if 'KDA' not in t: continue
                k = t.index('KDA'); kda = t[k + 1].split('/') if k + 1 < len(t) else []
                nums = [num(x) for x in t[k + 2:k + 6]]
                # name and hero: left column lists name then hero before KDA; right column lists stats first
                nm = [x for x in t if x != 'KDA' and not re.fullmatch(r'[\d./]+', x)]
                if len(nm) < 2 or len(kda) != 3: continue
                players.append(dict(game=gi, side=side, team=names[0 if side == 'left' else 1], player=nm[0], hero=nm[1],
                                    kills=kda[0], deaths=kda[1], assists=kda[2], damage=nums[0], taken=nums[1],
                                    turret=nums[2], gold=nums[3]))
    return games, players


def squash(s):
    return re.sub(r'[^a-z0-9]', '', s.casefold())


def main(pages):
    pages = Path(pages); OUT.mkdir(parents=True, exist_ok=True)
    G, P = [], []
    for f in sorted(pages.glob('*.html'), key=lambda f: int(f.stem)):
        r = parse(f)
        if not r: continue
        for g in r[0]: G.append(dict(match_id=int(f.stem), **g))
        for p in r[1]: P.append(dict(match_id=int(f.stem), **p))
    for name, rows in (('games.csv', G), ('players.csv', P)):
        with open(OUT / name, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # link to Liquipedia MPL ID series by score + roster-name overlap
    sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))
    from load_all import load
    lp = [e for e in load(include_extra=False) if e['league'] == 'MPL ID']
    lp_names = {e['sid']: [set(squash(p.split(':', 1)[1]) for p in ps) for ps in e['players']] for e in lp}
    bym = collections.defaultdict(list)
    for p in P: bym[p['match_id']].append(p)
    gm = collections.defaultdict(list)
    for g in G: gm[g['match_id']].append(g)
    # pass 1: candidates per match (same score, any day), scored by squashed player-name overlap
    cand = {}
    for mid in sorted(gm):
        gs = gm[mid]; tl, tr = gs[0]['team_left'], gs[0]['team_right']
        wl = sum((g['winner_side'] == 'left') == (g['team_left'] == tl) for g in gs if g['winner_side'])
        wr = len([g for g in gs if g['winner_side']]) - wl
        names = [set(squash(p['player']) for p in bym[mid] if p['team'] == t) for t in (tl, tr)]
        cs = []
        for e in lp:
            a, b = lp_names[e['sid']]
            for flip, (x, y) in ((False, (a, b)), (True, (b, a))):
                if (e['s1'], e['s2']) != ((wr, wl) if flip else (wl, wr)): continue
                sc = len(names[0] & x) + len(names[1] & y)
                if sc >= 4: cs.append((sc, e['day'], e['sid'], flip, e))
        cand[mid] = sorted(cs, key=lambda c: (-c[0], c[1]))
    # pass 2: anchors = unique best with overlap >= 8 (both rosters nearly complete)
    links = {}; used = set()
    for mid, cs in cand.items():
        if cs and cs[0][0] >= 8 and (len(cs) == 1 or cs[1][0] < cs[0][0]) and cs[0][2] not in used:
            links[mid] = cs[0]; used.add(cs[0][2])
    # drop isolated anchors: season differs from both neighbouring anchors (same rosters + score in another season)
    srt = sorted(links)
    bad = [m for j, m in enumerate(srt) if 0 < j < len(srt) - 1
           and links[m][4]['tournament'] not in (links[srt[j - 1]][4]['tournament'], links[srt[j + 1]][4]['tournament'])]
    for m in bad: used.discard(links[m][2]); del links[m]
    # pass 3: other matches only inside the date window set by the nearest anchors by id (ids roughly chronological)
    import bisect
    for _ in range(3):
        anc = sorted((m, links[m][1], links[m][4]['tournament']) for m in links)
        ids = [a[0] for a in anc]
        for mid, cs in cand.items():
            if mid in links: continue
            i = bisect.bisect_left(ids, mid)
            lo = anc[i - 1][1] if i > 0 else '0000'; hi = anc[i][1] if i < len(anc) else '9999'
            if lo > hi: lo, hi = hi, lo
            tours = {anc[j][2] for j in (i - 1, i) if 0 <= j < len(anc)}  # same season as a neighbouring anchor
            ok = [c for c in cs if lo <= c[1] <= hi and c[2] not in used and c[0] >= 5 and c[4]['tournament'] in tours]
            if ok and (len(ok) == 1 or ok[1][0] < ok[0][0] or ok[0][1] < ok[1][1]):
                links[mid] = ok[0]; used.add(ok[0][2])
    links = [dict(match_id=mid, series_id=links[mid][2], day=links[mid][1], tournament=links[mid][4]['tournament'],
                  left_is_team1=int(not links[mid][3]), name_overlap=links[mid][0]) if mid in links else
             dict(match_id=mid, series_id='', day='', tournament='', left_is_team1='', name_overlap=cand[mid][0][0] if cand[mid] else 0)
             for mid in sorted(gm)]
    with open(OUT / 'links.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(links[0])); w.writeheader(); w.writerows(links)
    ok = [l for l in links if l['series_id']]
    print(f'matches {len(gm)}, games {len(G)}, player rows {len(P)}, linked {len(ok)}')
    print(collections.Counter(l['tournament'] for l in ok))


if __name__ == '__main__':
    main(sys.argv[1])
