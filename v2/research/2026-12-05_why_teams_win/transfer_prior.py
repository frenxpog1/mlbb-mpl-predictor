"""Round 87: fill season-start priors from dated transfers. The engine's prior for a new team key is the mean carried
rating of its roster-card players (needs >= 3 with a carry, else 0). For teams that fall short, add players whose latest
dated transfer before the team's first match moved them TO that team name (transfers.csv, 8,950 moves), and use their
carries. Pooled engine k32 r0.9 off16 (domestic series too). Score: first 5 series of the affected team keys
(domestic, 2019-26), LL vs default, team bootstrap."""
import bisect, collections, csv, itertools, json, math, random, sys
from pathlib import Path
V = Path(__file__).resolve().parents[2]; H = Path(__file__).parent
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
TR = V / 'data/multi_league/mac_update_2026-12-06/transfers/transfers.csv'
def norm(s): return ''.join(ch for ch in s.casefold() if ch.isalnum())
def pkey(p):
    p = p.split(':', 1)[1] if p.startswith('page:') else p
    return p.split(' (')[0].strip().casefold()
def load_moves():
    mv = collections.defaultdict(list)  # player -> [(date, to_team_norm)]
    for r in csv.DictReader(open(TR, encoding='utf-8')):
        if not r['date']: continue
        for p in {r['players'].strip(), r['player_links'].strip()}:
            if p: mv[pkey(p)].append((r['date'], norm(r['to_team'] or '')))
    for v in mv.values(): v.sort()
    return mv
class TP(bt.Engine):
    def __init__(self, mv, **kw): super().__init__(**kw); self.mv = mv; self.filled = {}; self.pnorm = {}
    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h = e['homes'][i]; card = list(e['players'][i])
            have = [p for p in card if p in self.carry]
            if len(have) < 3:
                name = norm(t.split('|', 1)[1]); day = e['day']; extra = []
                for p in self.carry:
                    if p in card: continue
                    m = self.mv.get(pkey(p))
                    if not m: continue
                    k = bisect.bisect_left(m, (day,)) - 1
                    if k >= 0 and m[k][1] == name and m[k][1]: extra.append(p)
                if len(have) + len(extra) >= 3:
                    vals = [self.carry[p][0] + self.off[self.carry[p][1]] - self.off[h] for p in have + extra]
                    self.base[t], self.home[t] = self.regress * sum(vals) / len(vals), h; self.filled[t] = (len(have), len(extra))
                    return self.base[t] + self.off[h]
        return super().team(e, i)
def run(ev, eng):
    out = {}; cnt = collections.Counter()
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['kind'] != 'international' and e['maps'] and e['s1'] != e['s2']:
                p = min(max(bt.series_p(eng.predict(e), max(e['bo'], 1)), 1e-6), 1 - 1e-6); y = int(e['s1'] > e['s2'])
                for t in e['teams']:
                    cnt[t] += 1
                    if cnt[t] <= 5: out[(e['sid'], t)] = (-math.log(p if y else 1 - p), int((p > .5) == y), e['day'][:4])
        for e in g: eng.update(e)
    return out
def main():
    mv = load_moves(); ev = bt.load(); kw = dict(scope='pooled', k=32, regress=0.9, k_off=16)
    eng = TP(mv, **kw); new = run(ev, eng); base = run(ev, bt.Engine(**kw))
    # sample player key format check
    sample = list(eng.carry)[:3]
    keys = [k for k in new if k[1] in eng.filled]
    d = [new[k][0] - base[k][0] for k in keys]; teams = sorted({k[1] for k in keys}); idx = collections.defaultdict(list)
    for i, k in enumerate(keys): idx[k[1]].append(i)
    rnd = random.Random(1); bs = sorted(sum(d[j] for j in ii) / len(ii) for ii in ([j for t in (rnd.choice(teams) for _ in teams) for j in idx[t]] for _ in range(2000))) if d else [0] * 2000
    out = dict(player_key_sample=sample, filled_teams=len(eng.filled), filled_examples=list(eng.filled.items())[:8], n_series_team=len(keys),
               base_ll=round(sum(base[k][0] for k in keys) / max(len(keys), 1), 4), new_ll=round(sum(new[k][0] for k in keys) / max(len(keys), 1), 4),
               base_acc=round(sum(base[k][1] for k in keys) / max(len(keys), 1), 4), new_acc=round(sum(new[k][1] for k in keys) / max(len(keys), 1), 4),
               dLL=round(sum(d) / max(len(d), 1), 5), ci=[round(bs[50], 5), round(bs[1949], 5)],
               dLL_2022_26=round(sum(x for x, k in zip(d, keys) if k and new[k][2] >= '2022') / max(1, sum(new[k][2] >= '2022' for k in keys)), 5))
    (H / 'out_transfer_prior.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
if __name__ == '__main__': main()
