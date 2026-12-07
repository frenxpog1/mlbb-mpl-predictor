"""Round 65: (1) stage-specific series logit scale (group/Swiss/wildcard vs knockout), tuned pre-2022, tested 2022-26;
(2) debutants: a team is a debutant if fewer than 3 of its listed players have any prior international series.
Calibration by debutant involvement and a shrink c_deb only for series involving a debutant."""
import collections, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
def main():
    ev = bt.load(); eng = bt.Engine(scope='pooled', k=32, regress=0.9, k_off=16); S = []; vet = set()
    for e in ev:
        if e['kind'] == 'international' and e['maps'] and e['s1'] != e['s2']:
            deb = [sum(p in vet for p in e['players'][i]) < 3 for i in (0, 1)]
            S.append(dict(year=e['day'][:4], t=e['tournament'], bo=max(e['bo'], 1), ko=any(k in e['sid'] for k in KO),
                          pm=eng.predict(e), y=int(e['s1'] > e['s2']), deb=any(deb), known=all(len(e['players'][i]) >= 3 for i in (0, 1))))
        if e['kind'] == 'international':
            for ps in e['players']: vet.update(ps)
        eng.update(e)
    sp = lambda r, c: min(max(bt.series_p(1 / (1 + math.exp(-c * math.log(r['pm'] / (1 - r['pm'])))), r['bo']), 1e-6), 1 - 1e-6)
    nll = lambda r, c: -(r['y'] * math.log(sp(r, c)) + (1 - r['y']) * math.log(1 - sp(r, c)))
    C = [x / 20 for x in range(12, 25)]
    tune = [r for r in S if r['year'] < '2022']; test = [r for r in S if r['year'] >= '2022']
    def fit(R): return min(C, key=lambda c: sum(nll(r, c) for r in R)) if R else 1.
    c1 = fit(tune); cg = fit([r for r in tune if not r['ko']]); ck = fit([r for r in tune if r['ko']])
    cd = fit([r for r in tune if r['deb']]); cn = fit([r for r in tune if not r['deb']])
    models = {'none': lambda r: 1., 'single': lambda r: c1, 'stage': lambda r: ck if r['ko'] else cg, 'debut': lambda r: cd if r['deb'] else cn,
              'debut_only': lambda r: cd if r['deb'] else 1.}
    def cmp(a, b='none'):
        by = collections.defaultdict(list)
        for r in test: by[r['t']].append(nll(r, models[a](r)) - nll(r, models[b](r)))
        T = sorted(by); obs = sum(sum(v) for v in by.values()) / len(test); rng = random.Random(9); bs = []
        for _ in range(2000):
            x = [v for t in (rng.choice(T) for _ in T) for v in by[t]]; bs.append(sum(x) / len(x))
        bs.sort(); return dict(d=round(obs, 4), ci=[round(bs[50], 4), round(bs[1949], 4)])
    def cal(R):
        f = [(max(sp(r, 1.), 1 - sp(r, 1.)), (sp(r, 1.) > .5) == r['y']) for r in R]
        return dict(n=len(f), fav_p=round(sum(a for a, _ in f) / len(f), 3), fav_win=round(sum(b for _, b in f) / len(f), 3)) if f else None
    out = dict(fitted=dict(single=c1, group=cg, ko=ck, debut=cd, non_debut=cn),
               n_tune_debut=sum(r['deb'] for r in tune), n_test_debut=sum(r['deb'] for r in test),
               calib_test=dict(debut=cal([r for r in test if r['deb']]), no_debut=cal([r for r in test if not r['deb']]),
                               group_debut=cal([r for r in test if r['deb'] and not r['ko']]), group_no_debut=cal([r for r in test if not r['deb'] and not r['ko']])),
               test_ll={k: round(sum(nll(r, f(r)) for r in test) / len(test), 4) for k, f in models.items()},
               stage_vs_none=cmp('stage'), stage_vs_single=cmp('stage', 'single'), debut_vs_none=cmp('debut'), debut_only_vs_none=cmp('debut_only'), single_vs_none=cmp('single'))
    (H / 'out_stage_debut.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
