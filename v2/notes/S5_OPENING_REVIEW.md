# S5 opening-week source review

November 30, 2026. This pass rereads two contemporary result narratives and an opening-week announcement. It compares source claims with raw records, without overwriting either. The three outstanding series scores remain unresolved; S5 contemporary score corroboration is still 52/55.

## Findings

The [Bren–Sunsparks report](https://www.dugout.ph/2020/02/bren-opens-mpl-ph-season-5-with-win.html) supports the recorded three-map winner order. The [Geek Fam–ULVL report](https://www.dugout.ph/2020/02/ulvl-sweeps-geekfam-to-open-mpl-ph.html) supports both ULVL winners. These five maps already exist in the raw data. They are corroborations, not five newly recovered or independently certified maps.

Eight partial team-draft comparisons produce seven agreements and one conflict. Geek Fam's game-1 raw list contains Claude; its report mentions Granger. Agreement of other named heroes does not adjudicate this discrepancy or certify complete drafts, player assignments or sides. Preserve both versions until broadcast evidence can identify the correct draft. No raw hero was changed.

The [February 21 announcement](https://gadgetsmagazine.com.ph/technology/gaming/mobile-legends-pro-league-philippines-returns-for-season-5) schedules opening weekend for February 29–March 1. Two raw fixtures dated February 28 fall outside that announced window. Three other raw dates remain within the broad weekend but disagree with the existing secondary schedule candidates. Plans and publication dates are not actual event timestamps, so none of the five dates is automatically repaired. Repeated announcements may share a press release and should not be counted as independent confirmations.

## Reproduce and inspect

```sh
python3 v2/review_s5_opening.py
python3 v2/data_admission.py
python3 v2/s5_opening_tests.py
python3 v2/admission_tests.py
```

See [18 row-level comparisons](../outputs/s5_opening/opening_review.csv), [counts/input hashes](../outputs/s5_opening/manifest.json) and [the source-claim file](../data/evidence/s5_opening_narratives.json). The admission report now includes this comparison layer: 12 corroborations, one quarantined draft conflict and five date reviews. These categories concern comparison claims, not silent removal or replacement of raw match rows.

## Retrieval limits and next concrete evidence

Two third-party video leads were located for BSB–Omega game 3 and Execration–ONIC game 1. Only search metadata was accessible; direct video opens failed and no frames were decoded. Their titles, upload dates and claimed game numbers do not establish final scores. A broadcast mirror returned HTTP 403; a BusinessMirror announcement returned HTTP 429 on direct opening. They were not promoted into independently inspected result claims.

The unresolved score fixtures remain Blacklist–STI, BSB–Omega and Execration–ONIC. Need complete final scoreboards or explicit contemporary result accounts, plus fixture-linked date evidence. The Geek Fam draft conflict specifically needs its game-1 draft/scoreboard frame. No new patch deployment evidence, exact known-at timestamp, psychological measurement or prospective forecast was established.

Seven new behavioral tests plus the 17 admission tests pass. Checks exercise score-independent fixture matching, duplicate fixture/map handling, contradictory map winners, impossible BO3 sequences, unrelated draft teams, announcement/date separation and admission categories. Raw/frozen data and both saved model bundles remain unchanged. No model fit or accuracy experiment was run.
