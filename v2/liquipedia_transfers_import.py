"""Dated player transfers from Liquipedia "Player Transfers/<year>/<month or quarter>" pages (2026-12-05).

Why: roster cards on tournament pages mark players who 'left' without a date, so mid-season moves can't be timed.
Transfer pages carry a date per move. Input: the tournament cache folder (the updater discovers the
"Player Transfers/" prefix into it). Output: data/multi_league/transfers/transfers.csv + checks.csv + summary.json.

Tolerant reader: any template whose name contains "transfer" and "row" (TransferRow, Transfer row, ...).
Reads both layouts seen on Liquipedia wikis: player1..N/team1 (from)/team2 (to), and name/fromteam/toteam.
Values it can't read stay blank and are counted in checks.csv; nothing is guessed. Every row keeps page + revid,
and the full parameter set as JSON so any field we don't map yet is still there.

Usage: python -I liquipedia_transfers_import.py /path/to/liquipedia_cache
"""
import csv
import json
import re
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
sys.path.insert(0, str(V))
import liquipedia_wikitext as lw  # noqa: E402

OUT = V / 'data/multi_league/transfers'
PREFIX = 'Player Transfers/'
LP = 'https://liquipedia.net/mobilelegends/'


def first(d, *keys):
    for k in keys:
        if d.get(k):
            return d[k]
    return ''


def clean(v):
    """[[Link|Text]] -> Text, {{TeamIcon|x}}-style -> x, strip refs/markup."""
    v = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', v or '', flags=re.S)
    v = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', v)
    m = re.fullmatch(r'\s*\{\{([^{}]*)\}\}\s*', v)
    if m:
        parts = [p.strip() for p in m.group(1).split('|')[1:] if p.strip() and '=' not in p]
        v = parts[0] if parts else ''
    return re.sub(r"'{2,}", '', v).strip()


def iso_date(v):
    v = clean(v)
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', v)
    if m:
        return m.group(0)
    d = lw.parse_date(v) if v else None
    if isinstance(d, tuple):
        d = d[0]
    return d[:10] if isinstance(d, str) and re.match(r'\d{4}-\d{2}-\d{2}', d) else ''


def read_row(named):
    players, links, flags = [], [], []
    i = 1
    while named.get(f'player{i}') or named.get(f'name{i}'):
        players.append(clean(first(named, f'player{i}', f'name{i}')))
        links.append(clean(first(named, f'player{i}link', f'link{i}')))
        flags.append(first(named, f'player{i}flag', f'flag{i}'))
        i += 1
    if not players and first(named, 'name', 'player'):
        players = [clean(first(named, 'name', 'player'))]
        links = [clean(first(named, 'link', 'playerlink'))]
        flags = [first(named, 'flag', 'playerflag')]
    return dict(date=iso_date(first(named, 'date')), date_estimated=iso_date(first(named, 'date_est')),
                players='|'.join(players), player_links='|'.join(links), flags='|'.join(flags),
                from_team=clean(first(named, 'team1', 'fromteam', 'from', 'oldteam')),
                to_team=clean(first(named, 'team2', 'toteam', 'to', 'newteam')),
                from_role=clean(first(named, 'role1', 'fromrole', 'oldrole')),
                to_role=clean(first(named, 'role2', 'torole', 'newrole')),
                position=clean(first(named, 'pos', 'pos1', 'position')),  # player / coach / analyst ...
                platform=clean(first(named, 'platform')), ref=bool(first(named, 'ref', 'ref1')))


def main(cache):
    rows, checks, pages = [], [], 0
    for f in sorted((Path(cache) / 'pages').glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        if not d['title'].startswith(PREFIX):
            continue
        pages += 1
        text = lw.strip_comments(d.get('wikitext') or '')
        n = 0
        for s, e, body in lw.spans(text):
            name, named, pos = lw.split_params(body)
            low = name.lower().replace('_', ' ')
            if 'transfer' not in low or 'row' not in low:
                continue
            n += 1
            r = dict(page=d['title'], revid=d.get('revid', ''), source_url=LP + d['title'].replace(' ', '_'),
                     template=name, **read_row(named), params=json.dumps(named, ensure_ascii=False))
            rows.append(r)
        checks.append(dict(check='page_has_transfer_rows', scope=d['title'], status='pass' if n else 'FLAG',
                           detail=f'{n} rows'))
    for name, ok in [('row_has_date', lambda r: r['date'] or r['date_estimated']),
                     ('row_has_player', lambda r: r['players']),
                     ('row_has_a_team', lambda r: r['from_team'] or r['to_team'])]:
        bad = sum(not ok(r) for r in rows)
        checks.append(dict(check=name, scope='all rows', status='pass' if not bad else 'FLAG',
                           detail=f'{bad} of {len(rows)} rows missing'))
    OUT.mkdir(parents=True, exist_ok=True)
    for fname, data in (('transfers.csv', rows), ('checks.csv', checks)):
        with (OUT / fname).open('w', newline='', encoding='utf-8') as fh:
            if data:
                w = csv.DictWriter(fh, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    dates = sorted(r['date'] or r['date_estimated'] for r in rows if r['date'] or r['date_estimated'])
    summary = dict(created='2026-12-05', source="Liquipedia api.php (CC BY-SA 3.0), fetched on Frenx's Mac",
                   pages=pages, rows=len(rows), first_date=dates[0] if dates else '', last_date=dates[-1] if dates else '',
                   checks={c['check']: c['status'] for c in checks if c['scope'] == 'all rows'},
                   pages_without_rows=sum(c['status'] == 'FLAG' for c in checks if c['check'] == 'page_has_transfer_rows'),
                   templates=sorted({r['template'] for r in rows}), admitted_to_training=False)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    return summary


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1]), indent=1))
