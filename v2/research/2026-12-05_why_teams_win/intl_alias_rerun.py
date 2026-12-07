"""Round 257: re-run the international candidates on 2022-26 with team keys merged by intl_aliases.csv (R248; merge
rows only), on top of the NL name link (R93). Engines: pooled Elo k32 regress 0.9 (NL) with k_off 16 (default) vs
k_off 8 (R145 candidate) vs in-event K 32/16 (R84 KE). Same rows() scoring as intl_k_in_event.py; tournament
bootstrap. An aliased key takes its canonical key and, where its roster card is empty, the canonical key's players
in the same tournament. Report only; loaders unchanged (2026-12-07)."""
import collections, copy, csv, json, math, random, sys
from pathlib import Path
H = Path('.').resolve(); sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / '2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
from intl_name_link import NL  # noqa: E402
ns = {'__file__': str(H / 'intl_k_in_event.py'), '__name__': 'x'}; exec(open(H / 'intl_k_in_event.py').read(), ns)
KE, rows = ns['KE'], ns['rows']
class KENL(KE, NL): pass
AL = {(r['event'], r['key']): r['canonical'] for r in csv.DictReader(open(H / 'intl_aliases.csv')) if r['decision'] == 'merge'}
def aliased(ev):
    ev = copy.deepcopy(ev); roster = {}
    for e in ev:
        for j in (0, 1):
            if any(e['players'][j]): roster.setdefault(e['teams'][j], e['players'][j])
    n = 0
    for e in ev:
        if e['kind'] != 'international': continue
        for j in (0, 1):
            c = AL.get((e['tournament'], e['teams'][j].split('|')[-1]))
            if c:
                key = e['teams'][j].rsplit('|', 1)[0] + '|' + c; e['teams'][j] = key; n += 1
                if not any(e['players'][j]) and key in roster: e['players'][j] = list(roster[key])
    return ev, n
def boot(base, new):
    bte = [r for r in base if r['year'] >= 2022]; nte = [r for r in new if r['year'] >= 2022]
    d = [n['l'] - b['l'] for n, b in zip(nte, bte)]; idx = collections.defaultdict(list)
    for i, r in enumerate(bte): idx[r['t']].append(i)
    ts = sorted(idx); rnd = random.Random(257); bs = []
    for _ in range(2000):
        ii = [j for t in (rnd.choice(ts) for _ in ts) for j in idx[t]]; bs.append(sum(d[j] for j in ii) / len(ii))
    bs.sort(); return dict(d_ll=round(sum(d) / len(d), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def summ(R):
    te = [r for r in R if r['year'] >= 2022]
    return dict(n=len(te), ll=round(sum(r['l'] for r in te) / len(te), 5), acc=round(sum(r['acc'] for r in te) / len(te), 4))
ev0 = bt.load(); ev1, n_alias = aliased(ev0)
kw = dict(scope='pooled', k=32, regress=0.9)
out = dict(n_alias_sides=n_alias)
for tag, ev in (('no_alias', ev0), ('alias', ev1)):
    base = rows(ev, NL(k_off=16, **kw)); ko8 = rows(ev, NL(k_off=8, **kw)); ke = rows(ev, KENL(32, 16, k_off=16, **kw))
    out[tag] = dict(base=summ(base), k_off8=summ(ko8), ke32_16=summ(ke), k_off8_vs_base=boot(base, ko8), ke_vs_base=boot(base, ke))
    if tag == 'no_alias': B0 = base
    else: out['alias_vs_no_alias_base'] = boot(B0, base)
(H / 'out_intl_alias_rerun.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
