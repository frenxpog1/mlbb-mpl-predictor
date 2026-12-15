# Learning guide: predicting MLBB and understanding teams

Research date: November 29, 2026. This is a practical synthesis with links to original research and official documentation. It is not an exhaustive review of every paper in each field. “Implemented” means runnable in this v2; “research extension” means studied and specified but not validated on this dataset.

## 1. Start with the question and the information available

Before picking an algorithm, write a prediction contract:

| Question | What you can know | What you cannot use yet |
| --- | --- | --- |
| Who wins a series before it starts? | Previous fixtures, verified announced lineup, known format | Current-series map results or future draft |
| Who wins map 1 after side assignment? | Earlier history, blue/red identity | Map 1 results, unknown picks |
| Who wins map 2 before draft? | Same-series map 1 and known series score | Map 2 picks, bans or objectives |
| Who wins after draft? | Completed legal draft, side, lineup | In-game gold, kills or winner |
| Who wins at minute 10? | State observed up to minute 10 | Later objectives or final statistics |

These are different tasks. A model with live gold information should not be compared directly with a model making a forecast before a draft. Yang, Qin and Lei's [Dota 2 study](https://arxiv.org/abs/1701.03162) explicitly separates prior information from real-time information; it is relevant methodological context, not an accuracy target transferable to MLBB.

**V2:** learns map outcomes. Game 1 and later-map scores are saved separately. It does not yet train a live gameplay model or a validated series-outcome model.

**Try it:** explain why “last game's duration” can be legal for map 2 while “this game's duration” is not.

## 2. Probability: predictions express uncertainty

A 70% forecast means that across comparable cases assigned about 70%, the predicted outcome should occur roughly 70% of the time. One loss does not falsify it; a pattern of miscalibration does. It also does not mean we know a team's permanent “true strength.”

### Bayesian shrinkage

If a team wins 3 of 4 observed maps, its raw rate is 75%. Using a Beta(2,2) prior gives a posterior mean of `(3+2)/(4+4) = 62.5%`. This deliberately resists extreme conclusions from small samples. The prior is a transparent modeling assumption, not established truth about teams. More observations reduce its influence.

V2 uses this smoothing for historical rates. Team-report intervals use Beta posterior quantiles, but maps are correlated within series, so simple independent-trial intervals are only illustrative.

### Map and series probabilities

For a best-of-three with a constant independent per-map win probability `p`, winning the series has probability `p² + 2p²(1-p)`. At `p=0.6`, that is `0.648`. In real MLBB, side changes, adaptive drafts and substitutions can change `p` from map to map. The implemented dynamic-programming helper calculates the stated constant-p scenario; it does not establish those assumptions empirically.

Do not multiply every model probability together. Those models see much of the same information and are not independent pieces of evidence.

### Uncertainty has several sources

- Outcome randomness: even a well-understood matchup can go either way.
- Parameter uncertainty: too few relevant fixtures to estimate reliably.
- Measurement error: a bad draft record or wrong roster.
- Distribution change: a new patch, lineup or tournament format.

More layers in a neural network cannot repair missing or wrongly timed observations.

**Try it:** compare a 1/1 win record with 50/100. Which estimate should move more after one new loss?

## 3. Statistics: how to tell improvement from noise

### What the metrics measure

| Metric | Meaning | Limitation |
| --- | --- | --- |
| Accuracy | Fraction of thresholded predictions correct | Ignores confidence; threshold matters |
| Log loss | Penalizes confident wrong probabilities | One badly overconfident forecast can matter a lot |
| Brier score | Average squared probability error | Mixes calibration and discrimination |
| Calibration table | Mean probability versus observed win frequency | Sparse bins are noisy; bin choices matter |
| Series bootstrap interval | Resample series, retaining all their maps | Does not model every dependence across teams or seasons |

V2 chooses probability-blend weights using log loss on earlier forward predictions. It does not choose weights to maximize the latest-season accuracy. See outputs/calibration.csv for bin counts, not just a claim that probabilities are reliable.

### Time and groups

Randomly splitting maps may put the same series or a later version of a team into training and an earlier map into testing. The [scikit-learn cross-validation guide](https://scikit-learn.org/stable/modules/cross_validation.html) explains why time-dependent and grouped samples require appropriate splits. V2 evaluates successive seasons using earlier seasons for training; it also freezes cross-series information for a date because exact times are absent.

### Comparison discipline

Compare models on the same fixtures with paired predictions. A higher score on a different subset does not prove improvement. A small gap on 134 maps can easily be unstable. Try a paired series bootstrap of the log-loss difference before drawing conclusions. The reported per-model intervals are not a formal test of the difference.

Testing dozens of features until one improves Season 17 gradually turns Season 17 into training feedback. There is no untouched test left in the current workflow: v1 already examined that season. New dated fixtures are needed for prospective evidence.

### Correlation and causation

Suppose a team loses more when hero H is banned. Opponents may ban H because they are stronger, because of patch changes, or because the team already has a narrow draft pool. A ban association does not establish that banning H causes the losses. Opponent-adjusted modeling, patch/roster controls and future tests help; they do not magically create randomization.

**Try it:** explain why 70.15% logistic accuracy versus 69.40% ensemble accuracy does not establish that logistic will always win.

## 4. Ratings and conventional machine learning

| Method | What it learns | Strength | Weakness | V2 status |
| --- | --- | --- | --- | --- |
| Team Elo | A changing relative rating from prior results | Simple baseline, easy to inspect | Rating scale and update choices; ignores many matchup details | Implemented |
| Glicko-2 | Rating, uncertainty and volatility | Makes rating uncertainty explicit | Player participation and rating periods need careful definitions | Research extension |
| Logistic regression | A weighted sum passed through a sigmoid | Regularizable and relatively interpretable | Misses interactions unless represented | Implemented |
| Random forest | Average of many randomized trees | Handles interactions and nonlinear thresholds | Can overfit small subgroups and stale identities | Implemented, shallow |
| Gradient boosting | Trees added to reduce remaining error | Useful for tabular nonlinear structure | Flexible enough to exploit leaks or noise | Implemented, shallow |
| Hierarchical Bayesian model | Shared league patterns plus partial team/player effects | Useful for sparse teams and uncertainty | More assumptions and inference work | Research extension |

Elo gives `1/(1+10^(-rating_difference/400))`. The numbers 400 and update rate are conventions to validate for the task, not physical laws of MLBB. V2 uses team series-result updates and treats that probability as a baseline for maps; it may need calibration.

Glickman's [Glicko-2 specification](https://glicko.net/glicko/glicko2.pdf) includes rating deviation and volatility and batches results into rating periods. A future implementation should reflect actual team participation, not infer five starters from a season roster. **Do not interpret Glicko volatility as a direct measure of emotional instability.** It is a rating-system quantity.

In the [Grinsztajn et al. benchmark](https://proceedings.neurips.cc/paper_files/paper/2022/hash/0378c7692da36807bdec87ab043cdadc-Abstract-Datasets_and_Benchmarks.html), tree methods were strong on the studied medium-sized tabular datasets. This motivates including simple and tree baselines; it does not prove which method wins on these MLBB records.

**Try it:** identify a feature whose apparent predictive power could come from team identity rather than a generalizable mechanism.

## 5. Neural networks and deep learning

A neural network composes weighted transformations. Training changes the weights to reduce a loss using gradients. It is a mathematical learner; the word “neural” does not mean it understands a human brain or knows a player's thoughts.

| Architecture | Suitable input | Potential benefit | Main limitation here |
| --- | --- | --- | --- |
| Small multilayer perceptron | A small numeric feature vector | Learns nonlinear feature combinations | Small, correlated dataset; can overfit |
| LSTM / GRU | Ordered per-minute or per-action sequences | Models temporal progression | Current CSV lacks the needed reliable sequences |
| Transformer | Draft/action sequences with context | Models relationships over sequence positions | Requires trustworthy order, context and adequate data |
| Graph neural network | Player/team/hero interactions | Shares information through relationships | Graph built with future edges can leak; sparse combinations |
| Deep ensemble | Several independently trained networks | Models disagreement and predictive uncertainty | Extra computation; shared data biases remain |

**Implemented:** a small MLP with hidden layers of 12 and 6 units, input scaling and regularization. It is a candidate in the ensemble, not a claim that deep learning is superior. Its internal random validation split is disabled; evaluation happens on future seasons. The [MLPClassifier documentation](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html) documents training controls, regularization and automatic early-stopping behavior. More training epochs or hidden layers are not evidence of better generalization.

[Lakshminarayanan, Pritzel and Blundell](https://papers.nips.cc/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html) study deep ensembles for uncertainty estimation. Their benchmark findings make this a useful later experiment. They do not guarantee robust MLBB forecasts, especially when a roster or patch differs from training.

**Try it:** describe why an LSTM trained on arbitrarily sorted dates would learn an ordering artifact rather than genuine game progression.

## 6. Ensembling: combining models into one forecast

V2 uses a convex blend: `p_final = sum(weight_j * p_j)`, with nonnegative weights summing to one. All components predict the same map outcome using the same information boundary.

### How weights are learned without looking ahead

1. Train each candidate on seasons before season S.
2. Predict S and save each candidate probability, untouched by that season's labels during fitting.
3. For a subsequent season, learn blend weights using only previously saved forward predictions.
4. Predict that subsequent season with the already-fixed weights.
5. Repeat. The first evaluation season uses uniform weights because no earlier forward predictions are saved.

The full deployment bundle is fitted afterward on all available data; it is not used to report historical evaluation scores. [Phillips et al.](https://arxiv.org/abs/2204.06139) discuss how a Super Learner combines candidate learners through cross-validation and why specification choices matter. V2 uses the related idea of a constrained blend with explicitly chronological predictions. It is not a full reproduction of that paper's framework or guarantees.

### What can go wrong

- Similar models can make the same mistake, adding little diversity.
- Adding a poor component can hurt.
- A meta-model trained on in-sample component outputs sees unrealistically good predictions.
- Random-fold stacking can mix later fixtures into earlier forecasts.
- Learned weights can become stale after changes in the league.
- A better log loss can coexist with lower thresholded accuracy.

V2's actual latest-season result illustrates the last point: the ensemble is not the top model by every metric. Inspect all candidates rather than hiding the strongest single model.

### Calibration is a separate question

The [Guo et al. calibration paper](https://proceedings.mlr.press/v70/guo17a.html) found poor probability calibration in the modern neural networks it studied and evaluated post-processing methods. For this project, temperature or sigmoid calibration is a candidate, not an implemented guarantee. Fit a calibrator on an earlier chronological calibration slice and test later; do not fit it to the same observations used to advertise its improvement.

**Try it:** if two models always output identical probabilities, explain why blending them adds no information.

## 7. Game theory and advanced algorithms

Prediction asks “what will probably happen?” A game-theoretic policy asks “what should we choose when the opponent responds?” They require different validation.

### Draft as a sequential decision problem

A draft state includes legal picks/bans, action order, side, role coverage and rules. An action changes that state, then the opponent chooses a response. A useful evaluator estimates the resulting composition's performance while accounting for teams, players and patch. It cannot simply use raw hero win rate as a causal value.

[Chen et al.'s DraftArtist paper](https://web.cs.ucla.edu/~yzsun/papers/2018_recsys_drafting.pdf) models MOBA drafting as a combinatorial game and uses Monte Carlo tree search to evaluate hero combinations. This supports studying draft search, but its setting and evaluation do not validate an MLBB policy on our tiny professional snapshot.

### Algorithms worth understanding

| Idea | What it does | When useful | Main risk |
| --- | --- | --- | --- |
| Minimax | Chooses an action against a worst-case opponent response | Small reliable payoff trees | Humans may not follow worst-case play; branching explodes |
| Mixed strategy | Randomizes actions to reduce exploitability | Repeated strategic choices with meaningful payoffs | Bad payoff estimates give bad policies |
| Monte Carlo tree search | Allocates simulations to promising branches | Large legal draft spaces | A biased evaluator can confidently recommend bad drafts |
| Counterfactual regret minimization | Learns strategies through regret at information sets | Explicit imperfect-information games | Requires a correct game abstraction and information structure |
| Dynamic programming | Reuses solutions to repeated states | Series-score probabilities | Wrong independence/state assumptions give wrong forecasts |
| Reinforcement learning | Learns a policy from reward and transitions | A valid simulator or rich logged decision data | Offline actions are selected, not randomized; counterfactuals are missing |

[Zinkevich et al.](https://proceedings.neurips.cc/paper_files/paper/2007/hash/08d98638c6fcd194a4b1e6992063e944-Abstract.html) introduce counterfactual regret for large incomplete-information games and demonstrate it in poker. Treat that as a theoretical research direction. MLBB is not automatically a tractable poker-style abstraction, and these CSVs cannot support a claim of equilibrium-optimal drafting.

**Implemented:** a small zero-sum matrix maximin solver and a series-state probability calculator. A rock-paper-scissors test checks the solver. No MLBB payoff matrix was invented. MCTS, CFR and reinforcement learning are research extensions.

**Try it:** explain why a hero recommended against a passive opponent might fail against a team that changes its next pick.

## 8. Psychology and how people think

Players must attend to changing information, coordinate actions and decide under uncertainty. Plausible concepts include working-memory load, attention, anticipation, communication and response to setbacks. But these are latent mechanisms unless measured; a result label is not a brain scan.

In a [2021 esports competition study](https://pmc.ncbi.nlm.nih.gov/articles/PMC8000917/), researchers measured anxiety, perceived match importance and cortisol in 25 expert and 20 control participants. They reported anticipatory differences, but not significant winner–loser differences on those variables. The small, specific League of Legends sample does not supply a universal coefficient relating “stress” to MLBB wins. That is precisely why inventing a tilt score from match losses would be unjustified.

### Translate ideas into observable, testable questions

| Concept | Observation we could collect | Alternative explanation to check |
| --- | --- | --- |
| Recovery after a setback | Next-map outcome and annotated decisions after defeat | Opponent strength, side swap, draft adaptation |
| Decision load | Timing of decisions during overlapping objective threats | Gold deficit, vision, legal available options |
| Coordination | Time-aligned rotations or structured communication coding | Team composition, map position, opponent pressure |
| Adaptation | Draft/strategy changes after a loss | Patch, format, comfort availability |
| Fatigue | Verified schedule and prospective self-report | Travel, illness, competition quality; not inferable from schedule alone |
| Pressure | Predefined elimination context plus prospective questionnaire | Different opponents and formats |

**Currently implemented:** descriptive next-map-after-loss rates, first-map results, side splits and draft frequencies. These are behavior summaries, not measurements of anxiety, intelligence, cortisol, resilience or personality. Team reports explicitly use “review question” language.

### How to learn a team's weaknesses responsibly

1. Identify a repeatable pattern with counts and uncertainty.
2. Compare fixtures under similar opponents, patch, side and lineup.
3. Watch both successful and unsuccessful examples; record observable decisions with VOD timestamps.
4. Separate “what happened” from “why I think it happened.”
5. Form a hypothesis that later evidence could disprove.
6. Test it on later fixtures before calling it a stable weakness.

For example: “Team A won 3 of 11 maps immediately after a loss” is an observation. “Team A tilts” is an unsupported psychological interpretation. “Test whether its post-loss draft becomes more predictable” is a useful next research question.

## 9. Explainability and error analysis

Feature importance tells us what a fitted model uses, not what causes victory. [Scikit-learn's permutation-importance guide](https://scikit-learn.org/stable/modules/permutation_importance.html) also explains how correlated inputs can mask one another's importance. Elo, form and historical win rate are correlated; their individual rankings should not be treated as separate causal discoveries.

For every serious forecast error, record: prediction time, available inputs, predicted probability, actual result, missing data, opponent, side and a short evidence-based explanation if one exists. Check whether errors cluster around a new patch, new lineup, rebrand, low-data team or late series map. Do this before adding more features.

## 10. The research plan and learning order

| Stage | Build or learn | Gate before moving on |
| --- | --- | --- |
| 1. Data | Source provenance, missingness, identity, chronology | Records reconcile and gaps are explicit |
| 2. Probability | Conditional probability, smoothing, calibration | Can explain a 70% prediction and its limits |
| 3. Baselines | Elo and logistic regression | Reproducible forward predictions |
| 4. ML/NN comparison | Shallow trees and a small neural net | Same inputs, same splits, recorded settings |
| 5. Ensemble | Earlier-season probability blending | Beats or complements simple baselines on future evidence |
| 6. Team analysis | Opponent-adjusted patterns and VOD annotation | Observations separated from causal/psychological claims |
| 7. Draft strategy | Legal state, verified draft order, utility model | Future prediction quality before recommending actions |
| 8. Temporal deep learning | Gold/objective/action sequences | Enough reliable sequences and a valid cutoff |
| 9. Psychology | Prospective measurement and defined hypotheses | A measure actually observes the claimed construct |

The central finding from [Kapoor and Narayanan's leakage study](https://arxiv.org/abs/2207.07048) is that methodological errors can make complex models look much better than they are. For this project, the practical lesson is to preserve the experiment trail and challenge every impressive result with a simple baseline and a timeline check.

Continue in WORK_LOG.md: question, method, data snapshot, split, result, interpretation, limitation and next falsifiable question. That makes the project a learning record instead of a pile of increasingly complicated scripts.


## Follow-up: patches, correlated factors and verification

Read DATA_RECOVERY_REPORT.md for the recovered evidence, PATCH_RESEARCH.md for version coverage and tournament deployment gaps, and RESEARCH_PROTOCOL.md for the controlled series experiment. The concrete lesson is that useful associations can be learned without a causal explanation, but future availability and changing patches must be checked. More features did not establish better probability estimates here. Numeric coefficients are conditional associations, not shares of causal responsibility. Actual future drafts, post-game statistics and guessed psychology cannot enter a pre-series forecast.

Implemented: strict source recovery, facet-specific patch exposure helper with evidence gates, chronological series ablations and source/availability tests. Still missing: exact tournament patch assignments, recovered scoreboard map winners, independently resolved conflicts, and prospective validation. No claim that all historical patches have been read or all data is complete is justified.


## Follow-up learning: evidence can disagree, even on an official site

FOLLOWUP_REPORT.md shows six Season 6 archive discrepancies resolved using contemporary reports, and all 341 supplemented map winner labels with explicit source grades. A useful data pipeline retains the original observation and the resolution, so a future correction is possible. Source reputation helps prioritize research but does not make individual fields infallible.

The stronger validation is implemented in validation_controls.py and sensitivity_checks.py. Shuffling outcomes and rebuilding history asks whether the pipeline invents prediction under a null signal. Supplying the actual outcome in an isolated positive control demonstrates how leakage produces 100%. Week/season blocks test sensitivity to dependence assumptions. Each method has limits, explained in its saved results. Neither chance-level null results nor passing unit tests prove universal model correctness.

The refreshed series rating baseline and append-only ledger are implemented in series_forecast.py. Current map, lineup and patch evidence are still required for richer forecasts. Team-specific historical patterns are saved for all eight S18 teams; tactical and psychological interpretations require direct evidence.


## Field-level corroboration and evidence joins — implemented November 29, 2026

`continue_research.py` joins source claims by season, stage, team pair and source date window before checking the score. It requires a unique fixture and preserves perspective, disagreement and evidence grade. Strength: a bad score becomes a visible conflict rather than disappearing from the join. Weakness: the external report can still be wrong and exact dates/lineups need separate evidence. Required data: an attributable contemporaneous score or complete game narrative, source publication date, temporal scope and season-specific name aliases. Fifty-two S5 scores have this corroboration; zero exact dates are certified by this pass. Sources and exact row-level notes are in CONTINUATION_REPORT.md and data/evidence/s5_contemporary_score_claims.csv.

The two Tracyy hero candidates are implemented as review overlays only. Raw values remain blank, candidate values retain caption-grade evidence, and training admission is false. This preserves the distinction between consistency with a draft, player-level evidence and visual certification. A date disagreement, missing frame or unknown information time stays unresolved rather than becoming an invented feature.


## Bracket completeness and chance events — implemented November 29, 2026

A score check on existing rows cannot discover a match that was never collected. Audit the full event bracket by round and compare counts as well as outcomes. Two teams may play twice on the same day; opponent/date deduplication would erase a real rematch. The official S2 reports demonstrate ten playoff series versus nine rows, including separate upper and grand finals between Bren and Cignal. S4's absent 3–2 final still needs exact round reconciliation. Code: bracket_completeness.py. Strength: surfaces missing-series candidates without changing valid existing scores. Weakness: raw data lacks round identity, so some findings still need source adjudication. Sources and statuses: BRACKET_AND_CONTEXT_REPORT.md.

Battlefield changes belong alongside hero, item and economy changes. For a forecast before a map draw, combine conditional scenario probabilities only under supplied, defensible map weights; otherwise retain scenario bounds. For a later forecast, admit the realized variant only with fixture/game evidence known by the cutoff. Code: forecast_context.py; implemented gates and scenario mathematics, not a learned feature or draft recommender. Required data: actual map, reveal stage, exact information time, tournament scope and source. Primary 2025 announcements justify collection but not fixture assignment or unchanged 2026 rules. See the new report for developer/league source links, an explicitly hypothetical numerical example, and statistical/causal limitations.


## Repaired outcome subset versus benchmark update — implemented November 29, 2026

`recover_s2_playoffs.py` turns primary report claims into ten series and 26 map winners while preserving raw observations. It validates each ordered sequence against its reported score and stops when the required wins are reached. Strength: actual reusable repair records replace a mere missing-data warning. Weakness: the verified subset contains playoffs only and has no exact map times, sides or drafts; it does not certify the regular season. Required data: primary round-level fixture evidence, individual game winner narrative and documented identity scope. Status: outcome tables implemented, frozen model unchanged. Sources: the official S2 day-1/day-2 reports linked in S2_PLAYOFF_RECOVERY.md.

Do not automatically treat more rows as better evidence: playoff selection, historical roster changes and team alias mistakes can alter the target population. Report a new dataset version and evaluate it under a recorded protocol before comparing its model scores. An event-day boundary can support conservative retrospective history updates, but it cannot establish what was known at an exact within-day cutoff.


## Structural coverage and source coverage — implemented November 29, 2026

`evidence_inventory.py` compares linked raw map counts against each original series score before aggregating. Extra maps in one series cannot cancel missing maps in another. Strength: exposes systematic S1–3 omissions and provides an inspectable per-season denominator. Weakness: wrong original scores or wholly absent fixtures are outside that internal denominator. Required external evidence remains full fixture/bracket records. A zero internal shortfall is not certification: S4 demonstrates that existing rows can agree while a final result is absent.

The S4 final supplement stores the reported 3–2 result and the five winners logically implied by a reverse sweep under a BO5 format. That is graded inference, not frame-level observation; preserve the derivation and leave the legacy merge unresolved. The current catalog and STATUS.md distinguish verified/source-observed subsets, corrections, candidates and frozen experiments. This prevents count inflation and makes incomplete research easier to inspect.


## League calendar and executable admission contracts — implemented November 29, 2026

Model chronology is defined by the source league calendar, not whichever timezone a caller supplies. Shared helpers convert aware timestamps to Philippine dates and reject ambiguous event/patch information times. This prevents same-day future results from slipping across an apparent date boundary. A completed draw is a valid sporting result but cannot silently become a loss in a binary winner model; reject it here or define and validate a separate draw-aware target. Duplicate source fixtures must not become extra evidence merely because their local keys differ.

Participant history now requires fixture/date/team linkage. General context or unrelated same-day rows cannot alter a team's roster features. Strength: these contracts make corruption and leakage failures explicit before training or prediction. Weakness: correct metadata cannot prove the underlying report true. Required data: valid targets, fixture identities, actual source linkage and explicit timezones. Status: executable guards and 30 relevant passing tests; feature and probability parity on current valid history. See RUNTIME_FIXES.md for examples, archived code and validation evidence.


## Tracking a forecast fairly

See [LEDGER_FIXES.md](LEDGER_FIXES.md) for the implemented read-only evaluator. Count the first valid forecast for each exact fixture group; ten revisions of one match are not ten independent trials. Keep pending/invalid/conflicting outcomes visible so missing results cannot silently improve the reported subset. Brier score measures squared probability error; clipped log loss penalizes confident mistakes strongly. Accuracy alone discards confidence. Calibration bins describe this scored sample and need enough observations before interpretation. Neither good historical calibration nor an unverified CSV timestamp establishes future reliability. Actual ledgers currently contain no forecasts/results, so no prospective performance is measured.


## Evidence admission before modeling

Implemented: [data-admission audit](DATA_ADMISSION.md) records one decision per registered observation without merging training data. The key distinction is the unit of evidence: a series, map, participant slot and article claim cannot all count as independent matches. A duplicate agrees with an existing observation but adds no independent outcome. A source grade records how a claim was obtained; it is not a numerical feature weight or proof of correct timing.

Read outputs/data_admission/decisions.csv alongside its source URLs and the existing source reports. Strengths are explicit reasons, preserved provenance, conflict/linkage checks and reproducibility. Limits include uninspected new sources, missing fixtures outside registered layers and unresolved identities/availability times. Next work is human/source adjudication followed by a separately designed chronological extension experiment; automatic promotion and new performance improvements are not implemented.


## When two plausible sources disagree

The [S5 opening review](S5_OPENING_REVIEW.md) gives a concrete example: a report names Granger where the raw team draft contains Claude. Preserve both values and seek the relevant broadcast frame; neither source becomes truth because its other fields agree. Five map winners agree with reporting, but those comparisons do not independently validate every draft field.

A pre-event schedule expresses an intention, a publication date identifies a document, and a game timestamp describes an event. Keep these separate. An announced February 29–March 1 weekend strengthens a date concern without proving all five actual fixture days. Implemented comparison code exposes these distinctions; primary frame-level adjudication and complete historical dates remain unfinished.


## Margin-aware ratings and "surprise" form — implemented December 2, 2026

A plain Elo treats a 2–0 and a 2–1 the same. The map-share Elo updates on the fraction of maps won: actual share minus expected win probability, times K=24. It keeps more information from each series and beat series Elo in every rolling season, S12–S18. Strength: the scores are already verified, so no new data is needed. Weakness: a dead-rubber or experimental map counts like any other. Required data: verified series scores. Status: implemented in v2/merged_training.py; see outputs/merged_training/MERGED_TRAINING.md.

Recent form mostly repeats the rating, because good teams win often. The useful part is the *surprise*: how far a team's recent results ran above or below what its rating expected (its residual). Averaging the last five residuals gives a feature only weakly tied to the rating (correlation 0.24), and adding it improved log loss in all six development seasons. Plausible readings include roster changes, meta shifts or improvement that the rating has not yet absorbed. These are hypotheses, not measured causes. Weaknesses: five series is a noisy window, the window length was chosen without tuning but also without theory, and the gain is mainly calibration rather than more correct picks. Status: implemented in v2/merged_training_round2.py; see outputs/merged_training/round2/ROUND2.md.

Two general lessons came out of this work. First, decide the pass rule and the deciding seasons before running; here that was S12–S17, with S18 shown but never used to choose. Second, more flexible models such as gradient boosting on every feature did worse on about 700 training series. Better inputs helped; more model capacity did not. A shuffled-label control should give near-coin-flip log loss. Its accuracy can still sit above 50% when matchup ordering has a base rate, so read log loss rather than accuracy for that control.


## Reading the merged-model audit

The [independent audit](CODEX_CLAUDE_AUDIT_2026-12-04.md) reproduces the reported candidate and distinguishes reproducibility from future validation. Pairing compares two forecasts on the same fixture; grouping by season changes the resampling assumption, but six season clusters cannot represent every source of uncertainty. Selection on development data still requires a fresh test. Model output agreement is not independent verification of the source scores.

The residual feature uses information available before the day's updates, but remains a heuristic based on map share. The exploratory hero helper needs the same participant linkage contract as the base pipeline: same date alone does not make a record relevant. An invariance test with an unrelated synthetic fixture exposes that failure without adding fake rows to real evidence.


The December 4 repair also illustrates numerical reproducibility limits: archived boosting predictions differ across the audited runtimes even though the valid feature frames before/after the linkage repair are identical. Record runtime versions and actual maximum errors rather than treating a script's exit code as a parity result. The selected logistic candidate reproduces independently; source-score certainty and future validation remain separate questions.


## Is a dataset legitimate?

[The December 4 dataset audit](DATASET_LEGITIMACY_AUDIT_2026-12-04.md) separates three questions: does a record have a valid structure, does it agree with attributable external evidence, and was that information available for the prediction task? All are necessary, and one does not substitute for another. Exact raw map/score consistency can coexist with an entirely missing final. An official score display can corroborate a winner without certifying a draft or actual timestamp. A derived winner conditional on a series score is not a separately observed match.

The implemented audit links fixtures before checking labels, preserves disagreements, reports inaccessible seasons separately, and hashes inputs to catch accidental edits. Its strengths are inspectable comparisons and explicit scope; its limits include source dependence, inaccessible records and unverified information timing. This is why 715 primary agreements support the historical series task while missing rosters and guessed patches still block stronger feature claims.


## Improving weak data without fabricating it

[The quality controls](DATA_QUALITY_IMPROVEMENTS_2026-12-04.md) implement field-specific eligibility. A supported series winner can coexist with an unusable draft, missing roster or uncertain time. Keep the outcome while blocking the unsupported field. Incomplete map-level evidence is excluded as a group rather than silently turning a five-hero team into a four-hero sample. This reduces one missingness distortion but can introduce selection bias if missing maps differ systematically; eligibility is not proof of unbiased sampling.

A score-derived map is a conditional deduction from its parent score. It can explain a gap, but it adds no independent verification. Two source records about the same map are not two outcomes. Patch candidates require exact fixture deployment and known-at evidence; a plausible guessed version stays out. The implemented repair queue names the evidence needed for adjudication, while actual recovery is still incomplete. All new default hero-feature behavior is versioned separately from archived experiment metrics.


## Implemented: source triangulation and conflict retention (December 4, 2026)
Compare date, season-specific teams and team-assigned score, independent of row orientation. Strength: exposes table errors without overwriting evidence. Weakness: syndicated stories can share a source; agreement is not independent replication, and a publication timestamp is not an event timestamp. Required data: attributable event-specific reports and unambiguous fixture linkage. Implemented in recovery_review.py; S8 findings and source links: EVIDENCE_RECOVERY_2026-12-04.md. No new training data or accuracy claim.


## December 4, 2026 — S8 resolution update

Implemented scoped evidence resolution: close a historical outcome task through attributable event reporting only when the queue's required evidence allows that alternative. Preserve contradictory claims, evidence tier and unknown fields. Strength: auditably resolves usable facts without demanding an inaccessible single website. Weakness: reporting can err or share upstream sources; coverage is not publisher independence. Required data: event date, participants, team-assigned score, report URL, retained source and human interpretation. Implemented in recovery_review.py / evidence_quality.py / data_admission.py. See S8_RESULT_RESOLUTION_2026-12-04.md for source links and findings.


## December 4, 2026 — Administrative-outcome correction

Implemented outcome semantics: administrative standings awards are valid results but should not enter played-performance history as actual maps. Strength: separates league enforcement from in-game skill and avoids looking for nonexistent drafts. Weakness: only explicitly reviewed administrative events are excluded; post-event filtering can change the evaluation population, so keep target definitions and before/after outputs explicit. Required data: attributable ruling/no-show report, event identity and awarded score. Defaults now exclude known no-play awards; archived reproduction is opt-in. Source links, sensitivity and limitations: ADMINISTRATIVE_OUTCOME_CORRECTION_2026-12-04.md.


## December 4, 2026 — Corrected baseline retrain

Implemented versioned retraining and independent reproduction. Store the exact used rows/features, source/code hashes, settings and numerical runtime; refuse to overwrite prior versions. Strength: a stored prediction can be tied to its actual model/data instead of a mutable filename. Weakness: same-runtime reproducibility does not establish source truth or out-of-sample accuracy, and library versions may alter numerical results. Final fitting uses all corrected available history; performance is measured by separate earlier-season fits, while future validation requires forecasts logged before events. Implemented in series_forecast.py and verify_retrained_baseline.py; current artifact and split results: CORRECTED_BASELINE_RETRAINING_2026-12-04.md.


## When an official scoreboard belongs to a different match — December 4, 2026

An official page can attach a scoreboard to the wrong game. One check is cheap: do the listed players appear anywhere else in that season for those teams? In the April 18, 2026 TNC–TWIS game 1, none of the ten did, while games 2 and 3 used the regular rosters. That is strong grounds to **exclude** the record, but it does not tell you the true draft; the competing legacy draft still needs its own source. Mirrors (fan sites repeating league data) agree with their source by construction, so they add no independent support. Strength: needs no new data. Weakness: a genuine full-substitute lineup would also fail it, so it flags rather than proves. Status: applied manually in [DRAFT_PARTICIPANT_REVIEW_2026-12-04.md](DRAFT_PARTICIPANT_REVIEW_2026-12-04.md); not yet an automated audit.

Respect a site's robots.txt. If an automated fetch is refused, a person can open and save the page instead, and the saved copy becomes the evidence capture.


## One map, many records — December 4, 2026

When several files describe the same game, join them on a single identity (here: legacy match ID + game number) before counting anything. Three useful outcomes follow: agreement (corroboration, not a new game), a conflict (needs adjudication), or new information such as an unknown game order. If a source states only one game of a 2–1 series, the score fixes the other early game. Record that game as *derived after observation*, never as observed. Implemented in `missing_map_reconciliation.py`.

## Versioning a research candidate — December 4, 2026

A candidate model earns a bundle before it is used for anything forward-looking. The bundle holds the exact code and inputs with SHA-256 fingerprints, the runtime, the training features, and the state needed for inference, and it refuses to load if anything changed. That makes "this model said X on date Y" checkable later, which prospective evaluation depends on. A bundle is not a claim of better accuracy. Implemented in `candidate_bundle.py` for `map_share_residual_v1_2026-12-04`.

## Masked-hero (self-supervised) draft learning — December 15, 2026
Status: implemented (tools/p3_masked_hero.py, tools/p3_draft_fit.py). Learns draft structure well (R487) but its draft-fit score does not predict winners (R488, negative).
Idea: hide one hero of a finished draft and train a model to guess it from the other nine, as language models guess a
hidden word. No match result is used, so every drafted map (all tiers) can teach which heroes go together and against
which. Strengths: uses far more data than win-label models; learns hero roles and pairings without labels. Weaknesses:
"fits the draft" is not "wins"; meta drift needs decay weights and refits; pick order is unverified so drafts are
unordered sets. Data: hero lists per map (Liquipedia layers). Baselines: frequency, PMI co-occurrence. Reading: Devlin et
al. 2019, BERT (https://arxiv.org/abs/1810.04805); Mikolov et al. 2013, word2vec CBOW (https://arxiv.org/abs/1301.3781).
