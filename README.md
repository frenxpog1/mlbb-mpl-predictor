<p align="center"><img src="assets/banner.svg" alt="MLBB Pro Match Predictor: 65.5% pre-match, 71.9% live with draft, 300+ research rounds, 12 ideas adopted" width="100%"></p>

<p align="center"><a href="https://github.com/frenxpog1/mlbb-mpl-predictor/actions/workflows/tests.yml"><img src="https://github.com/frenxpog1/mlbb-mpl-predictor/actions/workflows/tests.yml/badge.svg" alt="tests"></a></p>

<p align="center">
<a href="RESEARCH_LOG.md"><b>Research log</b></a> ·
<a href="#what-we-learned">Findings</a> ·
<a href="#run-it">Run it</a> ·
<a href="DATA_SOURCES.md">Data &amp; credits</a>
</p>

Predicting who wins professional **Mobile Legends: Bang Bang** matches (MPL Philippines, Indonesia, Malaysia, Singapore, plus MSC and the M-series World Championships), and an open, round-by-round research log on **why teams win**.

This is a personal research project by Frenx. It started as an MPL Philippines win predictor and grew into a long-running study: every research round tests one idea honestly, using only information available before the match, and records the result whether it helped or not. New rounds are added to the [research log](RESEARCH_LOG.md) as they finish.

### New here? Start with these

1. **[RESEARCH_LOG.md](RESEARCH_LOG.md)**: one row per round, in plain language. What was tried, what came out, what changed.
2. **[What we learned](#what-we-learned)** below: the five-minute version with charts.
3. **[v2/picks/](v2/picks/)**: tools you can run yourself, like live series odds during a match.

## Where it stands

<p align="center"><img src="assets/accuracy_ladder.svg" alt="Accuracy ladder: coin flip 50%, pre-match 65.5%, live with draft 71.9%, confident picks 77.9%, after game 1 79.2%" width="760"></p>

| Measure | Test | Result |
| --- | --- | --- |
| Pre-match series accuracy | Rolling test, 3,492 MPL series, 4 leagues, 2019-26 | **65.55%** (Elo + empirical-Bayes Kalman ensemble; log loss 0.6205 vs Elo 0.6254) |
| Live series accuracy once the draft is locked | 2023-26 rolling, 4,795 map states | **71.9%** (from 71.3% without draft) |
| Live single-map accuracy | same | **62.4%** (from 61.7%) |
| Confident pre-match picks (model 70%+) | domestic, fixed threshold, 2019-26 | **77.9%** right on the 35% of series it calls (selective, not all matches) |
| After game 1, draft-aware | 2,577 series | **79.2%** |

**> **Audited numbers.** Headline numbers were re-run after two independent audits (13-14 Dec 2026) ([SCOREBOARD.md](v2/notes/SCOREBOARD.md)). The 2019-26 benchmark is development data, reused in hundreds of experiments; an improvement counts as confirmed only on prospective data at the checkpoints in [PREREGISTERED_S19.md](v2/notes/PREREGISTERED_S19.md). Selective-pick accuracy (about 77-78% on roughly a third of series) is not accuracy on all matches (65.5%).

The honest ceiling.** Even knowing each team's true season strength in hindsight, MPL series are only about 64-74% predictable depending on the league. Indonesia's model is already at its ceiling; in the other leagues the remaining gap sits almost entirely in each team's first few series of a season, before results reveal how good a reshuffled roster really is.

<p align="center"><img src="assets/league_ceiling.svg" alt="Model vs hindsight ceiling: Philippines 69.7 vs 73.8, Malaysia 67.8 vs 73.6, Singapore 62.9 vs 67.3, Indonesia 63.8 vs 64.1" width="760"></p>

## What we learned

- **Teams win mainly because they are stronger over the whole season**, and that strength is already captured by ratings. Form, fatigue, breaks between matches, coaches, travel, crowds, meta shifts, patches and box scores add nothing measurable on top.
- **The locked draft is the one new signal that works**: hero form in the current patch plus team-wide hero counters. It is a live signal only, because drafting well is not a stable team skill.
- **A team that just got stomped** (lost a map in under ~13 minutes) wins the next map only about a third of the time; this is in the live model.
- **Pick selectively**: model calls at 70%+ domestically, or 65%+ at internationals, hit about 77%.
- Over 300 rounds and about 260 tested ideas, 12 adopted. The null results are documented as carefully as the wins: each one rules out a reason teams win that the ratings don't already capture.

<p align="center"><img src="assets/idea_families.svg" alt="Ideas tested in rounds 1-122 by kind: draft and heroes 6 of 29 adopted, in-game 1 of 6, past results 3 of 35, rosters 1 of 31, schedule 0 of 17, outside data 0 of 4" width="760"></p>

Read the full story in **[RESEARCH_LOG.md](RESEARCH_LOG.md)**: one row per round with what was tried, what came out and what it changed.

## How much does each part of the model add?

Walk-forward test on 3,492 domestic MPL series (PH, ID, MY, SG, 2019-26). Log loss: lower is better, 0.693 is a coin flip.

| Model | What it knows | Accuracy | Log loss |
| --- | --- | --- | --- |
| Coin flip | nothing | 50.0% | 0.693 |
| Pre-season prior only | last season's strength of each team's players, never updated | 58.8% | 0.666 |
| In-season map win % | this tournament's results only | 64.9% | 0.656 |
| Plain Elo | results, every team starts equal | 64.6% | 0.636 |
| Elo + player carry | ratings follow players between seasons | 65.3% | 0.625 |
| EB-Kalman alone | player-based prior plus uncertainty-aware updates | **65.6%** | 0.622 |
| Ensemble (official) | average of Elo and EB-Kalman | 65.5% | **0.621** |

About 80% of the total gain over a coin flip comes from simply updating a rating after each result. More history doesn't help (the last 2-3 years do as well as everything), and the measured ~0.1% error rate in the results data costs almost nothing. Details: [SIMPLICITY_LADDER.md](v2/notes/SIMPLICITY_LADDER.md).

## Repository layout

| Path | What it is |
| --- | --- |
| [RESEARCH_LOG.md](RESEARCH_LOG.md) | Plain-language round-by-round log (updated as rounds finish) |
| [v2/research/2026-12-05_why_teams_win/](v2/research/2026-12-05_why_teams_win/) | One script per research round, its `out_*.json` results, and a numbered [README](v2/research/2026-12-05_why_teams_win/README.md) with full numbers |
| [v2/notes/](v2/notes/) | Research journal, scoreboard, reliability audit, literature reviews, pre-registered tests for the next season |
| [v2/picks/](v2/picks/) | Usable tools: live in-series model, draft helper, M8 World Championship simulator and scorer, "Frenx vs the model" pick log |
| [v2/mlbbpred/](v2/mlbbpred/) | The core package: data loader, rating engines, probability helpers, prospective test (`pytest v2/tests` runs its regression tests) |
| [v2/tools/](v2/tools/) | Data fetchers and `reproduce_scoreboard.py` |
| [v2/](v2/) | The v2 pipeline: data import and admission checks, rating models, evaluation, tests |
| [v2/data/](v2/data/) | Liquipedia-derived match, draft, roster and transfer data (CC BY-SA, see below) |
| [assets/](assets/) | README charts and the script that draws them from the research outputs |
| [legacy_v1/](legacy_v1/) | The original v1 predictor code (kept for history; it has known bugs, see its CODE_REVIEW.md) |

## Run it

Python 3.12+ with the packages in [v2/requirements.txt](v2/requirements.txt).

```sh
pip install -r v2/requirements.txt

# Run the regression tests, then rebuild every number in the scoreboard (~20 s)
(cd v2 && python3 -m pytest -q tests)
python3 v2/tools/reproduce_scoreboard.py

# Live series odds from a score, a locked draft and the previous map's length
python3 v2/picks/live_model.py --help

# M8 World Championship title odds (Monte Carlo)
python3 v2/picks/m8_sim.py --help
```

Some older v2 pipeline scripts (the MPL PH S1-S18 evidence recovery from early December) need source files that are not published here (their sites do not allow redistribution), so they will not run from this repo alone. Everything in the research rounds and `v2/picks/` runs on the published data.

## How the research works

1. **Chronological only.** Every prediction uses only information from before the series starts. Tests are rolling: fit on the past, predict the next block, move forward.
2. **One idea per round.** Compare against the current model on log loss and accuracy, with bootstrap confidence intervals by tournament.
3. **Many ideas, so correct for luck.** With hundreds of tests, a few will look good by chance. Meta-reviews apply multiple-testing corrections, and promising-but-unproven ideas are frozen in [PREREGISTERED_S19.md](v2/notes/PREREGISTERED_S19.md) to be scored on future seasons without refitting.
4. **No leakage.** Studies that use the same game's end-of-match stats (gold, towers, KDA) to "predict" that game are describing the result, not forecasting it.

Next: the M8 World Championship (17 Dec 2026 to 23 Jan 2027) is the first truly prospective test, followed by MPL Season 19.

## Data sources and credits

See [DATA_SOURCES.md](DATA_SOURCES.md) for full details.

- **Liquipedia** Mobile Legends contributors, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/): results, drafts, rosters and transfers. Data in `v2/data/` adapted from Liquipedia stays under CC BY-SA 3.0.
- **Data: MLBBHub (mpl.mlbbhub.com)**: per-game lineups and box scores for MPL S17-S18 used in several research rounds, with the owner's permission. Raw MLBBHub data is not stored in this repo; `v2/tools/mlbbhub_fetch.py` fetches it.
- **MLBBDex** ([achedon12/mlbb](https://github.com/achedon12/mlbb), MIT code; data from Liquipedia and the Mobile Legends community wiki under CC BY-SA).
- Official MPL ID match pages (id-mpl.com) and mlbb.io ranked statistics were used for individual research rounds; only aggregate results are published.

Mobile Legends: Bang Bang is a trademark of Moonton. This project is independent and not affiliated with Moonton, MPL or any team.

## License

Code: [MIT](LICENSE). Data in `v2/data/`: CC BY-SA 3.0, following its Liquipedia and wiki sources.
