"""Round 275: M8 sequential monitoring plan. Proxy for M8 forecasts = the M7 dry run (picks/dryrun_m7/m7_scoreboard.csv,
61 series: wildcard 14, Swiss 33, knockout 14; frozen engine p_pre). M8 counts assumed similar (wildcard ~20 series
incl. Bo1/Bo3 groups, Swiss 5 rounds x 8 Bo1/Bo3 = ~33, knockout ~14). Monte Carlo (20k): draw M8 forecast
probabilities by resampling M7 p_pre, outcomes from those probabilities (model assumed calibrated; a second scenario
shrinks the truth 30% toward 50% = model overconfident). Reports: accuracy bands at checkpoints, power of
(a) one-sided z test on mean log-score skill vs coin, (b) anytime-valid e-process vs coin (running product of
p_outcome/0.5, stop when >= 20, alpha 5% at any time); paired model vs sd75 variant from the M7 dry run. Report only.
"""
import csv, json, math, random
from common import HERE
R = list(csv.DictReader(open(HERE.parents[1] / 'picks/dryrun_m7/m7_scoreboard.csv')))
P = [max(float(r['p_pre']), 1 - float(r['p_pre'])) for r in R]  # favourite probability (orientation irrelevant)
CK = dict(wildcard=20, swiss=53, knockout=67)
rng = random.Random(275)
def sim(shrink):
    acc = {k: [] for k in CK}; zpow = {k: 0 for k in CK}; epow = {k: 0 for k in CK}
    for _ in range(20000):
        ps = [rng.choice(P) for _ in range(CK['knockout'])]
        truth = [0.5 + (1 - shrink) * (p - 0.5) for p in ps]
        ys = [rng.random() < t for t in truth]
        hits = 0; s = s2 = 0.; loge = 0.; crossed = False
        for i, (p, y) in enumerate(zip(ps, ys), 1):
            hits += y; g = math.log((p if y else 1 - p) / 0.5); s += g; s2 += g * g; loge += g
            crossed = crossed or loge >= math.log(20)
            for k, n in CK.items():
                if i == n:
                    acc[k].append(hits / n); m = s / n; sd = math.sqrt(max(s2 / n - m * m, 1e-9))
                    zpow[k] += m / (sd / math.sqrt(n)) > 1.645; epow[k] += crossed
    q = lambda v, a: round(100 * sorted(v)[int(a * len(v))], 1)
    return {k: dict(n=CK[k], acc_mean=round(100 * sum(acc[k]) / len(acc[k]), 1), acc_80=[q(acc[k], .1), q(acc[k], .9)],
                    acc_95=[q(acc[k], .025), q(acc[k], .975)], power_z_vs_coin=round(zpow[k] / 20000, 3),
                    power_eprocess_vs_coin=round(epow[k] / 20000, 3)) for k in CK}
out = dict(mean_fav_prob_m7=round(sum(P) / len(P), 3), calibrated=sim(0.0), overconfident_30pct=sim(0.3))
# model vs sd75 variant: paired log-loss differences on M7 -> series needed for z=1.645 at 80% power
ll = lambda p, y: -math.log(p if y else 1 - p)
d = [ll(float(r['p_sd75']), int(r['a_won'])) - ll(float(r['p_pre']), int(r['a_won'])) for r in R]
m = sum(d) / len(d); sd = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1))
out['variant_sd75_vs_pre_m7'] = dict(mean_diff=round(m, 4), sd=round(sd, 4),
    series_needed_80pct_power=(round(((1.645 + 0.84) * sd / abs(m)) ** 2) if m else None))
(HERE / 'out_m8_monitor_plan.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
