# Literature dive 18: crowds, pick'em and experts as new information (round 342, 2026-12-07)

**Why this dive.** R341 showed that half of the remaining error is early-season lopsided series. The early phase is calibrated, so the model is not wrong about what it knows: it lacks pre-season information. Human forecasts are the obvious free source of that information.

## What the literature says
- **Crowds vs pundits vs models (NFL, football).** Aggregated fan picks usually match or beat individual pundits. Against betting markets and good rating models they are roughly equal, and rarely better. LSE "Goal-line oracles" (football crowd forecasts) and the NFL "surprisingly popular" study (Judgment and Decision Making) find crowd majority picks near market accuracy, with gains from weighting confident or contrarian minorities.
- **Recognition heuristic** ("wisdom of ignorant crowds", JDM): even name recognition predicts winners above chance, because famous teams are strong. This warns that crowd signal can be mostly the same information as past results.
- **Smaller, smarter crowds** (Goldstein, McAfee & Suri, Microsoft Research): a few skilled forecasters beat large crowds. For us that means *expert* pre-season power rankings, not fan polls.
- **Where crowds add information beyond models:** at regime changes such as roster moves, new seasons and injuries, which is exactly our early-season gap. Experts watch scrims, bootcamps and roster news before any official results exist.

## What exists for MLBB
- **Official pick'em percentages (MPL app / M-series Pick'em):** not published as data. They show only inside the app, so no archive exists.
- **Pre-season power rankings:** many published articles. ONE Esports has MPL S9 (Feb 2022), MPLI, M3 and global rankings; there are also thegame.ph (S17), Hotspawn (S17), dugout.ph (S16), AFK Gaming (S9) and GosuGamers (S10). Coverage is patchy and the sources vary, but PH has one for most seasons.
- **Access:** these hosts are not on the cloud allowlist (curl blocked). WebFetch reads individual public articles. Reading a handful of articles by hand is ordinary browsing, not scraping, so it fits the rules.

## Rule check
Frenx's rule: "statements are for ideas only, never model inputs." That rule was about player and coach statements creating bias. Expert power rankings are forecasts, not team statements, but they are still human opinion. **So:** test them as research only. If they ever help, ask Frenx before any adoption.

## One test (R343)
**Do pre-season power rankings explain early-season strength beyond our season-start prior?**
- Collect one pre-season PH ranking per season for S11-S18 (2023-26; about 8 seasons x 8-10 teams), plus ID/MY where an article exists.
- Measure: Spearman correlation of expert rank with the residual of hindsight season strength minus the EB prior.
- Also: on early-phase series, LL of the ensemble vs ensemble + rank-difference term (leave-one-season-out).
- Small n (about 70-100 team-seasons), so the result is descriptive: report the effect size and CI. If the residual correlation is meaningfully above 0 (|rho| >= 0.25, CI excluding 0), it is a strong reason to build a proper archive.
