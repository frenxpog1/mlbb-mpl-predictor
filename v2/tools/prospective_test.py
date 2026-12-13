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


def label(r, checkpoint, pseudo=False, exploratory=False):
    """Final wording for one item, after holm()."""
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
