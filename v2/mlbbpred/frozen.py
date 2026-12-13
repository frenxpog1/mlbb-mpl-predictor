"""md5-checked execution of byte-frozen pre-registered scripts (PREREGISTERED_S19.md). These files must never be
edited, so tools that need their intermediate objects run them here: the file's md5 is checked first (a mismatch
raises), the source is cut at a fixed marker, optional literal replacements are applied (each must occur exactly
once), and the globals are returned. This is the ONLY place in the live tools that executes another file's source."""
import hashlib, os
from .paths import RD

FROZEN = {  # script -> md5 prefix it must have
    'season_start_stack.py': '3bd85855',
    'persistent_anchor.py': '98f5d8cf',
    'live_anchor.py': '57368680',
    'transfer_prior_rolling.py': '053d4f67',
    'hero_adjusted_all.py': '16ba1f24',   # pinned watch item R318 variant B (not pre-registered; pinned 2026-12-13)
}


def run_frozen(script, stop_marker, replacements=(), name='frozen'):
    p = RD / script; src = p.read_text()
    want = FROZEN.get(script)
    if want is None: raise ValueError(f'{script} is not a registered frozen script')
    got = hashlib.md5(p.read_bytes()).hexdigest()
    if not got.startswith(want): raise RuntimeError(f'{script} md5 {got[:8]} != frozen {want}: the frozen file changed')
    if src.count(stop_marker) < 1: raise ValueError(f'marker not found in {script}')
    src = src[:src.index(stop_marker)]
    for a, b in replacements:
        if src.count(a) != 1: raise ValueError(f'replacement target must occur exactly once in {script}: {a!r}')
        src = src.replace(a, b)
    g = {'__file__': str(p), '__name__': name}; cwd = os.getcwd(); os.chdir(RD)
    try: exec(compile(src, script, 'exec'), g)
    finally: os.chdir(cwd)
    return g
