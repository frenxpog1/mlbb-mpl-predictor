"""R280: pick-order check on the extra (MDL, ESL/Snapdragon, MCT, SEA Games...) and more (tiers S-D, lower-tier) Liquipedia
layers, same verdict logic as pick_order_check.py (R277). Hero presence per year is pooled over core+extra+more maps
so lower-tier meta is measured on the widest base. Verdict per tournament (>=30 maps with 5+5 picks and a side):
slot concentration >=0.75 -> role order; else snake Spearman rho <= -0.7 -> draft order (likely); else unclear.
Output out_pick_order_layers.csv/json.
"""
import csv, collections, json
from common import HERE
D = HERE.parents[1] / 'data/multi_league'
LAYERS = dict(core=D / 'mac_update_2026-12-05/liquipedia_2026-12-05', extra=D / 'mac_update_2026-12-06/liquipedia_extra',
              more=D / 'mac_update_2026-12-06b/liquipedia_more')
rows = []
for lay, S in LAYERS.items():
    ser = {s['series_id']: s for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8'))}
    for m in csv.DictReader(open(S / 'maps.csv', encoding='utf-8')):
        s = ser.get(m['series_id'])
        if not s or not s['date'] or m['team1_side'] not in ('blue', 'red'): continue
        p1 = [h.strip().lower() for h in m['team1_picks'].split('|')]; p2 = [h.strip().lower() for h in m['team2_picks'].split('|')]
        if len(p1) != 5 or len(p2) != 5 or '' in p1 + p2: continue
        b = [h.strip().lower() for h in (m['team1_bans'] + '|' + m['team2_bans']).split('|') if h.strip()]
        bl, rd = (p1, p2) if m['team1_side'] == 'blue' else (p2, p1)
        rows.append((lay, s['tournament'], s.get('tier', ''), s['date'][:4], bl, rd, b, m['series_id'] + '#' + m['game_number']))
# de-duplicate identical map ids across layers (R175: none expected)
seen = set(); rows = [r for r in rows if not (r[7] in seen or seen.add(r[7]))]
pres = collections.defaultdict(collections.Counter); nm = collections.Counter()
for _, _, _, y, a, c, b, _ in rows:
    nm[y] += 1
    for h in set(a + c + b): pres[y][h] += 1
SNAKE = ['B1', 'R1', 'R2', 'B2', 'B3', 'R3', 'R4', 'B4', 'B5', 'R5']
def rank(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, j) for j, i in enumerate(o)]; return r
def spearman(x, y):
    rx, ry = rank(x), rank(y); n = len(x); return 1 - 6 * sum((a - b) ** 2 for a, b in zip(rx, ry)) / (n * (n * n - 1))
T = collections.defaultdict(list)
for r in rows:
    if r[0] != 'core': T[(r[0], r[1])].append(r)
out = []
for (lay, t), rs in T.items():
    if len(rs) < 30: continue
    acc = collections.defaultdict(float); C = collections.defaultdict(collections.Counter)
    for _, _, _, y, bl, rd, b, _ in rs:
        for i, h in enumerate(bl): acc['B%d' % (i + 1)] += pres[y][h] / nm[y]; C[h][i] += 1
        for i, h in enumerate(rd): acc['R%d' % (i + 1)] += pres[y][h] / nm[y]; C[h][i] += 1
    curve = [acc[k] / len(rs) for k in SNAKE]
    conc = sum(max(c.values()) for c in C.values()) / sum(sum(c.values()) for c in C.values())
    rho = spearman(list(range(10)), curve)
    out.append(dict(layer=lay, tournament=t, tier=rs[0][2], year=min(r[3] for r in rs), maps=len(rs), slot_concentration=round(conc, 2),
                    snake_rho=round(rho, 2), verdict='role order' if conc >= 0.75 else 'draft order (likely)' if rho <= -0.7 else 'unclear',
                    curve=' '.join(f'{v:.2f}' for v in curve)))
out.sort(key=lambda r: (r['layer'], r['year'], r['tournament']))
with open(HERE / 'out_pick_order_layers.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
summ = collections.defaultdict(collections.Counter); by_year = collections.defaultdict(collections.Counter)
for r in out:
    summ[(r['layer'], r['verdict'])]['tournaments'] += 1; summ[(r['layer'], r['verdict'])]['maps'] += r['maps']
    by_year[r['year']][r['verdict']] += r['maps']
small = collections.Counter(lay for (lay, t), rs in T.items() if len(rs) < 30)
res = dict(maps_total=len(rows), summary={f'{l}|{v}': dict(c) for (l, v), c in sorted(summ.items())},
           maps_by_year={y: dict(v) for y, v in sorted(by_year.items())}, tournaments_under_30_maps=dict(small),
           draft_order_list=[(r['layer'], r['tournament'], r['year'], r['maps'], r['snake_rho']) for r in out if r['verdict'].startswith('draft')])
(HERE / 'out_pick_order_layers.json').write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != 'draft_order_list'}, indent=1)); print(len(res['draft_order_list']))
for x in res['draft_order_list'][:60]: print(x)
