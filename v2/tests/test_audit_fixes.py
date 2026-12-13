"""Round 478: regression tests for the audit fixes. Run from v2/: python3 -I tests/test_audit_fixes.py
(no pytest needed; also collected by pytest)."""
import json, subprocess, sys, tempfile
from pathlib import Path
V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'tools')); sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))


def test_one_tournament_is_insufficient():
    import prospective_test as pt
    r = pt.cluster_test({'t1': [-0.00017] * 30}, 30)
    assert r['status'] == 'insufficient evidence'
    assert pt.label(r, checkpoint='C1-S19') == 'insufficient evidence'


def test_no_pass_without_checkpoint():
    import prospective_test as pt
    r = pt.cluster_test({f't{i}': [-0.05 + 0.001 * i, -0.04] * 20 for i in range(6)}, 30); pt.holm({'a': r})
    assert 'PASS' not in pt.label(r, checkpoint=None)
    assert pt.label(r, checkpoint='C1-S19') == 'PASS'


def test_freeze_tamper_and_late_freeze():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'p.csv'; f.write_text('a,b\n1,2\n')
        run = lambda *a: subprocess.run([sys.executable, '-I', str(V / 'tools/freeze_predictions.py'), *a, '--ledger', d + '/L'], capture_output=True, text=True)
        assert run('freeze', '--event', 'x', '--first-match', '2099-01-01T00:00:00Z', '--files', str(f)).returncode == 0
        assert run('verify').returncode == 0
        assert run('freeze', '--event', 'late', '--first-match', '2000-01-01T00:00:00Z', '--files', str(f)).returncode != 0
        next(Path(d, 'L').glob('*/p.csv')).write_text('changed')
        assert run('verify').returncode != 0


def test_loader_flags():
    from common import events
    ev = events()
    unknown = [e for e in ev if not e['maps_known']]
    assert len(unknown) > 400                       # series without observed map winners are flagged
    assert all(e['bo'] in (0, 1, 2, 3, 5, 7) for e in ev)
    inf = [e for e in ev if e['bo_inferred']]
    assert all(max(e['s1'], e['s2']) == e['bo'] // 2 + 1 for e in inf)   # inferred format matches the score


def test_order_independent_update():
    import backtest as bt
    from kalman_ml import Kalman
    base = dict(day='2024-01-01', order=0, sid='x', tournament='T', kind='domestic', league='MPL PH', season='',
                bo=3, s1=2, s2=1, teams=['T|a', 'T|b'], players=[[], []], homes=['MPL PH'] * 2, maps_known=False)
    out = []
    for maps in ([1, 1, 2], [1, 2, 1], [2, 1, 1]):
        for M in (bt.Engine(scope='league', league='MPL PH', k=24, regress=0.7), Kalman(regress=0.7, v_known=.15, v_unknown=.5, q=0)):
            e = dict(base, maps=maps); M.update(e); out.append((type(M).__name__, round(M.predict(dict(base, maps=maps)), 10)))
    assert len({o for o in out if o[0] == 'Engine'}) == 1 and len({o for o in out if o[0] == 'Kalman'}) == 1


def test_no_future_home_league():
    import build, inspect
    src = inspect.getsource(build.load)
    assert 'k[2] < t0' in src                      # only domestic tournaments that started earlier


def test_mlbbpred_reexports_are_the_same_objects():
    sys.path.insert(0, str(V))
    import mlbbpred as mp, backtest as bt, kalman_ml, season_start
    assert mp.Engine is bt.Engine and mp.Kalman is kalman_ml.Kalman and mp.EBKalman is season_start.EBKalman
    assert abs(mp.series_p(mp.inv_series(0.7, 2), 3) - 0.7) < 1e-6


def test_run_frozen_refuses_changed_or_unknown_files():
    sys.path.insert(0, str(V))
    import mlbbpred.frozen as fz
    try: fz.run_frozen('rolling_eval.py', 'x'); assert False
    except ValueError: pass
    old = fz.FROZEN['persistent_anchor.py']; fz.FROZEN['persistent_anchor.py'] = '00000000'
    try: fz.run_frozen('persistent_anchor.py', 'out = dict('); assert False
    except RuntimeError: pass
    finally: fz.FROZEN['persistent_anchor.py'] = old


def test_frozen_md5s_match_preregistration():
    import hashlib
    sys.path.insert(0, str(V))
    from mlbbpred.frozen import FROZEN
    from mlbbpred.paths import RD
    for f, m in FROZEN.items(): assert hashlib.md5((RD / f).read_bytes()).hexdigest().startswith(m), f


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('ok', n)


def test_exact_scores_sum_to_printed_series_odds():
    """Round 480: every exact-score table (live tools and the M8 viewing pack) sums to the printed series chance."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'picks'))
    from live_model import exact_scores
    for q in (.3, .5, .62, .8):
        for need, kap, ser in ((2, 10, .71), (3, None, .66), (2, 10, .2)):
            e = exact_scores(q, q, 0, 0, need, kap, series=ser)
            assert abs(sum(v for k, v in e.items() if k[0] > k[1]) - ser) < 1e-12 and abs(sum(e.values()) - 1) < 1e-12
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'picks', 'm8_viewing_pack.py')).read()
    assert "series=float(r['bo3_p_a'])" in src and "series=float(r['bo5_p_a'])" in src
