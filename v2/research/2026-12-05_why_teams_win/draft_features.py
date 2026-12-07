"""Walk-forward draft features (shared by round 13 scripts and the draft helper), 2026-12-05.
Each map sees only maps from earlier days. Decayed (exponential, half-life in days) counts.
  form    : sum over 5 picks of logit(hero's shrunk recent win rate)            -> team1 minus team2
  counter : mean over 25 cross pairs of logit(shrunk win rate of my hero vs their hero)
  synergy : mean over 10 own pairs of logit(shrunk win rate of the pair together), team1 minus team2
"""
import csv, math
import datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-05/liquipedia_2026-12-05'
lg = lambda p: math.log(p / (1 - p))


class Dec:
    def __init__(self, half):
        self.k = math.log(2) / half; self.v = {}

    def get(self, key, day):
        if key not in self.v: return 0., 0.
        w, g, d = self.v[key]; f = math.exp(-self.k * (day - d)); return w * f, g * f

    def add(self, key, day, win):
        w, g = self.get(key, day); self.v[key] = (w + win, g + 1, day)


def rd(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def load_maps(snap=SNAP):
    S = {s['series_id']: s for s in rd(snap / 'series.csv')}
    maps = []
    for m in rd(snap / 'maps.csv'):
        s = S.get(m['series_id'])
        a = [h.strip().casefold() for h in m['team1_picks'].split('|') if h.strip()]; b = [h.strip().casefold() for h in m['team2_picks'].split('|') if h.strip()]
        if not s or not s['date'] or m['winner'] not in ('1', '2') or len(a) != 5 or len(b) != 5: continue
        maps.append(dict(sid=m['series_id'], g=int(m['game_number']), day=dt.date.fromisoformat(s['date'][:10]).toordinal(),
                         a=a, b=b, y=int(m['winner'] == '1'), side=m['team1_side'].lower()))
    maps.sort(key=lambda m: (m['day'], m['sid'], m['g']))
    return maps


class State:
    def __init__(self, hero_half=90, pair_half=365, syn_half=365, shrink=(5, 3, 3)):
        self.hero, self.pair, self.syn = Dec(hero_half), Dec(pair_half), Dec(syn_half); self.s = shrink

    def hero_rate(self, h, d):
        w, g = self.hero.get(h, d); return (w + self.s[0]) / (g + 2 * self.s[0]), g

    def pair_rate(self, x, y, d):
        w, g = self.pair.get((x, y), d); return (w + self.s[1]) / (g + 2 * self.s[1]), g

    def syn_rate(self, x, y, d):
        w, g = self.syn.get(tuple(sorted((x, y))), d); return (w + self.s[2]) / (g + 2 * self.s[2]), g

    def features(self, a, b, d):
        form = lambda hs: sum(lg(self.hero_rate(h, d)[0]) for h in hs)
        syn = lambda hs: sum(lg(self.syn_rate(x, y, d)[0]) for i, x in enumerate(hs) for y in hs[i + 1:]) / 10
        cnt = sum(lg(self.pair_rate(x, y, d)[0]) for x in a for y in b) / 25
        return [form(a) - form(b), cnt, syn(a) - syn(b)]

    def update(self, a, b, y, d):
        for hs, win in ((a, y), (b, 1 - y)):
            for h in hs: self.hero.add(h, d, win)
            for i, x in enumerate(hs):
                for z in hs[i + 1:]: self.syn.add(tuple(sorted((x, z))), d, win)
        for x in a:
            for z in b:
                self.pair.add((x, z), d, y); self.pair.add((z, x), d, 1 - y)


def walk(maps, **kw):
    """(sid, game) -> features, strict: a day's maps see only earlier days. Returns (features, final state)."""
    st = State(**kw); feat = {}; pending = []; cur = None
    for m in maps:
        if m['day'] != cur:
            for p in pending: st.update(*p)
            pending = []; cur = m['day']
        feat[(m['sid'], m['g'])] = st.features(m['a'], m['b'], m['day'])
        pending.append((m['a'], m['b'], m['y'], m['day']))
    for p in pending: st.update(*p)
    return feat, st
