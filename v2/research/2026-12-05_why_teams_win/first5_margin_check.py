# Round 358 robustness check for first5_margin.py: ensemble baseline identity, period split, wider m grid (argv[1]).
src=open('first5_margin.py').read()
import sys
grid_m=sys.argv[1] if len(sys.argv)>1 else None
if grid_m: src=src.replace("for m in (0., .5, 1., 1.5) for n in (6, 12)]","for m in ("+grid_m+") for n in (6, 12)]")
src=src[:src.index("(HERE / 'out_first5_margin.json')")]
exec(src)
V=list(rows.values())
for r in V: r['ens_plain']=sg((lg(r['plain'])+lg(float(R[r['sid']]['eb_kalman'])))/2)
print('max |ens-ens_plain|', max(abs(r['ens']-r['ens_plain']) for r in V))
print('all fast vs plain-ens', cmp('ens_plain','ens_fast'))
for per in (('2019','2020','2021','2022'),('2023','2024','2025','2026')):
    V=[r for r in rows.values() if R[r['sid']]['year'] in per]
    V2=[r for r in V if r['sid'] in F5]; print(per, len(V), cmp('ens_plain','ens_fast'), 'first5', len(V2)); V=V2; print('  first5', cmp('ens_plain','ens_fast'))
V=[r for r in rows.values() if r['sid'] in F5]; print('first5', cmp('ens_plain','ens_fast'))
