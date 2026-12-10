# Plan: GameFolio

> Sources: [PRD](../prd/gamefolio.md), [research](../RESEARCH.md), and [selected card grid](../prototypes/collection.html).

## Architectural decisions

- **URLs.** Use named routes for account actions under `/accounts/` and namespaced collection routes. The owner collection opens at `/`, catalog search at `/catalog/`, and wishlist at `/wishlist/`. Use verified IGDB integer IDs to add games, owner-scoped entry primary keys for private records, and an opaque token for the read-only route under `/share/`.
- **Ownership.** The Django collection app owns catalog integration, shared game metadata, collection and wishlist records, and sharing. Use Django users and sessions for authentication. All private reads and changes are scoped to the signed-in owner. Require CSRF-protected POST for changes.
- **Relationships.** Migrate the shared Game, Genre, and Platform records and owner-to-game CollectionEntry first. Maintain separate many-to-many relations for available and selected platforms. Add review and rating fields, WishlistEntry, cover media, and sharing state in the phases that expose those workflows. Use database constraints for duplicates and score rules.
- **Browser.** Server-render Django templates and build local Tailwind CSS and DaisyUI assets. Add HTMX progressively with equivalent ordinary forms and links. Use the selected card grid.
- **Catalog and deployment.** Use IGDB through server-side Twitch OAuth. Keep reads of saved collections independent of live requests within provider terms. Use a single-process local server and a separate optional, clearly labeled demo database. Live credentials take precedence over demo mode. Confirm storage, backups, shared display, and attribution terms before deploying with live catalog data.

## Phase gate

Run the full Django test suite, system checks, and Ruff lint and format checks for every phase. Document outcomes in PROMPTS.md and provide the manual browser steps. Wait for the user's confirmation that manual review passed, then commit and push. Verify the push succeeded before beginning the next phase. Change AGENTS.md by 1–7 lines only when the completed phase introduces a durable project-wide instruction.

## Phase 1 — Sign-up, catalog search, and the first card

**User stories** 1, 3, 4, 5, 13.

### Implementation tasks

- Establish the local Django, SQLite, uv, and CSS build workflow. Wire username and password signup, login, and POST logout.
- Add shared catalog models and owner-scoped entries. Connect a submitted IGDB search to an add form with an optional platform selection and a play status. Verify the ID and selections server-side. Render a saved entry in the private grid from local data.
- Handle token reuse, rate limiting, and temporary failures. Supply fictional records for credential-free manual review.

### Acceptance criteria

- [ ] A visitor can register without email, sign out, and sign in again. Private pages require login.
- [ ] Submitted search shows available title, year, and platforms. A verified result can be saved with optional platforms and a default of Not Started.
- [ ] An owner sees their saved card. Another account cannot see it. Repeated adds preserve the original entry and its choices.
- [ ] The saved grid remains available when search fails. Empty search and temporary unavailability have different messages.

### Automated tests

- Exercise account flows, login and CSRF enforcement, owner isolation, duplicate preservation, invalid platform/status or unknown ID, search states, local reads during upstream failure, token renewal, and rate-limit backoff with simulated responses.

### Manual browser verification

1. Start the server in demo mode. Register and confirm the empty private grid.
2. Search for `Tide`, select PC, and add the game. Confirm the grid shows Below the Tide, PC, and Not Started.
3. Add the same result again with Switch selected. Confirm there is still one card with PC.
4. Sign out, then sign in with a second account. Confirm it has an empty collection.
5. Restart with demo mode disabled, no IGDB credentials, and the same demo database explicitly selected. Search for a title, confirm the configuration message, and verify the original owner's saved card is still visible.

## Phase 2 — Collection editing, ratings, and browsing

**User stories** 4–7, 10.

### Implementation tasks

- Deliver owner-scoped detail, edit, confirmed delete, and re-add flows. Never discard historical selected platforms when refreshing catalog choices.
- Add score, rating-status snapshot, and review validation with database constraints. Save the score and snapshot together.
- Implement title search, AND filters, allowed sort keys, and stable pagination. Enhance catalog search, collection filters, and status updates with HTMX. Preserve GET state in page links and return full-page fallbacks and error feedback.

### Acceptance criteria

- [ ] Owners can inspect, edit, delete, and re-add entries. Deletion requires confirmation and affects only their entry.
- [ ] Only blank ratings and half-point scores from 1 through 10 are valid. Reviews require a score. Clearing both is an explicit operation.
- [ ] Score changes capture the resulting status. Status-only changes preserve the rating snapshot.
- [ ] Combined filters, local title search, sorting, and paging return the expected cards and preserve applicable query state. HTMX updates search results and play status in place.

### Automated tests

- Cover rating boundaries and database constraints, review and snapshot transitions, cross-owner object lookups, confirmed deletion, filter composition, sort ties, page state, and fragment/full-page behavior.

### Manual browser verification

1. Edit a game to Playing and set a rating of 7.5 with a review. Change only the status and confirm the original rating snapshot stays visible.
2. Try an invalid score and try clearing only the score. Confirm validation, then explicitly clear the score and review together.
3. Add enough sample entries to page through results. Combine filters, change sort, navigate pages, and reset the filters.
4. Verify the inline status change and search refresh with HTMX. Disable JavaScript and verify equivalent ordinary submissions. Confirm delete, then re-add and inspect the fresh entry.

## Phase 3 — Wishlist and in-place transfer

**User stories** 8, 10, 13.

### Implementation tasks

- Add private wishlist list and add, remove, and move actions from catalog and saved game data.
- Enforce per-owner uniqueness, prevent wishlisting owned games, and transfer to the collection and remove matching wishlist entries in one transaction. Keep saved wishlist reads and maintenance available during an upstream outage.
- Enhance wishlist actions with HTMX and return updated rows, counts, and feedback. Keep ordinary forms for fallback.

### Acceptance criteria

- [ ] An owner can add and remove wishlisted games. Duplicates, owned games, and another user's records are protected.
- [ ] A successful collection add or move removes the corresponding owner's wishlist entry. A failed move leaves it available.
- [ ] Wishlist actions update in place and work in ordinary navigation.

### Automated tests

- Cover duplicate and owned-game prevention, cross-owner authorization, transfer success and rollback, cleanup after catalog add, CSRF, saved-data outage behavior, and HTMX response feedback.

### Manual browser verification

1. Wishlist a game from catalog search and repeat the add. Confirm a single wishlist entry.
2. Move it to the collection. Confirm it disappears from the wishlist and appears in the grid without losing the current view state.
3. Confirm an owned game cannot be wishlisted. Disable JavaScript and verify add, remove, and move forms navigate successfully.

## Phase 4 — Custom covers and revocable sharing

**User stories** 9, 11–13.

### Implementation tasks

- Set and document the upload allowlist and size cap. Verify image contents, handle replacement and removal, and serve private covers through authorized routes. Keep the fallback order of custom cover, permitted catalog art, and placeholder.
- Add opt-in sharing with a clear disclosure, securely random token, read-only public projection, no-store headers, and fresh tokens after revocation. Disable HTMX history snapshots for sensitive pages.

### Acceptance criteria

- [ ] Valid uploads appear on the owner's card. Invalid uploads preserve the prior cover. A second user and the public route cannot retrieve private media.
- [ ] Active links expose only game titles and selected platforms, use local data, and work while signed out. Disabling a link invalidates it permanently.
- [ ] Re-enabling creates a different link and the old one remains invalid. Shared views offer no edit capability.

### Automated tests

- Cover file type, actual content, size, replacement and removal, and media authorization. Cover active, disabled, and reissued links, public field allowlisting, cache headers, and offline shared reads.

### Manual browser verification

1. Upload and replace a valid cover, then submit an invalid file. Confirm the current cover survives. Remove it and check the fallback.
2. Enable sharing and open the link in a private browser window. Verify only game titles and selected platforms are present. Try the private cover URL in the same window and check access is denied.
3. Disable sharing and refresh the old link. Re-enable sharing and confirm the new link works while the old one remains invalid.

## Phase 5 — Verified-email recovery and hosted pilot verification

**User stories** 2, 13.

### Implementation tasks

- Add optional email entry, address verification, and email-based password reset only for verified addresses. Configure and verify delivery for the pilot.
- Confirm the provider terms and record the result. Prepare a single hosted Django instance with persistent database and private media storage, HTTPS, secure configuration, reproducible assets, and a tested restore procedure. Retest feature workflows and outage handling in the pilot environment.

### Acceptance criteria

- [ ] Users can sign up without email. Verified users can recover access, and an absent or unverified email cannot be used for recovery.
- [ ] Provider permission for planned persistence and display is confirmed before going live with catalog data.
- [ ] The hosted pilot survives a restart and a backup restore recovers the expected database and media. All launch flows pass manual review.

### Automated tests

- Cover verification and reset tokens, disallow unverified recovery, and confirm the updated password works. Run the complete suite, production-config Django checks, and an automated smoke check on the configured pilot.

### Manual browser verification

1. Register without email. Add and verify an address for a test account and complete a password reset. Verify the new password works.
2. On the pilot, repeat the core catalog, collection, wishlist, upload, and share flows on desktop and a narrow viewport.
3. Simulate a temporary catalog outage and verify that private and shared saved data remain usable. Restore a backup to an isolated environment and confirm representative records and media are present.

### User-directed search correction at the Phase 5 review gate

- **Tasks.** Make the live catalog and offline demo clear in the UI and setup guide. Search IGDB with paged results, exact and prefix priority within a page, and a case-insensitive title contains option and fallback. Keep collection adds tied to verified provider IDs.
- **Acceptance.** Use configured IGDB credentials to find Minecraft and God of War. Browse a later page in a broad search with and without HTMX. Add a result twice and confirm one entry. Confirm missing credentials and simulated outages leave saved collections usable and produce distinct feedback.
- **Automated verification.** Exercise modeled IGDB requests, pagination and relevance, distinct releases, demo/configuration precedence, and outage behavior.
- **Gate.** The owner must manually accept the corrected live search before Phase 5 is closed.
