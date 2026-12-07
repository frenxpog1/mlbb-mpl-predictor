"""League-pattern analysis (2026-12-05). Descriptive only; nothing feeds the model. Writes findings.json."""
import collections, json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import build
HERE = Path(__file__).resolve().parent
D = build.load()
def grp(h):
    return 'MPL MY' if h == 'MPL MY/SG' else h if h.startswith('MPL') else 'Other'
def ci(k, n):
    if not n: return [None, None]
    p = k / n; z = 1.96; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d; w = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return [round(c - w, 3), round(c + w, 3)]
def dur(m):
    try: a, b = m['duration'].split(':')[:2]; return int(a) * 60 + int(b)
    except Exception: return None
F = {}
# 1. International head-to-head by league
I = [s for s in D if s['kind'] == 'international']
h2h = collections.defaultdict(lambda: [0, 0, 0, 0])  # series won, series, maps won, maps
for s in I:
    a, b = map(grp, s['homes'])
    if a == b: continue
    w = 1 if int(s['score1']) > int(s['score2']) else 2
    for side, (x, y) in enumerate(((a, b), (b, a))):
        r = h2h[(x, y)]; r[0] += (w == side + 1); r[1] += 1
        r[2] += int(s['score1'] if side == 0 else s['score2']); r[3] += int(s['score1']) + int(s['score2'])
F['international_h2h'] = {f'{x} vs {y}': dict(series=f'{v[0]}/{v[1]}', series_wr=round(v[0]/v[1], 3), ci=ci(v[0], v[1]), map_wr=round(v[2]/v[3], 3))
                          for (x, y), v in sorted(h2h.items()) if v[1] >= 5}
# overall international record per league, by era
rec = collections.defaultdict(lambda: [0, 0])
for s in I:
    for i, h in enumerate(s['homes']):
        g = grp(h); o = grp(s['homes'][1 - i])
        if g == o: continue
        won = (int(s['score1']) > int(s['score2'])) == (i == 0)
        era = '2017-2020' if s['year'] <= '2020' else '2021-2023' if s['year'] <= '2023' else '2024-2026'
        for key in ((g, 'all'), (g, era)): rec[key][0] += won; rec[key][1] += 1
F['international_record'] = {f'{g} {e}': dict(series=f'{v[0]}/{v[1]}', wr=round(v[0]/v[1], 3), ci=ci(*v)) for (g, e), v in sorted(rec.items()) if v[1] >= 8}
# titles
champ = {}
for s in I:
    if s['stage'].lower() in ('playoffs', 'knockout stage', '') and s['best_of'] and int(s['best_of']) >= 5:
        champ.setdefault(s['tournament'], []).append(s)
titles = {}
for t, ss in champ.items():
    last = max(ss, key=lambda s: (s['date'], s['slot']))
    w = 0 if int(last['score1']) > int(last['score2']) else 1
    titles[t] = dict(winner=last['cards'][w] or last[f'team{w+1}_key'], league=grp(last['homes'][w]), final_date=last['date'][:10])
F['international_finals_last_bo5plus'] = titles
# 2. PH at internationals: game-number win rate (adaptation), Bo5+ vs Bo3, deciders, sides, durations
def side_stats(filter_league):
    by_game = collections.defaultdict(lambda: [0, 0]); dec = [0, 0]; bo = collections.defaultdict(lambda: [0, 0])
    side = collections.defaultdict(lambda: [0, 0]); wins_d, loss_d = [], []
    after_loss = [0, 0]; after_win = [0, 0]
    for s in I:
        for i in (0, 1):
            if grp(s['homes'][i]) != filter_league or grp(s['homes'][1 - i]) == filter_league: continue
            me = i + 1; prev = None
            n = int(s['score1']) + int(s['score2'])
            for m in s['maps']:
                if m['winner'] not in ('1', '2'): continue
                won = int(m['winner']) == me; g = int(m['game_number'])
                by_game[min(g, 5)][0] += won; by_game[min(g, 5)][1] += 1
                if g == n and int(s['best_of'] or 0) >= 3 and abs(int(s['score1']) - int(s['score2'])) == 1:
                    dec[0] += won; dec[1] += 1
                sd = m['team1_side'].lower() if me == 1 else {'blue': 'red', 'red': 'blue'}.get(m['team1_side'].lower(), '')
                if sd: side[sd][0] += won; side[sd][1] += 1
                d = dur(m)
                if d: (wins_d if won else loss_d).append(d)
                if prev is not None:
                    t = after_win if prev else after_loss; t[0] += won; t[1] += 1
                prev = won
            bo[int(s['best_of'] or 0)][0] += (int(s['score1']) > int(s['score2'])) == (i == 0); bo[int(s['best_of'] or 0)][1] += 1
    med = lambda x: sorted(x)[len(x)//2] if x else None
    return dict(map_wr_by_game={g: dict(wr=round(v[0]/v[1], 3), n=v[1], ci=ci(*v)) for g, v in sorted(by_game.items())},
                decider_maps=dict(wr=round(dec[0]/dec[1], 3) if dec[1] else None, n=dec[1], ci=ci(*dec)),
                series_wr_by_best_of={b: dict(wr=round(v[0]/v[1], 3), n=v[1]) for b, v in sorted(bo.items()) if v[1]},
                side_wr={k: dict(wr=round(v[0]/v[1], 3), n=v[1]) for k, v in side.items()},
                median_win_s=med(wins_d), median_loss_s=med(loss_d),
                after_map_win=dict(wr=round(after_win[0]/after_win[1], 3), n=after_win[1]) if after_win[1] else None,
                after_map_loss=dict(wr=round(after_loss[0]/after_loss[1], 3), n=after_loss[1], ci=ci(*after_loss)) if after_loss[1] else None)
F['at_internationals'] = {g: side_stats(g) for g in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG')}
# 3. Domestic league profiles (main stages, 2021+ for comparability)
prof = {}
for lg in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG'):
    ss = [s for s in D if s['league'] == lg and s['year'] >= '2021']
    ms = [m for s in ss for m in s['maps'] if m['winner'] in ('1', '2')]
    ds = [d for d in map(dur, ms) if d]
    blue = [((m['team1_side'].lower() == 'blue') == (m['winner'] == '1')) for m in ms if m['team1_side'].lower() in ('blue', 'red')]
    seasons = collections.defaultdict(list)
    for s in ss: seasons[s['tournament']].append(s)
    # parity: spread of regular-season series win% per team; hero pool: distinct heroes picked per season / maps
    spreads, pools, top3 = [], [], []
    for t, x in seasons.items():
        wr = collections.defaultdict(lambda: [0, 0])
        for s in x:
            if s['stage'] != 'Regular Season': continue
            w = 1 if int(s['score1']) > int(s['score2']) else 2
            for k in (1, 2): wr[s[f'team{k}_key'].casefold()][0] += (w == k); wr[s[f'team{k}_key'].casefold()][1] += 1
        v = [a/b for a, b in wr.values() if b >= 5]
        if len(v) >= 6:
            mu = sum(v)/len(v); spreads.append((sum((q-mu)**2 for q in v)/len(v))**.5)
        heroes = collections.Counter(h for s in x for m in s['maps'] for h in (m['team1_picks'] + '|' + m['team2_picks']).split('|') if h)
        nm = sum(1 for s in x for m in s['maps'] if m['team1_picks'])
        if nm >= 50:
            pools.append(len(heroes))
            top3.append(sum(c for _, c in heroes.most_common(10)) / (nm * 10))
    sweep = [s for s in ss if int(s['best_of'] or 0) == 3]
    prof[lg] = dict(series=len(ss), maps=len(ms), median_game_s=sorted(ds)[len(ds)//2] if ds else None,
                    share_under_15min=round(sum(d < 900 for d in ds)/len(ds), 3) if ds else None,
                    blue_side_wr=round(sum(blue)/len(blue), 3) if blue else None, blue_n=len(blue),
                    bo3_sweep_rate=round(sum(1 for s in sweep if abs(int(s['score1'])-int(s['score2'])) == 2)/len(sweep), 3) if sweep else None,
                    win_pct_spread=round(sum(spreads)/len(spreads), 3) if spreads else None,
                    heroes_per_season=round(sum(pools)/len(pools), 1) if pools else None,
                    top10_hero_pick_share=round(sum(top3)/len(top3), 3) if top3 else None)
F['domestic_profiles_2021plus'] = prof
# 4. Drafting at internationals: do PH teams play heroes that later spread? share of PH international picks that were
#    rare in other leagues' previous 60 days but common there in the next 60 days ("ahead of meta").
import datetime as dt
picks = []  # (date, league, hero)
for s in D:
    if not s['date']: continue
    d = dt.date.fromisoformat(s['date'][:10])
    for m in s['maps']:
        for k in (1, 2):
            lg = grp(s['homes'][k-1]) if s['kind'] == 'international' else grp(s['league'])
            for h in m[f'team{k}_picks'].split('|'):
                if h: picks.append((d, lg, h.casefold(), s['kind']))
def share(lg_set, start, end):
    c = collections.Counter(h for d, lg, h, _ in picks if lg in lg_set and start <= d < end); n = sum(c.values()) or 1
    return c, n
ahead = {}
for g in ('MPL PH', 'MPL ID', 'MPL MY'):
    tot = hits = 0
    for t in sorted({s['tournament'] for s in I}):
        ts = [s for s in I if s['tournament'] == t and s['date']]
        if not ts: continue
        d0 = min(dt.date.fromisoformat(s['date'][:10]) for s in ts); d1 = max(dt.date.fromisoformat(s['date'][:10]) for s in ts)
        mine = collections.Counter(h for d, lg, h, k in picks if k == 'international' and lg == g and d0 <= d <= d1)
        others = {'MPL PH', 'MPL ID', 'MPL MY', 'MPL SG'} - {g}
        before, nb = share(others, d0 - dt.timedelta(days=60), d0)
        after, na = share(others, d1 + dt.timedelta(days=1), d1 + dt.timedelta(days=90))
        for h, c in mine.items():
            if c < 3: continue
            tot += 1
            if before[h]/nb < 0.01 and after[h]/na >= 0.02: hits += 1
    ahead[g] = dict(signature_heroes=tot, later_spread_to_other_leagues=hits, rate=round(hits/tot, 3) if tot else None)
F['ahead_of_meta'] = ahead
(HERE / 'findings.json').write_text(json.dumps(F, indent=1), encoding='utf-8')
print(json.dumps(F, indent=1))
# 5. Checks on the headline patterns: bootstrap CIs for differences
rng = random.Random(20261205)
def boot_diff(a, b, stat, n=2000):
    vals = sorted(stat([rng.choice(a) for _ in a]) - stat([rng.choice(b) for _ in b]) for _ in range(n))
    return [round(vals[int(.025*n)], 3), round(vals[int(.975*n)], 3)]
med = lambda x: sorted(x)[len(x)//2]
mean = lambda x: sum(x)/len(x)
durs = {lg: [d for s in D if s['league'] == lg and s['year'] >= '2021' for m in s['maps'] if m['winner'] in ('1','2') for d in [dur(m)] if d]
        for lg in ('MPL PH', 'MPL ID', 'MPL MY', 'MPL SG')}
others = durs['MPL ID'] + durs['MPL MY'] + durs['MPL SG']
F['check_ph_longer_games'] = dict(ph_median=med(durs['MPL PH']), others_median=med(others),
    diff_median_s_ci=boot_diff(durs['MPL PH'], others, med, 1000),
    ph_share_under_15=round(mean([d < 900 for d in durs['MPL PH']]), 3), others_share_under_15=round(mean([d < 900 for d in others]), 3))
# bounce-back: map after a lost map, PH vs ID/MY/SG at internationals, and the dip vs after a win
def seq(lg):
    after_l, after_w = [], []
    for s in I:
        for i in (0, 1):
            if grp(s['homes'][i]) != lg or grp(s['homes'][1-i]) == lg: continue
            prev = None
            for m in s['maps']:
                if m['winner'] not in ('1','2'): continue
                won = int(m['winner']) == i + 1
                if prev is not None: (after_w if prev else after_l).append(won)
                prev = won
    return after_l, after_w
pl, pw = seq('MPL PH'); rest_l, rest_w = [], []
for lg in ('MPL ID', 'MPL MY', 'MPL SG'):
    a, b = seq(lg); rest_l += a; rest_w += b
F['check_bounce_back'] = dict(ph_after_loss=round(mean(pl), 3), n=len(pl), rest_after_loss=round(mean(rest_l), 3), n_rest=len(rest_l),
    diff_ci=boot_diff(pl, rest_l, mean), ph_dip=round(mean(pw) - mean(pl), 3), rest_dip=round(mean(rest_w) - mean(rest_l), 3),
    note='Descriptive; stronger teams win more maps in any state, so part of this is just PH being stronger.')
(HERE / 'findings.json').write_text(json.dumps(F, indent=1), encoding='utf-8')
