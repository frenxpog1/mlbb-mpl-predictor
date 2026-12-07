# Patch research: mechanisms, evidence and missing coverage

**Latest follow-up:** [FOLLOWUP_REPORT.md](FOLLOWUP_REPORT.md) records all 341 recovered secondary winner labels, 73 resolved S6 series, expanded patch extraction, stronger validation and the new forecast ledger. The original official observation layer and earlier experiment remain preserved.

Checked November 29, 2026. Patches plausibly change team performance, but a public release date does not prove a tournament used that version.

## Coverage audit

All 109 legacy patch records were inspected. All 109 lack item adjustments; 74 have empty hero-adjustment objects. Several entries describe generic events rather than individual heroes. The match table generally stores season-wide version ranges, not exact per-fixture deployment. These are inadequate inputs for a trustworthy patch-strength score.

The coverage index contains 111 versions including newly indexed official articles. Ten full official articles were inspected; one official article body was unavailable. Two additional moderator transcriptions were reviewed for relevant balance sections. This is partial historical text coverage, not a claim to have read every patch ever released. Automatic counts include cosmetic and alternate-mode sections and are not validated balance features.

| Version | Official article | Review |
| --- | --- | --- |
| 2.1.40 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=3250621) | full_article_inspected |
| 2.2.16 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=3503357) | full_article_inspected |
| 2.1.88 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=3314600) | full_article_inspected |
| 1.9.42 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2820780) | full_article_inspected |
| 1.9.20 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2764736) | full_article_inspected |
| 1.9.06 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2744453) | full_article_inspected |
| 1.8.92 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2739213) | full_article_inspected |
| 1.8.78 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2704129) | full_article_inspected |
| 1.8.66 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2684699) | full_article_inspected |
| 1.8.56 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=2684728) | full_article_inspected |
| 1.9.90 | [Developer notes](https://www.mobilelegends.com/news/articleldetail?newsid=3062931) | article_body_unavailable |

## What needs to become structured data

| Change family | Possible performance pathway | Required scope check |
| --- | --- | --- |
| Hero skill/rework | Changes comfort picks, matchups and role options | Exact skill, level/scaling, hero availability and tournament version |
| Items | Changes damage, durability and build timing across many heroes | Full numeric/passive change; likely builds known before forecast |
| Emblems/spells | Changes lane trades, engage and objective control | Role and applicable mode; interaction with the hero/build |
| Jungle/minion economy | Changes rotations, farming speed and power spikes | Map/server/ruleset; gold and EXP timing |
| Objectives/turrets/map | Changes siege, comeback and contest decisions | Competitive battlefield applicability |
| Bug fixes/eligibility | Can enable or prohibit a pick independently of its nominal strength | Effective fixture/week and official restrictions |

Examples from inspected developer articles: 2.1.40 discusses Sora, roaming income, items, battle spells and base/turret durability. 2.1.88 includes Hirara, Retribution and creep/roaming economy changes alongside mode-specific statistics and Brawl sections. 2.2.16 discusses Masha/Bruno changes, minor-camp gold, bounty thresholds and minion gold growth. 1.8.78 includes emblem and jungle reward/buff changes. These are candidate mechanisms, not measured effects on any particular team. Public event changes are not automatically applicable to MPL.

Separate increased cooldown, increased damage and removed interactions. A global `BUFF=+1` cannot represent mixed effects, mastery, counters, composition or timing. The implementation computes relative numeric exposure by facet using historical pick shares, only after verified assignments and changes exist. It does not collapse the facets into invented team-strength points. Exposure from observed past picks is itself only a proxy for future adaptability.

## Conflicting secondary evidence

Moderator transcriptions for [2.1.61](https://www.reddit.com/r/MobileLegendsGame/comments/1rqrm1e/patch_notes_2161_org_server/) and [2.1.67](https://www.reddit.com/r/MobileLegendsGame/comments/1stbxo5/patch_notes_2167_org_server/) add useful leads. The latter disagrees with the stored overall Harith and Terizla labels and the recorded release date. `source_conflicts.csv` retains these disagreements pending developer confirmation. A publication date can differ from a deployment date or timezone. No automatic correction was applied. The exact 2.1.67a source/deployment remains unresolved.

A [historical MPL operations FAQ](https://ph-mpl.com/news/episode-2) discusses weekly prohibited heroes and broadcast announcements. It supports collecting eligibility separately, but does not establish the current 2026 rule or any fixture's patch. Consult current tournament evidence before applying that rule.

## Admission gate implemented

`patch_features.py` rejects version ranges and release-date assumptions. It requires one exact version and a tournament-confirmed source assignment. Individual changes must be marked verified, apply to tournament 5v5, and have been known by prediction time. Brawl and future-known changes are rejected by tests.

There are currently **zero verified exact tournament assignments** and no admitted numeric change rows. Patch variables are consequently not fitted. This is missing evidence, not a finding that patches do not matter. Public notes cannot fill the deployment gap by themselves.

Files: `coverage_inventory.csv` tracks every indexed version; `season_patch_gaps.csv` retains legacy season ranges; `official_review_inventory.csv` records article review coverage; `source_register.csv` distinguishes transcriptions; `tournament_assignments.csv` and `verified_numeric_changes.csv` define the required evidence schemas.

Next research should prioritize official match briefings, eligibility announcements and attributable tournament VOD patch indicators. Build fixture-specific assignments first, then extract applicable numeric and interaction changes, and compare a patch-exposure model with the same baseline on the same fixtures. Keep advance-server notes, public-server notes, hotfixes and tournament builds distinct.


## Expanded archive and the mixed-effect problem

The follow-up downloads a 340-version index and 18 detailed secondary records, retaining the full source JSON, attribution and transfer hashes. It extracts 134 sections and 1,029 hero-change rows without simplifying formulas. `secondary_fixture_claims.csv` holds 65 S17 claims across 64 fixtures; ONIC–Aurora on May 27 has two conflicting versions. These are candidate evidence, not admitted tournament assignments. Source dates for 2.1.61 and 2.1.67 are May 1 in this archive, conflicting with earlier public-note evidence, so those dates cannot drive assignment.

The archived 2.1.67a Aulus entry combines fewer stacks with removal of control immunity. Its Chou entry changes cooldown by level alongside damage and knockback distance. The 2.1.95a Hayabusa entry combines increased early-skill damage with reduced ultimate damage. In 2.2.16a, Aulus has level-dependent changes and Kalea has damage and movement changes. These examples show why a single overall buff/nerf number loses information. These hotfix examples were read from secondary archive records and still require developer and tournament-scope confirmation before training.

The inspected official articles, the archive index, detailed secondary notes and confirmed tournament assignments are separate coverage measures. The last still has zero entries. The admission gate can additionally require an assignment to have been known by forecast time, preventing a later-discovered patch claim from masquerading as a pre-match input.
