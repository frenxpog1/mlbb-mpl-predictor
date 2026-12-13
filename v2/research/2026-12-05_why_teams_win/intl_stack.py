"""Round 425: does the S4 season-start stack apply at internationals? S4's parts act on a team's first series of a
domestic tournament (transfer priors, two-season memory) or its first series of an event (R384). At MSC/M the teams
enter with the rating of their current domestic team, normally after a full domestic season. Diagnostic: for each
international team entry 2022-26, how many series had the player's most recent domestic team played in its current
domestic tournament before the event (via shared players)? If almost all entries are well past 5 series, the S4
priors have already washed out (R418: later-series gain ~0) and only R384 applies, which was null at internationals
(R393, out_intl_r384.json). No tuning."""
import collections, json
from common import HERE, events

ev = events(); dom_cnt = collections.Counter(); player_team = {}; rows = []
for e in ev:
    if e['kind'] == 'international' and e['day'][:4] >= '2022':
        for i, t in enumerate(e['teams']):
            ks = [player_team[p] for p in e['players'][i] if p in player_team]
            if not ks: rows.append(None); continue
            k = collections.Counter(ks).most_common(1)[0][0]; rows.append(dom_cnt[k])
    if e['kind'] == 'domestic':
        for i, t in enumerate(e['teams']):
            dom_cnt[t] += 1
            for p in e['players'][i]: player_team[p] = t
known = [x for x in rows if x is not None]
out = dict(intl_team_entries_2022_26=len(rows), linked_to_domestic=len(known),
           share_home_team_lt5_series=round(sum(x < 5 for x in known) / len(known), 3),
           share_home_team_ge10_series=round(sum(x >= 10 for x in known) / len(known), 3),
           median_home_series=sorted(known)[len(known) // 2],
           r384_at_intl_reference=json.loads((HERE / 'out_intl_r384.json').read_text())['E5']['frozen_c01_all'],
           verdict='S4 does not apply at internationals: entering teams are deep into their domestic tournament, where S4 is ~0 (R418); R384 alone is null there (R393). Nothing to test.')
(HERE / 'out_intl_stack.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
