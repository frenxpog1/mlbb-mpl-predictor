"""Round 420: S4 season-start stack as the pre-series prior of the simple live map model (live_r384.py form: map
chance q = inverse of series p under first-to-n, live logit = logit(q) + b*score_diff, b tuned on 2019-21 with the
ensemble prior, then frozen). Compare prior = ensemble vs prior = S4 ('s12+r384', frozen season_start_stack.py) on
2022-26 maps (all, early series), tournament bootstrap; plus series-winner accuracy/log loss after game 1."""
import collections, csv, json, math, random
from common import HERE, events, ll

src = open(HERE / 'residual_margin.py').read(); gm = {'__name__': 'rm', '__file__': str(HERE / 'residual_margin.py')}
exec(src[:src.index('rows = []; last = {}')], gm); inv = gm['inv']
s2 = (HERE / 'season_start_stack.py').read_text(); s2 = s2[:s2.index('def boot(')]
g = {'__file__': str(HERE / 'season_start_stack.py'), '__name__': 'ls420'}; exec(compile(s2, 'season_start_stack.py', 'exec'), g)
ST = g['rows']; sg = g['sg']
R = {r['sid']: r for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
lg = lambda p: math.log(p / (1 - p))
maps = []; ser = []; cnt = collections.Counter()
for e in events():
    s = e['sid']
    if s not in R: continue
    t0, t1 = [(e['tournament'], t) for t in e['teams']]; early = min(cnt[t0], cnt[t1]) < 5
    a, b = e['s1'], e['s2']
    if a != b and e['maps']:
        n = max(a, b); pe = float(R[s]['ensemble']); ps = sg(ST[s]['s12+r384']) if s in ST else None
        qe = inv(round(pe, 4), n); qs = inv(round(ps, 4), n) if ps is not None else None; sd = 0; ws = []
        for i, w in enumerate(e['maps']):
            if w not in (1, 2): break
            maps.append(dict(t=R[s]['tournament'], yr=R[s]['year'], y=int(w == 1), qe=qe, qs=qs, sd=sd, early=early)); sd += 1 if w == 1 else -1; ws.append(w)
        if ws and qs is not None:
            ser.append(dict(t=R[s]['tournament'], y=int(a > b), qe=qe, qs=qs, n=n, g1=1 if ws[0] == 1 else -1, early=early))
    cnt[t0] += 1; cnt[t1] += 1
tr = [r for r in maps if r['yr'] <= '2021']
Bg = [0, .05, .1, .15, .2, .3]; b0 = min(Bg, key=lambda b: sum(ll(sg(lg(r['qe']) + b * r['sd']), r['y']) for r in tr))
te = [r for r in maps if r['yr'] >= '2022' and r['qs'] is not None]
fe = lambda r: sg(lg(r['qe']) + b0 * r['sd']); fs = lambda r: sg(lg(r['qs']) + b0 * r['sd'])
def boot(V, f0, f1, seed=420):
    by = collections.defaultdict(list)
    for r in V: by[r['t']].append(ll(f1(r), r['y']) - ll(f0(r), r['y']))
    T = list(by); rnd = random.Random(seed)
    bs = sorted(sum(sum(by[t]) for t in c) / sum(len(by[t]) for t in c) for c in ([rnd.choice(T) for _ in T] for _ in range(2000)))
    return dict(n=len(V), d_ll=round(sum(map(sum, by.values())) / len(V), 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
def win_from(q, need_a, need_b, sd, memo=None):  # P(team A wins series) from state, map chance depends on score diff
    if need_a == 0: return 1.
    if need_b == 0: return 0.
    m = sg(lg(q) + b0 * sd)
    return m * win_from(q, need_a - 1, need_b, sd + 1) + (1 - m) * win_from(q, need_a, need_b - 1, sd - 1)
for r in ser:
    na, nb = (r['n'] - 1, r['n']) if r['g1'] == 1 else (r['n'], r['n'] - 1)
    r['pe'] = win_from(r['qe'], na, nb, r['g1']); r['ps'] = win_from(r['qs'], na, nb, r['g1'])
acc = lambda V, k: round(sum((r[k] > .5) == r['y'] for r in V) / len(V), 4)
SE = [r for r in ser if r['early']]
out = dict(b_score=b0, maps_all=boot(te, fe, fs), maps_early=boot([r for r in te if r['early']], fe, fs),
           after_g1_all=dict(n=len(ser), acc_ens=acc(ser, 'pe'), acc_stack=acc(ser, 'ps'), **{'d_ll': boot(ser, lambda r: r['pe'], lambda r: r['ps'])}),
           after_g1_early=dict(n=len(SE), acc_ens=acc(SE, 'pe'), acc_stack=acc(SE, 'ps'), **{'d_ll': boot(SE, lambda r: r['pe'], lambda r: r['ps'])}))
(HERE / 'out_live_stack.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
