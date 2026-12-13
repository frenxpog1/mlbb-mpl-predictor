"""Round 439: S19 transfer-prior dry run (pipeline readiness, no claims). Runs the round-87 transfer-filled engine
(TP, pooled, k 32, regress 0.9, k_off 16) over every event in the current snapshot, then projects each MPL PH/ID/MY
Season 18 team into S19: start from its last S18 lineup card, drop players whose latest dated transfer after the S18
final day moved them to another team (or released them), add players whose latest such transfer moved them to this
team name. Prior = regress x mean carried rating of projected players with a carry (needs >= 3, else 0 = unknown), the
same rule TP uses at a real season start. Output out_s19_prior_dryrun.json: per team prior, current S18 end rating,
roster changes, unknown players. Transfers snapshot: transfer_prior.TR (latest move dated 2026-12-04)."""
import bisect, collections, json
from common import HERE
from transfer_prior import TP, load_moves, norm, pkey, TR
import backtest as bt
MV = load_moves(); ev = bt.load(); eng = TP(MV, scope='pooled', k=32, regress=0.9, k_off=16)
for e in ev:
    if e['maps']: eng.predict(e); eng.update(e)
def disp(p): return p.split(':', 1)[1] if ':' in p else p
out = {'transfers_file': str(TR.relative_to(HERE.parents[1])), 'events_last_day': max(e['day'] for e in ev), 'leagues': {}}
for L, tour in (('MPL PH', 'MPL/Philippines/Season 18'), ('MPL ID', 'MPL/Indonesia/Season 18'), ('MPL MY', 'MPL/Malaysia/Season 18')):
    E = [e for e in ev if e['tournament'] == tour and e['maps']]
    if not E: out['leagues'][L] = 'no S18 events'; continue
    end = max(e['day'] for e in E); last = {}
    for e in E:
        for i in (0, 1): last[e['teams'][i]] = (e['players'][i], e['homes'][i])
    after = {}  # player key -> latest move after S18 end
    for pk, mv in MV.items():
        k = bisect.bisect_right(mv, (end, '￿'))
        if k < len(mv): after[pk] = mv[-1]
    rows = []
    for t, (card, h) in sorted(last.items()):
        name = norm(t.split('|', 1)[1]); keep, left = [], []
        for p in card:
            m = after.get(pkey(p))
            (left if m and m[1] != name else keep).append(p)
        cardk = {pkey(p) for p in card}
        joined = [c for c in eng.carry if pkey(c) not in cardk and after.get(pkey(c), ('', ''))[1] == name]
        joined_unrated = sorted(pk for pk, m in after.items() if m[1] == name and pk not in cardk and pk not in {pkey(c) for c in joined})
        proj = keep + joined; have = [p for p in proj if p in eng.carry]
        vals = [eng.carry[p][0] + eng.off[eng.carry[p][1]] - eng.off[h] for p in have]
        prior = 0.9 * sum(vals) / len(vals) if len(vals) >= 3 else None
        rows.append(dict(team=t.split('|', 1)[1], s18_end_rating=round(eng.base[t], 1), s19_prior=None if prior is None else round(prior, 1),
                         kept=[disp(p) for p in keep], left=[disp(p) for p in left], joined=[disp(p) for p in joined],
                         joined_no_rating=joined_unrated, n_rated=len(have)))
    rows.sort(key=lambda r: -(r['s19_prior'] if r['s19_prior'] is not None else -1e9))
    out['leagues'][L] = dict(s18_last_day=end, teams=rows, n_teams=len(rows), n_with_prior=sum(r['s19_prior'] is not None for r in rows),
                             n_changed=sum(bool(r['left'] or r['joined'] or r['joined_no_rating']) for r in rows))
(HERE / 'out_s19_prior_dryrun.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
for L, d in out['leagues'].items():
    print(L, d['s18_last_day'], d['n_teams'], d['n_with_prior'], 'changed', d['n_changed'])
    for r in d['teams']: print('  ', r['team'], r['s18_end_rating'], r['s19_prior'], 'L', r['left'], 'J', r['joined'], r['joined_no_rating'])
