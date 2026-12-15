"""Round 487, priority 3 step A (spec: notes/PREREG_NEW_PRIORITIES_R481.md, "Priority 3").
Self-supervised masked-hero prediction on unordered drafts. The map result is never used.
Models: M0 decayed frequency, M1 PMI co-occurrence (team + opponent), M2 small embedding model (numpy, Adam).
Quarterly refit 2023Q1-2026Q4 on maps strictly before the cut-off (180-day half-life); test = core-layer maps.
Writes out_p3_masked_hero.json next to --out (default research_state/p3_draft/)."""
import argparse, collections, csv, datetime, json, math, os, random, sys
from pathlib import Path
import numpy as np

V = Path(__file__).resolve().parents[1]
R = V / 'research/2026-12-05_why_teams_win'
HALF = 180.0; SHRINK = 5.0; D = 16; L2 = 1e-4; EPOCHS = 4; LR = 3e-3; SEED = 487


def load_all():
    sys.path.insert(0, str(R))
    from draft_features import load_maps, SNAP
    from hero_alias import canon_maps
    core = canon_maps(load_maps())
    extra = canon_maps(load_maps(V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'))
    more = canon_maps(load_maps(V / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'))
    with open(SNAP / 'series.csv', newline='', encoding='utf-8') as f:
        meta = {r['series_id']: (r['tournament'], r['league']) for r in csv.DictReader(f)}
    return dedup([('core', core), ('extra', extra), ('more', more)]), meta


def dedup(layers):
    """Same rule as round 159: (day, sorted a, sorted b, y) in either orientation; first layer wins."""
    seen = set(); out = []
    for layer, ms in layers:
        for m in ms:
            k1 = (m['day'], tuple(sorted(m['a'])), tuple(sorted(m['b'])), m['y'])
            k2 = (m['day'], tuple(sorted(m['b'])), tuple(sorted(m['a'])), 1 - m['y'])
            if k1 in seen or k2 in seen: continue
            seen.add(k1); out.append(dict(m, layer=layer))
    out.sort(key=lambda m: m['day'])
    return out


def clean(maps):
    """Drop maps whose 10 heroes are not all distinct (a hero cannot be drafted twice: data error). Returns (kept, dropped)."""
    keep = [m for m in maps if len(set(m['a'] + m['b'])) == 10]
    return keep, len(maps) - len(keep)


def queries(m):
    """Ten masked queries per map: (target, 4 teammates, 5 opponents)."""
    q = []
    for own, opp in ((m['a'], m['b']), (m['b'], m['a'])):
        for i, h in enumerate(own):
            q.append((h, own[:i] + own[i + 1:], list(opp)))
    return q


def train_rows(maps, cut):
    """Training maps strictly before the cut-off day, with decay weights. Never returns a map on/after cut."""
    tr = [m for m in maps if m['day'] < cut]
    return tr, np.array([0.5 ** ((cut - m['day']) / HALF) for m in tr])


class Counts:
    def __init__(self, tr, w):
        self.f = collections.Counter(); self.team = collections.Counter(); self.opp = collections.Counter()
        self.tot = 0.0
        for m, wt in zip(tr, w):
            for h, mates, opps in queries(m):
                self.f[h] += wt; self.tot += wt
                for t in mates: self.team[(h, t)] += wt
                for o in opps: self.opp[(h, o)] += wt
        self.heroes = sorted(self.f)
        self.team_tot = sum(self.team.values()) or 1.0; self.opp_tot = sum(self.opp.values()) or 1.0

    def freq_logp(self, cands):
        s = np.array([self.f[h] + 1.0 for h in cands]); return np.log(s / s.sum())

    def pmi(self, tab, tot, h, c):
        ph = self.f[h] / self.tot; pc = self.f[c] / self.tot
        exp = ph * pc * tot
        return math.log((tab[(h, c)] + SHRINK) / (exp + SHRINK))      # 5 pseudo-pairs toward independence

    def pmi_logp(self, cands, mates, opps):
        s = self.freq_logp(cands)
        s = s + np.array([sum(self.pmi(self.team, self.team_tot, h, t) for t in mates) +
                          sum(self.pmi(self.opp, self.opp_tot, h, o) for o in opps) for h in cands])
        return s - np.logaddexp.reduce(s)


class Embed:
    def __init__(self, heroes, rng):
        self.H = {h: i for i, h in enumerate(heroes)}; n = len(heroes)
        self.P = [np.zeros(n), rng.normal(0, .05, (n, D)), rng.normal(0, .05, (n, D)), rng.normal(0, .05, (n, D))]

    def ctx(self, mates, opps):
        _, _, T, O = self.P
        return T[[self.H[t] for t in mates]].mean(0) + O[[self.H[o] for o in opps]].mean(0)

    def fit(self, tr, w, rng):
        Q = [(self.H[h], [self.H[t] for t in mt], [self.H[o] for o in op], wt) for m, wt in zip(tr, w) for h, mt, op in queries(m)]
        if not Q: return self
        tg = np.array([q[0] for q in Q]); TM = np.array([q[1] for q in Q]); OP = np.array([q[2] for q in Q]); W = np.array([q[3] for q in Q])
        W = W / W.mean()
        mom = [np.zeros_like(p) for p in self.P]; var = [np.zeros_like(p) for p in self.P]; step = 0
        bs = 512
        for _ in range(EPOCHS):
            order = rng.permutation(len(Q))
            for s in range(0, len(order), bs):
                ix = order[s:s + bs]; b, E, T, O = self.P
                c = T[TM[ix]].mean(1) + O[OP[ix]].mean(1)              # (n, D)
                z = b[None, :] + c @ E.T                                  # (n, H)
                mask = np.zeros_like(z, bool)
                np.put_along_axis(mask, TM[ix], True, 1); np.put_along_axis(mask, OP[ix], True, 1)
                z[mask] = -1e9
                p = np.exp(z - z.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
                g = p; g[np.arange(len(ix)), tg[ix]] -= 1; g *= W[ix][:, None] / len(ix)
                gb = g.sum(0); gE = g.T @ c; gc = g @ E
                gT = np.zeros_like(T); gO = np.zeros_like(O)
                np.add.at(gT, TM[ix], np.repeat(gc[:, None, :] / 4, 4, 1)); np.add.at(gO, OP[ix], np.repeat(gc[:, None, :] / 5, 5, 1))
                grads = [gb, gE + L2 * E, gT + L2 * T, gO + L2 * O]; step += 1
                for k, gr in enumerate(grads):
                    mom[k] = .9 * mom[k] + .1 * gr; var[k] = .999 * var[k] + .001 * gr * gr
                    self.P[k] -= LR * (mom[k] / (1 - .9 ** step)) / (np.sqrt(var[k] / (1 - .999 ** step)) + 1e-8)
        return self

    def logp(self, cands, mates, opps):
        b, E, _, _ = self.P; c = self.ctx(mates, opps)
        s = np.array([b[self.H[h]] + E[self.H[h]] @ c for h in cands]); return s - np.logaddexp.reduce(s)


def score_quarter(models, counts, te):
    """Per masked query: (map, target, {model: (nll, rank)}). Unseen target -> uniform over n+1 for every model."""
    out = []
    known = set(counts.heroes)
    for m in te:
        for h, mates, opps in queries(m):
            if not set(mates + opps) <= known:
                continue                                                  # context hero unseen: skip row for all models
            cands = [x for x in counts.heroes if x not in mates and x not in opps]
            res = {}
            for name, fn in models.items():
                if h not in known:
                    res[name] = (math.log(len(cands) + 1), len(cands) + 1)
                    continue
                lp = fn(cands, mates, opps); i = cands.index(h)
                res[name] = (-float(lp[i]), int((lp > lp[i]).sum()) + 1)
            out.append((m, h, res))
    return out


def quarter_cuts():
    qs = [datetime.date(y, 3 * q - 2, 1).toordinal() for y in range(2023, 2027) for q in (1, 2, 3, 4)]
    return list(zip(qs, qs[1:] + [datetime.date(2027, 1, 1).toordinal()]))


def boot(rows, a, b, key, n=2000, seed=SEED):
    by = collections.defaultdict(list)
    for r in rows: by[key(r)].append(r[2][b][0] - r[2][a][0])
    ids = list(by); rr = random.Random(seed); tot = sum(map(len, by.values()))
    bs = sorted(sum(sum(by[i]) for i in c) / sum(len(by[i]) for i in c) for c in ([rr.choice(ids) for _ in ids] for _ in range(n)))
    return dict(d=round(sum(map(sum, by.values())) / tot, 4), ci=[round(bs[int(.025 * n)], 4), round(bs[int(.975 * n) - 1], 4)], clusters=len(ids))


def summ(rows, names):
    return {k: dict(ll=round(float(np.mean([r[2][k][0] for r in rows])), 4), top1=round(100 * np.mean([r[2][k][1] == 1 for r in rows]), 2),
                    top5=round(100 * np.mean([r[2][k][1] <= 5 for r in rows]), 2)) for k in names} | {'n': len(rows)}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=os.environ.get('MLBB_P3_OUT', '/mnt/project-files/research_state/p3_draft'))
    ap.add_argument('--quarters', type=int, default=16)
    args = ap.parse_args(argv)
    maps, meta = load_all(); maps, dropped = clean(maps); rng = np.random.default_rng(SEED)
    rows = []
    for c0, c1 in quarter_cuts()[:args.quarters]:
        tr, w = train_rows(maps, c0)
        te = [m for m in maps if m['layer'] == 'core' and c0 <= m['day'] < c1]
        if not te: continue
        cnt = Counts(tr, w); emb = Embed(cnt.heroes, rng).fit(tr, w, rng)
        models = {'M0_freq': lambda c, t, o: cnt.freq_logp(c), 'M1_pmi': cnt.pmi_logp, 'M2_embed': emb.logp}
        q = score_quarter(models, cnt, te); rows += q
        print(datetime.date.fromordinal(c0), len(tr), len(te), summ(q, models)['M2_embed'], flush=True)
    names = ['M0_freq', 'M1_pmi', 'M2_embed']
    tour = lambda r: meta.get(r[0]['sid'], ('?', '?'))[0]
    lg = lambda r: meta.get(r[0]['sid'], ('?', '?'))[1]
    out = dict(round=487, spec='PREREG_NEW_PRIORITIES_R481.md Priority 3 step A', maps_all_layers=len(maps), dropped_duplicate_hero_maps=dropped,
               all=summ(rows, names), m2_vs_m1=boot(rows, 'M1_pmi', 'M2_embed', tour), m2_vs_m0=boot(rows, 'M0_freq', 'M2_embed', tour),
               m1_vs_m0=boot(rows, 'M0_freq', 'M1_pmi', tour))
    out['by_league'] = {L: summ([r for r in rows if lg(r) == L], names) for L in sorted({lg(r) for r in rows})}
    ph = [r for r in rows if lg(r) == 'MPL PH']
    out['ph_m2_vs_m1'] = boot(ph, 'M1_pmi', 'M2_embed', tour) if ph else None
    out['by_year'] = {y: summ([r for r in rows if datetime.date.fromordinal(r[0]['day']).year == y], names) for y in range(2023, 2027)}
    a = out['m2_vs_m1']; passed = out['all']['M2_embed']['ll'] < min(out['all']['M0_freq']['ll'], out['all']['M1_pmi']['ll']) and a['ci'][1] < 0
    out['gate'] = 'PASS: step B runs' if passed else 'FAIL: priority 3 closes for unordered drafts'
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / 'out_p3_masked_hero.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
    return out


if __name__ == '__main__':
    main()
