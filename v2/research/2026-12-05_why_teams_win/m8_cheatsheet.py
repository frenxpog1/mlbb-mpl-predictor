"""Round 81: M8 draft cheat sheet from the adopted live draft statistics (core + extra maps, hero half-life 90 days,
counter pairs 365 days, shrink 40/10) as of the latest map in the data. Writes
/mnt/project-files/frenx_vs_model/m8_draft_cheatsheet.md."""
import collections
from pathlib import Path
from common import HERE
from draft_features import load_maps, walk
from hero_alias import canon_maps
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
maps = canon_maps(sorted(load_maps() + load_maps(EXTRA), key=lambda m: (m['day'], m['sid'], m['g'])))
_, st = walk(maps, shrink=(40, 10, 3)); d = maps[-1]['day'] + 1
import datetime as dt
asof = dt.date.fromordinal(d - 1).isoformat()
heroes = sorted({h for m in maps for h in m['a'] + m['b']})
form = [(h,) + st.hero_rate(h, d) for h in heroes]
pop = sorted(form, key=lambda x: -x[2])[:20]
lines = [f'# M8 draft cheat sheet (data up to {asof})', '',
         'From the live draft model now in use (hero results weighted to the last ~90 days, matchups to the last year,',
         'rarely played heroes pulled toward 50%; hero nicknames merged). The draft edge is small per hero; it adds up over five picks and is',
         'worth about +0.7 points of series accuracy once both drafts are locked. Ratings come from MPL, MSC/M-series and',
         'other pro events; ranked play is not used.', '',
         '## Strongest heroes right now (at least 30 weighted recent games)', '', '| Hero | Win rate (shrunk) | Recent games |', '| --- | --- | --- |']
for h, r, g in sorted((x for x in form if x[2] >= 30), key=lambda x: -x[1])[:15]: lines.append(f'| {h} | {r:.1%} | {g:.0f} |')
lines += ['', '## Weakest heroes still being picked (at least 30 weighted recent games)', '', '| Hero | Win rate (shrunk) | Recent games |', '| --- | --- | --- |']
for h, r, g in sorted((x for x in form if x[2] >= 30), key=lambda x: x[1])[:10]: lines.append(f'| {h} | {r:.1%} | {g:.0f} |')
lines += ['', '## Best answers to the 20 most-picked heroes', '', 'Win rate of the answering hero against the target, from maps where they faced each other (shrunk toward 50%; games in brackets).', '',
          '| Most-picked hero | Recent games | Best answers |', '| --- | --- | --- |']
for h, r, g in pop:
    c = []
    for x in heroes:
        if x == h: continue
        rr, gg = st.pair_rate(x, h, d)
        if gg >= 8: c.append((rr, gg, x))
    c.sort(reverse=True)
    lines.append(f'| {h} | {g:.0f} | ' + ', '.join(f'{x} {rr:.0%} ({gg:.0f})' for rr, gg, x in c[:3]) + ' |')
lines += ['', 'Use with picks/draft_helper.py during a match (form / counter / draft commands).']
out = Path('/mnt/project-files/frenx_vs_model/m8_draft_cheatsheet.md'); out.write_text('\n'.join(lines) + '\n'); print('\n'.join(lines))
