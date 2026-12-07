"""Multi-league import (step 3): player identity and match-team -> roster links (2026-12-05).

Inputs: the step-2 layer (data/multi_league/liquipedia_2026-12-05/) and the identity cache fetched on Frenx's Mac
(liquipedia_identity_2026-12-05.zip: player pages + redirects; Liquipedia has no Template:Team/... pages on the
MLBB wiki, so team keys are linked to roster cards inside each tournament instead).
Output (new files only): data/multi_league/identity_2026-12-05/. Nothing is admitted to training.

Rules (never guesses silently; every link records its method):
  players: roster name (or its explicit link) -> Liquipedia page after redirects.
           A bare-name redirect to a disambiguated page ("ACE" -> "Ace (Burmese player)") is accepted only when the
           roster flag agrees with the page's country; otherwise flagged.
           No page -> identity stays "name:<name>" within that league (flagged as weak).
  teams:   inside one tournament, a match key links to a roster card by exact name, then normalized name,
           then a unique initials/prefix match, then a unique same-initial abbreviation. Ambiguous or unmatched keys stay unlinked.

Usage: python -I liquipedia_identity.py /path/to/identity/cache
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
L2 = V / 'data/multi_league/liquipedia_2026-12-05'
OUT = V / 'data/multi_league/identity_2026-12-05'
COUNTRY = {'ph': 'philippines', 'id': 'indonesia', 'my': 'malaysia', 'sg': 'singapore', 'mm': 'myanmar',
           'kh': 'cambodia', 'th': 'thailand', 'vn': 'vietnam', 'la': 'laos', 'us': 'united states', 'br': 'brazil',
           'ru': 'russia', 'tr': 'turkey', 'jp': 'japan', 'mn': 'mongolia', 'cn': 'china', 'sa': 'saudi arabia',
           'eg': 'egypt', 'ae': 'united arab emirates', 'kz': 'kazakhstan', 'ua': 'ukraine', 'pe': 'peru'}
STOP = {'esports', 'esport', 'gaming', 'team', 'club', 'e-sports', 'the', 'gg', 'pro'}


def read_csv(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', newline='', encoding='utf-8') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def infobox(text):
    m = re.search(r'\{\{\s*Infobox player(.*?)\n\}\}', text or '', re.S | re.I)
    out = {}
    if m:
        for line in m.group(1).split('\n|'):
            if '=' in line:
                k, v = line.split('=', 1); out[k.strip().lower()] = v.strip().strip('|').strip()
    return out


def load_players(cache):
    cache = Path(cache)
    st = json.loads((cache / 'state.json').read_text(encoding='utf-8'))
    pages = {}
    for f in (cache / 'pages').glob('*.json'):
        d = json.loads(f.read_text(encoding='utf-8'))
        pages[d['title']] = d
    return st['done'], pages


def norm(name):
    w = re.sub(r'[^a-z0-9 ]', ' ', name.casefold()).split()
    return ' '.join(x for x in w if x not in STOP) or ' '.join(w)


def initials(name):
    return ''.join(x[0] for x in norm(name).split())


def player_identity(rosters, done, pages):
    rows, seen = [], {}
    # Players first seen in the newer TeamParticipants format were not in the identity fetch list. For those
    # (never queried), reuse the page identity of the same name when exactly one exists; flagged as such.
    by_name = collections.defaultdict(set)
    for r in rosters:
        t = (r['player_link'] or r['player']).strip()
        e = done.get(t) or done.get(t[:1].upper() + t[1:]) or {}
        tgt = e.get('redirect_to', t)
        if e and pages.get(tgt) and not pages[tgt].get('missing') and pages[tgt].get('wikitext'):
            by_name[r['player'].strip().casefold()].add(f'page:{pages[tgt]["title"]}')
    for r in rosters:
        if r['group'] == 'staff':
            continue
        title = (r['player_link'] or r['player']).strip()
        key = (title, r['flag'])
        if key in seen:
            continue
        entry = done.get(title) or done.get(title[:1].upper() + title[1:]) or {}
        target, method = title, 'page'
        if 'redirect_to' in entry:
            target, method = entry['redirect_to'], 'redirect'
        page = pages.get(target)
        if not entry and len(by_name.get(r['player'].strip().casefold(), ())) == 1:
            ident, method, country = next(iter(by_name[r['player'].strip().casefold()])), \
                'not_fetched_name_matched_to_page', ''
        elif not entry:
            ident, method, country = f'name:{title.casefold()}', 'not_fetched', ''
        elif not page or page.get('missing') or not page.get('wikitext'):
            ident, method, country = f'name:{title.casefold()}', 'no_page', ''
        else:
            info = infobox(page['wikitext'])
            country = info.get('country', '').casefold()
            ident = f'page:{page["title"]}'
            flag_country = COUNTRY.get(r['flag'].casefold(), r['flag'].casefold())
            if method == 'redirect' and '(' in target and r['flag'] and country and flag_country != country:
                ident, method = f'name:{title.casefold()}', 'redirect_country_conflict'
        seen[key] = ident
        rows.append(dict(roster_name=r['player'], roster_link=r['player_link'], roster_flag=r['flag'],
                         identity=ident, method=method, page_country=country))
    return rows, seen


def is_subseq(short, long):
    it = iter(long)
    return all(ch in it for ch in short)


def squash(name):
    return re.sub(r'[^a-z0-9]', '', name.casefold())


def team_links(series, rosters):
    cards = collections.defaultdict(set)
    for r in rosters:
        if r['team'].strip():
            cards[r['tournament']].add(r['team'].strip())
    rows = []
    keys = collections.defaultdict(set)
    for s in series:
        if s['status'] == 'played':
            for k in (s['team1_key'], s['team2_key']):
                if k.strip():
                    keys[s['tournament']].add(k.strip())
    for t, ks in sorted(keys.items()):
        names = sorted(cards[t])
        for k in sorted(ks):
            exact = [n for n in names if n.casefold() == k.casefold()]
            nn = [n for n in names if norm(n) == norm(k)]
            pre = [n for n in names if norm(n).replace(' ', '').startswith(norm(k).replace(' ', '')) or
                   initials(n) == norm(k).replace(' ', '')]
            if not names:
                card, method = '', 'no_roster_cards_in_tournament'
            elif exact:
                card, method = exact[0], 'exact'
            elif len(nn) == 1:
                card, method = nn[0], 'normalized'
            elif len(pre) == 1 and len(norm(k).replace(' ', '')) >= 2:
                card, method = pre[0], 'prefix_or_initials'
            else:
                # Abbreviation as letters in order: 'blck' -> Blacklist International, 'nxpe' -> Nexplay EVOS,
                # 'onic ph' -> FNATIC Onic PH. Same first letter preferred; only a unique hit is accepted.
                q = squash(k)
                sub0 = [n for n in names if len(q) >= 3 and squash(n)[:1] == q[:1] and is_subseq(q, squash(n))]
                sub = [n for n in names if len(q) >= 3 and is_subseq(q, squash(n))]
                if len(sub0) == 1:
                    card, method = sub0[0], 'abbreviation_same_initial'
                # Letters scattered anywhere were tested and rejected (S7 'lpe' hit 'ONIC Philippines'); a key that
                # starts at a later word of the card is kept: 'onic' -> Fnatic ONIC, 'echo' -> Liquid Echo.
                elif not sub0:
                    later = [n for n in names if len(q) >= 3 and any(
                        squash(' '.join(n.split()[i:])).startswith(q) for i in range(1, len(n.split())))]
                    if len(later) == 1:
                        card, method = later[0], 'starts_at_later_word'
                    else:
                        card, method = '', 'ambiguous' if (nn or pre or sub or later) else 'unmatched'
                else:
                    card, method = '', 'ambiguous' if (nn or pre or sub) else 'unmatched'
                pre = pre or sub0 or sub
            rows.append(dict(tournament=t, team_key=k, roster_card=card, method=method,
                             candidates='|'.join(nn or pre)))
    return rows


def main(cache):
    series = read_csv(L2 / 'series.csv')
    rosters = read_csv(L2 / 'rosters.csv')
    done, pages = load_players(cache)
    players, ident = player_identity(rosters, done, pages)
    teams = team_links(series, rosters)
    write_csv(OUT / 'player_identity.csv', players)
    write_csv(OUT / 'team_key_links.csv', teams)
    # Cross-tournament players: the links a player-level rating would carry between leagues.
    trips = collections.defaultdict(set)
    for r in rosters:
        if r['group'] != 'staff':
            i = ident.get(((r['player_link'] or r['player']).strip(), r['flag']))
            if i:
                trips[i].add(r['tournament'].split('/')[0] if not r['tournament'].startswith('MPL/')
                             else '/'.join(r['tournament'].split('/')[:2]))
    linked = {i: v for i, v in trips.items() if len(v) > 1}
    link = {(t['tournament'], t['team_key']) for t in teams if t['roster_card']}
    played = [s for s in series if s['status'] == 'played' and s['stage_type'] == 'main']
    both = sum((s['tournament'], s['team1_key'].strip()) in link and (s['tournament'], s['team2_key'].strip()) in link
               for s in played)
    summary = dict(created='2026-12-05',
                   players=len(players), player_methods=dict(collections.Counter(p['method'] for p in players)),
                   players_in_2plus_competitions=len(linked),
                   page_players_in_2plus=sum(1 for i in linked if i.startswith('page:')),
                   team_keys=len(teams), team_methods=dict(collections.Counter(t['method'] for t in teams)),
                   main_stage_series=len(played), series_with_both_rosters=both,
                   by_league={lg: dict(series=sum(1 for s in played if s['league'] == lg),
                                       both_rosters=sum(1 for s in played if s['league'] == lg and
                                                        (s['tournament'], s['team1_key'].strip()) in link and
                                                        (s['tournament'], s['team2_key'].strip()) in link))
                              for lg in sorted({s['league'] for s in played})},
                   admitted_to_training=False)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    return summary


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1]), indent=1))
