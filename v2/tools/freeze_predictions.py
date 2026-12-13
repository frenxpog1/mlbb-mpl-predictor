"""Freeze and timestamp prediction files BEFORE the matches they cover (round 476 audit fix, P0-4).

Each freeze copies the given files into a ledger folder under a UTC-timestamped name, records their SHA-256, the
code version (md5 of the model scripts named with --code), the earliest match start the predictions are for
(--first-match, UTC), and a hash chain (each entry stores the previous entry's hash), appending one line to
ledger.jsonl. A freeze made after --first-match is refused. Scoring scripts must only use frozen files whose
frozen_at < the match start (check with `verify`). For an outside timestamp, also push the ledger line to the public
GitHub mirror (its commit time is independent of this machine).

Usage (from v2/):
  python3 -I tools/freeze_predictions.py freeze --event "M8 wildcard day 1" --first-match 2026-12-17T08:00:00Z \
      --code picks/m8_model.py picks/m8_sim.py picks/live_model.py --files picks/m8_matrix.csv picks/m8_sim.csv
  python3 -I tools/freeze_predictions.py verify          # re-hash every frozen file, check the chain
  python3 -I tools/freeze_predictions.py usable --match-start 2026-12-17T08:00:00Z   # entries frozen before then
Default ledger: /mnt/project-files/forecast_ledger/ (shared, survives this machine); --ledger to change."""
import argparse, datetime as dt, hashlib, json, shutil, sys
from pathlib import Path

DEFAULT = Path('/mnt/project-files/forecast_ledger')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
now = lambda: dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
parse = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def entries(led):
    f = led / 'ledger.jsonl'
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []


def line_hash(e):
    return hashlib.sha256(json.dumps({k: v for k, v in e.items() if k != 'entry_hash'}, sort_keys=True).encode()).hexdigest()


def freeze(a):
    led = Path(a.ledger); led.mkdir(parents=True, exist_ok=True)
    t = now(); first = parse(a.first_match)
    if t >= first:
        sys.exit(f'refused: now {t.isoformat()} is not before the first match {first.isoformat()}')
    prev = entries(led)
    dest = led / ('%s_%03d' % (t.strftime('%Y%m%dT%H%M%SZ'), len(prev))); dest.mkdir()
    files = []
    for f in a.files:
        p = Path(f); q = dest / p.name; shutil.copy2(p, q); files.append(dict(source=str(p), frozen=str(q), sha256=sha(q)))
    e = dict(frozen_at=t.isoformat().replace('+00:00', 'Z'), event=a.event, first_match=first.isoformat().replace('+00:00', 'Z'),
             files=files, code={c: hashlib.md5(Path(c).read_bytes()).hexdigest() for c in a.code or []},
             prev_hash=prev[-1]['entry_hash'] if prev else None, note=a.note or '')
    e['entry_hash'] = line_hash(e)
    with open(led / 'ledger.jsonl', 'a') as fh: fh.write(json.dumps(e, sort_keys=True) + '\n')
    print(json.dumps(e, indent=1))


def problems(led):
    """All integrity problems of a ledger (chain, edited lines, changed/missing files, late freezes). Round 482:
    a missing or empty ledger is itself a problem (audit 2 bug 9: it used to verify as clean)."""
    led = Path(led); prev = None; bad = []
    if not (led / 'ledger.jsonl').exists(): return [(None, 'no ledger.jsonl at ' + str(led))]
    E = entries(led)
    if not E: return [(None, 'ledger is empty')]
    for e in E:
        if e.get('prev_hash') != prev: bad.append((e['frozen_at'], 'chain broken'))
        if line_hash(e) != e['entry_hash']: bad.append((e['frozen_at'], 'entry edited'))
        for f in e['files']:
            if not Path(f['frozen']).exists() or sha(f['frozen']) != f['sha256']: bad.append((e['frozen_at'], 'file changed: ' + f['frozen']))
        if parse(e['frozen_at']) >= parse(e['first_match']): bad.append((e['frozen_at'], 'frozen after first match'))
        prev = e['entry_hash']
    return bad


def verified_files(led, event, name):
    """Round 482 (audit 2 bug 4): frozen copies a scorer may use. Refuses to return anything unless the WHOLE ledger
    verifies; then keeps entries of exactly this event whose file `name` still has its recorded SHA-256 and that were
    frozen before their first match. Returns [(first_match, frozen_at, path)] sorted by first_match, frozen_at."""
    bad = problems(led)
    if bad: raise RuntimeError(f'ledger {led} failed verification: {bad[:5]}')
    out = []
    for e in entries(Path(led)):
        if e.get('event') != event: continue
        for f in e['files']:
            if Path(f['frozen']).name == name and sha(f['frozen']) == f['sha256'] and parse(e['frozen_at']) < parse(e['first_match']):
                out.append((e['first_match'], e['frozen_at'], f['frozen']))
    return sorted(out)


def verify(a):
    bad = problems(a.ledger)
    print(json.dumps(dict(entries=len(entries(Path(a.ledger))), problems=bad), indent=1)); sys.exit(1 if bad else 0)


def usable(a):
    m = parse(a.match_start)
    print(json.dumps([e for e in entries(Path(a.ledger)) if parse(e['frozen_at']) < m], indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('freeze'); f.add_argument('--event', required=True); f.add_argument('--first-match', required=True)
    f.add_argument('--files', nargs='+', required=True); f.add_argument('--code', nargs='*'); f.add_argument('--note')
    v = sub.add_parser('verify'); u = sub.add_parser('usable'); u.add_argument('--match-start', required=True)
    for p in (f, v, u): p.add_argument('--ledger', default=str(DEFAULT))
    a = ap.parse_args(); {'freeze': freeze, 'verify': verify, 'usable': usable}[a.cmd](a)
