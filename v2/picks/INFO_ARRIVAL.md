# When to trust the call during a series (round 243, 2026-12-07)

Based on 1,743 MPL series from 2023 to 2026 (PH, ID, MY, SG) where every game's draft is known. "Right" means how often the team the model favours at that moment goes on to win the series.

## Bo3 (1,538 series)

| Moment | Model right | Typical swing in the odds |
|---|---|---|
| Before the series | 67% | – |
| After the game 1 draft | 67% | 2 pts |
| After game 1 | 81% | 22 pts |
| After the game 2 draft | 81% | 2 pts |
| After game 2 (includes 2-0 sweeps) | 83% | 21 pts |
| Game 3 draft, at 1-1 | 62% | 5 pts |

## Bo5 (161 series)

| Moment | Model right |
|---|---|
| Before the series | 64% |
| After game 1 | 72% |
| After game 2 | 76% |
| After game 3 | 82% |
| Game 5 draft, at 2-2 | 62% |

## Bo7 (44 series, small sample)

| Moment | Model right |
|---|---|
| Before the series | 64% |
| After game 1 | 68% |
| After game 3 | 82% |

## How to read this

- **Results carry almost everything.** About 98% of what the model learns during a series comes from who wins each game. Drafts usually move the odds by only 1-3 points.
- **Drafts matter most in a decider.** At 1-1 in a Bo3 (or 2-2 in a Bo5) the series is close to a coin flip, and the draft moves the odds by about 5 points. That is the moment to read the draft closely.
- **Game 1 is the big moment in a Bo3.** The model is right 81% of the time after game 1, and it is the same call as backing the game 1 winner.
- **Long series reward patience.** In a Bo5 or Bo7, the call is about as reliable as a Bo3's after game 1 only after three games.

These figures are from MPL league play. International matches are a bit less predictable.
