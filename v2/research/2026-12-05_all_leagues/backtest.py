"""Predict every league and internationals (2026-12-05).

Frenx: scale to predicting all MLBB tournaments; per-league predictors (ID, MY, SG, PH), an international model for
MSC/M-series, cross-league patterns, and whether learning from all leagues helps MPL PH (same gate as before).

Engine (one rating model, three ways to feed it):
  team rating inside a tournament, updated per map (Elo, scale 400). When a team first appears in a tournament its
  rating starts from its players' carried values (so rebrands, transfers and imports keep their strength), shrunk
  toward the league average by `regress`; teams without known players start at the league average.
  * 'league'   : only that league's matches.
  * 'pooled'   : all leagues + internationals; a team's effective rating = base + offset[home league]; offsets move
                 only on international maps between different home leagues.
Reference for PH: team Elo on official PH codes (model A of the earlier gate test).

Protocol: walk forward by day. Settings chosen by log loss on 2021-2022 series only, then frozen; reported on
2023-2026 (and PH S12-S17 for comparison with earlier work). International settings: tune on events before 2022,
test 2022-2026. Retrospective; no future information enters a prediction.
"""
import collections
import itertools
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-12-05_league_patterns'))
import build  # noqa: E402
LEGACY = build.LEGACY  # MLBB_LEGACY=1: pre-audit behaviour (fabricated order used as if real)

LEAGUES = ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG')


def lg_of(h):
    # Non-MPL teams keep their own country (other:mm, other:br, ...) or 'unknown': lumping them into one 'Other'
    # bucket mixed elite non-SEA teams with wildcard teams and made its offset swing (tested 2026-12-05).
    return 'MPL MY' if h == 'MPL MY/SG' else h


def expect(a, b):
    return 1 / (1 + 10 ** ((b - a) / 400))


import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('_mlbb_probability', Path(__file__).resolve().parents[2] / 'mlbbpred/probability.py')
PROB = _ilu.module_from_spec(_spec); _spec.loader.exec_module(PROB)


def series_p(p, bo):
    """Round 482 (audit 2 bug 1): delegates to mlbbpred.probability.series_p (Bo1 = p, Bo2 = decided 2-0 chance,
    invalid formats raise). MLBB_LEGACY=1 keeps the pre-audit helper (every non-3/5/7 format as Bo3) byte for byte."""
    if LEGACY:
        bo = bo if bo in (3, 5, 7) else 3
        need = bo // 2 + 1
        return sum(math.comb(need - 1 + k, k) * p ** need * (1 - p) ** k for k in range(need))
    return PROB.series_p(min(max(p, 1e-12), 1 - 1e-12), bo)


def load():
    rows = build.load()
    last = collections.defaultdict(str)
    for s in rows:
        if s['date']: last[s['tournament']] = max(last[s['tournament']], s['date'][:10])
    ev = []
    for i, s in enumerate(rows):
        day = s['date'][:10] or last[s['tournament']]
        if not day:
            continue
        obs = [int(m['winner']) for m in s['maps'] if m['winner'] in ('1', '2')]
        s1, s2 = int(s['score1']), int(s['score2'])
        # Audit fix (round 476): map order is only known when every map winner is observed and matches the score.
        # Otherwise e['maps'] keeps a placeholder list with the right counts (team1's wins first) for code that only
        # counts maps, and e['maps_known'] is False: rating engines then update order-independently (frozen pre-series
        # probability), and order-dependent analyses (game 1, live states) must skip the series.
        known = len(obs) == s1 + s2 and obs.count(1) == s1
        maps = obs if known else [1] * s1 + [2] * s2
        if LEGACY: maps = obs or [1] * s1 + [2] * s2  # pre-audit: partial lists kept as they were
        homes = [lg_of(h) for h in s['homes']] if s['kind'] == 'international' else [lg_of(s['league'])] * 2
        # Audit fix (round 478): 869 evaluated series have no best_of; series_p then assumed Bo3. A decided series that
        # ends with max score m can only be a Bo(2m-1) (m=1 Bo1, m=3 Bo5, m=4 Bo7), so that format is certain;
        # m=2 stays Bo3 (a Bo2 2-0 would look the same; no Bo2 is listed for these leagues' main stages). Draws keep 0.
        bo = int(s['best_of'] or 0); bo_inf = False
        if bo not in (1, 2, 3, 5, 7) and not LEGACY and s1 != s2:
            bo = 2 * max(s1, s2) - 1; bo_inf = True
        # Audit 2 fix (round 482, bug 5): counts can match while the order is impossible (MPL SG S11 2026-05-24
        # Absolute Zero vs Sindicate 1-2 recorded B,B,A). Such series are quarantined from order-dependent work.
        seq_flag = ''
        if known and not LEGACY and s1 != s2 and not PROB.legal_sequence(obs, bo, s1, s2):
            known = False; maps = [1] * s1 + [2] * s2; seq_flag = 'illegal_sequence'
        ev.append(dict(day=day, order=i, sid=s['series_id'], map_order_flag=seq_flag, tournament=s['tournament'], kind=s['kind'],
                       league=lg_of(s['league']) if s['kind'] == 'domestic' else 'International',
                       season=s['season'], bo=bo, bo_inferred=bo_inf, s1=int(s['score1']), s2=int(s['score2']),
                       maps=maps, maps_known=known or LEGACY, teams=[f"{s['tournament']}|{(c or k).casefold()}" for c, k in
                                         zip(s['cards'], (s['team1_key'], s['team2_key']))],
                       players=s['players'], homes=homes))
    ev.sort(key=lambda e: (e['day'], e['order']))
    return ev


class Engine:
    def __init__(self, k=24, regress=0.7, k_off=0., scope='pooled', league=None):
        self.k, self.regress, self.k_off, self.scope, self.league = k, regress, k_off, scope, league
        self.base, self.home = {}, {}               # team id -> base rating, home league
        self.carry = {}                             # player -> (base value, home league)
        self.off = collections.defaultdict(float)

    def uses(self, e):
        return self.scope == 'pooled' or e['league'] == self.league

    def team(self, e, i):
        t = e['teams'][i]
        if t not in self.base:
            h = e['homes'][i]
            vals = [self.carry[p][0] + self.off[self.carry[p][1]] - self.off[h] for p in e['players'][i] if p in self.carry]
            start = sum(vals) / len(vals) if len(vals) >= 3 else 0.
            self.base[t], self.home[t] = self.regress * start, h
        return self.base[t] + self.off[self.home[t]]

    def predict(self, e):
        return expect(self.team(e, 0), self.team(e, 1))

    def update(self, e):
        if not self.uses(e):
            return
        a, b = e['teams']
        p0 = expect(self.team(e, 0), self.team(e, 1))
        for w in e['maps']:
            # unknown order: frozen pre-series probability -> update depends only on the map counts
            res = (w == 1) - (expect(self.team(e, 0), self.team(e, 1)) if e.get('maps_known', True) else p0)
            self.base[a] += self.k * res; self.base[b] -= self.k * res
            ha, hb = self.home[a], self.home[b]
            if e['kind'] == 'international' and self.k_off and ha != hb:
                self.off[ha] += self.k_off * res; self.off[hb] -= self.k_off * res
        for i in (0, 1):
            for p in e['players'][i]:
                self.carry[p] = (self.base[e['teams'][i]], self.home[e['teams'][i]])


def run(events, model, want):
    out = []
    for _, group in itertools.groupby(events, key=lambda e: e['day']):
        group = list(group)
        for e in group:
            if want(e) and e['s1'] != e['s2']:
                out.append(dict(sid=e['sid'], day=e['day'], league=e['league'], season=e['season'],
                                p=series_p(model.predict(e), e['bo']), y=int(e['s1'] > e['s2']), homes=e['homes']))
        for e in group:
            model.update(e)
    return out


def score(rows):
    if not rows:
        return dict(n=0)
    acc = sum((r['p'] > .5) == r['y'] for r in rows) / len(rows)
    ll = -sum(math.log(max(1e-9, r['p'] if r['y'] else 1 - r['p'])) for r in rows) / len(rows)
    return dict(n=len(rows), accuracy=round(acc, 4), log_loss=round(ll, 4))


def tune_eval(events, make, grid, want, tune, test):
    best = None
    for cfg in grid:
        rows = run(events, make(cfg), want)
        s = score([r for r in rows if tune(r)])
        if s['n'] and (best is None or s['log_loss'] < best[0]['log_loss']):
            best = (s, cfg, rows)
    s, cfg, rows = best
    return dict(settings=cfg, tune=s, test=score([r for r in rows if test(r)])), rows


# ---- luck ceiling --------------------------------------------------------------------------------------------------
def ceiling(events, league, years=('2023', '2024', '2025', '2026'), sims=400, seed=7):
    """Accuracy if true team strength were known, from a luck-vs-skill split of regular-season map records:
    var(true win share) = var(observed) - mean binomial noise; strengths ~ N(0, s^2) on the Elo scale with s chosen
    so a simulated round robin reproduces that true variance; ceiling = how often the truly stronger team wins a Bo3."""
    rng = random.Random(seed)
    per_t = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for e in events:
        if e['league'] != league or e['day'][:4] not in years or e['kind'] != 'domestic':
            continue
        for w in e['maps']:
            for i in (0, 1):
                r = per_t[e['tournament']][e['teams'][i]]; r[0] += (w == i + 1); r[1] += 1
    true_vars = []
    for t, teams in per_t.items():
        v = [(a / n, n) for a, n in teams.values() if n >= 10]
        if len(v) < 6: continue
        mu = sum(p for p, _ in v) / len(v)
        obs = sum((p - mu) ** 2 for p, _ in v) / (len(v) - 1)
        noise = sum(p * (1 - p) / n for p, n in v) / len(v)
        true_vars.append(max(obs - noise, 0))
    tv = sum(true_vars) / len(true_vars)

    def sim_var(sig):
        vs = []
        for _ in range(60):
            s = [rng.gauss(0, sig) for _ in range(8)]
            w = [sum(expect(s[i], s[j]) for j in range(8) if j != i) / 7 for i in range(8)]
            m = sum(w) / 8; vs.append(sum((x - m) ** 2 for x in w) / 7)
        return sum(vs) / len(vs)
    lo, hi = 0., 800.
    for _ in range(25):
        mid = (lo + hi) / 2
        if sim_var(mid) < tv: lo = mid
        else: hi = mid
    sig = (lo + hi) / 2
    hit = 0
    for _ in range(sims * 50):
        a, b = rng.gauss(0, sig), rng.gauss(0, sig)
        p = series_p(expect(a, b), 3)
        hit += max(p, 1 - p)
    return dict(true_win_share_sd=round(tv ** .5, 3), strength_sd_elo=round(sig, 1), bo3_ceiling=round(hit / (sims * 50), 3),
                seasons=len(true_vars))


def main():
    ev = load()
    T21, T23 = lambda r: '2021' <= r['day'][:4] <= '2022', lambda r: r['day'][:4] >= '2023'
    grid_league = [dict(k=k, regress=g) for k in (16, 24, 32, 48) for g in (0.5, 0.7, 0.9)]
    grid_pooled = [dict(k=k, regress=g, k_off=ko) for k in (16, 24, 32) for g in (0.5, 0.7, 0.9) for ko in (0, 16, 32, 64)]
    out = dict(created='2026-12-05', leagues={}, international={}, ph_gate={})
    for lg in LEAGUES:
        want = lambda e, lg=lg: e['league'] == lg
        own, own_rows = tune_eval(ev, lambda c, lg=lg: Engine(scope='league', league=lg, **c), grid_league, want, T21, T23)
        pooled, pooled_rows = tune_eval(ev, lambda c: Engine(scope='pooled', **c), grid_pooled, want, T21, T23)
        out['leagues'][lg] = dict(own_league_only=own, pooled_all_leagues=pooled, luck_ceiling=ceiling(ev, lg))
        if lg == 'MPL PH':
            out['_ph_rows'] = (own_rows, pooled_rows)
    # International: tune < 2022, test 2022+
    wanti = lambda e: e['kind'] == 'international'
    Ti, Xi = lambda r: r['day'][:4] < '2022', lambda r: r['day'][:4] >= '2022'
    no_off, rows_a = tune_eval(ev, lambda c: Engine(scope='pooled', k_off=0, **c), grid_league, wanti, Ti, Xi)
    with_off, rows_b = tune_eval(ev, lambda c: Engine(scope='pooled', **c), [g for g in grid_pooled if g['k_off'] > 0], wanti, Ti, Xi)
    # region-only prior: pick the team whose league has the better international record so far (walk-forward)
    rec = collections.defaultdict(lambda: [1, 2]); prior_rows = []
    for _, group in itertools.groupby(ev, key=lambda e: e['day']):
        group = list(group)
        for e in group:
            if wanti(e) and e['s1'] != e['s2']:
                a, b = (rec[h][0] / rec[h][1] for h in e['homes'])
                prior_rows.append(dict(day=e['day'], p=min(max(.5 + (a - b), .05), .95), y=int(e['s1'] > e['s2'])))
        for e in group:
            if wanti(e) and e['homes'][0] != e['homes'][1] and e['s1'] != e['s2']:
                w = 0 if e['s1'] > e['s2'] else 1
                for i in (0, 1): rec[e['homes'][i]][0] += (i == w); rec[e['homes'][i]][1] += 1
    out['international'] = dict(ratings_no_league_offsets=no_off, ratings_with_league_offsets=with_off,
                                region_record_only=dict(test=score([r for r in prior_rows if Xi(r)])))
    cross = [r for r in rows_b if Xi(r) and r['homes'][0] != r['homes'][1]]
    out['international']['with_offsets_cross_region_only'] = score(cross)
    eng = Engine(scope='pooled', **with_off['settings']); run(ev, eng, wanti)
    out['international']['learned_offsets_elo'] = {k: round(v, 1) for k, v in sorted(eng.off.items(), key=lambda kv: -kv[1])}
    # PH gate on the same 384 S12-S17 series used before
    own_rows, pooled_rows = out.pop('_ph_rows')
    s12 = lambda r: r['season'] and 12 <= int(r['season']) <= 17
    ids = {r['sid'] for r in own_rows if s12(r)} & {r['sid'] for r in pooled_rows if s12(r)}
    a = {r['sid']: r for r in own_rows}; b = {r['sid']: r for r in pooled_rows}
    ll = lambda r: -math.log(max(1e-9, r['p'] if r['y'] else 1 - r['p']))
    d = [ll(b[s]) - ll(a[s]) for s in sorted(ids)]
    rng = random.Random(20261205)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    out['ph_gate'] = dict(n=len(ids), own_league=score([a[s] for s in ids]), pooled=score([b[s] for s in ids]),
                          delta_log_loss=round(sum(d) / len(d), 4), ci95=[round(bs[49], 4), round(bs[1949], 4)],
                          reference_team_elo_official_codes='68.2% / 0.5866 on the same 384 series (earlier gate test)')
    (HERE / 'results.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
