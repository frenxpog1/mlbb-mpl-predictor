"""Round 421: how much of the season-start gap the S4 stack closes. Hindsight probability per series exactly as
gap_decomposition.py (R341; executed in memory up to its summary, sid added to rows; file untouched). For 2022-26
series with S4 rows: gap_closed = (LL_ens - LL_S4) / (LL_ens - LL_hindsight), overall, early (either team < 5 series),
and by early x hindsight-closeness cell. R349 reference: expert-level pre-season info worth ~-0.003 ensemble LL."""
import json
from common import HERE, ll
src = (HERE / 'gap_decomposition.py').read_text(); src = src[:src.index('for x in rows: x[\'pc\']')]
old = "rows.append(dict(pc=None,"; assert src.count(old) == 1; src = src.replace(old, "rows.append(dict(sid=r['sid'], h=h, pc=None,")
g = {'__file__': str(HERE / 'gap_decomposition.py'), '__name__': 'gap421'}; exec(compile(src, 'gap_decomposition.py', 'exec'), g)
H = {x['sid']: x for x in g['rows']}
s2 = (HERE / 'season_start_stack.py').read_text(); s2 = s2[:s2.index('def boot(')]
gs = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'stk421'}; exec(compile(s2, 'season_start_stack.py', 'exec'), gs)
ST, sg = gs['rows'], gs['sg']
V = [dict(e=ST[s]['early'], y=ST[s]['y'], pe=sg(ST[s]['ens']), ps=sg(ST[s]['s12+r384']), h=H[s]['h'], close=H[s]['close']) for s in ST if s in H]
def summ(W):
    n = len(W); le = sum(ll(r['pe'], r['y']) for r in W) / n; ls = sum(ll(r['ps'], r['y']) for r in W) / n; lh = sum(ll(r['h'], r['y']) for r in W) / n
    acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in W) / n, 4)
    return dict(n=n, ll_ens=round(le, 4), ll_s4=round(ls, 4), ll_hind=round(lh, 4), gap=round(le - lh, 4),
                gap_closed=round((le - ls) / (le - lh), 3) if le > lh else None, acc_ens=acc('pe'), acc_s4=acc('ps'), acc_hind=acc('h'))
out = dict(all_2022_26=summ(V), early=summ([r for r in V if r['e']]), later=summ([r for r in V if not r['e']]),
           early_by_closeness={c: summ([r for r in V if r['e'] and r['close'] == c]) for c in ('<55', '55-65', '65-80', '80+')},
           r349_reference='expert-level pre-season info ~-0.003 ensemble LL overall (+0.4 pt); S4 overall gain vs that below')
out['s4_vs_r349_expert_overall'] = round((out['all_2022_26']['ll_ens'] - out['all_2022_26']['ll_s4']) / 0.003, 2)
(HERE / 'out_stack_gap.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
