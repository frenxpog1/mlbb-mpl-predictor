"""One-command data updater (2026-12-05). Runs on Frenx's Mac (Liquipedia blocks cloud IPs). Standard library only.

  python3 update_all.py --contact <your-contact> --tournaments ~/mlbb_data/liquipedia_cache \
      --players ~/mlbb_data/player_cache

Steps (each resumable; the fetcher keeps >=15 s between requests across runs and stops on blocks or API errors):
  1. discover tournament pages under every prefix in PREFIXES (new seasons and events appear automatically)
  2. refresh: re-queue tournament pages whose Liquipedia revision changed (results added, corrections)
  3. fetch the queue
  4. parse -> data/multi_league/liquipedia_2026-12-05/ (rebuilt in place; checks.csv, coverage.csv)
  4b. extra events (MDL, Snapdragon/ESL, EWC, MCT, SEA Games, SIBOL) -> data/multi_league/liquipedia_extra/
  4c. dated transfers (Player Transfers/<year>/<month>) -> data/multi_league/transfers/
  4d. every other tournament (tier categories + subpages; full runs only) -> data/multi_league/liquipedia_more/
  5. queue player pages for roster names not fetched yet, refresh changed player pages, fetch
  6. link identities -> data/multi_league/identity_2026-12-05/
  7. write data/multi_league/update_log.jsonl (one line per run: what changed, flag counts)
Nothing is admitted to training; the PH model is untouched.
"""
import argparse
import csv
import datetime
import json
import subprocess
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
sys.path.insert(0, str(V))
PREFIXES = ['MPL/', 'MSC', 'M1 World Championship', 'M2 World Championship', 'M3 World Championship',
            'M4 World Championship', 'M5 World Championship', 'M6 World Championship', 'M7 World Championship',
            'M8 World Championship', 'M9 World Championship', 'MDL/', 'Esports World Cup/',
            # extra events (2026-12-05), parsed into a separate layer by liquipedia_extra_import.py
            'ESL/', 'Snapdragon', 'MCT/', 'Southeast Asian Games/', 'SIBOL National Team Selection/',
            # dated player moves (2026-12-05), parsed by liquipedia_transfers_import.py
            'Player Transfers/']


def fetcher(cache, contact, *args):
    cmd = [sys.executable, str(V / 'liquipedia_slow_fetch.py'), '--out', str(cache), '--contact', contact, *args]
    print('>', ' '.join(cmd[2:]), flush=True)
    return subprocess.run(cmd, check=True)


def state(cache):
    p = Path(cache) / 'state.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else dict(queue=[], done={})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--contact', required=True)
    ap.add_argument('--tournaments', required=True)
    ap.add_argument('--players', required=True)
    ap.add_argument('--skip-discover', action='store_true', help='only refresh + fetch (faster daily run)')
    a = ap.parse_args()
    t0 = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    before_t, before_p = len(state(a.tournaments)['done']), len(state(a.players)['done'])
    if not a.skip_discover:
        fetcher(a.tournaments, a.contact, 'discover', *sum((['--prefix', p] for p in PREFIXES), []))
        # third layer: every other tournament in the tier categories + its subpages (weekly, ~1 request / 500 titles)
        import liquipedia_more_import as lm
        roots, allt = Path(a.tournaments) / 'more_roots.json', Path(a.tournaments) / 'all_titles.json'
        fetcher(a.tournaments, a.contact, 'list-titles', *sum((['--category', c] for c in lm.TIER_CATEGORIES), []),
                '--to', str(roots))
        fetcher(a.tournaments, a.contact, 'list-titles', '--all', '--to', str(allt))
        more = lm.select_titles(json.loads(roots.read_text(encoding='utf-8')), json.loads(allt.read_text(encoding='utf-8')),
                                lm.done_titles(a.tournaments))
        mf = Path(a.tournaments) / 'more_titles.txt'
        mf.write_text('\n'.join(more) + '\n', encoding='utf-8')
        if more:
            fetcher(a.tournaments, a.contact, 'enqueue', '--titles-file', str(mf))
    fetcher(a.tournaments, a.contact, 'refresh')
    fetcher(a.tournaments, a.contact, 'fetch')
    subprocess.run([sys.executable, str(V / 'liquipedia_import.py'), a.tournaments], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(V / 'liquipedia_extra_import.py'), a.tournaments], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(V / 'liquipedia_transfers_import.py'), a.tournaments], check=True, stdout=subprocess.DEVNULL)
    roots = Path(a.tournaments) / 'more_roots.json'
    if roots.exists():
        subprocess.run([sys.executable, str(V / 'liquipedia_more_import.py'), 'parse', a.tournaments, str(roots)],
                       check=True, stdout=subprocess.DEVNULL)
    # new players from parsed rosters (core + extra events, so rookies' MDL history is fetched too)
    names = set()
    for layer in ('liquipedia_2026-12-05', 'liquipedia_extra'):
        rp = V / 'data/multi_league' / layer / 'rosters.csv'
        if rp.exists() and rp.stat().st_size:
            with open(rp, newline='', encoding='utf-8') as f:
                names |= {(r['player_link'] or r['player']).strip() for r in csv.DictReader(f) if r['group'] != 'staff'}
    known = set(state(a.players)['done']) | set(state(a.players)['queue'])
    bad = set('[]|#<>{}')
    new = sorted(n for n in names if n and not (set(n) & bad) and n not in known)
    tf = Path(a.players) / 'new_player_titles.txt'
    tf.write_text('\n'.join(new) + '\n', encoding='utf-8')
    if new:
        fetcher(a.players, a.contact, 'enqueue', '--titles-file', str(tf))
    fetcher(a.players, a.contact, 'refresh')
    fetcher(a.players, a.contact, 'fetch')
    out = subprocess.run([sys.executable, str(V / 'liquipedia_identity.py'), a.players], check=True, capture_output=True, text=True)
    ident = json.loads(out.stdout)
    summ = json.loads((V / 'data/multi_league/liquipedia_2026-12-05/summary.json').read_text(encoding='utf-8'))
    extra = json.loads((V / 'data/multi_league/liquipedia_extra/summary.json').read_text(encoding='utf-8'))
    trans = json.loads((V / 'data/multi_league/transfers/summary.json').read_text(encoding='utf-8'))
    mp = V / 'data/multi_league/liquipedia_more/summary.json'
    more_s = json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else {}
    line = dict(started=t0, finished=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                tournament_pages=len(state(a.tournaments)['done']), tournament_pages_added=len(state(a.tournaments)['done']) - before_t,
                player_pages=len(state(a.players)['done']), new_player_titles=len(new),
                played_series=summ['played'], maps=summ['maps'],
                flags={k: v for k, v in summ['checks'].items() if k.endswith('FLAG')},
                extra_played_series=extra['played'], extra_maps=extra['maps'], extra_by_kind=extra['by_kind'],
                more_played_series=more_s.get('played'), more_maps=more_s.get('maps'),
                more_maps_with_drafts=more_s.get('maps_with_drafts'),
                transfer_rows=trans['rows'], transfer_last_date=trans['last_date'],
                series_with_both_rosters=ident['series_with_both_rosters'], main_stage_series=ident['main_stage_series'])
    with open(V / 'data/multi_league/update_log.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(line) + '\n')
    print(json.dumps(line, indent=1))


if __name__ == '__main__':
    main()
