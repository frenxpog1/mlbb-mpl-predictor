"""R281: on likely draft-order maps (R277 + R280 verdicts), do a team's phase-2 bans (last 2 of its 5 Liquipedia bans; first
3 = phase 1) target the roles the opponent has NOT yet filled after its first 3 picks? Hero role = the slot (0-4) a hero
occupies most often in 2023+ role-ordered pick lists (EXP, jungle, mid, gold, roam). Placebo = the same team's phase-1 bans
(made before any picks) against the same opponent gap. Also: does the phase-2 ban hit a hero in the role the opponent then
actually picks with its last 2 picks? Output out_ban_phase2_roles.json. Map-cluster bootstrap CIs.
"""
import csv, collections, json, random
from common import HERE
D = HERE.parents[1] / 'data/multi_league'
LAYERS = dict(core=D / 'mac_update_2026-12-05/liquipedia_2026-12-05', extra=D / 'mac_update_2026-12-06/liquipedia_extra',
              more=D / 'mac_update_2026-12-06b/liquipedia_more')
draft_t = {(r['tournament']) for r in csv.DictReader(open(HERE / 'out_pick_order_check.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
draft_t |= {r['tournament'] for r in csv.DictReader(open(HERE / 'out_pick_order_layers.csv', encoding='utf-8')) if r['verdict'].startswith('draft')}
role_ct = collections.defaultdict(collections.Counter); maps = []
for lay, S in LAYERS.items():
    ser = {s['series_id']: s for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8'))}
    for m in csv.DictReader(open(S / 'maps.csv', encoding='utf-8')):
        s = ser.get(m['series_id'])
        if not s or not s['date']: continue
        P = [[h.strip().lower() for h in m[k].split('|')] for k in ('team1_picks', 'team2_picks')]
        if any(len(p) != 5 or '' in p for p in P): continue
        if s['date'][:4] >= '2023':
            for p in P:
                for i, h in enumerate(p): role_ct[h][i] += 1
        if s['tournament'] in draft_t and m['team1_side'] in ('blue', 'red'):
            B = [[h.strip().lower() for h in m[k].split('|') if h.strip()] for k in ('team1_bans', 'team2_bans')]
            if all(len(b) == 5 for b in B): maps.append((P, B, m['team1_side'], s['tournament']))
role = {h: c.most_common(1)[0][0] for h, c in role_ct.items() if sum(c.values()) >= 20 and c.most_common(1)[0][1] / sum(c.values()) >= 0.6}
recs = []
for P, B, side, t in maps:
    for me in (0, 1):
        op = 1 - me; first3 = P[op][:3]; last2 = P[op][3:]
        if any(h not in role for h in P[op]): continue
        gap = set(range(5)) - {role[h] for h in first3}; late = {role[h] for h in last2}
        for ph, bans in (('p1', B[me][:3]), ('p2', B[me][3:])):
            for h in bans:
                if h in role: recs.append(dict(ph=ph, gap=role[h] in gap, late=role[h] in late, gapsize=len(gap), map=id(P)))
def rate(rs, k): return sum(r[k] for r in rs) / len(rs)
by = collections.defaultdict(list)
for r in recs: by[r['map']].append(r)
keys = list(by); random.seed(7)
def stat(ks):
    rs = [r for k in ks for r in by[k]]; a = [r for r in rs if r['ph'] == 'p2']; b = [r for r in rs if r['ph'] == 'p1']
    return rate(a, 'gap') - rate(b, 'gap'), rate(a, 'late') - rate(b, 'late')
bs = [stat(random.choices(keys, k=len(keys))) for _ in range(1000)]
ci = lambda j: [round(sorted(x[j] for x in bs)[25], 3), round(sorted(x[j] for x in bs)[974], 3)]
p1 = [r for r in recs if r['ph'] == 'p1']; p2 = [r for r in recs if r['ph'] == 'p2']
res = dict(draft_tournaments=len(draft_t), maps=len(maps), heroes_with_role=len(role), ban_records=len(recs),
           mean_gap_size=round(sum(r['gapsize'] for r in p2) / len(p2), 2),
           chance_gap=round(sum(r['gapsize'] for r in p2) / len(p2) / 5, 3),
           p1_in_gap=round(rate(p1, 'gap'), 3), p2_in_gap=round(rate(p2, 'gap'), 3), diff_gap=round(stat(keys)[0], 3), ci_gap=ci(0),
           p1_in_late_roles=round(rate(p1, 'late'), 3), p2_in_late_roles=round(rate(p2, 'late'), 3), diff_late=round(stat(keys)[1], 3), ci_late=ci(1))
(HERE / 'out_ban_phase2_roles.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
