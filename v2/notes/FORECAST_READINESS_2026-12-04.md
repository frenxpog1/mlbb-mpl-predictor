# Forecast readiness, December 4, 2026

Both models can now log real, timestamped forecasts. No forecast has been recorded yet, because no eligible fixture with a published start time exists today.

## What can be forecast, and when

| Event | Dates | PH teams | Forecastable by these models? |
|---|---|---|---|
| M8 Wild Card (Bangkok) | Dec 17–20, 2026 | None | No. Only MPL PH teams are rated |
| M8 Main Stage, Swiss (Istanbul) | Jan 3–10, 2027 | Aurora (rora), Team Falcons PH (flcn), seeded directly into the Main Stage | Only if rora meets flcn. Bo1/Bo3 |
| M8 Knockout + Grand Final | Jan 14–23, 2027 | Whichever of the two advance | Only rora vs flcn. Bo3, Bo5, Bo7 final |
| MPL PH Season 19 | Not announced (past seasons started late Feb–Mar; a guess) | All 8 | Yes, every series |

Source for M8 PH qualification and format: [bittopup M8 qualified teams (Nov 24, 2026)](https://news.bittopup.com/news/m8-qualified-teams-mlbb-world-championship). The local Liquipedia mirror (`data/external/dex/esports.json`, Nov 22) has Wild Card times but no pairings.

Rating teams from other regions (needed for most M8 matches) is the long-term "all MLBB tournaments" goal and is not built.

## Commands (run from `FrenzPredictionModel/`, recorded runtime)

Pre-match, both models. Record only once the fixture and start time are published; `--event-start` must carry a timezone and be in the future:

```sh
python3 v2/series_forecast.py scenario --team-a rora --team-b flcn --event-start 2027-01-05T15:00:00+03:00 --record --source-url https://...
python3 v2/kalman_candidate.py scenario --team-a rora --team-b flcn --best-of 3 --event-start 2027-01-05T15:00:00+03:00 --record --source-url https://...
```

For MPL PH S19 regular-season matches add `--mpl-season 19` to the Kalman command (applies the same season-start uncertainty bump as in training). Leave it out for M8.

In-series (live), after each map, before the next map starts (`--event-start` = next map's start):

```sh
python3 v2/kalman_candidate.py live --team-a rora --team-b flcn --best-of 5 --maps rora --event-start <next map start> --record --source-url https://...
```

After the series, record the result for every forecast ID (`outcome --forecast-id ... --outcome-a 1|0 --source-url https://...`; the default model uses `series_forecast.py outcome`).

Ledgers: default model `data/prospective_forecasts.csv` / `prospective_outcomes.csv`; Kalman candidate `data/prospective_forecasts_kalman_map_v1.csv`, `data/prospective_live_forecasts_kalman_map_v1.csv`, `data/prospective_outcomes_kalman_map_v1.csv` (created on first record). A second forecast for the same fixture and map state is refused; the first one stands.

## Known limits

- Ratings are frozen at Oct 25, 2026. Off-season roster moves are not reflected.
- A handful of PH-vs-PH M8 matches, if any, is far too few to judge a model. S19 is the first real test.
