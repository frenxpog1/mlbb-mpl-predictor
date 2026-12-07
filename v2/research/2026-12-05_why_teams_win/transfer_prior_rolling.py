"""Round 88: verify round 87's transfer fill in the official setup. Per-league Elo engines (SET) with and without the
TP fill; check base Elo reproduces out_rolling_predictions 'elo'; ensemble = logit-mean of Elo and eb_kalman (EB-Kalman
unchanged, so conservative). All rolling rows 2019-26, tournament bootstrap, by year and league; plus a match audit of
filled teams (which players were added and the transfer row that moved them)."""
import collections, csv, itertools, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues')); sys.path.insert(0, str(H))
import backtest as bt  # noqa: E402
from transfer_prior import TP, load_moves, pkey  # noqa: E402
SET = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9), 'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}
lg = lambda p: math.log(p / (1 - p)); sg = lambda z: 1 / (1 + math.exp(-z))
class TPA(TP):
    def team(self, e, i):
        t = e['teams'][i]; new = t not in self.base; v = super().team(e, i)
        if new and t in self.filled:
            card = set(e['players'][i]); self.audit.append(dict(team=t, day=e['day'], card_rated=[p for p in card if p in self.carry],
                added=[p for p in self.carry if p not in card and (m := self.mv.get(pkey(p))) and any(d < e['day'] for d, _ in m) and
                       [x for x in m if x[0] < e['day']][-1][1] == ''.join(ch for ch in t.split('|', 1)[1].casefold() if ch.isalnum())]))
        return v
def preds(ev, mk):
    eng = {l: mk(l) for l in SET}; out = {}
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['league'] in eng and e['kind'] == 'domestic' and e['s1'] != e['s2']:
                out[e['sid']] = bt.series_p(eng[e['league']].predict(e), max(e['bo'], 1))
        for e in g:
            for x in eng.values(): x.update(e)
    return out, eng
def main():
    mv = load_moves(); ev = bt.load()
    base, _ = preds(ev, lambda l: bt.Engine(scope='league', league=l, **SET[l]))
    def mk(l):
        x = TPA(mv, scope='league', league=l, **SET[l]); x.audit = []; return x
    new, engs = preds(ev, mk)
    R = list(csv.DictReader(open(H / 'out_rolling_predictions.csv', encoding='utf-8')))
    R = [r for r in R if r['sid'] in base]
    repro = max(abs(base[r['sid']] - float(r['elo'])) for r in R)
    L = lambda p, y: -math.log(min(max(p if y else 1 - p, 1e-9), 1))
    rows = []
    for r in R:
        y = int(r['y']); eb = min(max(float(r['eb_kalman']), 1e-6), 1 - 1e-6)
        pb = min(max(base[r['sid']], 1e-6), 1 - 1e-6); pn = min(max(new[r['sid']], 1e-6), 1 - 1e-6)
        eb_ = sg((lg(pb) + lg(eb)) / 2); en_ = sg((lg(pn) + lg(eb)) / 2)
        rows.append(dict(t=r['tournament'], year=r['year'], league=r['league'], d_elo=L(pn, y) - L(pb, y), d_ens=L(en_, y) - L(eb_, y),
                         changed=abs(pn - pb) > 1e-9, acc_b=int((eb_ > .5) == y), acc_n=int((en_ > .5) == y), ens_csv=float(r['ensemble']), ens_b=eb_))
    by = collections.defaultdict(list)
    for i, r in enumerate(rows): by[r['t']].append(i)
    T = sorted(by); rnd = random.Random(88); boots = [[j for t in (rnd.choice(T) for _ in T) for j in by[t]] for _ in range(2000)]
    def stat(k, idx=None):
        idx = idx if idx is not None else range(len(rows)); v = [rows[i][k] for i in idx]; m = sum(v) / len(v)
        bs = sorted(sum(rows[j][k] for j in ii) / len(ii) for ii in boots); return dict(n=len(v), d=round(m, 5), ci=[round(bs[50], 5), round(bs[1949], 5)])
    audit = [a for x in engs.values() for a in x.audit]
    out = dict(elo_reproduction_max_abs=round(repro, 6), ens_reproduction_max_abs=round(max(abs(r['ens_csv'] - r['ens_b']) for r in rows), 5),
               n=len(rows), changed_rows=sum(r['changed'] for r in rows), filled_teams=len(audit),
               elo=stat('d_elo'), ensemble=stat('d_ens'),
               acc_ens=[round(sum(r['acc_b'] for r in rows) / len(rows), 4), round(sum(r['acc_n'] for r in rows) / len(rows), 4)],
               by_year={y: round(sum(r['d_ens'] for r in rows if r['year'] == y) / sum(r['year'] == y for r in rows), 5) for y in sorted({r['year'] for r in rows})},
               by_league={l: round(sum(r['d_ens'] for r in rows if r['league'] == l) / sum(r['league'] == l for r in rows), 5) for l in SET},
               audit=audit[:25])
    (H / 'out_transfer_prior_rolling.json').write_text(json.dumps(out, indent=1, default=list)); print(json.dumps({k: v for k, v in out.items() if k != 'audit'}, indent=1))
    for a in audit[:25]: print(a['day'], a['team'], 'card', len(a['card_rated']), 'added', a['added'])
if __name__ == '__main__': main()
