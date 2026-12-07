"""Slow, resumable Liquipedia downloader that follows Liquipedia's API terms of use.

Created December 4, 2026 for a personal, non-commercial research project.
Uses only the free MediaWiki API (api.php) of the Mobile Legends wiki, never HTML page scraping.

Rules it follows (Liquipedia API terms of use):
  * A User-Agent naming the tool and a real contact (you must pass --contact).
  * gzip-compressed responses.
  * At most 1 request every 2 seconds; this script defaults to 1 every 15 seconds.
  * No action=parse (that has a much stricter limit); wikitext comes from action=query.
  * Up to 50 pages per request, so few requests are needed.
On a 429/403 it does NOT retry quickly: it waits (Retry-After or 1 hour) and quits after 3 such blocks.
It never rotates IPs, proxies or user agents.

Standard library only. Works on Windows, macOS and Linux with Python 3.9+.

  python liquipedia_slow_fetch.py --contact you@example.com discover --prefix "MPL/Philippines"
  python liquipedia_slow_fetch.py --contact you@example.com fetch
  python liquipedia_slow_fetch.py --contact you@example.com discover --namespace 10 --prefix "Team/"
  python liquipedia_slow_fetch.py --contact you@example.com enqueue --titles-file titles.txt
  python liquipedia_slow_fetch.py --contact you@example.com refresh
  python liquipedia_slow_fetch.py --contact you@example.com list-titles --category "S-Tier Tournaments" --to roots.json
  python liquipedia_slow_fetch.py --contact you@example.com list-titles --all --to all_titles.json
  python liquipedia_slow_fetch.py status

Re-running continues where it stopped; finished pages are never downloaded twice.
Output (default folder liquipedia_cache/): state.json, pages/<sha1 of title>.json (wikitext + revision id
+ timestamp), log.txt and ATTRIBUTION.txt. Liquipedia content is CC BY-SA 3.0.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = 'https://liquipedia.net/mobilelegends/api.php'
TOOL = 'FrenzMPLResearch-slowfetch/1.0'
MIN_INTERVAL = 2.0          # Liquipedia's published floor; the delay below may not go lower
BATCH = 50
MAX_BLOCKS = 3


def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')


class Client:
    def __init__(self, out, contact, delay):
        if '@' not in contact and '://' not in contact:
            sys.exit('--contact must be an email address or a URL where Liquipedia can reach you')
        self.out, self.delay = out, max(delay, MIN_INTERVAL)
        self.ua = f'{TOOL} (personal non-commercial research; contact: {contact})'
        self.blocks = 0
        self.stamp = out / 'last_request.txt'  # shared across runs, so separate commands keep the delay
        self.last = float(self.stamp.read_text()) if self.stamp.exists() else 0.

    def log(self, msg):
        line = f'{now()} {msg}'; print(line, flush=True)
        with (self.out / 'log.txt').open('a', encoding='utf-8') as f: f.write(line + '\n')

    def get(self, params):
        params = dict(params, format='json', formatversion='2')
        url = API + '?' + urllib.parse.urlencode(params)
        while True:
            wait = self.last + self.delay - time.time()
            if wait > 0: time.sleep(wait)
            self.last = time.time(); self.stamp.write_text(repr(self.last))
            req = urllib.request.Request(url, headers={'User-Agent': self.ua, 'Accept-Encoding': 'gzip'})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = r.read()
                    if r.headers.get('Content-Encoding') == 'gzip': body = gzip.decompress(body)
                    data = json.loads(body)
                    if 'error' in data:
                        self.log(f'API error: {json.dumps(data["error"])[:300]}')
                        sys.exit('API returned an error; nothing was saved for this request.')
                    for w in (data.get('warnings') or {}).values():
                        self.log(f'API warning: {json.dumps(w)[:300]}')
                    return data
            except urllib.error.HTTPError as e:
                if e.code in (429, 403, 503):
                    self.blocks += 1
                    pause = int(e.headers.get('Retry-After') or 3600)
                    self.log(f'HTTP {e.code} (block {self.blocks}/{MAX_BLOCKS}); pausing {pause}s')
                    if self.blocks >= MAX_BLOCKS: sys.exit('Blocked repeatedly; stopping. Try again tomorrow.')
                    time.sleep(pause); continue
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:  # ConnectionError: reset mid-read (seen 2026-12-05)
                self.log(f'network error {e}; waiting 5 minutes'); time.sleep(300)


def load_state(out):
    p = out / 'state.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else dict(queue=[], done={}, prefixes=[])


def save_state(out, st):
    tmp = out / 'state.json.tmp'; tmp.write_text(json.dumps(st, indent=1), encoding='utf-8')
    tmp.replace(out / 'state.json')


def discover(c, st, prefix, namespace=0):
    """List every page whose title starts with prefix (namespace 0 = articles, 10 = templates) and queue it."""
    params = dict(action='query', list='allpages', apprefix=prefix, apnamespace=namespace, aplimit='max')
    found = 0
    while True:
        r = c.get(params)
        for p in r.get('query', {}).get('allpages', []):
            t = p['title']
            if t not in st['done'] and t not in st['queue']: st['queue'].append(t); found += 1
        if 'continue' not in r: break
        params.update(r['continue'])
    tag = prefix if namespace == 0 else f'ns{namespace}:{prefix}'
    if tag not in st['prefixes']: st['prefixes'].append(tag)
    c.log(f'discover "{tag}": {found} new pages queued, {len(st["queue"])} waiting')


def refresh(c, st):
    """Re-queue pages whose live revision differs from the saved one (one request per 50 titles)."""
    saved = {t: v['revid'] for t, v in st['done'].items() if v.get('revid')}
    titles, changed = sorted(saved), 0
    for i in range(0, len(titles), BATCH):
        r = c.get(dict(action='query', prop='info', titles='|'.join(titles[i:i + BATCH])))
        q = r.get('query', {})
        norm = {m['to']: m['from'] for m in q.get('normalized', [])}
        for p in q.get('pages', []):
            t = norm.get(p['title'], p['title'])
            if t in saved and p.get('lastrevid') and p['lastrevid'] != saved[t]:
                st['done'].pop(t, None)
                if t not in st['queue']: st['queue'].append(t)
                changed += 1
        save_state(c.out, st)
    c.log(f'refresh: {changed} changed pages re-queued, {len(st["queue"])} waiting')
    return changed


def list_titles(c, categories, everything, path):
    """Write titles to a JSON file without queueing them: {title: [categories]} for --category, or every
    article title (namespace 0) for --all. 500 titles per request."""
    out = {}
    jobs = [('category', cat) for cat in categories or []] + ([('all', None)] if everything else [])
    for kind, cat in jobs:
        if kind == 'category':
            params = dict(action='query', list='categorymembers', cmtitle=f'Category:{cat}', cmnamespace=0,
                          cmlimit='max')
            key = 'categorymembers'
        else:
            params = dict(action='query', list='allpages', apnamespace=0, aplimit='max', apfilterredir='nonredirects')
            key = 'allpages'
        n = 0
        while True:
            r = c.get(params)
            for p in r.get('query', {}).get(key, []):
                out.setdefault(p['title'], [])
                if cat and cat not in out[p['title']]: out[p['title']].append(cat)
                n += 1
            if 'continue' not in r: break
            params.update(r['continue'])
        c.log(f'list-titles {cat or "all articles"}: {n} titles')
    Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')


def enqueue(c, st, path):
    """Queue exact titles from a UTF-8 file, one per line (no API request)."""
    found = 0
    for t in Path(path).read_text(encoding='utf-8').splitlines():
        t = t.strip()
        if t and t not in st['done'] and t not in st['queue']: st['queue'].append(t); found += 1
    c.log(f'enqueue "{path}": {found} new titles queued, {len(st["queue"])} waiting')


def fetch(c, st, limit):
    pages = c.out / 'pages'; pages.mkdir(exist_ok=True); n = 0
    while st['queue'] and (limit is None or n < limit):
        batch = st['queue'][:BATCH]
        r = c.get(dict(action='query', prop='revisions', rvprop='ids|timestamp|content', rvslots='main',
                       titles='|'.join(batch), redirects='1'))
        q = r.get('query', {}); got = set()
        for p in q.get('pages', []):
            rev = (p.get('revisions') or [{}])[0]
            rec = dict(title=p['title'], missing=bool(p.get('missing')), pageid=p.get('pageid'),
                       revid=rev.get('revid'), rev_timestamp=rev.get('timestamp'), retrieved_at_utc=now(),
                       source=f'https://liquipedia.net/mobilelegends/{p["title"].replace(" ", "_")}',
                       license='CC BY-SA 3.0', wikitext=rev.get('slots', {}).get('main', {}).get('content'))
            name = hashlib.sha1(p['title'].encode()).hexdigest() + '.json'
            (pages / name).write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
            st['done'][p['title']] = dict(file=name, revid=rec['revid'], at=rec['retrieved_at_utc']); got.add(p['title'])
        for m in q.get('redirects', []) + q.get('normalized', []):
            if m['to'] in got: st['done'][m['from']] = dict(redirect_to=m['to'], at=now())
        for t in batch:
            if t not in st['done']: st['done'][t] = dict(not_returned=True, at=now())
        st['queue'] = [t for t in st['queue'] if t not in st['done']]
        save_state(c.out, st); n += 1
        c.log(f'fetched {len(batch)} titles; {len(st["queue"])} left')
    c.log('queue empty, finished' if not st['queue'] else f'stopped after {n} requests')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='liquipedia_cache'); ap.add_argument('--contact', default='')
    ap.add_argument('--delay', type=float, default=15., help='seconds between requests (minimum 2)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('discover'); d.add_argument('--prefix', action='append', required=True)
    d.add_argument('--namespace', type=int, default=0, help='0 = articles (default), 10 = templates')
    e = sub.add_parser('enqueue'); e.add_argument('--titles-file', required=True)
    lt = sub.add_parser('list-titles', help='write category members or all article titles to a JSON file (no queueing)')
    lt.add_argument('--category', action='append'); lt.add_argument('--all', action='store_true')
    lt.add_argument('--to', required=True)
    sub.add_parser('refresh', help='re-queue pages that changed on Liquipedia since they were saved')
    f = sub.add_parser('fetch'); f.add_argument('--limit', type=int, help='stop after this many requests')
    sub.add_parser('status')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(exist_ok=True)
    (out / 'ATTRIBUTION.txt').write_text('Content from Liquipedia (https://liquipedia.net/mobilelegends), '
                                         'licensed CC BY-SA 3.0. Each page file records its source URL and revision.\n')
    st = load_state(out)
    if a.cmd == 'status':
        print(json.dumps(dict(waiting=len(st['queue']), done=len(st['done']), prefixes=st['prefixes']), indent=1)); return
    c = Client(out, a.contact, a.delay)
    if a.cmd == 'discover':
        for p in a.prefix: discover(c, st, p, a.namespace)
        save_state(out, st)
    elif a.cmd == 'enqueue':
        enqueue(c, st, a.titles_file); save_state(out, st)
    elif a.cmd == 'list-titles':
        list_titles(c, a.category, a.all, a.to)
    elif a.cmd == 'refresh':
        refresh(c, st); save_state(out, st)
    else:
        fetch(c, st, a.limit)


if __name__ == '__main__':
    main()
