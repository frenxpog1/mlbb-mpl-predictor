"""M8 live poller (round 227, 2026-12-07). Data: MLBBHub (mpl.mlbbhub.com).

Polls https://mpl.mlbbhub.com/api/v2/live (at most once per 60 s, with If-None-Match), fetches /matches/{id} for each
live or upcoming series, and prints: teams, Bo, score, pre-series odds (picks/m8_matrix.csv by team name, else 50%
with a warning) and live odds from the packaged live model (picks/live_model.py: score, next-map side when known,
previous-map length when durationSec is present, locked draft of an unfinished map when 5+5 picks are present).

From v2/:
  python -I picks/m8_live.py --once                 # one poll
  python -I picks/m8_live.py --interval 90          # keep polling (min 60 s); Ctrl-C to stop
  python -I picks/m8_live.py --replay <match.json>  # offline: walk a saved match map by map
  [--pre 0.6]  override the pre-series chance for team A; [--matrix path] other odds matrix
"""
import argparse, csv, json, math, sys, time, urllib.request, urllib.error
from pathlib import Path

V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'picks'))
from draft_helper import win_from, map_p, sg, check_live  # noqa: E402
import importlib.util as _iu  # noqa: E402
_sp = _iu.spec_from_file_location('picks_live_model', V / 'picks/live_model.py'); _lm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_lm)
exact_scores = _lm.exact_scores  # picks/live_model.py (a research/ file has the same name)

BASE = 'https://mpl.mlbbhub.com/api/v2'
CREDIT = 'Data: MLBBHub (mpl.mlbbhub.com)'
UA = 'FrenzPredictionModel-research/1.0 (personal, non-commercial; m8_live poller)'
CFG = json.loads((V / 'picks/live_model.json').read_text())
_etag, _cache, _draft_state = {}, {}, None


def get(path):
    req = urllib.request.Request(BASE + path, headers={'User-Agent': UA, 'Accept': 'application/json'})
    if path in _etag: req.add_header('If-None-Match', _etag[path])
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = json.loads(r.read().decode()); et = r.headers.get('ETag')
            if et: _etag[path] = et
            _cache[path] = body; return body
    except urllib.error.HTTPError as e:
        if e.code == 304: return _cache[path]
        raise


def norm(s): return ''.join(ch for ch in (s or '').casefold() if ch.isalnum())


def load_matrix(path):
    out = {}
    if not Path(path).exists(): return out
    for r in csv.DictReader(open(path)):
        out[(norm(r['team_a']), norm(r['team_b']))] = r
    return out


def pre_odds(mx, a, b, bo):
    """Round 482 (audit 2 bug 2): Bo1 reads map_p_a (there is no bo1 column; every Bo1 used to fall back to 50%).
    A pair that IS in the matrix but lacks the column is an error, not a 50% fallback."""
    check_live(0.5, bo)
    col = 'map_p_a' if bo == 1 else f'bo{bo}_p_a'
    for r, flip in ((mx.get((norm(a), norm(b))), False), (mx.get((norm(b), norm(a))), True)):
        if r is None: continue
        if not r.get(col): raise ValueError(f'odds matrix has {a} vs {b} but no {col} value')
        v = float(r[col]); check_live(v, bo)
        return (1 - v if flip else v), ''
    return 0.5, f'WARNING: {a} vs {b} not in odds matrix, using 50%'


def _old_pre_odds(mx, a, b, bo):  # pre-round-482 lookup, kept only for the regression test
    col = f'bo{bo}_p_a'
    r = mx.get((norm(a), norm(b)))
    if r and r.get(col): return float(r[col]), ''
    r = mx.get((norm(b), norm(a)))
    if r and r.get(col): return 1 - float(r[col]), ''
    return 0.5, f'WARNING: {a} vs {b} not in odds matrix, using 50%'


def draft_state():
    global _draft_state
    if _draft_state is None:
        sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))
        from draft_features import load_maps, walk
        maps = load_maps(); EX = V / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
        if EX.exists(): maps = sorted(maps + load_maps(EX), key=lambda m: (m['day'], m['sid'], m['g']))
        _, st = walk(maps, hero_half=CFG['hero_half'], pair_half=CFG['pair_half'], shrink=tuple(CFG.get('shrink', (5, 3, 3))))
        _draft_state = (st, maps[-1]['day'] + 1)
    return _draft_state


def live_odds(pre, bo, sa, sb, side=0, A=None, B=None, prev_min=None, last=None):
    """Same arithmetic as live_model.main(). Returns (next-map p, series p, label, exact-score dict)."""
    need = check_live(pre, bo, sa, sb)  # round 482: validates pre, format and score
    if (A is None) != (B is None) or (A is not None and (len(A) != 5 or len(B) != 5)): A = B = None  # incomplete draft -> no draft
    dm = None if prev_min is None or last is None else (1 if last == 'B' else -1) * max(0., (16 - prev_min) / 4)
    sfx = '' if dm is None else '_prev_map'
    mp = map_p(pre, bo); z = math.log(mp / (1 - mp))
    c = CFG['coefs_without_draft' + sfx]; p = sg(c[0] + c[1] * z + c[2] * (sa - sb) + c[3] * side + (c[4] * dm if dm is not None else 0)); label = 'no draft'
    if A and B and len(A) == 5 and len(B) == 5:
        st, day = draft_state(); f = st.features(A, B, day); c = CFG['coefs_with_draft' + sfx]
        p = sg(c[0] + c[1] * z + c[2] * (sa - sb) + c[3] * side + c[4] * f[0] + c[5] * f[1] + (c[6] * dm if dm is not None else 0))
        label = f'draft form {f[0]:+.2f}, counters {f[1]:+.2f}'
    if dm is not None: label += f', prev map {prev_min:.1f} min won by {last}'
    ser = p * win_from(mp, need - sa - 1, need - sb) + (1 - p) * win_from(mp, need - sa, need - sb - 1)
    ex = exact_scores(p, mp, sa, sb, need, CFG.get('exact_kappa_bo3', 10) if bo == 3 else None, series=ser)  # R477: one distribution
    return p, ser, label, ex


def tname(t): return (t or {}).get('name', '?') if isinstance(t, dict) else str(t)
def tid(t): return (t or {}).get('id') if isinstance(t, dict) else t


def same_team(t, mt):
    """Game-level team (often only {'id': None, 'label': 'SRG'} in MY data) vs a match team; None if unknown."""
    if not isinstance(t, dict) or not t: return None
    if t.get('id') and mt.get('id'): return t['id'] == mt['id']
    lab = norm(t.get('label') or t.get('name'))
    if not lab: return None
    return lab in {norm(mt.get(k)) for k in ('name', 'shortName', 'slug') if mt.get(k)}


def game_view(m, g):
    """Orient a game to the match's team A: (A won? or None, A side +1/-1/0, A heroes, B heroes, minutes).
    Round 228 fix: game teams/winner may carry only a label (no id), so match by id, else by name/short name/slug."""
    ga = same_team(g.get('teamA'), m['teamA'])
    if ga is None:
        gb = same_team(g.get('teamB'), m['teamA']); ga = (not gb) if gb is not None else True
    ga_is_a = ga
    w = g.get('winner'); a_won = None
    wa = same_team(w, m['teamA']) if isinstance(w, dict) else None
    if g.get('winnerSide') in ('a', 'b'): a_won = (g['winnerSide'] == 'a') == ga_is_a
    elif wa is not None: a_won = wa
    sides = g.get('sides') or {}; s = sides.get('teamA' if ga_is_a else 'teamB'); side = {'blue': 1, 'red': -1}.get(s, 0)
    d = g.get('draft') or {}
    pa = [(h.get('name') or h.get('id') or '').casefold() for h in (d.get('picksA') or []) if isinstance(h, dict)]
    pb = [(h.get('name') or h.get('id') or '').casefold() for h in (d.get('picksB') or []) if isinstance(h, dict)]
    A, B = (pa, pb) if ga_is_a else (pb, pa)
    mins = g['durationSec'] / 60 if g.get('durationSec') else None
    return a_won, side, A, B, mins


def report(m, mx, pre_override=None, upto=None):
    """Print odds for match m. upto: number of finished games to count (replay); None = all finished."""
    a, b, bo = tname(m.get('teamA')), tname(m.get('teamB')), int(m.get('bestOf') or 3)
    pre, warn = (pre_override, '') if pre_override is not None else pre_odds(mx, a, b, bo)
    games = sorted(m.get('games') or [], key=lambda g: g.get('gameNo', 0))
    done = [g for g in games if game_view(m, g)[0] is not None]
    if upto is not None: done = done[:upto]
    sa = sum(1 for g in done if game_view(m, g)[0]); sb = len(done) - sa; need = bo // 2 + 1
    if m.get('status') != 'completed' and max(sa, sb) >= need and upto is None:   # bestOf 'assumed' too low (e.g. Bo7 finals listed as Bo5)
        bo = 2 * max(sa, sb) + 1; need = bo // 2 + 1; print(f'  note: bestOf looks wrong ({m.get("formatSource")}), using Bo{bo}')
    if upto is not None:
        tot = [game_view(m, g)[0] for g in games if game_view(m, g)[0] is not None]; ta = sum(tot); tb = len(tot) - ta
        if max(ta, tb) > need or (m.get('status') == 'completed' and max(ta, tb) < need): bo = 2 * max(ta, tb) - 1; need = bo // 2 + 1
    head = f'{a} vs {b}  Bo{bo}  {sa}-{sb}  [{m.get("status", "?")}]  pre-series {a} {pre:.1%}'
    print(head + (f'  {warn}' if warn else ''))
    if sa >= need or sb >= need:
        print(f'  series over: {a if sa > sb else b} wins {max(sa, sb)}-{min(sa, sb)}'); return
    prev_min = last = None
    if done:
        aw, _, _, _, mins = game_view(m, done[-1])
        if mins is not None: prev_min, last = mins, ('A' if aw else 'B')
    nxt = games[len(done)] if len(games) > len(done) and upto is None else (games[len(done)] if upto is not None and len(games) > len(done) else None)
    side, A, B = 0, None, None
    if nxt is not None:
        _, side, A, B, _ = game_view(m, nxt)
        if not (len(A) == 5 and len(B) == 5): A = B = None
    p0, s0, _, _ = live_odds(pre, bo, sa, sb, side, None, None, prev_min, last)
    print(f'  before draft: {a} wins map {len(done) + 1} {p0:.1%}, series {s0:.1%}' + (f'  (side {"blue" if side > 0 else "red"})' if side else ''))
    if A:
        p, s, label, ex = live_odds(pre, bo, sa, sb, side, A, B, prev_min, last)
        print(f'  after draft ({label}): {a} wins map {len(done) + 1} {p:.1%}, series {s:.1%}')
        print(f'    {a}: {", ".join(A)} | {b}: {", ".join(B)}')
    else:
        _, _, _, ex = live_odds(pre, bo, sa, sb, side, None, None, prev_min, last)
    print('  final score (A-B): ' + ', '.join(f'{x}-{y} {v:.0%}' for (x, y), v in sorted(ex.items(), key=lambda t: (-t[0][0] + t[0][1]))))


def poll(mx, pre_override):
    d = get('/live'); body = d.get('data', d); ids = []
    for key in ('live', 'next'):
        for it in body.get(key) or []:
            mid = it.get('id') or it.get('matchId') if isinstance(it, dict) else it
            if mid: ids.append((key, mid, it))
    print(time.strftime('%Y-%m-%d %H:%M:%S %Z') + f'  live {len(body.get("live") or [])}, next {len(body.get("next") or [])}   {CREDIT}')
    if not ids:
        ev = get('/events/m8'); days = ev.get('days') or []
        up = [t for dd in days for t in dd.get('utc_times', []) if t >= time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())]
        print(f'  no live or upcoming series listed. Next M8 slot (UTC): {up[0] if up else "none listed"}')
    for key, mid, it in ids:
        try: md = get(f'/matches/{mid}'); m = md.get('data', md)
        except Exception as e: print(f'  {key} {mid}: detail failed ({e}); using list entry'); m = it
        print(f'[{key}]', end=' '); report(m, mx, pre_override)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--once', action='store_true'); ap.add_argument('--interval', type=int, default=60)
    ap.add_argument('--replay'); ap.add_argument('--pre', type=float); ap.add_argument('--matrix', default=str(V / 'picks/m8_matrix.csv'))
    a = ap.parse_args(); mx = load_matrix(a.matrix)
    if a.pre is not None:
        try: check_live(a.pre, 3)
        except ValueError as err: sys.exit(f'invalid --pre: {err}')  # round 483: clean refusal, no traceback
    if a.replay:
        d = json.load(open(a.replay)); m = d.get('data', d); m = m.get('match') or m
        n = len([g for g in m.get('games') or [] if game_view(m, g)[0] is not None])
        print(f'REPLAY {Path(a.replay).name}   {CREDIT}')
        for k in range(n + 1): print(f'-- after {k} map(s)'); report(m, mx, a.pre, upto=k)
        return
    iv = max(60, a.interval)
    while True:
        try: poll(mx, a.pre)
        except Exception as e: print(f'poll failed: {e}')
        if a.once: return
        time.sleep(iv)


if __name__ == '__main__':
    main()
