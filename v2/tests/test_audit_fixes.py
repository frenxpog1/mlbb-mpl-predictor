"""Round 478: regression tests for the audit fixes. Run from v2/: python3 -I tests/test_audit_fixes.py
(no pytest needed; also collected by pytest)."""
import json, subprocess, sys, tempfile
from pathlib import Path
V = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V / 'tools')); sys.path.insert(0, str(V / 'research/2026-12-05_why_teams_win'))


def _fake_s19_events():
    return [dict(league=lg, season='19', day='2027-05-01', order=i, sid=f'lp1-X{lg[-2:]}S19PL-r1m1') for i, lg in enumerate(('MPL PH', 'MPL ID', 'MPL MY'))]


def test_one_tournament_is_insufficient():
    import prospective_test as pt
    r = pt.cluster_test({'t1': [-0.00017] * 30}, 30)
    assert r['status'] == 'insufficient evidence'
    pt.validate_checkpoint('C1-S19', pt.PROSPECTIVE_START, False, _fake_s19_events(), today='2027-12-01')
    assert pt.label(r, checkpoint='C1-S19') == 'insufficient evidence'
    pt.validate_checkpoint(None, pt.PROSPECTIVE_START, False, [])


def test_no_pass_without_checkpoint():
    import prospective_test as pt
    r = pt.cluster_test({f't{i}': [-0.05 + 0.001 * i, -0.04] * 20 for i in range(6)}, 30); pt.holm({'a': r})
    assert 'PASS' not in pt.label(r, checkpoint=None)
    pt.validate_checkpoint('C1-S19', pt.PROSPECTIVE_START, False, _fake_s19_events(), today='2027-12-01')
    assert pt.label(r, checkpoint='C1-S19') == 'PASS'
    pt.validate_checkpoint(None, pt.PROSPECTIVE_START, False, [])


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


# ---- Round 482: regression tests for every bug in Frenx's second audit (2026-12-13) ----
def _expect_exit(fn, *a, **k):
    try: fn(*a, **k)
    except (SystemExit, ValueError, RuntimeError): return True
    raise AssertionError(f'{fn.__name__} accepted {a} {k}')


def test_bug1_bo1_series_is_the_map():
    sys.path.insert(0, str(V)); from mlbbpred import probability as P
    import backtest as bt
    for p in (.6, .7, .8, .9):
        assert P.series_p(p, 1) == p and abs(bt.series_p(p, 1) - p) < 1e-12
        assert abs(P.series_p(p, 3) - (p * p * (3 - 2 * p))) < 1e-12
        assert abs(P.series_p(p, 2) - p * p / (p * p + (1 - p) ** 2)) < 1e-12
    for bad in ((.6, 4), (.6, 0), (1.4, 3), (-0.1, 1), (float('nan'), 3)): _expect_exit(P.series_p, *bad)


def test_bug2_m8_live_bo1_uses_map_column():
    import csv, importlib.util as u
    sp = u.spec_from_file_location('m8l', V / 'picks/m8_live.py'); m = u.module_from_spec(sp); sp.loader.exec_module(m)
    mx = m.load_matrix(V / 'picks/m8_matrix.csv'); rows = list(csv.DictReader(open(V / 'picks/m8_matrix.csv')))
    assert rows
    for r in rows:
        p, w = m.pre_odds(mx, r['team_a'], r['team_b'], 1); assert w == '' and abs(p - float(r['map_p_a'])) < 1e-12
        p, w = m.pre_odds(mx, r['team_b'], r['team_a'], 1); assert abs(p - (1 - float(r['map_p_a']))) < 1e-12
    _expect_exit(m.pre_odds, mx, rows[0]['team_a'], rows[0]['team_b'], 4)


def test_bug3_checkpoints_cannot_be_faked():
    import prospective_test as pt
    ev = _fake_s19_events(); S = pt.PROSPECTIVE_START
    _expect_exit(pt.validate_checkpoint, 'banana', S, False, ev, today='2027-12-01')
    _expect_exit(pt.validate_checkpoint, 'C0-M8', S, False, ev, today='2027-12-01')
    _expect_exit(pt.validate_checkpoint, 'C1-S19', S, True, ev, today='2027-12-01')          # pseudo run
    _expect_exit(pt.validate_checkpoint, 'C1-S19', '2019-01-01', False, ev, today='2027-12-01')  # moved window
    _expect_exit(pt.validate_checkpoint, 'C1-S19', S, False, ev[:2], today='2027-12-01')    # MY S19 missing
    _expect_exit(pt.validate_checkpoint, 'C1-S19', S, False, [dict(e, sid='lp1-XS19RS-r1m1') for e in ev], today='2027-12-01')  # no playoffs
    _expect_exit(pt.validate_checkpoint, 'C3-2028', S, False, ev, today='2028-06-01')
    pt.validate_checkpoint(None, S, False, [])
    r = dict(status='ok', dLL=-0.1, p_one_sided=0.001)
    _expect_exit(pt.label, r, 'C1-S19')                                                          # not validated
    out = subprocess.run([sys.executable, str(V / 'tools/watch_first5.py'), '--after', '2023-01-01', '--checkpoint', 'banana'], capture_output=True, text=True, cwd=V)
    assert out.returncode != 0 and 'PASS' not in out.stdout


def test_bug4_scorer_refuses_tampered_or_foreign_freezes():
    import freeze_predictions as FP
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'm8_teams.csv'; f.write_text('team,rating\nA,0\nB,0\n')
        run = lambda *a: subprocess.run([sys.executable, '-I', str(V / 'tools/freeze_predictions.py'), *a, '--ledger', d + '/L'], capture_output=True, text=True)
        assert run('freeze', '--event', 'M8', '--first-match', '2099-01-01T00:00:00Z', '--files', str(f)).returncode == 0
        assert run('freeze', '--event', 'other', '--first-match', '2099-01-01T00:00:00Z', '--files', str(f)).returncode == 0
        assert len(FP.verified_files(d + '/L', 'M8', 'm8_teams.csv')) == 1           # the foreign event is not used
        next(Path(d, 'L').glob('*_000/m8_teams.csv')).write_text('team,rating\nA,400\nB,0\n')
        _expect_exit(FP.verified_files, d + '/L', 'M8', 'm8_teams.csv')                # tampered -> refused
        out = subprocess.run([sys.executable, '-I', str(V / 'picks/m8_score.py'), '--ledger', d + '/L', '--out', d + '/o'], capture_output=True, text=True)
        assert out.returncode != 0 or 'no played series' in out.stdout


def test_bug5_impossible_map_order_is_quarantined():
    sys.path.insert(0, str(V)); from mlbbpred import probability as P
    assert not P.legal_sequence([2, 2, 1], 3, 1, 2) and P.legal_sequence([1, 2, 2], 3, 1, 2) and P.legal_sequence([1], 1, 1, 0)
    assert not P.legal_sequence([1, 1, 1, 2], 5, 3, 1) and P.legal_sequence([2, 1, 1, 1], 5, 3, 1)
    from common import events
    e = [x for x in events() if x['sid'] == 'lp18588-MPLSGS11CS-r3m1']
    assert e and not e[0]['maps_known'] and e[0]['map_order_flag'] == 'illegal_sequence'


def test_bug6_scoreboard_aggregates_frozen_rows_only():
    src = (V / 'picks/m8_score.py').read_text()
    assert "PRO = [r for r in rows if r['frozen_at'] != 'not_frozen'" in src and 'rows = PRO' in src


def test_bug7_live_inputs_are_validated():
    sys.path.insert(0, str(V / 'picks')); from draft_helper import check_live, map_p
    for bad in ((1.4, 3), (.6, 4), (0., 3), (.6, 2)): _expect_exit(check_live, *bad)
    _expect_exit(check_live, .6, 3, 2, 0); _expect_exit(check_live, .6, 3, -1, 0)
    assert map_p(.7, 1) == .7
    run = lambda *a: subprocess.run([sys.executable, '-I', str(V / 'picks/live_model.py'), *a], capture_output=True, text=True)
    assert run('--pre', '1.4', '--bo', '4').returncode != 0
    assert run('--pre', '0.6', '--a', 'a,b,c,d,e').returncode != 0                     # one-sided draft
    assert '70.' in run('--pre', '0.7', '--bo', '1').stdout


def test_bug8_p2_paths_are_configurable():
    import os
    env = dict(os.environ, MLBB_LINEUPS='/nonexistent/lineups.csv')
    out = subprocess.run([sys.executable, str(V / 'tools/p2_player_model.py')], capture_output=True, text=True, env=env)
    assert out.returncode != 0 and 'MLBB_LINEUPS' in out.stderr


def test_bug9_missing_ledger_fails_verification():
    with tempfile.TemporaryDirectory() as d:
        out = subprocess.run([sys.executable, '-I', str(V / 'tools/freeze_predictions.py'), 'verify', '--ledger', d + '/none'], capture_output=True, text=True)
        assert out.returncode != 0


def test_bug10_direct_runner_runs_every_test():
    out = subprocess.run([sys.executable, str(Path(__file__)), '--list'], capture_output=True, text=True)
    names = [n for n in globals() if n.startswith('test_')]
    assert out.stdout.split() == sorted(names), out.stdout


def test_rel1_m8_matrix_is_internally_consistent():
    """Round 483 (REL-1): every M8 matrix row has map chance in (0,1) and Bo3/5/7 columns equal series_p(map) (3 dp)."""
    import csv
    sys.path.insert(0, str(V)); from mlbbpred import probability as P
    rows = list(csv.DictReader(open(V / 'picks/m8_matrix.csv'))); assert rows
    for r in rows:
        q = float(r['map_p_a']); assert 0 < q < 1
        for b in (3, 5, 7): assert abs(float(r[f"bo{b}_p_a"]) - P.series_p(q, b)) <= 0.0025, (r["team_a"], r["team_b"], b)  # map rounded to 3-4 dp


def test_rel1_m8_sim_formats():
    import random, importlib.util as u
    sp = u.spec_from_file_location('m8s', V / 'picks/m8_sim.py'); m = u.module_from_spec(sp); sp.loader.exec_module(m)
    rng = random.Random(483); n = 20000
    assert abs(sum(m.series(.7, 1, rng) for _ in range(n)) / n - .7) < .015
    assert abs(sum(m.series(.7, 3, rng) for _ in range(n)) / n - .784) < .015
    for bad in ((.7, 4), (.7, 2), (1.3, 3)): _expect_exit(m.series, bad[0], bad[1], rng)


def test_rel1_m8_live_cli_refuses_bad_pre():
    out = subprocess.run([sys.executable, '-I', str(V / 'picks/m8_live.py'), '--pre', '1.4', '--once'], capture_output=True, text=True, timeout=60)
    assert out.returncode != 0 and 'invalid --pre' in out.stderr and 'Traceback' not in out.stderr


def test_rel_p2_scripts_run_end_to_end_when_data_exists():
    """Round 484: the P2 player scripts must run start to finish (R482 left a shadowed variable that only broke at the
    last line). Skipped where the non-redistributable lineup data is absent (public repo / CI)."""
    import os
    lp = Path(os.environ.get('MLBB_LINEUPS', '/mnt/project-files/research_state/p2_lineups/lineups.csv'))
    if not lp.exists(): return
    with tempfile.TemporaryDirectory() as d:
        for s in ('p2_player_model.py', 'p2_familiarity.py'):
            out = subprocess.run([sys.executable, str(V / 'tools' / s), '--out', d], capture_output=True, text=True, timeout=900)
            assert out.returncode == 0, (s, out.stderr[-500:])
        assert json.loads(Path(d, 'out_familiarity_hp2.json').read_text())['primary']['n'] == json.loads(Path(d, 'out_player_model_hp1.json').read_text())['primary']['n']


def test_style_profiles_use_only_the_window_and_helpers_are_sane():
    """Round 485: profiles ignore maps on/after the cut-off and before `lo`; ARI(a, a) = 1; k-means is deterministic."""
    import numpy as np, p2_style_profiles as S
    mk = lambda day, team, won, dur: dict(day=day, league='PH', team=team, won=won, dur=dur, blue=won, picks=['a', 'b', 'c', 'd', 'e'])
    rows = [mk(d, t, (d + i) % 2 == 0, 12 + (d % 7)) for d in range(1, 60) for i, t in enumerate('xyz')]
    later = rows + [mk(100, 'x', True, 40.)] * 50
    assert S.profiles(rows, 60) == S.profiles(later, 60)                       # nothing from day >= cut
    assert S.profiles(rows, 60, lo=30) != S.profiles(rows, 60)                 # lo really cuts
    assert abs(S.ari([0, 0, 1, 1, 2], [5, 5, 3, 3, 9]) - 1) < 1e-12
    X = np.random.default_rng(1).normal(size=(30, 3)); a1, _ = S.kmeans(X, 3, 5); a2, _ = S.kmeans(X, 3, 5); assert (a1 == a2).all()


def test_style_test_offset_fit_recovers_a_known_effect():
    """Round 486: the offset logistic used by p2_style_test recovers a planted coefficient and returns ~0 for noise."""
    import numpy as np, p2_style_test as T
    rng = np.random.default_rng(486); n = 20000; z0 = rng.normal(0, 1, n); X = rng.normal(0, 1, (n, 2))
    y = (rng.random(n) < 1 / (1 + np.exp(-(z0 + 0.5 * X[:, 0])))).astype(float)
    b = T.fit(z0, X, y); assert abs(b[0] - 0.5) < 0.05 and abs(b[1]) < 0.05
    assert T.summ([]) is None


def test_p3_masked_hero_no_future_maps_masking_and_learning():
    """Round 487: training never sees maps on/after the cut-off; 10 queries per map with the target removed from
    the context; duplicate-hero maps are dropped; probabilities sum to 1 over candidates; the embedding learns a
    planted pairing (y always drafted with x) better than frequency."""
    import math, numpy as np, p3_masked_hero as P
    hs = [f'h{i}' for i in range(20)]
    mk = lambda d, a, b: dict(day=d, a=a, b=b, y=1, sid=f's{d}', g=1, layer='core')
    rng = np.random.default_rng(0); maps = []
    for d in range(1, 400):
        r = list(rng.permutation(hs[2:]))
        a = ['h0', 'h1'] + r[:3] if d % 2 else r[:5]; b = r[5:10] if d % 2 else r[5:10]
        maps.append(mk(d, a, b))
    tr, w = P.train_rows(maps + [mk(500, hs[:5], hs[5:10])], 300)
    assert max(m['day'] for m in tr) < 300 and len(tr) == len(w) and w.max() <= 1
    q = P.queries(maps[0]); assert len(q) == 10 and all(h not in mt + op and len(mt) == 4 and len(op) == 5 for h, mt, op in q)
    kept, dropped = P.clean([mk(1, hs[:5], hs[4:9]), maps[0]]); assert dropped == 1 and kept == [maps[0]]
    old = P.EPOCHS; P.EPOCHS = 60                                                  # tiny data: more passes
    cnt = P.Counts(tr, w); emb = P.Embed(cnt.heroes, np.random.default_rng(1)).fit(tr, w, np.random.default_rng(2)); P.EPOCHS = old
    mates, opps = ['h0', 'h2', 'h3', 'h4'], ['h5', 'h6', 'h7', 'h8', 'h9']
    cands = [h for h in cnt.heroes if h not in mates + opps]
    for lp in (cnt.freq_logp(cands), cnt.pmi_logp(cands, mates, opps), emb.logp(cands, mates, opps)):
        assert abs(math.exp(np.logaddexp.reduce(lp)) - 1) < 1e-9
    i = cands.index('h1')
    assert emb.logp(cands, mates, opps)[i] > cnt.freq_logp(cands)[i] + 0.5
    assert cnt.pmi_logp(cands, mates, opps)[i] > cnt.freq_logp(cands)[i] + 0.5


def test_p3_draft_fit_score_and_comparison_are_sane():
    """Round 488: draft-fit is antisymmetric (swap sides -> minus), None for an unknown hero, and compare() refuses
    different rows and gives dLL 0 / CI [0, 0] for identical predictions."""
    import numpy as np, p3_draft_fit as F, p3_masked_hero as P
    hs = [f'h{i}' for i in range(14)]
    rng = np.random.default_rng(3)
    maps = [dict(day=d, a=list(p[:5]), b=list(p[5:10]), y=1, sid=f's{d}', g=1, layer='core') for d in range(1, 120) for p in [rng.permutation(hs)]]
    tr, w = P.train_rows(maps, 200); emb = P.Embed(hs, rng).fit(tr, w, rng)
    a, b = hs[:5], hs[5:10]
    assert abs(F.draft_fit(emb, a, b) + F.draft_fit(emb, b, a)) < 1e-9
    assert F.draft_fit(emb, a[:4] + ['new_hero'], b) is None
    rows = [dict(sid=f's{i // 2}', y=i % 2) for i in range(10)]
    A = [(x, 0.6) for x in rows]; r = F.compare(A, list(A)); assert r['dLL'] == 0 and r['ci'] == [0.0, 0.0]
    try: F.compare(A, [(dict(x), p) for x, p in A]); assert False
    except AssertionError as e: assert 'rows differ' in str(e)


def test_hub_flatten_puts_totals_on_the_right_team(tmp_path=None):
    """2026-12-22: PH team kills were left blue side first (148 games), 2 of them with a missing/wrong side label."""
    import csv, json, subprocess, sys, tempfile
    from pathlib import Path
    tmp = Path(tmp_path or tempfile.mkdtemp()); d = tmp / 'ph/s18/matches'; d.mkdir(parents=True)
    def game(no, side, kills, gold, pk, pg, summary=True, n=5):
        pl = [dict(side=s, slot=i, team={'name': s.upper()}, kills=pk[s] if i == 0 else 0, deaths=0, gold=pg[s] if i == 0 else 0) for s in 'ab' for i in range(n)]
        return dict(gameNo=no, teamA={'name': 'A'}, teamB={'name': 'B'}, sides=side and {'teamA': side}, winnerSide='a', teamAKills=kills[0], teamBKills=kills[1], players=pl,
                    summary=[dict(label='Total Gold', teamA=gold[0], teamB=gold[1]), dict(label='Lord Kill', teamA=3, teamB=0)] if summary else [])
    k, m = dict(a=9, b=4), dict(a=500, b=400)
    G = [game(1, 'blue', (9, 4), (500, 400), k, m), game(2, 'red', (4, 9), (400, 500), k, m),           # normal blue / red
         game(3, 'blue', (4, 9), (400, 500), k, m), game(4, None, (4, 9), (400, 500), k, m),              # wrong / missing side label
         game(5, 'red', (9, 4), None, k, m, summary=False),                                               # MY style: no summary, already by team
         game(6, 'red', (4, 9), (400, 500), k, m, n=0), game(7, 'red', (5, 5), (400, 500), dict(a=5, b=5), m)]   # no players -> side; tied kills -> gold
    (d / 'x.json').write_text(json.dumps(dict(data=dict(match=dict(id='x', region='ph', season=18), games=G))))
    subprocess.run([sys.executable, '-I', str(Path(__file__).resolve().parents[1] / 'tools/mlbbhub_flatten.py'), str(tmp)], check=True, capture_output=True)
    R = list(csv.DictReader(open(tmp / 'games.csv', encoding='utf-8')))
    assert [(r['kills_a'], r['kills_b']) for r in R] == [('9', '4')] * 6 + [('5', '5')]
    assert all((r['total_gold_a'], r['total_gold_b']) == ('500', '400') for r in R if r['game'] != '5')
    assert [r['lord_kill_a'] for r in R] == ['3', '0', '0', '0', '', '0', '0']
    assert [r['summary_swapped_for_red'] for r in R] == ['0', '1', '1', '1', '0', '1', '1'] and R[5]['order_checked_with'] == 'side'


def test_m8_participant_names_align_to_snapshot_rosters():
    """Round 489: MLBBHub names ('Leon Esports', 'Titan Esports Club') map to snapshot names ('Leon Esports TH',
    'titan esports club ar'); new teams get None; short names never prefix-match; a roster name is used once."""
    import importlib.util as u
    spec = u.spec_from_file_location('m8m', V / 'picks/m8_model.py'); M = u.module_from_spec(spec); spec.loader.exec_module(M)
    m, left = M.align(['Leon Esports', 'Titan Esports Club', 'Saigon Phantom', 'LYON', 'Team falcons', 'Team Falcons PH'],
                      ['Leon Esports TH', 'titan esports club ar', 'LYON', 'Team falcons', 'Team Falcons PH', 'Old Team'])
    assert m['Leon Esports'] == 'Leon Esports TH' and m['Titan Esports Club'] == 'titan esports club ar'
    assert m['Saigon Phantom'] is None and m['LYON'] == 'LYON' and left == ['Old Team']
    assert m['Team falcons'] == 'Team falcons' and m['Team Falcons PH'] == 'Team Falcons PH'
    m2, _ = M.align(['ONE'], ['ONE Esports']); assert m2['ONE'] is None          # 3 chars: no prefix match
    m3, _ = M.align(['Team falcons', 'Team Falcons PH'], ['Team Falcons PH', 'Team falcons'])   # exact beats prefix
    assert m3 == {'Team falcons': 'Team falcons', 'Team Falcons PH': 'Team Falcons PH'}


def test_m8_score_from_mlbbhub_feed_with_frozen_ledger(tmp_path=None):
    """Round 490: m8_score --hub scores completed MLBBHub matches against the frozen ratings; incomplete, tied or
    impossible scores are skipped; names match by normalised/prefix lookup; PH series are flagged; rows count as
    prospective only with a verified freeze."""
    import importlib.util as u, json, subprocess, tempfile, csv as _csv
    tmp = Path(tmp_path or tempfile.mkdtemp())
    spec = u.spec_from_file_location('m8s', V / 'picks/m8_score.py'); S = u.module_from_spec(spec); spec.loader.exec_module(S)
    tbl = {S._norm('Leon Esports'): (100.0, '?'), S._norm('Team Falcons PH'): (200.0, 'MPL PH'), S._norm('Team falcons'): (150.0, '?')}
    assert S.lookup(tbl, 'Leon Esports TH') == (100.0, '?') and S.lookup(tbl, 'team falcons') == (150.0, '?')
    assert S.lookup(tbl, 'Team Falcons') == (150.0, '?') and S.lookup(tbl, 'XYZ') is None
    teams = tmp / 'm8_teams.csv'
    teams.write_text('team,rating,home,players,known_players,confidence\nTeam Falcons PH,200,MPL PH,0,0,x\nLeon Esports,100,?,0,0,x\nLYON,0,?,0,0,LOW\n')
    led = tmp / 'ledger'
    r = subprocess.run([sys.executable, '-I', str(V / 'tools/freeze_predictions.py'), 'freeze', '--ledger', str(led), '--event', 'M8 test',
                        '--first-match', '2030-01-02T05:00:00Z', '--code', str(V / 'picks/m8_model.py'), '--files', str(teams)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    mk = lambda i, a, b, sa, sb, bo, done=True, stage='wild-card-groups': dict(id=f'm{i}', stage=stage, day='2030-01-02', best_of=bo, team_a=a, team_b=b, score_a=sa, score_b=sb, completed=done)
    feed = dict(matches=[mk(1, 'Team Falcons PH', 'LYON', 1, 0, 1), mk(2, 'Leon Esports TH', 'LYON', 0, 1, 1), mk(3, 'LYON', 'Leon Esports', None, None, 1, False),
                         mk(4, 'LYON', 'Leon Esports', 2, 1, 5, stage='wild-card-bracket'), mk(5, 'LYON', None, 1, 0, 1), mk(6, 'Team Falcons PH', 'Leon Esports', 3, 1, 5, stage='wild-card-bracket')])
    hub = tmp / 'm8.json'; hub.write_text(json.dumps(feed))
    ev = S.hub_events(hub); assert [e['sid'] for e in ev] == ['hub-m1', 'hub-m2', 'hub-m6-KNOCKOUT']
    out = tmp / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, '-I', str(V / 'picks/m8_score.py'), '--ledger', str(led), '--event', 'M8 test', '--hub', str(hub), '--out', str(out)],
                       capture_output=True, text=True, cwd=str(V))
    assert r.returncode == 0, r.stderr[-800:]
    rows = list(_csv.DictReader(open(out / 'm8_scoreboard.csv')))
    assert len(rows) == 3 and all(x['frozen_at'] != 'not_frozen' and x['rating_source'] == 'm8_teams' for x in rows)
    assert [x['ph'] for x in rows] == ['1', '0', '1'] and rows[0]['p_after_g1'] == '' and 'PH-team series' in r.stdout


if __name__ == '__main__':   # round 482: at the END of the file so every test is defined (audit 2 bug 10)
    tests = sorted((n, f) for n, f in globals().items() if n.startswith('test_') and callable(f))
    if '--list' in sys.argv: print('\n'.join(n for n, _ in tests)); sys.exit(0)
    failed = 0
    for n, f in tests:
        try: f(); print('ok', n)
        except Exception as err: failed += 1; print('FAIL', n, repr(err))
    print(f'{len(tests) - failed}/{len(tests)} passed'); sys.exit(1 if failed else 0)

