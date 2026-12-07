"""Daily snapshot of public ranked hero statistics from mlbb.io/hero-statistics (approved by Frenx 2026-12-06).
robots.txt (checked 2026-12-06): 'User-agent: * Allow: /'; no terms page found (/terms -> 404). One page request per
run, at most one saved snapshot per UTC day. Parses the page's embedded 'initialStatistics' list (hero, role, lane,
pick/win/ban rate, rank_name, timeframe_name, created_at) and writes <outdir>/<YYYY-MM-DD>.csv. Not admitted to training.
Usage: python3 -I mlbbio_snapshot.py /mnt/project-files/ranked_snapshots
"""
import csv, datetime as dt, json, re, sys, urllib.request
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
day = dt.datetime.now(dt.timezone.utc).date().isoformat(); f = out / f'{day}.csv'
if f.exists(): print('already have', f); sys.exit(0)
req = urllib.request.Request('https://mlbb.io/hero-statistics', headers={'User-Agent': 'mlbb-research-snapshot/1.0 (personal, 1 request/day)'})
html = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'ignore')
txt = html.replace('\\"', '"')
i = txt.find('"initialStatistics":[')
if i < 0: sys.exit('initialStatistics not found: page layout changed')
j = i + len('"initialStatistics":'); depth = 0
for k in range(j, len(txt)):
    depth += txt[k] == '['; depth -= txt[k] == ']'
    if depth == 0: break
rows = json.loads(txt[j:k + 1])
# Round 198: mlbb.io's data can stay unchanged for days (Dec 5-7 2026 all created_at 2026-12-06T03:04Z). Skip
# saving when the source's created_at equals the newest saved snapshot's, so the folder only holds real updates.
prev = sorted(out.glob('20??-??-??.csv'))
if prev:
    last = {r['created_at'] for r in csv.DictReader(open(prev[-1], encoding='utf-8'))}
    if last == {r.get('created_at') for r in rows}: print('source not updated since', prev[-1].name, '- nothing saved'); sys.exit(0)
cols = ['hero_id', 'hero_name', 'role', 'lane', 'pick_rate', 'win_rate', 'ban_rate', 'rank_name', 'timeframe_name', 'created_at']
with open(f, 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(cols + ['fetched_utc'])
    for r in rows:
        w.writerow([('|'.join(r[c]) if isinstance(r.get(c), list) else r.get(c)) for c in cols] + [dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')])
print('saved', f, len(rows), 'heroes')
