"""M8 prospective scoreboard (round 71, 2026-12-06). Run after each M8 day once the Mac updater has the results.
For every played series of --tournament (default 'M8 World Championship') it scores, with no hindsight:
  pre   = frozen pre-event model (for M8: picks/m8_teams.csv ratings, as in the pick log; other events: the pooled
          international Elo frozen the day before the event, as m8_model/dryrun do)
  sd75  = the same averaged over per-team rating noise sd 75 (round 59 candidate)
  g1    = after game 1, maps independent at the frozen map chance (score-only live; draft-aware live odds come from
          picks/live_model.py during the match)
and flags openers (either team's first series of the event, round 66 hypothesis). Round 86 adds stage (group/Swiss vs
knockout; 2022-26 slopes 0.62 vs 0.98) and two in-event updating columns: p_roll = pooled Elo updated after each day
of the event (k32), p_ke = same with k 16 after a team's first series of the event plus sd75 noise (rounds 84-85
candidate). Writes
/mnt/project-files/frenx_vs_model/m8_scoreboard.csv (one row per series) and m8_scoreboard_daily.csv (running
accuracy / log loss per day), prints a summary, and runs score_picks.py on frenx_picks.csv if it has rows.
Usage (from v2/): python -I picks/m8_score.py [--tournament 'M7 World Championship'] [--out DIR]
"""
import argparse, collections, csv, itertools, json, math, subprocess, sys
from pathlib import Path
import numpy as np
V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'research/2026-12-05_all_leagues'))
import backtest as bt  # noqa: E402
X, W = np.polynomial.hermite_e.hermegauss(20); W = W / W.sum()
def sp(d, bo, sd=0.):
    if not sd: return bt.series_p(1 / (1 + 10 ** (-d / 400)), bo)
    return float(sum(w * bt.series_p(1 / (1 + 10 ** (-(d + sd * math.sqrt(2) * x) / 400)), bo) for x, w in zip(X, W)))
def after_g1(pm, bo, won):
    if bo < 2: return None
    need = bo // 2 + 1; a, b = (1, 0) if won else (0, 1)
    def f(a, b):
        if a == need: return 1.
        if b == need: return 0.
        return pm * f(a + 1, b) + (1 - pm) * f(a, b + 1)
    return f(a, b)
KO = ('KNOCKOUT', 'KNCKT', 'PLO')
import datetime as dt, re
_tok = lambda s: [w for w in re.split(r'[^a-z0-9]+', s.casefold()) if w]
def _contains(a, b):
    a, b = _tok(a), _tok(b)
    if not a or not b: return False
    if len(a) < len(b): a, b = b, a
    return any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))
class NL:
    """Round 93 data fix: an international team key with an empty roster card inherits the rating and home of the most
    recent team key (last 270 days) whose name contains it or vice versa (e.g. MSC 2024 'bren' = 'falcons ap.bren')."""
    def team(self, e, i):
        if not hasattr(self, 'lastseen'): self.lastseen = {}
        t = e['teams'][i]
        if t not in self.base and e['kind'] == 'international' and not [p for p in e['players'][i] if p]:
            n = t.split('|', 1)[1]; d0 = dt.date.fromisoformat(e['day']); best = None
            for k, day in self.lastseen.items():
                if k.split('|', 1)[0] == t.split('|', 1)[0] or (d0 - dt.date.fromisoformat(day)).days > 270: continue
                if _contains(k.split('|', 1)[1], n) and (best is None or day > best[1]): best = (k, day)
            if best: self.base[t], self.home[t] = self.base[best[0]], self.home[best[0]]
        return super().team(e, i)
    def update(self, e):
        super().update(e)
        if not hasattr(self, 'lastseen'): self.lastseen = {}
        for t in e['teams']: self.lastseen[t] = e['day']
class Elo(NL, bt.Engine): pass
_norm = lambda s: ''.join(ch for ch in (s or '').casefold() if ch.isalnum())


def hub_events(path, tournament='M8 World Championship'):
    """Round 490: played series from an MLBBHub events/<slug> JSON (Data: MLBBHub, mpl.mlbbhub.com), in the event
    shape this script scores. Only completed matches with two named teams, a decided score and a known best-of are
    kept; per-map order is not in this feed, so maps = [] (no after-game-1 column) and maps_known = True."""
    d = json.load(open(path, encoding='utf-8')); out = []
    for m in d.get('matches', []):
        a, b, sa, sb, bo = m.get('team_a'), m.get('team_b'), m.get('score_a'), m.get('score_b'), m.get('best_of')
        if not (m.get('completed') and a and b and isinstance(sa, int) and isinstance(sb, int) and sa != sb and bo in (1, 3, 5, 7)):
            continue
        if max(sa, sb) != bo // 2 + 1: continue                      # impossible final score for the format
        stage = (m.get('stage') or '').upper()
        out.append(dict(day=m['day'], sid='hub-' + m['id'] + ('-KNOCKOUT' if 'BRACKET' in stage or 'KNOCK' in stage or 'PLAYOFF' in stage else ''),
                        tournament=tournament, kind='international', league='International', teams=[f'{tournament}|{a}', f'{tournament}|{b}'],
                        homes=['?', '?'], players=[[], []], s1=sa, s2=sb, bo=bo, maps=[], maps_known=True, source='mlbbhub'))
    return sorted(out, key=lambda e: (e['day'], e['sid']))


def lookup(table, name):
    """Round 490: frozen-rating lookup by normalised name; else a unique prefix match of 6+ characters
    ('Leon Esports TH' -> 'Leon Esports'). None when absent or ambiguous."""
    n = _norm(name)
    if n in table: return table[n]
    hits = [k for k in table if min(len(k), len(n)) >= 6 and (k.startswith(n) or n.startswith(k))]
    return table[hits[0]] if len(hits) == 1 else None
class KE(bt.Engine):
    """Round 84: k_first for a team's first series of an international event, k_in afterwards."""
    def __init__(self, k_first=32, k_in=16, **kw):
        super().__init__(**kw); self.k_first, self.k_in = k_first, k_in; self.seen = set()
    def update(self, e):
        if e['kind'] != 'international': return bt.Engine.update(self, e)
        a, b = e['teams']; ka, kb = (self.k_in if (e['tournament'], t) in self.seen else self.k_first for t in (a, b))
        for w in e['maps']:
            res = (w == 1) - bt.expect(self.team(e, 0), self.team(e, 1)); self.base[a] += ka * res; self.base[b] -= kb * res
            ha, hb = self.home[a], self.home[b]
            if self.k_off and ha != hb: self.off[ha] += self.k_off * res; self.off[hb] -= self.k_off * res
        for i in (0, 1):
            for p in e['players'][i]: self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])
        self.seen.update({(e['tournament'], a), (e['tournament'], b)})
class KENL(NL, KE): pass
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tournament', default='M8 World Championship')
    ap.add_argument('--out', default='/mnt/project-files/frenx_vs_model'); ap.add_argument('--ledger', default='/mnt/project-files/forecast_ledger'); ap.add_argument('--event', default='M8')
    ap.add_argument('--hub', help='MLBBHub events/m8 JSON: score its completed matches instead of the Liquipedia snapshot (round 490)'); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ev = bt.load(); T = [e for e in ev if e['tournament'] == a.tournament and e['s1'] != e['s2'] and e['maps'] and e.get('maps_known', True)]
    if a.hub: T = hub_events(a.hub, a.tournament)
    if not T: print(f'no played series of {a.tournament} in the data yet'); return
    start = min(e['day'] for e in T); kw = dict(scope='pooled', k=32, regress=0.9, k_off=16)
    eng = Elo(**kw); roll = Elo(**kw); ke = KENL(**kw)
    for e in ev:
        if e['day'] >= start: break
        for m in (eng, roll, ke): m.update(e)
    later = [e for e in ev if e['day'] >= start]; rp = {}
    for _, g in itertools.groupby(later, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['tournament'] == a.tournament: rp[e['sid']] = (roll.team(e, 0) - roll.team(e, 1), ke.team(e, 0) - ke.team(e, 1))
        for e in g: roll.update(e); ke.update(e)
    # Round 476 audit fix (P0-4): ratings come from the m8_teams.csv FROZEN before each match day
    # (tools/freeze_predictions.py ledger): the latest freeze whose first_match date is on or before the series day.
    # Series with no such freeze use the frozen pre-event engine and are flagged 'not_frozen' (they do not count as
    # prospective evidence). The live picks/m8_teams.csv is never read here, so later refreshes cannot leak.
    # Round 482 (audit 2 bug 4/6): only copies that pass tools/freeze_predictions.verified_files (whole ledger
    # verifies, same --event, file hash unchanged, frozen before its first match). A series uses the latest such
    # freeze whose first match is on or before the series day. Anything else is 'not_frozen' and is reported
    # separately as retrospective, never in the prospective summary.
    import importlib.util as _iu
    _s = _iu.spec_from_file_location('freeze_predictions', V / 'tools/freeze_predictions.py'); FP = _iu.module_from_spec(_s); _s.loader.exec_module(FP)
    FZ = []
    if a.tournament.startswith('M8'):
        try: FZ = FP.verified_files(a.ledger, a.event, 'm8_teams.csv')
        except RuntimeError as err: sys.exit(f'refused: {err}')
    cache = {}
    def m8_for(day):
        ok = [x for x in FZ if x[0][:10] <= day]
        if not ok: return None, {}
        fz = ok[-1]
        if fz[2] not in cache: cache[fz[2]] = {_norm(r['team']): (float(r['rating']), r.get('home', '?')) for r in csv.DictReader(open(fz[2], encoding='utf-8'))}
        return fz[1], cache[fz[2]]
    seen = collections.Counter(); rows = []
    for e in T:
        names = [t.split('|', 1)[1] for t in e['teams']]
        frozen_at, m8 = m8_for(e['day']) if a.tournament.startswith('M8') else (None, {})
        fr = [lookup(m8, n) for n in names]
        r = [f[0] if f else eng.team(e, i) for i, (n, f) in enumerate(zip(names, fr))]
        d = r[0] - r[1]; bo = max(e['bo'], 1); y = int(e['s1'] > e['s2']); pm = 1 / (1 + 10 ** (-d / 400))
        g1 = after_g1(pm, bo, e['maps'][0] == 1) if e['maps'] else None
        rq = rp.get(e['sid'])
        rows.append(dict(day=e['day'], sid=e['sid'], team_a=names[0], team_b=names[1], best_of=bo, score=f"{e['s1']}-{e['s2']}", a_won=y,
                         rating_source='m8_teams' if all(fr) else 'frozen_engine', ph=int(any(f and f[1] == 'MPL PH' for f in fr)), frozen_at=frozen_at or 'not_frozen',
                         p_pre=round(sp(d, bo), 4), p_sd75=round(sp(d, bo, 75), 4), p_after_g1=None if g1 is None else round(g1, 4),
                         p_roll=None if rq is None else round(sp(rq[0], bo), 4), p_ke=None if rq is None else round(sp(rq[1], bo, 75), 4),
                         stage='knockout' if any(k in e['sid'] for k in KO) else 'group',
                         opener=int(any(seen[t] == 0 for t in e['teams']))))
        for t in e['teams']: seen[t] += 1
    tag = a.tournament.split()[0].lower().replace('/', '')
    with open(out / f'{tag}_scoreboard.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    ll = lambda p, y: -math.log(max(1e-9, p if y else 1 - p))
    def summ(R, k):
        R = [r for r in R if r[k] is not None]
        return (len(R), sum((r[k] > .5) == r['a_won'] for r in R) / len(R), sum(ll(r[k], r['a_won']) for r in R) / len(R)) if R else (0, 0, 0)
    # Round 482 (audit 2 bug 6): aggregates use frozen rows only; the rest is printed as retrospective.
    PRO = [r for r in rows if r['frozen_at'] != 'not_frozen' and r['rating_source'] == 'm8_teams']
    RETRO = [r for r in rows if r not in PRO]
    daily = []
    for day, _ in itertools.groupby(PRO, key=lambda r: r['day']):
        R = [r for r in PRO if r['day'] <= day]; row = dict(day=day, series=len(R))
        for k in ('p_pre', 'p_sd75', 'p_roll', 'p_ke', 'p_after_g1'):
            n, acc, l = summ(R, k); row[f'{k}_acc'] = round(acc, 3); row[f'{k}_ll'] = round(l, 4)
        daily.append(row)
    if daily:
        with open(out / f'{tag}_scoreboard_daily.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(daily[0])); w.writeheader(); w.writerows(daily)
    print(f'{a.tournament}: {len(rows)} series from {start}; prospective (frozen) {len(PRO)}, retrospective {len(RETRO)}')
    for lab, RR in (('PROSPECTIVE (frozen before the match)', PRO), ('RETROSPECTIVE (not frozen: not evidence)', RETRO)):
        print(' ', lab)
        for k in ('p_pre', 'p_sd75', 'p_roll', 'p_ke', 'p_after_g1'):
            n, acc, l = summ(RR, k); print(f'    {k:11s} n={n:3d} acc={acc:.1%} logloss={l:.4f}')
    rows = PRO  # every breakdown below is prospective only
    for lab, R in (('PH-team series', [r for r in rows if r['ph']]), ('other series', [r for r in rows if not r['ph']])):
        n, acc, l = summ(R, 'p_pre'); print(f'  {lab:15s} n={n:3d} acc={acc:.1%} logloss={l:.4f}')
    for lab, R in (('openers', [r for r in rows if r['opener']]), ('later', [r for r in rows if not r['opener']])):
        n, acc, l = summ(R, 'p_pre'); fav = sum(max(r['p_pre'], 1 - r['p_pre']) for r in R) / max(n, 1)
        print(f'  {lab:8s} n={n:3d} favourite given {fav:.1%}, won {acc:.1%}')
    for st in ('group', 'knockout'):
        R = [r for r in rows if r['stage'] == st]
        for k in ('p_pre', 'p_ke'):
            Rk = [r for r in R if r[k] is not None]
            n, acc, l = summ(Rk, k); fav = sum(max(r[k], 1 - r[k]) for r in Rk) / max(n, 1)
            if n: print(f'  {st:8s} {k:6s} n={n:3d} favourite given {fav:.1%}, won {acc:.1%}, logloss={l:.4f}')
    bins = collections.defaultdict(list)
    for r in [r for r in rows if r['p_pre'] is not None]: bins[min(int(max(r['p_pre'], 1 - r['p_pre']) * 10), 9)].append((r['p_pre'] > .5) == r['a_won'])
    print('  calibration (favourite p bin: n, win rate):', {f'{b/10:.1f}': (len(v), round(sum(v) / len(v), 2)) for b, v in sorted(bins.items())})
    pf = V / 'picks/frenx_picks.csv'
    if pf.exists() and sum(1 for _ in open(pf)) > 1:
        print(subprocess.run([sys.executable, '-I', str(V / 'picks/score_picks.py'), str(pf)], capture_output=True, text=True).stdout)
if __name__ == '__main__': main()
