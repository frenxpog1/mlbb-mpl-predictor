"""Download MLBBHub's public MPL API (https://mpl.mlbbhub.com/api/v2) into a dated folder.
Permission: MLBBHub (owner) replied to Frenx on 2026-12-07: data may be used freely with credit to MLBBHub.
robots.txt allows all; API needs no key; limit 600 requests/min per client - this script sends ~1 request/0.6 s.
Credit to show wherever this data is used: "Data: MLBBHub (mpl.mlbbhub.com)"; when a response's meta.credit names
Liquipedia (drafts, sides, some winners), also show that CC BY-SA 3.0 credit (stored in credits.json).
Saves raw JSON responses: regions, seasons, per season: teams (+team detail), matches, drafts, unverified-drafts,
standings, stats families, and every match detail (games, per-game players/heroes/stats). Also /events/m8.
Usage: python3 -I tools/mlbbhub_fetch.py /mnt/project-files/mlbbhub [--delay 0.6]
"""
import json, sys, time, urllib.request, urllib.error, datetime, argparse
from pathlib import Path
BASE = 'https://mpl.mlbbhub.com/api/v2'
UA = 'FrenzPredictionModel-research/1.0 (personal research; credit MLBBHub)'

def get(path, delay):
    for attempt in range(4):
        time.sleep(delay)
        try:
            req = urllib.request.Request(BASE + path, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(int(e.headers.get('Retry-After', '30'))); continue
            if e.code in (404, 410): return {'error': e.code, 'body': e.read().decode('utf-8', 'replace')[:500]}
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    return {'error': 'failed'}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--delay', type=float, default=0.6); a = ap.parse_args()
    root = Path(a.out) / datetime.date.today().isoformat(); root.mkdir(parents=True, exist_ok=True)
    credits = set(); n = 0
    def save(rel, obj):
        nonlocal n; p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj, ensure_ascii=False)); n += 1
        c = (obj.get('meta') or {}).get('credit') if isinstance(obj, dict) else None
        if c: credits.add(c)
    regions = get('/regions', a.delay); save('regions.json', regions)
    save('events/m8.json', get('/events/m8', a.delay))
    for reg in [r['code'] if isinstance(r, dict) else r for r in regions.get('data', [])]:
        seasons = get(f'/regions/{reg}/seasons', a.delay); save(f'{reg}/seasons.json', seasons)
        for s in seasons.get('data', []):
            num = s['number']; f = set(s.get('features', [])); pre = f'/regions/{reg}/seasons/{num}'; d = f'{reg}/s{num}'
            matches = get(pre + '/matches', a.delay); save(f'{d}/matches.json', matches)
            if 'teams' in f:
                teams = get(pre + '/teams', a.delay); save(f'{d}/teams.json', teams)
                if 'team_detail' in f:
                    for t in teams.get('data', []): save(f"{d}/teams/{t['slug']}.json", get(f"{pre}/teams/{t['slug']}", a.delay))
            if 'standings' in f: save(f'{d}/standings.json', get(pre + '/standings', a.delay))
            if 'draft' in f: save(f'{d}/drafts.json', get(pre + '/drafts', a.delay))
            if 'unverified_draft' in f: save(f'{d}/unverified_drafts.json', get(pre + '/unverified-drafts', a.delay))
            for fam in s.get('statFamilies', []): save(f'{d}/stats/{fam}.json', get(f'{pre}/stats/{fam}', a.delay))
            if 'match_detail' in f:
                for m in matches.get('data', []):
                    mid = m['id'] if 'id' in m else m.get('match', {}).get('id')
                    if mid and m.get('status', 'completed') == 'completed': save(f'{d}/matches/{mid}.json', get(f'/matches/{mid}', a.delay))
            print(reg, num, 'done', n, flush=True)
    (root / 'credits.json').write_text(json.dumps(sorted(credits), indent=1))
    (root / 'README.md').write_text('Raw MLBBHub API v2 responses fetched ' + datetime.datetime.utcnow().isoformat() + 'Z.\n'
        'Credit: Data from MLBBHub (https://mpl.mlbbhub.com/), used with the owner\'s permission (email to Frenx, 2026-12-07).\n'
        'Some fields (drafts, sides, some winners) come from Liquipedia via MLBBHub: CC BY-SA 3.0, see credits.json.\n'
        'Picks are in wiki slot order, not draft (pick) order.\n')
    print('saved', n, 'responses to', root)

if __name__ == '__main__':
    main()
