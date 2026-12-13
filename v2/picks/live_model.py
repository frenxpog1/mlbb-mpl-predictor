"""Live series model (round 17, 2026-12-05). Chance that team A wins the next map and the series, during a series.

From v2/:
  python -I picks/live_model.py --pre 0.62 --bo 5 --score 1-1 [--side blue|red] [--a "5 heroes" --b "5 heroes"]
--pre   pre-series chance for team A (e.g. m8_matrix.csv bo5_p_a, or the domestic model)
--score maps won so far, A-B;  --side A's side next map (blue picks first); omit if unknown
--a/--b the locked draft of the next map (both, 5 heroes each); omit before the draft.
--prev-minutes / --last  length of the previous map in minutes (e.g. 12.5) and who won it (A or B); optional.
--exact   also print the chance of each final series score. Round 127: in Bo3 later maps use a Beta 'urn'
  (kappa 10: the true map chance is uncertain and learned from the maps played), which matches the real 2-0 sweep
  rate (59% vs 58% predicted; independent maps said 54%) and improves exact-score log loss -0.0026 (CI excludes 0,
  domestic 2023-26). Bo5/Bo7 keep independent maps (urn was +0.008, n.s. worse there).
  Round 102: a team that just lost a quick stomp (<16 min, strongest under ~13) wins the next map less often than
  the score alone says; a long, close loss carries no penalty. Domestic 2023-26 -0.0019 map log loss (CI excludes 0).
Coefficients: picks/live_model.json (fitted on 6,600+ MPL maps). Tested 2023-26 (rolling, 4,606 maps):
without draft map 61.7% / series 71.0%, with draft map 62.3% / series 71.7%; predicted vs actual within ~2 pts.
"""
import argparse, json, math, sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'picks'))
from draft_helper import series_p, win_from, map_p, sg, check_live  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pre', type=float, required=True); ap.add_argument('--bo', type=int, default=3)
    ap.add_argument('--score', default='0-0'); ap.add_argument('--side', choices=['blue', 'red'])
    ap.add_argument('--a', default=''); ap.add_argument('--b', default='')
    ap.add_argument('--prev-minutes', type=float); ap.add_argument('--last', choices=['A', 'B'])
    ap.add_argument('--exact', action='store_true'); a = ap.parse_args()
    cfg = json.loads((V / 'picks/live_model.json').read_text())
    try:
        sa, sb = (int(x) for x in a.score.split('-')); need = check_live(a.pre, a.bo, sa, sb)
    except ValueError as err: sys.exit(f'invalid input: {err}')
    if bool(a.a) != bool(a.b): sys.exit('give the locked draft of both sides (--a and --b, 5 heroes each), or neither')
    if (a.prev_minutes is None) != (a.last is None): sys.exit('give both --prev-minutes and --last, or neither')
    dm = None if a.prev_minutes is None else (1 if a.last == 'B' else -1) * max(0., (16 - a.prev_minutes) / 4)
    sfx = '' if dm is None else '_prev_map'
    mp = map_p(a.pre, a.bo); z = math.log(mp / (1 - mp)); s = {'blue': 1, 'red': -1}.get(a.side, 0)
    c = cfg['coefs_without_draft' + sfx]; p = sg(c[0] + c[1] * z + c[2] * (sa - sb) + c[3] * s + (c[4] * dm if dm is not None else 0)); label = 'no draft yet'
    if a.a and a.b:
        sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))
        from draft_features import load_maps, walk
        maps = load_maps()
        EX = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'  # round 53: extra events feed hero stats
        if EX.exists(): maps = sorted(maps + load_maps(EX), key=lambda m: (m['day'], m['sid'], m['g']))
        _, st = walk(maps, hero_half=cfg['hero_half'], pair_half=cfg['pair_half'], shrink=tuple(cfg.get('shrink', (5, 3, 3))))
        A = [h.strip().casefold() for h in a.a.split(',') if h.strip()]; B = [h.strip().casefold() for h in a.b.split(',') if h.strip()]
        if len(A) != 5 or len(B) != 5: sys.exit('give 5 heroes for each side')
        f = st.features(A, B, maps[-1]['day'] + 1); c = cfg['coefs_with_draft' + sfx]
        p = sg(c[0] + c[1] * z + c[2] * (sa - sb) + c[3] * s + c[4] * f[0] + c[5] * f[1] + (c[6] * dm if dm is not None else 0)); label = f'draft form {f[0]:+.2f}, counters {f[1]:+.2f}'
    ser = p * win_from(mp, need - sa - 1, need - sb) + (1 - p) * win_from(mp, need - sa, need - sb - 1)
    if dm is not None: label += f', previous map {a.prev_minutes:g} min won by {a.last}'
    print(f'Bo{a.bo} at {sa}-{sb} ({label}): A wins next map {p:.1%}, A wins series {ser:.1%}')
    if a.exact:
        d = exact_scores(p, mp, sa, sb, need, cfg.get('exact_kappa_bo3', 10) if a.bo == 3 else None, series=ser)
        print('Final score (A-B): ' + ', '.join(f'{x}-{y} {v:.1%}' for (x, y), v in sorted(d.items(), key=lambda t: (-t[0][0] + t[0][1]))))


def exact_scores(p, q, sa, sb, need, kappa=None, series=None):
    """Chance of each final score. Next map p; later maps independent at q, or a Beta(kappa q, kappa (1-q)) urn
    updated by every map played (kappa given). Round 477 (audit P1): with `series` (the printed series chance) the
    A-win scores are rescaled to sum to it and the B-win scores to 1 - it, so the series chance and the exact scores
    come from ONE distribution (urn shape, independent-maps series chance). Tested in
    research/.../exact_reconcile.py: exact-score log loss same as the urn (+0.0002, CI -0.0011..+0.0013, Bo3 2023-26)
    and series log loss unchanged."""
    out = {}
    def go(a, b, wa, wb, pr, first):
        if a == need or b == need: out[(a, b)] = out.get((a, b), 0) + pr; return
        r = p if first else (q if kappa is None else (kappa * q + wa) / (kappa + wa + wb))
        go(a + 1, b, wa + 1, wb, pr * r, False); go(a, b + 1, wa, wb + 1, pr * (1 - r), False)
    go(sa, sb, sa, sb, 1., True)
    if series is not None:
        ua = sum(v for (x, y), v in out.items() if x > y); ub = 1 - ua
        if ua > 0 and ub > 0:
            out = {k: v * (series / ua if k[0] > k[1] else (1 - series) / ub) for k, v in out.items()}
    return out


if __name__ == '__main__':
    main()
