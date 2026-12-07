"""Round 44: published preseason power rankings vs the model's season-start ratings (2026-12-06).
Only a few genuinely pre-season rankings could be found (free articles): MPL PH S15 (Hotspawn, 2025-02-27, the day
before week 1), MPL PH S17 (Hotspawn 2026-04-02; TheGame.ph 2026-03-23), MPL MY S17 (Hotspawn 2026-04-03). Others
found were mid-season or roster lists. Too few for a held-out model test, so a descriptive check: Spearman rank
correlation with each team's regular-season map win share, for (a) the article ranking, (b) the model's start rating
(own-league Elo, frozen settings, rating at the team's first series), (c) the average of (a) and (b) ranks.
Also each team's first 5 series: article favourite vs model favourite accuracy.
"""
import collections, json, itertools
from common import HERE, OWN, events
import backtest as bt
from statistics import correlation
RANK = {  # lower = stronger; ties share the average rank
 'MPL/Philippines/Season 15': {'hotspawn': {'onic philippines': 1, 'team falcons ph': 2, 'team liquid ph': 3.5, 'aurora gaming ph': 3.5,
        'omega esports': 5, 'tnc pro team': 6, 'ap.bren': 7, 'twisted minds ph': 8}},
 'MPL/Philippines/Season 17': {'hotspawn': {'aurora gaming ph': 1, 'team liquid ph': 2, 'team falcons ph': 3, 'tnc pro team': 4, 'onic philippines': 5,
        'twisted minds ph': 6, 'omega esports': 7, 'ap.bren': 8},
                              'thegame': {'aurora gaming ph': 1.5, 'team liquid ph': 1.5, 'team falcons ph': 3, 'twisted minds ph': 4, 'onic philippines': 5,
        'tnc pro team': 6, 'ap.bren': 7.5, 'omega esports': 7.5}},
 'MPL/Malaysia/Season 17': {'hotspawn': {'selangor red giants': 1, 'ac esports': 2, 'rrq tora': 3, 'team flash': 4, 'invictus gaming': 5,
        'bigetron my by vit': 6, 'team vamos': 7, 'team rey': 8}}}
ev = events(); out = {}
def ranks(d, rev=False):
    s = sorted(d, key=lambda k: d[k], reverse=rev); r = {}
    for v, grp in itertools.groupby(s, key=lambda k: d[k]):
        grp = list(grp); base = len(r)
        for k in grp: r[k] = base + (len(grp) + 1) / 2
    return r
for T, arts in RANK.items():
    L = next(e['league'] for e in ev if e['tournament'] == T)
    eng = bt.Engine(scope='league', league=L, **OWN[L]); start = {}; first = collections.Counter(); fav = collections.defaultdict(lambda: [0, 0, 0])
    w = collections.Counter(); n = collections.Counter()
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['tournament'] == T:
                names = [t.split('|', 1)[1] for t in e['teams']]
                for i in (0, 1):
                    start.setdefault(names[i], eng.team(e, i))
                if e['s1'] != e['s2'] and min(first[names[0]], first[names[1]]) < 5:
                    y = e['s1'] > e['s2']; mfav = eng.predict(e) > .5
                    for a, art in arts.items():
                        afav = art[names[0]] < art[names[1]] if art[names[0]] != art[names[1]] else mfav
                        fav[a][0] += afav == y; fav[a][2] += 1
                    fav['model'][0] += mfav == y; fav['model'][2] += 1
                if 'regular' in e['sid'].lower() or True:
                    for i in (0, 1):
                        w[names[i]] += sum(x == i + 1 for x in e['maps']); n[names[i]] += len(e['maps'])
        for e in g:
            if e['tournament'] == T:
                for t in e['teams']: first[t.split('|', 1)[1]] += 1
            eng.update(e)
    share = {t: w[t] / n[t] for t in n}; teams = sorted(share)
    res = {}
    actual = [share[t] for t in teams]
    res['model_start'] = round(correlation([ranks(start, True)[t] for t in teams], [ranks(share, True)[t] for t in teams]), 2)
    for a, art in arts.items():
        res[a] = round(correlation([art[t] for t in teams], [ranks(share, True)[t] for t in teams]), 2)
        mr = ranks(start, True); res[a + '+model'] = round(correlation([(art[t] + mr[t]) / 2 for t in teams], [ranks(share, True)[t] for t in teams]), 2)
    res['first5_favourite_correct'] = {k: f'{v[0]}/{v[2]}' for k, v in fav.items()}
    out[T] = res
out['note'] = 'Spearman = correlation of ranks with the final map-win-share rank (1 = perfect). Whole tournament incl. playoffs.'
(HERE / 'out_preseason_rankings.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
