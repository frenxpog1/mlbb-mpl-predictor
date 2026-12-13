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


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('ok', n)
