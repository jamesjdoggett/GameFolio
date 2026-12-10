# GameFolio final review

The seven core requirements below come from the approved proposal's technical requirements. This review also uses the current [PRD](../prd/gamefolio.md), [phased plan](../plans/gamefolio.md), and the final instruction to count HTMX and external API integration as the two additional features. The approved proposal was available separately. A standalone grading rubric was unavailable for independent comparison.

## Requirements and evidence

| Requirement | Status | Evidence |
| --- | --- | --- |
| 1. Authentication | Covered | Django registration, login, POST logout, and optional verified-email recovery. Tests cover login, reset eligibility, verification expiry and replay, and sign-in after reset. |
| 2. Authorization | Covered | Collection entries, wishlist rows, covers, and account settings are owner-scoped. Shared links expose only titles and selected platforms. Tests cover cross-owner reads and changes, anonymous access, CSRF, revocation, and expired HTMX sessions. |
| 3. Data models and relationships | Covered | User, Game, Genre, Platform, CollectionEntry, and WishlistEntry models represent shared catalog and personal data. The collection and wishlist connect users to games through owner-scoped records. Migrations also cover sharing and recovery state. |
| 4. Validated data entry and CRUD | Covered | Users can create, view, edit, and delete collection records and manage wishlist entries. Django forms validate input server-side. Tests cover invalid platforms, statuses, ratings, reviews, and cover uploads. |
| 5. Search, sorting, filtering, and pagination | Covered | The collection supports title search, combined genre/platform/status filters, approved sort options, and stable pagination. Live catalog results page independently. Tests verify ties, query retention, and later-page editions. |
| 6. Business logic | Covered | Database constraints enforce one collection entry and one wishlist entry per owner and game. Ratings are optional and limited to 1–10 in half points. A review requires a rating. Collection adds and wishlist moves clear the correct wishlist row atomically. Tests directly exercise duplicates, rating bounds and precision, and transfer rollback. |
| 7. Verification | Covered | 55 automated tests passed, alongside Django and Ruff checks. The development log contains research, prototype selection, planning, phase implementation, user reviews, and the search override. The user accepted the final browser verification. |
| Additional feature 1, HTMX | Covered | Catalog search, collection filters, play-status changes, and wishlist actions update in place. Standard navigation and forms remain available. Tests cover HTMX fragments, errors, and fallback request flows. |
| Additional feature 2, external API integration | Covered | IGDB uses server-side Twitch OAuth, live title search, match ranking, paging, rate-limit handling, verified game IDs, and local saved-data fallback. Automated tests simulate upstream responses. The user previously verified and accepted corrected live search. |
| Retained proposal feature, file uploads | Covered | JPEG, PNG, and WebP uploads are validated and normalized, then stored privately. Tests prove invalid uploads preserve the existing cover and other users cannot access it. |

## Scope changes and known limitations

- The approved proposal described a manually maintained catalog, one entry per game and platform, and a 1–5 score. The accepted product uses live IGDB search, one entry per owner and IGDB game ID with optional platform selections, and 1–10 half-point scores.
- The final feature checklist counts IGDB and HTMX as the two additional features. Validated private covers from the original proposal are still implemented. Planning also added opt-in sharing, verified-email recovery, and the visual card grid.
- The user rejected eight-game demo coverage during Phase 5 review. The accepted correction made live IGDB setup explicit and expanded its search with paging, title priority, and contains matching. See the [search override entry](../PROMPTS.md#user-directed-search-correction-after-phase-5-manual-verification) for the original issue, root cause, resolution, and acceptance. It is the reference for the student-authored reflection.
- Demo mode uses fictional records and a separate local database and private media directory. Live search requires Twitch developer credentials, depends on upstream availability and catalog data, and may omit incomplete records. Saved collections continue to work through simulated outages.
- The local pilot smoke test and backup restore were verified in Phase 5. A hosted pilot deployment, real SMTP delivery, and written confirmation of IGDB retention and shared-display terms remain pending. See the [pilot runbook](pilot.md).
- Revoking a link stops future access through GameFolio. Recipients can retain copies they already viewed. The security review covered application code and regression tests. It did not test a public deployment.

## Final verification results

- Full Django suite: 55 passing tests. Direct regressions cover duplicate collection and wishlist inserts, repeated catalog adds, allowed rating values, and rejected out-of-range and fractional storage values.
- Django system checks and migration drift check passed. The production-config deployment check reported only the opt-in HSTS preload warning. Ruff lint, Ruff format check, and the Tailwind/DaisyUI/HTMX asset build passed.
- A fresh isolated database migrated and seeded successfully. Both generated demo accounts could sign in. The collector saw two collection pages and a sample wishlist entry. The second account saw an empty collection.
- The credential review checked tracked filenames, configuration and history, and common credential signatures. No real credentials or API keys were found. The repository includes a placeholder-only environment example and ignores local environment variants, databases, and private uploads.
- The documentation audit confirmed README, PRD, research, prototype, phased plan, development log, and agent instructions. CLAUDE.md imports AGENTS.md. The reflection remains with the project author.

## Manual browser checklist

Start with the [offline demo setup](../README.md#offline-demo-and-demonstration-accounts). Use a regular window for the collector and a private window for the second account.

- [ ] Register a separate account without email. Sign out and sign back in. Verify an optional recovery address using the link printed in the development server terminal, then complete a signed-out password reset.
- [ ] Sign in as the demo collector. Open both collection pages. Search by title, combine genre, platform, and status filters, and change sort. Confirm paging retains query state and reset clears it.
- [ ] Save a 7.5 score and a review while Playing. Update the status inline to Completed and confirm the rating still says it was given while Playing. Try 7.25 and try clearing the rating alone. Confirm both are rejected. Then clear the review and rating together.
- [ ] Add an unowned title from the catalog twice. Confirm one collection card and the original selections. Open the entry's edit and removal URLs in the second account and confirm access is denied. Remove it in the owning account and confirm re-adding starts a fresh entry.
- [ ] Move The Amber Archive from the demo wishlist to the collection and confirm the row and count update without a full reload. Try wishlisting an owned game. Disable JavaScript and repeat a wishlist action and a status update through ordinary forms.
- [ ] Upload a valid cover, confirm it appears on the card, and try an invalid file. Confirm the previous cover remains. Open the cover URL in the other account and verify access is denied.
- [ ] Enable sharing and open the link while signed out. Check that only titles and selected platforms appear. Disable sharing and confirm the old link fails. Re-enable sharing and confirm only the new link works.
- [ ] Restart in [live IGDB mode](../README.md#full-igdb-catalog). Search for Minecraft and God of War, compare their available releases, and page a broad search. Save a later-page result twice and confirm one entry. In an isolated outage simulation, verify saved collection and wishlist data remain available.
