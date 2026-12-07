# Multi-league layer, step 3: identity (2026-12-05)

Built by `v2/liquipedia_identity.py` from the step-2 layer and `data/external/liquipedia/liquipedia_identity_2026-12-05.zip` (2,690 player titles fetched on Frenx's Mac: 1,001 pages, 348 redirects, 1,469 without a page, 5 not returned; 0 HTTP errors). Nothing is admitted to training.

- `player_identity.csv`: roster name -> Liquipedia page after redirects (1,403 direct, 344 via redirect, 1,512 without a page and 298 never fetched kept as `name:` identities, 7 never-fetched names matched to the one page with that name). A bare-name redirect to a disambiguated page is refused when the roster flag and page country disagree (0 such cases). 772 players appear in 2+ competitions (625 with a page); these carry player ratings between leagues.
- r13: rosters now also read from the newer `{{TeamParticipants}}` format (MPL PH S15+ and other recent pages had no TeamCard), which raised coverage from 3,350 to 4,175 series. The 298 never-fetched players come from that format; a small follow-up fetch would give them pages.
- `team_key_links.csv`: inside each tournament, match team key -> roster card (exact 1,193, normalized 97, prefix/initials 141, same-initial abbreviation 115, starts-at-later-word 10; 17 ambiguous and 146 unmatched left unlinked). Letters-scattered-anywhere matching was tried and rejected (S7 'lpe' wrongly hit 'ONIC Philippines').
- Coverage: 4,175 of 4,514 main-stage series have rosters for both teams (ID 1,205/1,262, PH 1,099/1,131, MY 655/751, MY/SG 241/340, SG 404/428, internationals 571/602; source of truth: summary.json).

Liquipedia's MLBB wiki has no `Template:Team/...` pages (probe found 0), so team identity across seasons is not claimed here; player identity is the bridge.
Limits: registered rosters, not per-map lineups; players without pages are matched by name only within the data.
