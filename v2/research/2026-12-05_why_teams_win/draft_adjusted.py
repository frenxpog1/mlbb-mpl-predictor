"""Round 19: draft-adjusted rating updates for PRE-series prediction (2026-12-05).
Draft edge is real per map (round 11) but not a team trait (round 15), so part of every map result is draft luck.
Variant Elo (own-league, same engine as rolling_eval): after each map the rating moves by
    k * (y - [ (1 - a) * p_plain + a * p_draft ])
where p_draft adds the draft's logit shift (w_form * form + w_counter * counter, strict walk-forward) to p_plain.
a = 0 is plain Elo; a = 1 credits only the part of the result the draft did not explain.
Weights: 'clean' = form only (0.21, fitted on maps before 2023; the pre-2023 counter weight was negative);
'live' = picks/draft_model.json (form 0.16, counter 1.30; fitted on all years, a small leak in two weights).
Rolling origin as round 3: per league and test year, k/regress/a chosen on the two previous years; 2019-26 test.
Pre-series predictions never use the coming series' drafts. Tournament bootstrap vs plain Elo and vs the ensemble.
"""
import collections, csv, json, math, random
from common import HERE, LEAGUES, events, ll
import backtest as bt
from draft_features import load_maps, walk

YEARS = [str(y) for y in range(2019, 2027)]
sg = lambda x: 1 / (1 + math.exp(-x)); lg = lambda p: math.log(p / (1 - p))


class DraftElo(bt.Engine):
    def __init__(self, shift, a=0., **kw):
        super().__init__(scope='league', **kw); self.shift, self.a = shift, a

    def update(self, e):
        if not self.uses(e): return
        a_, b_ = e['teams']
        for i, w in enumerate(e['maps']):
            p = bt.expect(self.team(e, 0), self.team(e, 1))
            s = self.shift.get((e['sid'], i + 1))
            if s is not None and self.a:
                p = (1 - self.a) * p + self.a * sg(lg(min(max(p, 1e-6), 1 - 1e-6)) + s)
            res = (w == 1) - p
            self.base[a_] += self.k * res; self.base[b_] -= self.k * res
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])


def main():
    ev = events(); feat, _ = walk(load_maps())
    cf = json.loads((HERE.parents[1] / 'picks/draft_model.json').read_text())['coefs']
    shifts = {'clean': {k: 0.211 * f[0] for k, f in feat.items()}, 'live': {k: cf[4] * f[0] + cf[5] * f[1] for k, f in feat.items()}}
    cover = sum((e['sid'], 1) in feat for e in ev if e['league'] in LEAGUES) / sum(e['league'] in LEAGUES for e in ev)
    grid = [dict(k=k, regress=g, a=a) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9) for a in (0., .5, 1.)]
    tour = {e['sid']: e['tournament'] for e in ev}
    ens = {r['sid']: float(r['ensemble']) for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv'))}
    out = dict(draft_coverage_of_series=round(cover, 3), variants={})
    for name, shift in shifts.items():
        rows = {}
        for lgname in LEAGUES:
            want = lambda e, L=lgname: e['league'] == L
            runs = [{r['sid']: r for r in bt.run(ev, DraftElo(shift, a=c['a'], k=c['k'], regress=c['regress'], league=lgname), want)} for c in grid]
            for year in YEARS:
                tune = [str(int(year) - 2), str(int(year) - 1)]
                def score(rs, allowed):
                    t = [r for r in rs.values() if r['day'][:4] in tune]
                    return sum(ll(r['p'], r['y']) for r in t) / len(t) if t else None
                sc = [(score(rs, None), i) for i, rs in enumerate(runs)]
                sc = [x for x in sc if x[0] is not None]
                if not sc: continue
                best = min(sc)[1]; plain = min(x for x in sc if grid[x[1]]['a'] == 0)[1]
                for sid, r in runs[best].items():
                    if r['day'][:4] == year and sid in ens:
                        rows[sid] = dict(t=tour[sid], y=r['y'], adj=r['p'], plain=runs[plain][sid]['p'], ens=ens[sid], a=grid[best]['a'])
        R = list(rows.values())
        def cmp(key_a, key_b):
            by = collections.defaultdict(list)
            for r in R: by[r['t']].append(ll(r[key_b], r['y']) - ll(r[key_a], r['y']))
            rng = random.Random(19); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            d = sum(sum(v) for v in by.values()) / len(R)
            p = 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / len(bs)
            return dict(d_ll=round(d, 4), ci95=[round(bs[50], 4), round(bs[1950], 4)], p_boot=round(p, 3))
        acc = lambda k: round(sum((r[k] > .5) == r['y'] for r in R) / len(R), 4)
        lls = lambda k: round(sum(ll(r[k], r['y']) for r in R) / len(R), 4)
        ensadj = [sg((lg(r['ens']) + lg(r['adj'])) / 2) for r in R]
        for r, q in zip(R, ensadj): r['ens_adj'] = q
        out['variants'][name] = dict(n=len(R), a_chosen=dict(collections.Counter(r['a'] for r in R)),
                                     plain_elo=dict(acc=acc('plain'), ll=lls('plain')), draft_adjusted_elo=dict(acc=acc('adj'), ll=lls('adj')),
                                     ensemble=dict(acc=acc('ens'), ll=lls('ens')), ensemble_plus_adjusted=dict(acc=acc('ens_adj'), ll=lls('ens_adj')),
                                     adjusted_vs_plain=cmp('plain', 'adj'), ens_plus_adjusted_vs_ensemble=cmp('ens', 'ens_adj'))
    (HERE / 'out_draft_adjusted.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
