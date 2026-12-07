"""Does multi-league data help PH predictions? (2026-12-05)

Question (agreed with Frenx 2026-12-04): player ratings that carry across leagues, with league offsets learned only
from international matches, kept only if MPL PH accuracy stays equal or better.

Three models, one harness, same PH evaluation series:
  A  team Elo, PH data only (team = official PH code via the step-2 key->code mapping)
  B  player Elo, PH data only (team strength = mean of its 5 registered main players)
  C  player Elo, all leagues + internationals; a league offset moves every player whose home league it is, and is
     updated ONLY by international maps; new players start at their league's offset.

Protocol: walk forward by day (all series of a day are predicted before any of them updates). Settings chosen by
log loss on PH S8-S11 only, then frozen; reported on PH S12-S17 (main research window) and S18. Evaluation set =
PH main-stage Bo3/Bo5/Bo7 series where every model has its inputs (both official codes and both rosters).
These windows were already used by earlier PH research, so this is a retrospective comparison, not an untouched test.

Usage: python -I player_rating_test.py   (reads data/multi_league/*; writes results next to this file)
"""
import collections
import csv
import datetime
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = HERE.parents[1]
ML = V / 'data/multi_league'
TUNE, TEST, LAST = range(8, 12), range(12, 18), 18


def rd(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load():
    series = [s for s in rd(ML / 'liquipedia_2026-12-05/series.csv') if s['status'] == 'played' and s['stage_type'] == 'main']
    maps = collections.defaultdict(list)
    for m in rd(ML / 'liquipedia_2026-12-05/maps.csv'):
        if m['winner'] in ('1', '2'):
            maps[m['series_id']].append((int(m['game_number']), int(m['winner'])))
    links = {(t['tournament'], t['team_key']): t['roster_card'] for t in rd(ML / 'identity_2026-12-05/team_key_links.csv')
             if t['roster_card']}
    ident = {}
    for p in rd(ML / 'identity_2026-12-05/player_identity.csv'):
        ident[((p['roster_link'] or p['roster_name']).strip(), p['roster_flag'])] = p['identity']
    rosters = collections.defaultdict(list)
    for r in rd(ML / 'liquipedia_2026-12-05/rosters.csv'):
        if r['group'] == 'main':
            pid = ident.get(((r['player_link'] or r['player']).strip(), r['flag']))
            if pid:
                rosters[(r['tournament'], r['team'].strip())].append(pid)
    codes = {int(r['season']): json.loads(r['key_to_code']) for r in rd(ML / 'liquipedia_2026-12-05/ph_official_crosscheck.csv')}
    # Order: by date; undated rows after the last dated row of their tournament, in page order.
    last = collections.defaultdict(str)
    for s in series:
        if s['date']:
            last[s['tournament']] = max(last[s['tournament']], s['date'][:10])
    events = []
    for i, s in enumerate(series):
        day = s['date'][:10] or last[s['tournament']]
        if not day:
            continue
        outcomes = [w for _, w in sorted(maps[s['series_id']])] or [1] * int(s['score1']) + [2] * int(s['score2'])
        keys = (s['team1_key'].strip(), s['team2_key'].strip())
        roster = [rosters.get((s['tournament'], links.get((s['tournament'], k), '')), [])[:5] for k in keys]
        code = [codes.get(int(s['season']) if s['season'] else -1, {}).get(k.casefold()) for k in keys] \
            if s['league'] == 'MPL PH' else [None, None]
        events.append(dict(day=day, order=i, league=s['league'], season=int(s['season']) if s['season'] else None,
                           tournament=s['tournament'], kind=s['kind'], best_of=int(s['best_of'] or 0),
                           s1=int(s['score1']), s2=int(s['score2']), maps=outcomes, keys=keys,
                           roster=roster, code=code, sid=s['series_id']))
    events.sort(key=lambda e: (e['day'], e['order']))
    return events


def series_p(p, best_of):
    need = best_of // 2 + 1
    q = 1 - p
    return sum(math.comb(need - 1 + k, k) * p ** need * q ** k for k in range(need))


def expect(ra, rb):
    return 1 / (1 + 10 ** ((rb - ra) / 400))


class TeamElo:
    """A: PH-only team Elo; team id = official code (S6+) or Liquipedia key (S1-S5 warm-up)."""
    def __init__(self, k, regress):
        self.k, self.regress, self.r, self.season = k, regress, collections.defaultdict(lambda: 1500.), None

    def ids(self, e):
        return [c or f'key:{k.casefold()}' for c, k in zip(e['code'], e['keys'])]

    def ready(self, e):
        return e['league'] == 'MPL PH'

    def predict(self, e):
        a, b = self.ids(e)
        return expect(self.r[a], self.r[b])

    def update(self, e):
        if e['league'] != 'MPL PH':
            return
        if e['season'] != self.season:
            for t in self.r: self.r[t] = 1500 + self.regress * (self.r[t] - 1500)
            self.season = e['season']
        a, b = self.ids(e)
        for w in e['maps']:
            d = self.k * ((w == 1) - expect(self.r[a], self.r[b]))
            self.r[a] += d; self.r[b] -= d


class PlayerElo:
    """B (ph_only=True) and C (all leagues + international-only league offsets)."""
    def __init__(self, k, k_off=0., ph_only=True):
        self.k, self.k_off, self.ph_only = k, k_off, ph_only
        self.r, self.home, self.off = {}, {}, collections.defaultdict(float)

    def rating(self, p):
        return self.r[p] + self.off[self.home[p]]

    def meet(self, players, league):
        for p in players:
            if p not in self.r:
                self.r[p] = 1500.
                self.home[p] = league if league != 'International' else 'unknown'
            elif self.home[p] == 'unknown' and league != 'International':
                # first domestic sighting: re-express the rating relative to that league's offset
                self.r[p] -= self.off[league]; self.home[p] = league

    def team(self, players):
        return sum(self.rating(p) for p in players) / len(players)

    def ready(self, e):
        return all(len(r) == 5 for r in e['roster'])

    def predict(self, e):
        for r in e['roster']: self.meet(r, e['league'])
        return expect(self.team(e['roster'][0]), self.team(e['roster'][1]))

    def update(self, e):
        if (self.ph_only and e['league'] != 'MPL PH') or not self.ready(e):
            return
        a, b = e['roster']
        self.meet(a, e['league']); self.meet(b, e['league'])
        for w in e['maps']:
            res = (w == 1) - expect(self.team(a), self.team(b))
            for p in a: self.r[p] += self.k * res
            for p in b: self.r[p] -= self.k * res
            if e['kind'] == 'international' and self.k_off:
                la = collections.Counter(self.home[p] for p in a).most_common(1)[0][0]
                lb = collections.Counter(self.home[p] for p in b).most_common(1)[0][0]
                if la != lb:
                    if la != 'unknown': self.off[la] += self.k_off * res
                    if lb != 'unknown': self.off[lb] -= self.k_off * res


def evaluable(e):
    return e['league'] == 'MPL PH' and e['best_of'] in (3, 5, 7) and e['s1'] != e['s2'] and None not in e['code'] \
        and all(len(r) == 5 for r in e['roster'])


def run(events, model):
    out = []
    for day, group in itertools.groupby(events, key=lambda e: e['day']):
        group = list(group)
        for e in group:
            if evaluable(e):
                p = series_p(model.predict(e), e['best_of'])
                out.append(dict(sid=e['sid'], season=e['season'], p=p, y=int(e['s1'] > e['s2'])))
        for e in group:
            model.update(e)
    return out


def score(rows, seasons):
    r = [x for x in rows if x['season'] in seasons]
    if not r:
        return dict(n=0)
    eps = 1e-9
    acc = sum((x['p'] > .5) == x['y'] for x in r) / len(r)
    ll = -sum(math.log(max(eps, x['p'] if x['y'] else 1 - x['p'])) for x in r) / len(r)
    return dict(n=len(r), accuracy=round(acc, 4), log_loss=round(ll, 4))


def main():
    events = load()
    grids = {
        'A_team_elo_ph_only': [dict(k=k, regress=g) for k in (8, 16, 24, 32, 48) for g in (0.5, 0.75, 1.0)],
        'B_player_elo_ph_only': [dict(k=k) for k in (4, 6, 8, 12, 16)],
        'C_player_elo_all_leagues': [dict(k=k, k_off=ko, ph_only=False) for k in (4, 6, 8, 12, 16) for ko in (0, 8, 16, 32, 64)],
    }
    makers = {'A_team_elo_ph_only': TeamElo, 'B_player_elo_ph_only': PlayerElo, 'C_player_elo_all_leagues': PlayerElo}
    results, preds = {}, {}
    for name, grid in grids.items():
        tuned = []
        for cfg in grid:
            rows = run(events, makers[name](**cfg))
            tuned.append((score(rows, TUNE)['log_loss'], cfg, rows))
        best_ll, cfg, rows = min(tuned, key=lambda t: t[0])
        preds[name] = rows
        results[name] = dict(settings=cfg, tune_S8_S11=score(rows, TUNE), test_S12_S17=score(rows, TEST),
                             S18=score(rows, [LAST]))
    # paired comparison on the identical series
    ids = set.intersection(*[{r['sid'] for r in v} for v in preds.values()])
    paired = {}
    for name, rows in preds.items():
        d = {r['sid']: r for r in rows if r['sid'] in ids}
        paired[name] = d
    boot = {}
    base = paired['A_team_elo_ph_only']
    test_ids = sorted(s for s in ids if base[s]['season'] in TEST)
    import random
    rng = random.Random(20261205)

    def ll(r): return -math.log(max(1e-9, r['p'] if r['y'] else 1 - r['p']))
    for name in ('B_player_elo_ph_only', 'C_player_elo_all_leagues'):
        diffs = [ll(paired[name][s]) - ll(base[s]) for s in test_ids]
        means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(2000))
        boot[name] = dict(delta_log_loss_vs_A=round(sum(diffs) / len(diffs), 4),
                          ci95=[round(means[49], 4), round(means[1949], 4)],
                          acc_delta_vs_A=round(sum(((paired[name][s]['p'] > .5) == base[s]['y']) -
                                                   ((base[s]['p'] > .5) == base[s]['y']) for s in test_ids) / len(test_ids), 4))
    out = dict(created='2026-12-05', evaluation='PH main-stage Bo3/Bo5/Bo7 series with codes and rosters for both teams',
               events=len(events), results=results, paired_test_S12_S17=dict(n=len(test_ids), vs_A=boot),
               note='Retrospective; S12-S17 and S18 were used by earlier PH research. Settings tuned on S8-S11 only.')
    (HERE / 'results.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))


def blend_check():
    """Pre-listed follow-up: average A and C in log-odds; weight chosen on S8-S11 only."""
    events = load()
    a = {r['sid']: r for r in run(events, TeamElo(16, 0.75))}
    c = {r['sid']: r for r in run(events, PlayerElo(12, 64, ph_only=False))}
    ids = sorted(set(a) & set(c))

    def lo(p): return math.log(p / (1 - p))
    out = {}
    for w in (0.0, 0.25, 0.5, 0.75, 1.0):
        rows = [dict(sid=s, season=a[s]['season'], y=a[s]['y'],
                     p=1 / (1 + math.exp(-((1 - w) * lo(a[s]['p']) + w * lo(c[s]['p']))))) for s in ids]
        out[w] = dict(tune=score(rows, TUNE), test=score(rows, TEST), S18=score(rows, [LAST]))
    best = min(out, key=lambda w: out[w]['tune']['log_loss'])
    res = dict(chosen_weight_on_C=best, table={str(k): v for k, v in out.items()})
    (HERE / 'blend_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res
