"""Round 194: data quality pass 2 (after round 175's audit). Coverage of map fields by layer and league-year:
share of played maps with a winner that have side, duration, 5+5 picks, 5+5 bans; hero tokens that canon() leaves
unknown (not seen as a canonical name >= 50 times anywhere); the 'js' token in context. Writes notes/DATA_COVERAGE.md."""
import collections, csv, json
from common import HERE
from hero_alias import canon
V = HERE.parents[1]
LAY = {'core': V / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05', 'extra': V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra', 'more': V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'}
cov = collections.defaultdict(lambda: [0] * 5); tok = collections.Counter(); where = collections.defaultdict(list)
for lay, d in LAY.items():
    S = {s['series_id']: s for s in csv.DictReader(open(d / 'series.csv', encoding='utf-8'))}
    for m in csv.DictReader(open(d / 'maps.csv', encoding='utf-8')):
        s = S.get(m['series_id'])
        if not s or m['winner'] not in ('1', '2'): continue
        yr = (s['date'] or '????')[:4]; key = (lay, s['league'] if lay == 'core' else lay, yr)
        sp = lambda c: [h.strip().lower() for h in m[c].split('|') if h.strip()]
        a, b, ba, bb = sp('team1_picks'), sp('team2_picks'), sp('team1_bans'), sp('team2_bans')
        c = cov[key]; c[0] += 1; c[1] += m['team1_side'].lower() in ('blue', 'red'); c[2] += bool(m['duration'].strip())
        c[3] += len(a) == 5 and len(b) == 5; c[4] += len(ba) >= 3 and len(bb) >= 3
        for h in a + b + ba + bb:
            h = canon(h); tok[h] += 1
            if len(where[h]) < 3: where[h].append(f"{s['tournament']} {(s['date'] or '')[:10]}")
known = {h for h, n in tok.items() if n >= 50}
odd = {h: (n, where[h]) for h, n in tok.items() if h not in known}
md = ['# Data coverage (round 194, 2026-12-07)', '', 'Share of played maps (winner known) with each field, by layer / league / year.', '',
      '| Layer | League | Year | Maps | Side | Duration | 5v5 picks | Bans (3+ each) |', '|---|---|---|---|---|---|---|---|']
rows = []
for (lay, lg, yr), c in sorted(cov.items()):
    if c[0] < 30: continue
    rows.append(dict(layer=lay, league=lg, year=yr, maps=c[0], side=round(c[1] / c[0], 3), duration=round(c[2] / c[0], 3), picks=round(c[3] / c[0], 3), bans=round(c[4] / c[0], 3)))
    md.append(f'| {lay} | {lg} | {yr} | {c[0]} | {100 * c[1] / c[0]:.0f}% | {100 * c[2] / c[0]:.0f}% | {100 * c[3] / c[0]:.0f}% | {100 * c[4] / c[0]:.0f}% |')
md += ['', f'Hero tokens seen fewer than 50 times after canon(): {len(odd)} ({sum(n for n, _ in odd.values())} uses).', '']
md += [f'- `{h}`: {n} ({"; ".join(w)})' for h, (n, w) in sorted(odd.items(), key=lambda t: -t[1][0])[:40]]
(V / 'notes/DATA_COVERAGE.md').write_text('\n'.join(md))
(HERE / 'out_data_quality2.json').write_text(json.dumps(dict(rows=rows, rare_tokens={h: n for h, (n, w) in odd.items()}), indent=1))
print('\n'.join(md))
