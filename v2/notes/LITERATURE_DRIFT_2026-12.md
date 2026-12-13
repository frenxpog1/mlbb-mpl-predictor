# Literature dive 28 (round 459, 2026-12-13): in-season rating drift and over-reaction relative to priors

Question: what does the literature say about ratings drifting away from pre-season priors during a season, and is
there an idea R441-458 has not covered?

| Source | Finding | Our rounds | Status |
|---|---|---|---|
| KenPom, "Preseason ratings: why weight?" (kenpom.com/blog/preseason-ratings-why-weight/, also ?p=354) | blending the preseason rating back in improves predictions through the whole season, with a weight that shrinks but stays above zero | A441 (R441-448): 10% from series 10; R447 weight curve | covered (this is A441) |
| Lopez, Matthews & Baumer, "How often does the best team win?" (arXiv 1701.05976, AoAS 2018) | state-space team strengths with season-to-season autoregression; between-season carry-over differs by sport | EB-Kalman, S2, persistence (round 1: PH/ID .97) | covered |
| NFL preseason results and the betting market (Yahoo/Ringer coverage of research) | even preseason games carry signal markets underweight | not applicable (MLBB has no preseason games) | n/a |
| Soccer odds over-reaction (Kurz-Kim? JQAS 2019 "Profiting from overreaction in soccer betting odds"; LSE eprint 115490); NBA/NFL market studies (J. Sports Econ 9(5) 2008; NBER f92072) | markets over-react to recent results, especially streaks | R384 found the opposite early (models under-react, lag-1 +.06); R446 late autocorrelation ~0; momentum vanishes once ratings update (Dec 4 round) | covered, consistent |
| Stern (1991) NFL point-spread model; Glickman & Stern (1998) | team strength evolves as AR(1) toward a mean between and within seasons | A441 is an AR(1) pull toward the roster prior (mean reversion target = prior) | covered |

## Possibly new
- **Anchor strength by prior certainty.** In a Bayesian reading, the pull toward the prior should be stronger when the
  prior is more certain (stable roster, many carried players) and weaker for rebuilt teams. R389 tested turnover only
  for R384. Queued **R466**: A441 gain split by roster continuity (share of carried players) and a w that scales with
  it, tuned 2019-21. Research only; A441 stays frozen.

Sources: https://kenpom.com/blog/preseason-ratings-why-weight/ , https://kenpom.com/blog/?p=354 ,
https://ar5iv.labs.arxiv.org/html/1701.05976 , https://www.degruyterbrill.com/document/doi/10.1515/jqas-2019-0009/pdf ,
https://researchonline.lse.ac.uk/id/eprint/115490 , https://ideas.repec.org/a/sae/jospec/v9y2008i5p488-503.html ,
https://conference.nber.org/conf_papers/f92072/f92072.pdf ,
https://au.sports.yahoo.com/want-to-beat-vegas-dont-ignore-nfl-preseason-results-175804061.html
