"""Round 204: reproduce the scoreboard (notes/SCOREBOARD.md) from the snapshots in this tree.
Re-runs research/2026-12-05_why_teams_win/rolling_eval.py (pre-match, writes out_rolling_predictions.csv) and
live_audit.py (live map/series with draft), then stomp_robust.py (stomp term), and checks every scoreboard number
within 0.001. Saved files are backed up first; the csv must come back byte for byte.
Usage (from v2/): python3 tools/reproduce_scoreboard.py"""
import hashlib, json, shutil, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1] / 'research/2026-12-05_why_teams_win'
EXPECT = {'pre_acc': .6546, 'pre_ll': .6207, 'pre_elo_acc': .6523, 'pre_elo_ll': .6252,
          'live_series_acc': .7171, 'live_series_ll': .5531, 'live_map_acc': .6277, 'live_map_ll': .6451,
          'base_series_acc': .7099, 'base_series_ll': .5571, 'base_map_acc': .617, 'base_map_ll': .6529,
          'stomp_map_dll': -.00197}
md5 = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
csv0 = md5(R / 'out_rolling_predictions.csv'); bak = Path('/tmp/repro_backup'); bak.mkdir(exist_ok=True)
for f in ('out_rolling_predictions.csv', 'out_rolling_eval.json', 'out_live_audit.json', 'out_stomp_robust.json'): shutil.copy(R / f, bak / f)
t0 = time.time(); timing = {}
for s in (['rolling_eval.py'], ['live_audit.py', 'all40'], ['stomp_robust.py']):
    t = time.time(); subprocess.run([sys.executable] + s, cwd=R, check=True, capture_output=True); timing[' '.join(s)] = round(time.time() - t, 1)
ov = json.loads((R / 'out_rolling_eval.json').read_text())['overall']; la = json.loads((R / 'out_live_audit.json').read_text())['all40']
sr = json.loads((R / 'out_stomp_robust.json').read_text())['domestic_test_2023_26']
got = {'pre_acc': ov['ensemble']['acc'], 'pre_ll': ov['ensemble']['ll'], 'pre_elo_acc': ov['elo']['acc'], 'pre_elo_ll': ov['elo']['ll'],
       'live_series_acc': la['with_draft']['series_acc'], 'live_series_ll': la['with_draft']['series_ll'], 'live_map_acc': la['with_draft']['map_acc'],
       'live_map_ll': la['with_draft']['map_ll'], 'base_series_acc': la['without_draft']['series_acc'], 'base_series_ll': la['without_draft']['series_ll'],
       'base_map_acc': la['without_draft']['map_acc'], 'base_map_ll': la['without_draft']['map_ll'], 'stomp_map_dll': sr['map']['dLL']}
bad = {k: (EXPECT[k], got[k]) for k in EXPECT if abs(EXPECT[k] - got[k]) > 1e-3}
out = dict(csv_identical=md5(R / 'out_rolling_predictions.csv') == csv0, numbers=got, mismatches=bad, seconds=timing, total_seconds=round(time.time() - t0, 1))
print(json.dumps(out, indent=1)); sys.exit(1 if bad or not out['csv_identical'] else 0)
