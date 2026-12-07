"""Pick-order check (Frenx 2026-12-07: 'maybe pick order is already there'). Liquipedia lists picks t1h1..t1h5 per team.
From 2023 they are in role order (hero->slot concentration ~0.91). Before 2023 concentration is ~0.47-0.55, so not role
order. Hypothesis: those lists are in DRAFT order. Test without ground truth: in a 1-2-2-2-2-1 snake draft
(B1, R1 R2, B2 B3, R3 R4, B4 B5, R5) the most contested heroes (yearly pick+ban presence) go first, so mean presence
should fall along that sequence. Per tournament: Spearman rho between snake position (1..10) and mean presence,
plus hero->slot concentration. Output out_pick_order_check.csv/json. MSL/extra/more layers not checked yet.
"""
import csv, collections, json, statistics as st
from common import HERE
S = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
ser = {s['series_id']: s for s in csv.DictReader(open(S / 'series.csv', encoding='utf-8'))}
rows = []
for m in csv.DictReader(open(S / 'maps.csv', encoding='utf-8')):
    s = ser.get(m['series_id'])
    if not s or not s['date'] or m['team1_side'] not in ('blue', 'red'): continue
    p1 = [h.strip().lower() for h in m['team1_picks'].split('|')]; p2 = [h.strip().lower() for h in m['team2_picks'].split('|')]
    b = [h.strip().lower() for h in (m['team1_bans'] + '|' + m['team2_bans']).split('|') if h.strip()]
    if len(p1) != 5 or len(p2) != 5: continue
    bl, rd = (p1, p2) if m['team1_side'] == 'blue' else (p2, p1)
    rows.append((s['tournament'], s['date'][:4], bl, rd, b))
pres = collections.defaultdict(collections.Counter); nm = collections.Counter()
for t, y, a, c, b in rows:
    nm[y] += 1
    for h in set(a + c + b): pres[y][h] += 1
SNAKE = ['B1', 'R1', 'R2', 'B2', 'B3', 'R3', 'R4', 'B4', 'B5', 'R5']
def rank(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, j) for j, i in enumerate(o)]; return r
def spearman(x, y):
    rx, ry = rank(x), rank(y); n = len(x); return 1 - 6 * sum((a - b) ** 2 for a, b in zip(rx, ry)) / (n * (n * n - 1))
T = collections.defaultdict(list)
for r in rows: T[r[0]].append(r)
out = []
for t, rs in T.items():
    if len(rs) < 30: continue
    acc = collections.defaultdict(float); C = collections.defaultdict(collections.Counter)
    for _, y, bl, rd, b in rs:
        for i, h in enumerate(bl): acc['B%d' % (i + 1)] += pres[y][h] / nm[y]; C[h][i] += 1
        for i, h in enumerate(rd): acc['R%d' % (i + 1)] += pres[y][h] / nm[y]; C[h][i] += 1
    curve = [acc[k] / len(rs) for k in SNAKE]
    conc = sum(max(c.values()) for c in C.values()) / sum(sum(c.values()) for c in C.values())
    rho = spearman(list(range(10)), curve)
    out.append(dict(tournament=t, year=rs[0][1], maps=len(rs), slot_concentration=round(conc, 2), snake_rho=round(rho, 2),
                    verdict='role order' if conc >= 0.75 else 'draft order (likely)' if rho <= -0.7 else 'unclear',
                    curve=' '.join(f'{v:.2f}' for v in curve)))
out.sort(key=lambda r: (r['year'], r['tournament']))
with open(HERE / 'out_pick_order_check.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
summ = collections.defaultdict(lambda: collections.Counter())
for r in out: summ[r['verdict']]['tournaments'] += 1; summ[r['verdict']]['maps'] += r['maps']
by_year = collections.defaultdict(collections.Counter)
for r in out: by_year[r['year']][r['verdict']] += r['maps']
res = dict(summary={k: dict(v) for k, v in summ.items()}, maps_by_year={y: dict(v) for y, v in sorted(by_year.items())})
(HERE / 'out_pick_order_check.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
