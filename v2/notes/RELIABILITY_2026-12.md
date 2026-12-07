# How trustworthy are the model's percentages? (round 151, 2023-26, out of sample)

Each table: when the model gave the favourite a chance in this band, how often the favourite actually won.

## Pre-match series odds, all leagues
1865 predictions, 66.3% picked right. ECE 0.023, slope 0.949 (1 = perfect; CI [0.828, 1.073]).

| model said | n | favourite won |
|---|---|---|
| 50-55% (avg 52.5%) | 371 | 51.5% |
| 55-60% (avg 57.5%) | 293 | 62.1% |
| 60-65% (avg 62.5%) | 291 | 61.9% |
| 65-70% (avg 67.4%) | 253 | 63.6% |
| 70-75% (avg 72.4%) | 219 | 75.3% |
| 75-80% (avg 77.3%) | 184 | 77.7% |
| 80-85% (avg 82.7%) | 123 | 80.5% |
| 85-90% (avg 87.2%) | 78 | 82.1% |
| 90-95% (avg 92.3%) | 42 | 92.9% |
| 95-100% (avg 96.4%) | 11 | 90.9% |

By league: MPL ID acc 63.8%, slope 0.843 [0.67, 1.036]; MPL MY acc 67.8%, slope 1.05 [0.883, 1.361]; MPL PH acc 69.7%, slope 1.083 [0.845, 1.32]; MPL SG acc 62.9%, slope 0.754 [0.517, 0.984].

Regular season slope 0.947 [0.819, 1.096]; playoffs slope 1.164 [0.782, 1.684].

## Live map odds (after the draft), all maps
4606 predictions, 62.5% picked right. ECE 0.006, slope 1.049 (1 = perfect; CI [0.956, 1.15]).

| model said | n | favourite won |
|---|---|---|
| 50-60% (avg 54.7%) | 2182 | 55.0% |
| 60-70% (avg 64.5%) | 1534 | 65.1% |
| 70-80% (avg 73.9%) | 736 | 74.2% |
| 80-90% (avg 83.7%) | 152 | 88.2% |
| 90-100% (avg 91.9%) | 2 | 100.0% |

By situation: game 1 n=1743 acc 64.0% ECE 0.024; level n=2548 acc 63.1% ECE 0.017; game 2 n=1743 acc 63.0% ECE 0.020; pre-series favourite ahead n=1320 acc 63.1% ECE 0.032; pre-series favourite behind n=738 acc 59.8% ECE 0.022; game 3 n=836 acc 60.3% ECE 0.025; game 4+ n=284 acc 57.7% ECE 0.046.

## Bo3 sweeps (2-0) predicted vs actual
| favourite map chance | n | predicted 2-0 | actual 2-0 |
|---|---|---|---|
| 50-60% | 765 | 55.1% | 57.1% |
| 60-70% | 522 | 58.6% | 57.9% |
| 70%+ | 251 | 67.4% | 66.5% |
| all | 1538 | 58.3% | 58.9% |
