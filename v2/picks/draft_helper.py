"""Live draft helper (2026-12-05). Uses the round-11/13 draft signal: hero form + hero-vs-hero counters.
All numbers come from every MPL/international map in the Mac snapshot up to its last day (Liquipedia maps.csv),
plus the extra-event layer (MDL, Snapdragon/ESL, MCT, SEA Games...) since round 53 (2026-12-06; --no-extra = old way).

From v2/:
  python -I picks/draft_helper.py form [--top 25]
      heroes ranked by recent win rate (half-life 90 days), with how many (decayed) games it rests on
  python -I picks/draft_helper.py counter --enemy "Lancelot,Chou,..." [--exclude "bans,own picks"] [--top 15]
      best answers to the enemy's picks so far: each hero's mean edge against them + its form
  python -I picks/draft_helper.py draft --a "5 heroes" --b "5 heroes" [--pre 0.6] [--bo 3] [--score 1-0] [--a-blue]
      chance team A wins this map (and the series from this score), given the pre-series chance for A (--pre,
      e.g. from m8_matrix.csv bo3_p_a; default 0.5) and the draft. Coefficients: picks/draft_model.json.
Hero names as Liquipedia writes them, case-insensitive (e.g. "x.borg", "yu zhong").
Edges are small: a strong draft moves a map by a few points, it does not decide it. Counter lists hide heroes with <10 games against the enemy picks; treat <30 games as noise.
"""
import argparse, json, math, sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))
from draft_features import load_maps, walk, lg, SNAP  # noqa: E402

sg = lambda x: 1 / (1 + math.exp(-x))


LIVE_FORMATS = (1, 3, 5, 7)


def check_live(pre, bo, sa=0, sb=0):
    """Round 482 (audit 2 bug 7): reject impossible inputs instead of printing 100%: pre must be strictly between
    0 and 1, best-of one of 1/3/5/7, scores whole numbers >= 0 that do not already decide the series."""
    if isinstance(pre, bool) or not isinstance(pre, (int, float)) or pre != pre or not 0 < pre < 1:
        raise ValueError(f'pre-series chance must be strictly between 0 and 1, got {pre!r}')
    if bo not in LIVE_FORMATS: raise ValueError(f'best-of must be one of {LIVE_FORMATS}, got {bo!r}')
    if any(not isinstance(x, int) or isinstance(x, bool) or x < 0 for x in (sa, sb)): raise ValueError(f'bad score {sa!r}-{sb!r}')
    need = bo // 2 + 1
    if sa >= need or sb >= need: raise ValueError(f'score {sa}-{sb} already decides a Bo{bo}')
    return need


def series_p(p, bo):
    if bo not in LIVE_FORMATS: raise ValueError(f'best-of must be one of {LIVE_FORMATS}, got {bo!r}')
    need = bo // 2 + 1
    return sum(math.comb(need - 1 + k, k) * p ** need * (1 - p) ** k for k in range(need))


def win_from(p, na, nb):
    if na <= 0: return 1.
    if nb <= 0: return 0.
    return p * win_from(p, na - 1, nb) + (1 - p) * win_from(p, na, nb - 1)


def map_p(ps, bo):
    check_live(ps, bo)
    if bo == 1: return ps  # Bo1: the series is the map (round 482)
    lo, hi = 1e-4, 1 - 1e-4
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if series_p(mid, bo) < ps else (lo, mid)
    return (lo + hi) / 2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['form', 'counter', 'draft'])
    ap.add_argument('--top', type=int, default=20); ap.add_argument('--enemy', default=''); ap.add_argument('--exclude', default='')
    ap.add_argument('--a', default=''); ap.add_argument('--b', default=''); ap.add_argument('--pre', type=float, default=.5)
    ap.add_argument('--bo', type=int, default=3); ap.add_argument('--score', default='0-0'); ap.add_argument('--a-blue', action='store_true')
    ap.add_argument('--snapshot', default=str(V / 'data/multi_league/mac_update_2026-12-06/liquipedia_2026-12-05'))
    ap.add_argument('--extra', default=str(V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'))
    ap.add_argument('--no-extra', action='store_true'); a = ap.parse_args()
    maps = load_maps(Path(a.snapshot))
    if not a.no_extra and Path(a.extra).exists(): maps = sorted(maps + load_maps(Path(a.extra)), key=lambda m: (m['day'], m['sid'], m['g']))
    cfg = json.loads((V / ('picks/draft_model_core_only_2026-12-05.json' if a.no_extra else 'picks/draft_model.json')).read_text())
    _, st = walk(maps, hero_half=cfg['hero_half'], pair_half=cfg['pair_half'], shrink=tuple(cfg.get('shrink', (5, 3, 3))))
    day = maps[-1]['day'] + 1; heroes = sorted({h for m in maps for h in m['a'] + m['b']})
    canon = {h.casefold(): h for h in heroes}
    names = lambda s: [canon.get(x.strip().casefold(), x.strip()) for x in s.split(',') if x.strip()]
    unknown = [h for h in names(a.enemy) + names(a.a) + names(a.b) + names(a.exclude) if h not in heroes]
    if unknown: print('not found (check spelling):', unknown)
    import datetime as dt
    print(f'data up to {dt.date.fromordinal(maps[-1]["day"])}, {len(maps)} maps')
    if a.cmd == 'form':
        rows = sorted(((st.hero_rate(h, day), h) for h in heroes), key=lambda r: -r[0][0])
        rows = [r for r in rows if r[0][1] >= 10][:a.top]
        for (rate, g), h in rows: print(f'{h:18s} recent win rate {rate:5.1%}   (~{g:4.0f} recent games)')
    elif a.cmd == 'counter':
        enemy = [h for h in names(a.enemy) if h in heroes]; excl = set(enemy) | set(names(a.exclude))
        c = cfg['coefs']; out = []
        for h in heroes:
            if h in excl: continue
            edges = [st.pair_rate(h, e, day) for e in enemy]
            edge = sum(lg(r) for r, _ in edges) / max(1, len(edges)); games = sum(g for _, g in edges)
            score = c[5] * edge / 5 + c[4] * lg(st.hero_rate(h, day)[0])  # one hero's share of the map logit
            out.append((score, h, edge, games, st.hero_rate(h, day)[0]))
        for score, h, edge, games, form in [o for o in sorted(out, reverse=True) if o[3] >= 10][:a.top]:
            print(f'{h:18s} map edge {100 * (sg(score) - .5):+5.1f} pts   vs enemy {100 * (sg(edge) - .5):+5.1f}   form {form:5.1%}   (~{games:4.0f} games vs them)')
    else:
        A, B = [h for h in names(a.a)], [h for h in names(a.b)]
        if len(A) != 5 or len(B) != 5: sys.exit('give 5 heroes for each side')
        f = st.features(A, B, day); c = cfg['coefs']
        sa, sb = (int(x) for x in a.score.split('-')); mp = map_p(a.pre, a.bo)
        z0 = c[0] + c[1] * lg(mp) + c[2] * (sa - sb) + c[3] * (1 if a.a_blue else -1)
        p0, p = sg(z0), sg(z0 + c[4] * f[0] + c[5] * f[1]); need = a.bo // 2 + 1
        ser = lambda q: q * win_from(mp, need - sa - 1, need - sb) + (1 - q) * win_from(mp, need - sa, need - sb - 1)
        print(f'draft edge for A: form {f[0]:+.2f}, counters {f[1]:+.2f}')
        print(f'map: A {p0:.1%} before the draft -> {p:.1%} with it')
        print(f'series (Bo{a.bo}, {sa}-{sb}): A {ser(p0):.1%} -> {ser(p):.1%}')


if __name__ == '__main__':
    main()
