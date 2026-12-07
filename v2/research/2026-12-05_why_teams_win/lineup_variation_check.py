"""Round 185: can lineup deviation be tested in all leagues? Counts team-seasons whose player set in events() varies
between series. Result: 0 of 615 domestic team-seasons vary - events() players are per-season roster cards, not
per-series lineups, so the test is only possible where per-series lineups exist (id-mpl.com, MPL ID, round 8)."""
import collections, json
from common import HERE, events
by = collections.defaultdict(set)
for e in events():
    if e['kind'] == 'domestic':
        for t, ps in zip(e['teams'], e['players']): by[(e['league'], t)].add(tuple(sorted(ps)))
out = {l: dict(team_seasons=sum(1 for (L, _) in by if L == l), varying=sum(1 for (L, _), s in by.items() if L == l and len(s) > 1)) for l in sorted({k[0] for k in by})}
(HERE / 'out_lineup_variation_check.json').write_text(json.dumps(out, indent=1)); print(out)
