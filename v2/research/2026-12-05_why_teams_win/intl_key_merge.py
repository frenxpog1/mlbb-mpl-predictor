"""Round 245: report (no loader change) of international team keys that are probably the same team inside one event
(R242 found M7 Swiss with 'srg.og' / 'selangor red giants' and 'dfyg' / 'dianfengyaoguai'). For each international
tournament 2022-26: pairs of keys that never play each other in the event and share >= 2 roster players, or where one
name is the other's acronym, or one name contains the other as whole tokens. Evidence listed; out_intl_key_merge.json."""
import collections, itertools, json, re
from common import HERE, events
from intl_name_link import contains
tok = lambda s: re.findall(r'[a-z0-9]+', s.casefold())
acr = lambda s: ''.join(w[0] for w in tok(s))
nm = lambda s: ''.join(tok(s))
ev = [e for e in events() if e['kind'] == 'international' and e['day'] >= '2022-01-01']
byT = collections.defaultdict(list)
for e in ev: byT[e['tournament']].append(e)
out = []; C = collections.Counter()
for T, E in byT.items():
    PL = collections.defaultdict(set); met = set(); n = collections.Counter()
    for e in E:
        a, b = e['teams']; met.add(frozenset((a, b)))
        for j in (0, 1): PL[e['teams'][j]] |= {p.casefold() for p in e['players'][j] if p}; n[e['teams'][j]] += 1
    for x, y in itertools.combinations(sorted(PL), 2):
        if frozenset((x, y)) in met: continue
        nx, ny = x.split('|')[-1], y.split('|')[-1]; ev_ = []
        sh = PL[x] & PL[y]
        if len(sh) >= 2: ev_.append(f'shared players {sorted(sh)}')
        if len(nm(nx)) >= 2 and (nm(nx) == acr(ny) or nm(ny) == acr(nx)): ev_.append('acronym')
        if contains(nx, ny): ev_.append('name containment')
        if ev_:
            C['pairs'] += 1
            out.append(dict(event=T, a=nx, b=ny, series_a=n[x], series_b=n[y], players_a=len(PL[x]), players_b=len(PL[y]), evidence=ev_))
res = dict(events=len(byT), candidate_pairs=len(out), by_evidence=dict(collections.Counter(k.split(' ')[0] for o in out for k in o['evidence'])),
           pairs=out, note='Report only. A pair that never met in the event and shares players is very likely one team split across two keys '
                           '(page-to-page naming). Fixing it means merging the keys before rating (affects intl tests and m8_score).')
(HERE / 'out_intl_key_merge.json').write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != 'pairs'}, indent=1))
for o in out: print(o['event'], '|', o['a'], '<->', o['b'], o['series_a'], o['series_b'], o['evidence'])
