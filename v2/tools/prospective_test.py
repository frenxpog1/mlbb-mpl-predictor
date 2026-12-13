"""Shared acceptance test for prospective (pre-registered) items. Round 476 audit fix, 2026-12-13.

The old per-script tests resampled tournaments with a bootstrap and returned PASS whenever the mean log-loss change
was negative and the bootstrap p was < .05. With one tournament every resample is the same tournament, so p was 0
and tiny effects "passed" (reproduced by Frenx's audit: 30 series, 1 tournament, dLL -0.00017 -> PASS).

Rules now (used by tools/watch_first5.py, tools/watch_score.py and score_preregistered.py):
1. Clusters are tournaments (independent units). Fewer than MIN_CLUSTERS tournaments or fewer than `minimum`
   observations -> result 'insufficient evidence' (never PASS, never fail).
2. Small-sample inference: cluster-robust one-sided t-test of the ratio mean (sum of dLL / n) with T-1 degrees of
   freedom, AND a tournament bootstrap; the larger (more conservative) p is reported.
3. Multiple testing: holm() adjusts p across the confirmatory items of one scoring run; an item passes only if its
   Holm-adjusted p < ALPHA and dLL < 0.
4. Pre-defined schedule: a verdict is only a verdict at a checkpoint listed in notes/PREREGISTERED_S19.md
   ("Evaluation schedule"). Run without --checkpoint, every result is labelled 'interim' and can never read PASS.
"""
import math, random

MIN_CLUSTERS = 5
ALPHA = 0.05


def _t_sf(t, df):
    """One-sided upper tail of Student's t (scipy if present, else a normal approximation for large df)."""
    try:
        from scipy.stats import t as T
        return float(T.sf(t, df))
    except Exception:  # pragma: no cover
        return 0.5 * math.erfc(t / math.sqrt(2))


def cluster_test(groups, minimum, seed=476, boots=4000):
    """groups: {cluster id: [dLL per observation]} (new minus old; negative = new better).
    Returns dict(n, clusters, dLL, p_t, p_boot, p_one_sided, status) where status is 'ok' or 'insufficient evidence'."""
    groups = {k: v for k, v in groups.items() if v}
    n = sum(len(v) for v in groups.values()); T = len(groups)
    if n < minimum or T < MIN_CLUSTERS:
        return dict(n=n, clusters=T, status='insufficient evidence',
                    why=f'need >= {minimum} observations and >= {MIN_CLUSTERS} tournaments')
    S = {k: sum(v) for k, v in groups.items()}; N = {k: len(v) for k, v in groups.items()}
    d = sum(S.values()) / n
    # cluster-robust (CR1-style) variance of the ratio estimator, df = T - 1
    nb = n / T
    u = [(S[k] - d * N[k]) / nb for k in groups]
    var = sum(x * x for x in u) / (T * (T - 1))
    se = math.sqrt(var) if var > 0 else 0.
    p_t = (0. if d < 0 else 1.) if se == 0 else _t_sf(-d / se, T - 1)  # H1: d < 0
    rnd = random.Random(seed); keys = list(groups); bs = []
    for _ in range(boots):
        c = [rnd.choice(keys) for _ in keys]
        bs.append(sum(S[k] for k in c) / sum(N[k] for k in c))
    p_b = sum(x >= 0 for x in bs) / len(bs)
    if se == 0: p_t = 1.  # zero between-tournament spread cannot establish uncertainty: never significant
    return dict(n=n, clusters=T, dLL=round(d, 5), p_t=round(p_t, 4), p_boot=round(p_b, 4),
                p_one_sided=round(max(p_t, p_b), 4), status='ok')


def holm(results):
    """results: {name: dict from cluster_test}. Adds 'p_holm' to every item with status 'ok' (in place)."""
    ok = sorted((r['p_one_sided'], k) for k, r in results.items() if r.get('status') == 'ok')
    m = len(ok); prev = 0.
    for i, (p, k) in enumerate(ok):
        prev = max(prev, min(1., (m - i) * p)); results[k]['p_holm'] = round(prev, 4)
    return results


PROSPECTIVE_START = '2026-12-07'
CHECKPOINTS = {'C1-S19': '19', 'C2-S20': '20', 'C3-2028': None}   # PREREGISTERED_S19.md "Evaluation schedule"
DESCRIPTIVE_ONLY = {'C0-M8'}
_VALIDATED = None


def _is_playoff(sid):
    parts = sid.split('-')
    return len(parts) > 1 and parts[1].endswith('PL')


def validate_checkpoint(name, after, pseudo, events, today=None):
    """Round 482 (audit 2 bug 3): a verdict needs a REAL scheduled checkpoint that has been reached, on the fixed
    prospective window. Unknown names (e.g. 'banana'), C0-M8 (descriptive only), pseudo runs, a moved --after, or a
    checkpoint whose seasons are not finished all stop the run. Returns the name, or None when no checkpoint is given."""
    global _VALIDATED
    import datetime
    if not name: _VALIDATED = None; return None
    if name in DESCRIPTIVE_ONLY: raise SystemExit(f'{name} is descriptive only: nothing can pass or fail there')
    if name not in CHECKPOINTS: raise SystemExit(f'unknown checkpoint {name!r}; scheduled: {sorted(CHECKPOINTS)}')
    if pseudo: raise SystemExit('a pseudo (development-data) run can never be a checkpoint')
    if after != PROSPECTIVE_START: raise SystemExit(f'checkpoints use the fixed window from {PROSPECTIVE_START}, not --after {after}')
    today = today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    season = CHECKPOINTS[name]
    if season is None:
        if today < '2029-01-01': raise SystemExit(f'{name} is only reached after the end of 2028 (today {today})')
    else:
        for lg in ('MPL PH', 'MPL ID', 'MPL MY'):
            S = sorted((e['day'], e['order'], e['sid']) for e in events
                       if e.get('league') == lg and str(e.get('season')) == season and e['day'] >= PROSPECTIVE_START)
            if not S: raise SystemExit(f'{name} not reached: no {lg} Season {season} series in the data')
            if not _is_playoff(S[-1][2]) or S[-1][0] >= today:
                raise SystemExit(f'{name} not reached: {lg} Season {season} has no finished playoffs in the data (last {S[-1][2]} on {S[-1][0]})')
    _VALIDATED = name
    return name


def label(r, checkpoint, pseudo=False, exploratory=False):
    """Final wording for one item, after holm(). A checkpoint wording needs validate_checkpoint() first (round 482)."""
    if checkpoint and checkpoint != _VALIDATED:
        raise SystemExit(f'checkpoint {checkpoint!r} was not validated (call validate_checkpoint first)')
    if r.get('status') != 'ok':
        return r.get('status', 'insufficient evidence')
    p = r.get('p_holm', r['p_one_sided']); good = r['dLL'] < 0 and p < ALPHA
    if pseudo: return ('looks better' if good else 'no clear gain') + ' (PSEUDO, not a test)'
    if exploratory: return ('looks better' if good else 'no clear gain') + ' (exploratory, never a pass)'
    if not checkpoint: return ('on track' if good else 'not on track') + ' (interim, not a verdict)'
    return 'PASS' if good else 'not passed'


if __name__ == '__main__':  # self-check, including the audit's one-tournament case
    one = {'t1': [-0.00017] * 30}
    r = cluster_test(one, 30); print('one tournament:', r)
    assert r['status'] == 'insufficient evidence'
    flat = {f't{i}': [-0.00017] * 30 for i in range(6)}
    r = cluster_test(flat, 30); print('six identical tournaments:', r)
    assert r['p_one_sided'] == 1.0
    rnd = random.Random(1)
    noise = {f't{i}': [rnd.gauss(0, .1) for _ in range(30)] for i in range(8)}
    r = cluster_test(noise, 30); print('pure noise:', r)
    res = holm({'a': dict(r), 'b': dict(r)}); print('holm:', {k: v['p_holm'] for k, v in res.items()})
    print('labels:', label(res['a'], checkpoint=False), '|', label(res['a'], checkpoint=True))
    print('self-check ok')
