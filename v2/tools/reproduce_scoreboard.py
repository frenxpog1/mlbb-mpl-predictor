"""Round 204: reproduce the scoreboard (notes/SCOREBOARD.md) from the snapshots in this tree.
Re-runs research/2026-12-05_why_teams_win/rolling_eval.py (pre-match, writes out_rolling_predictions.csv) and
live_audit.py (live map/series with draft), then stomp_robust.py (stomp term), and checks every scoreboard number
within 0.001. Saved files are backed up first; the csv must come back byte for byte.
Usage (from v2/): python3 tools/reproduce_scoreboard.py
Round 476 (audit fixes): default = fixed pipeline (no future rosters for international home leagues, order-independent
updates when map order is unknown); MLBB_LEGACY=1 reproduces the pre-audit scoreboard (r913) byte for byte. Years are
pinned to the 2019-2026 development data (MLBB_END_YEAR=2026); re-run rolling_eval.py without the pin before scoring
prospective items."""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1] / 'research/2026-12-05_why_teams_win'
LEGACY_EXPECT = {'pre_acc': .6546, 'pre_ll': .6207, 'pre_elo_acc': .6523, 'pre_elo_ll': .6252,
          'live_series_acc': .7171, 'live_series_ll': .5531, 'live_map_acc': .6277, 'live_map_ll': .6451,
          'base_series_acc': .7099, 'base_series_ll': .5571, 'base_map_acc': .617, 'base_map_ll': .6529,
          'stomp_map_dll': -.00197}
EXPECT_FIXED = {'pre_acc': 0.6555, 'pre_ll': 0.6205, 'pre_elo_acc': 0.6515, 'pre_elo_ll': 0.6254, 'live_series_acc': 0.7195, 'live_series_ll': 0.5519, 'live_map_acc': 0.6238, 'live_map_ll': 0.6463, 'base_series_acc': 0.7135, 'base_series_ll': 0.5551, 'base_map_acc': 0.6169, 'base_map_ll': 0.6527, 'stomp_map_dll': -0.00192}  # round 482 (audit 2: Bo1/Bo2 maths, illegal map order quarantined)
LEGACY = os.environ.get('MLBB_LEGACY') == '1'; EXPECT = LEGACY_EXPECT if LEGACY else EXPECT_FIXED
ENV = dict(os.environ, MLBB_END_YEAR='2026')
md5 = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
csv0 = md5(R / 'out_rolling_predictions.csv'); bak = Path('/tmp/repro_backup'); bak.mkdir(exist_ok=True)
for f in ('out_rolling_predictions.csv', 'out_rolling_eval.json', 'out_live_audit.json', 'out_stomp_robust.json'): shutil.copy(R / f, bak / f)
t0 = time.time(); timing = {}
for s in (['rolling_eval.py'], ['live_audit.py', 'all40'], ['stomp_robust.py']):
    t = time.time(); subprocess.run([sys.executable] + s, cwd=R, check=True, capture_output=True, env=ENV); timing[' '.join(s)] = round(time.time() - t, 1)
ov = json.loads((R / 'out_rolling_eval.json').read_text())['overall']; la = json.loads((R / 'out_live_audit.json').read_text())['all40']
sr = json.loads((R / 'out_stomp_robust.json').read_text())['domestic_test_2023_26']
got = {'pre_acc': ov['ensemble']['acc'], 'pre_ll': ov['ensemble']['ll'], 'pre_elo_acc': ov['elo']['acc'], 'pre_elo_ll': ov['elo']['ll'],
       'live_series_acc': la['with_draft']['series_acc'], 'live_series_ll': la['with_draft']['series_ll'], 'live_map_acc': la['with_draft']['map_acc'],
       'live_map_ll': la['with_draft']['map_ll'], 'base_series_acc': la['without_draft']['series_acc'], 'base_series_ll': la['without_draft']['series_ll'],
       'base_map_acc': la['without_draft']['map_acc'], 'base_map_ll': la['without_draft']['map_ll'], 'stomp_map_dll': sr['map']['dLL']}
bad = {k: (EXPECT[k], got[k]) for k in EXPECT if abs(EXPECT[k] - got[k]) > 1e-3}
out = dict(mode='legacy (pre-audit)' if LEGACY else 'fixed (rounds 476-482)', csv_identical=md5(R / 'out_rolling_predictions.csv') == csv0, numbers=got, mismatches=bad, seconds=timing, total_seconds=round(time.time() - t0, 1))
print(json.dumps(out, indent=1)); sys.exit(1 if bad or (LEGACY and not out['csv_identical']) else 0)
