"""Round 159 (Frenx-approved): pretrain a small draft model on every drafted map we have (core MPL/international layer +
extra events + third 'more' layer incl. lower tiers; deduplicated), then fine-tune on core maps, and test it inside the
adopted live map model, rolling 2023-26.
Model (numpy, no deep-learning library): P(team A wins) = sigmoid( sum_{h in A} b_h - sum_{h in B} b_h
  + (1/25) sum_{a in A, c in B} (u_a . w_c - u_c . w_a) ), d = 8 latent dims (antisymmetric counter term), L2 penalty.
Time handling: refit at the start of every quarter 2023Q1-2026Q4 on maps strictly before the cutoff, with sample
weights halving every 180 days back from the cutoff (the meta drifts). Pretrain = all layers (6 epochs Adam);
fine-tune = 3 more epochs on core-layer maps only at a lower learning rate. Variants scored as the draft term of the
live map model (pre-series map logit, score, side, [draft], stomp): (a) current form+counter (adopted), (b) NN
fine-tuned replaces form+counter, (c) NN trained on core only (no pretraining) replaces them, (d) current + NN.
Series bootstrap. Internationals are in the core layer and scored only through the domestic rolling rows here."""
import collections, datetime, io, contextlib, json, math, random, runpy
from pathlib import Path
import numpy as np
from common import HERE
from draft_features import load_maps
from hero_alias import canon_maps
from live_calibration import fit
V = HERE.parents[1]
src = (HERE / 'side_meta.py').read_text().replace("cc=cc, sd=sd, co=co))", "cc=cc, sd=sd, co=co, k=k))").replace("(HERE / 'out_side_meta.json').write_text", "(lambda *a: None)")
with contextlib.redirect_stdout(io.StringIO()):
    g = {'__file__': str(HERE / 'side_meta.py'), '__name__': 'sm'}; exec(compile(src, 'side_meta_patched', 'exec'), g)
X, I = g['X'], g['I']
core = canon_maps(load_maps())
extra = canon_maps(load_maps(V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'))
more = canon_maps(load_maps(V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'))
seen = set(); ALL = []
for layer, ms in (('core', core), ('extra', extra), ('more', more)):
    for m in ms:
        key = (m['day'], tuple(sorted(m['a'])), tuple(sorted(m['b'])), m['y'])
        key2 = (m['day'], tuple(sorted(m['b'])), tuple(sorted(m['a'])), 1 - m['y'])
        if key in seen or key2 in seen: continue
        seen.add(key); ALL.append(dict(m, layer=layer))
ALL.sort(key=lambda m: m['day'])
heroes = sorted({h for m in ALL for h in m['a'] + m['b']}); H = {h: i for i, h in enumerate(heroes)}; nH = len(heroes)
A = np.array([[H[h] for h in m['a']] for m in ALL]); B = np.array([[H[h] for h in m['b']] for m in ALL])
Y = np.array([m['y'] for m in ALL], float); DAY = np.array([m['day'] for m in ALL]); CORE = np.array([m['layer'] == 'core' for m in ALL])
d = 8; L2 = 1e-3
def logits(P, a, b):
    bb, u, w = P
    s = bb[a].sum(1) - bb[b].sum(1)
    Ua, Wa, Ub, Wb = u[a].sum(1), w[a].sum(1), u[b].sum(1), w[b].sum(1)
    return s + ((Ua * Wb).sum(1) - (Ub * Wa).sum(1)) / 25
def train(P, idx, wts, epochs, lr, rng):
    bb, u, w = P; m = [np.zeros_like(x) for x in P]; v = [np.zeros_like(x) for x in P]; t = 0
    for _ in range(epochs):
        rng.shuffle(idx)
        for s0 in range(0, len(idx), 256):
            j = idx[s0:s0 + 256]; a, b = A[j], B[j]; z = logits(P, a, b); p = 1 / (1 + np.exp(-z)); gz = (p - Y[j]) * wts[j]
            Ua, Wa, Ub, Wb = u[a].sum(1), w[a].sum(1), u[b].sum(1), w[b].sum(1)
            gb = np.zeros(nH); gu = np.zeros((nH, d)); gw = np.zeros((nH, d))
            np.add.at(gb, a, gz[:, None]); np.add.at(gb, b, -gz[:, None])
            np.add.at(gu, a, (gz[:, None] * Wb / 25)[:, None, :].repeat(5, 1)); np.add.at(gw, b, (gz[:, None] * Ua / 25)[:, None, :].repeat(5, 1))
            np.add.at(gu, b, (-gz[:, None] * Wa / 25)[:, None, :].repeat(5, 1)); np.add.at(gw, a, (-gz[:, None] * Ub / 25)[:, None, :].repeat(5, 1))
            n = max(wts[j].sum(), 1e-9); grads = [gb / n + L2 * bb, gu / n + L2 * u, gw / n + L2 * w]; t += 1
            for k2, (x, gr) in enumerate(zip(P, grads)):
                m[k2] = .9 * m[k2] + .1 * gr; v[k2] = .999 * v[k2] + .001 * gr * gr
                x -= lr * (m[k2] / (1 - .9 ** t)) / (np.sqrt(v[k2] / (1 - .999 ** t)) + 1e-8)
    return P
def quarter_start(y, q): return datetime.date(y, 3 * q - 2, 1).toordinal()
cuts = [quarter_start(y, q) for y in range(2022, 2027) for q in (1, 2, 3, 4)] + [datetime.date(2027, 1, 1).toordinal()]
FT, CO = {}, {}
rng = np.random.default_rng(159)
for c0, c1 in zip(cuts, cuts[1:]):
    tr = np.where(DAY < c0)[0]; wts = 0.5 ** ((c0 - DAY) / 180.)
    init = lambda: [np.zeros(nH), rng.normal(0, .05, (nH, d)), rng.normal(0, .05, (nH, d))]
    P = train(init(), tr.copy(), wts, 6, 3e-3, rng); P = train(P, tr[CORE[tr]].copy(), wts, 3, 1e-3, rng)
    Q = train(init(), tr[CORE[tr]].copy(), wts, 9, 3e-3, rng)
    te = [m for m in core if c0 <= m['day'] < c1]
    if te:
        a = np.array([[H[h] for h in m['a']] for m in te]); b = np.array([[H[h] for h in m['b']] for m in te])
        for m, z1, z2 in zip(te, logits(P, a, b), logits(Q, a, b)): FT[(m['sid'], m['g'])] = float(z1); CO[(m['sid'], m['g'])] = float(z2)
VARS = ['current', 'nn_finetuned', 'nn_core_only', 'current_plus_nn']
def Z(x, var):
    z = x['z']; k = x['k']
    if var == 'current': return z
    if var == 'nn_finetuned': return z[:3] + [FT.get(k, 0.)] + z[5:]
    if var == 'nn_core_only': return z[:3] + [CO.get(k, 0.)] + z[5:]
    return z + [FT.get(k, 0.)]
R = [x for x in X if x['k'] in FT]
def roll(var):
    P = []
    for yr in range(2023, 2027):
        tr = [x for x in R if x['year'] < yr]; b = fit(np.array([Z(x, var) for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x, 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(Z(x, var)))))) for x in R if x['year'] == yr]
    return P
nll = lambda y, p: -math.log(p if y else 1 - p)
def cmp(Aa, Bb):
    by = collections.defaultdict(list); yrs = collections.defaultdict(list)
    for (x, pa), (_, pb) in zip(Aa, Bb): v = nll(x['y'], pb) - nll(x['y'], pa); by[x['sid']].append(v); yrs[x['year']].append(v)
    ids = list(by); rr = random.Random(159); n = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rr.choice(ids) for _ in ids] for _ in range(2000)))
    return dict(n=n, dLL=round(sum(map(sum, by.values())) / n, 5), ci=[round(bs[50], 5), round(bs[1949], 5)], by_year={k: round(sum(v) / len(v), 4) for k, v in sorted(yrs.items())},
                acc=[round(100 * np.mean([(p > .5) == x['y'] for x, p in Aa]), 2), round(100 * np.mean([(p > .5) == x['y'] for x, p in Bb]), 2)])
out = dict(maps_all_layers_dedup=len(ALL), by_layer=dict(collections.Counter(m['layer'] for m in ALL)), heroes=nH, latent_dims=d, rows_2022_26=len(R))
base = roll('current'); rows_used = len(base)
out['n_rows_2023_26'] = rows_used
out['nn_draft_only_acc_2023_26'] = round(100 * np.mean([(FT[x['k']] > 0) == x['y'] for x in R if x['year'] >= 2023]), 2)
out['current_draft_only_acc_2023_26'] = round(100 * np.mean([((x['z'][3] * 0.35 + x['z'][4] * 2.4) > 0) == x['y'] for x in R if x['year'] >= 2023]), 2)
for v in VARS[1:]: out[v] = cmp(base, roll(v))
(HERE / 'out_nn_pretrain.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
