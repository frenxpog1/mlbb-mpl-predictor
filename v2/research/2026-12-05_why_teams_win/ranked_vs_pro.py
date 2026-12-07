"""Round 56: ranked meta (mlbb.io snapshot 2026-12-05, past 1 day, all ranks) vs pro meta (core+extra maps, last 90
days up to 2026-11-15). Descriptive: one ranked snapshot, no history yet."""
import collections, csv, json, math, re
from statistics import correlation
from draft_features import load_maps, rd, HERE
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.casefold())
maps = load_maps() + load_maps(EXTRA); last = max(m['day'] for m in maps)
pk, wn = collections.Counter(), collections.Counter(); bans = collections.Counter(); n = 0
SN = rd(HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_2026-12-05/maps.csv') + rd(EXTRA / 'maps.csv')
recent = {(m['sid'], m['g']) for m in maps if m['day'] > last - 90}
for m in maps:
    if (m['sid'], m['g']) not in recent: continue
    n += 1
    for hs, w in ((m['a'], m['y']), (m['b'], 1 - m['y'])):
        for h in hs: pk[norm(h)] += 1; wn[norm(h)] += w
for m in SN:
    if (m['series_id'], int(m['game_number'])) in recent:
        for c in ('team1_bans', 'team2_bans'):
            for h in m[c].split('|'):
                if h.strip(): bans[norm(h)] += 1
R = {norm(r['hero_name']): r for r in csv.DictReader(open('/mnt/project-files/ranked_snapshots/2026-12-05.csv', encoding='utf-8'))}
alias = {}
for k in list(pk) + list(bans):
    if k not in R:
        c = [r for r in R if r.startswith(k) or k.startswith(r)]
        if len(c) == 1: alias[k] = c[0]
rows = []
for k in set(pk) | set(bans):
    rk = alias.get(k, k)
    if rk not in R: continue
    r = R[rk]; presence = (pk[k] + bans[k]) / n
    rows.append(dict(hero=r['hero_name'], pro_maps=n, pro_picks=pk[k], pro_wr=round((wn[k] + 5) / (pk[k] + 10), 3), pro_presence=round(presence, 3),
                     ranked_wr=float(r['win_rate']), ranked_pick=float(r['pick_rate']), ranked_ban=float(r['ban_rate'])))
unmatched = sorted(k for k in set(pk) | set(bans) if alias.get(k, k) not in R)
def rk(v): s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, j) for j, i in enumerate(s)]; return r
sp = lambda a, b: round(correlation(rk([x[a] for x in rows]), rk([x[b] for x in rows])), 2)
out = dict(pro_maps_90d=n, heroes_matched=len(rows), unmatched=unmatched,
           spearman=dict(presence_vs_ranked_ban=sp('pro_presence', 'ranked_ban'), presence_vs_ranked_pick=sp('pro_presence', 'ranked_pick'),
                         pro_wr_vs_ranked_wr=sp('pro_wr', 'ranked_wr'), presence_vs_ranked_wr=sp('pro_presence', 'ranked_wr')))
top_pro = sorted(rows, key=lambda x: -x['pro_presence'])[:10]
out['top_pro_presence'] = [(x['hero'], x['pro_presence'], x['ranked_wr'], x['ranked_ban']) for x in top_pro]
out['ranked_strong_pro_ignored'] = [(x['hero'], x['ranked_wr'], x['pro_presence']) for x in sorted(rows, key=lambda x: -x['ranked_wr']) if x['pro_presence'] < .05][:8]
with open('/mnt/project-files/ranked_snapshots/analysis_2026-12-06.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(sorted(rows, key=lambda x: -x['pro_presence']))
(HERE / 'out_ranked_vs_pro.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
