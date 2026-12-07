# V2 run results

These are retrospective diagnostics on structurally checked source data, not externally certified truth or promised future accuracy.

Accepted 2340 / 2340 maps; 906 series. Quarantined 153 series.

## Latest available season diagnostic

| Model | Maps | Accuracy | Log loss | Brier | Series bootstrap accuracy interval |
| --- | ---: | ---: | ---: | ---: | --- |
| elo | 134 | 67.16% | 0.6230 | 0.2158 | 58.2%–76.0% |
| logistic | 134 | 70.15% | 0.6067 | 0.2093 | 61.9%–77.7% |
| forest | 134 | 68.66% | 0.6131 | 0.2116 | 59.7%–77.5% |
| boosting | 134 | 67.91% | 0.6131 | 0.2121 | 59.3%–76.2% |
| neural | 134 | 69.40% | 0.6178 | 0.2137 | 60.7%–77.1% |
| ensemble | 134 | 69.40% | 0.6105 | 0.2106 | 61.1%–77.1% |

## Ensemble weights (learned on earlier forward predictions)

{'elo': 0.1332, 'logistic': 0.2007, 'forest': 0.1904, 'boosting': 0.1809, 'neural': 0.2948}

Use metrics.csv for every season, predictions.csv for every forecast, quarantine.csv for excluded fixtures, and run.json for versions and source hashes.

Models stay fixed within each test season. Historical feature state updates after each completed date. Game 2+ sees earlier maps only in its own series. Exact team names are intentionally not merged across unverified rebrands.

No claim of an untouched holdout: this source snapshot and latest season were already examined during the v1 audit. Freeze this version and collect genuinely new fixtures for prospective evaluation. The latest source season is incomplete.
