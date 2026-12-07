"""Behavioral tests for kalman_candidate.py (run from FrenzPredictionModel/: python3 v2/kalman_candidate_tests.py)."""
import sys, tempfile, types, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kalman_candidate as k
def expect_exit(f, text):
    try: f()
    except SystemExit as e: assert text in str(e), e; return
    raise AssertionError('expected refusal: ' + text)
# best-of-N math
assert abs(k.series_p(0.5, 3) - 0.5) < 1e-12 and abs(k.series_p(0.6, 1) - 0.6) < 1e-12
assert abs(k.series_p(0.6, 3) - (0.36 + 2 * 0.6 * 0.4 * 0.6)) < 1e-12
assert k.series_p(0.3, 5, 3, 0) == 1.0 and k.series_p(0.9, 5, 0, 3) == 0.0
# symmetry of the bundle prediction
b = k.load_bundle()
p1 = k.predict(b, 'tlph', 'rora', 3, '2027-03-01T00:00:00Z')['probability_a']; p2 = k.predict(b, 'rora', 'tlph', 3, '2027-03-01T00:00:00Z')['probability_a']
assert abs(p1 + p2 - 1) < 1e-12
# refusals
expect_exit(lambda: k.predict(b, 'tlph', 'nope', 3, '2027-03-01T00:00:00Z'), 'Unknown team code')
expect_exit(lambda: k.predict(b, 'tlph', 'rora', 3, '2027-03-01T00:00:00Z', ['tlph', 'tlph']), 'already decided')
d = Path(tempfile.mkdtemp()); k.FORECASTS, k.LIVE, k.OUTCOMES = d / 'f.csv', d / 'l.csv', d / 'o.csv'
args = lambda **kw: types.SimpleNamespace(**{**dict(team_a='rora', team_b='flcn', best_of=3, event_start='2099-01-05T10:00:00+03:00', record=True,
                                                  source_url='https://example.org/x', mpl_season=None, maps='rora'), **kw})
expect_exit(lambda: k.scenario(args(event_start='2020-01-01T00:00:00Z')), 'not in the future')
expect_exit(lambda: k.scenario(args(source_url='http://insecure')), 'https')
k.scenario(args()); expect_exit(lambda: k.scenario(args(team_a='flcn', team_b='rora')), 'already recorded')
k.scenario(args(), True); expect_exit(lambda: k.scenario(args(), True), 'already recorded'); k.scenario(args(maps='rora,flcn'), True)
expect_exit(lambda: k.outcome(types.SimpleNamespace(forecast_id='missing', outcome_a=1, source_url='https://example.org/r')), 'exactly one')
print('kalman_candidate_tests: all passed')
