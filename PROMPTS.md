# GameFolio planning session

## Initial brief

- Build a web application for managing personal video game collections with Django and uv.
- Proposed stack includes SQLite, Tailwind CSS, DaisyUI, HTMX, and an external video game API.
- Let users find and manage games by genre, platform, and play status, track progress, assign ratings, and write personal reviews.
- Prevent duplicate entries within each user's collection and enforce a rating range of 1 through 10.
- Refine scope, features, business rules, and technical choices one question at a time. Keep implementation on hold during planning.

## Question 1 — What counts as a duplicate?

Should the same user be able to add the same game on two different platforms?

**Options.** One entry per game keeps a single play status, rating, and review across platforms. One entry per game and platform lets users track those details separately, so a title they own on multiple platforms can appear more than once.

**Recommendation.** Allow one entry per user, game, and platform. A user can track PC and Switch copies separately, while a second entry for the same game on Switch is a duplicate.

**Decision.** One entry per game per user, with a shared play status, rating, and review. Adding the same game again is a duplicate regardless of platform.

## Question 2 — What should platform filters show?

If a game is available on PC and Switch and the user only plays it on PC, should it appear when they filter their collection by Switch?

**Options.** Filter by platforms the user selects for their entry, which takes a small amount of input and reflects their collection. Alternatively, filter by all platforms listed by the game API, which is automatic and includes platforms the user may never use.

**Recommendation.** Filter by user-selected platforms. Allow multiple selections on a single game entry so the user can organize their collection without adding duplicates.

**Decision.** Platform filters use the platforms the user selects. A single game entry can have multiple selected platforms.

## Question 3 — Is a platform required when adding a game?

Can a user add a game before choosing a platform?

**Options.** Make platform selection optional so users can add a game quickly or record a game whose platform is undecided. These entries appear in the full collection and are excluded from individual platform filters until tagged. Alternatively, require at least one platform so every entry is available through a platform filter, at the cost of an extra required choice when adding each game.

**Recommendation.** Make platform selection optional and let users edit it later.

**Decision.** Platform selection is optional when adding a game. An entry without a selected platform still appears in the full collection.

## Question 4 — Where do platform choices come from?

If the game catalog omits a platform the user plays on, should they be able to add it themselves?

**Options.** Use the catalog's platform list for each game. This keeps names consistent for filtering, but users may need to leave the platform blank when the catalog is incomplete. Alternatively, also allow custom platform names. This covers missing platforms, but different spellings can split filter results unless the app handles those variations.

**Recommendation.** Use the catalog's platform list for the first version. Optional selection gives users a way to save a game when the list is incomplete.

**Decision.** Use the catalog's platform list for each game in the first version. Users can leave the platform blank when their platform is missing.

## Question 5 — Who assigns genres?

Should GameFolio use the catalog's genres automatically, or should each user be able to change the genres on their own collection entry?

**Options.** Use the catalog's genres automatically so games are filterable as soon as they are added. Users may disagree with some classifications or find a game with no genre data. Alternatively, start with the catalog's genres and let users edit them on their own entries. This supports personal organization and adds an editing step for anyone who wants to customize the defaults.

**Recommendation.** Use catalog genres automatically for the first version. If a game has several genres, it appears under each one.

**Decision.** Use catalog genres automatically for the first version. A game with multiple genres appears under each applicable filter.

## Question 6 — Which play statuses should the first version support?

Should the first version offer three basic play statuses, or also distinguish games that are paused or dropped?

**Options.** Start with Not Started, Playing, and Completed. These are easy to choose, but they leave no clear status for games users have stopped playing. Alternatively, add On Hold and Dropped so users can distinguish games they might return to from games they have decided to stop playing.

**Recommendation.** Offer Not Started, Playing, On Hold, Completed, and Dropped. Keep one status per game entry and settle the default separately.

**Decision.** Each game entry has one of five play statuses: Not Started, Playing, On Hold, Completed, or Dropped.

## Question 7 — What is the default play status?

Should a new entry start as Not Started, or should the user have to pick a status before saving?

**Options.** Preselect Not Started and let the user change it when adding the game or later. This keeps adding games quick, but users importing games they have already played must update the default. Alternatively, require an explicit selection for each entry. This avoids assuming the user's progress, but adds a required choice to every add.

**Recommendation.** Preselect Not Started and let users change it before saving or later.

**Decision.** New entries default to Not Started. Users can change the status when adding the game or later.

## Question 8 — When can users rate a game?

Should an optional rating be available at any play status, or only after a game is marked Completed?

**Options.** Allow ratings at any status so users can rate games they are still playing, dropped, or played before adding them. This can also leave a rating on an entry marked Not Started. Alternatively, allow ratings only for Completed games. This ties ratings to finished playthroughs but excludes games users deliberately dropped and games without a clear ending.

**Recommendation.** Make ratings optional and available at any play status. Every rating must be within the agreed 1–10 range.

**Decision.** Ratings are optional and available at any play status. Display the play status recorded when the user rated the game. Later changes to the entry's play status leave that recorded status intact.

## Question 9 — What happens to the recorded status when a rating changes?

If someone gives a game 7 while Playing and changes it to 9 after marking it Completed, which play status should appear beside the 9?

**Options.** Update the recorded status when the score changes so the displayed status describes the current score. Alternatively, keep the original status so the display preserves when the game was first rated, even if the score was revised later.

**Recommendation.** Record the current play status each time the user sets or changes the score. A status-only edit leaves the rating's recorded status intact.

**Decision.** When the user changes the score, record the current play status alongside the new score. In the example, display 9 with Completed.

## Question 10 — Should ratings allow half points?

Should users be able to enter a score such as 7.5, or should ratings use whole numbers from 1 through 10?

**Options.** Use whole numbers, giving users ten choices and a simple rating control. Alternatively, allow half-point increments, giving users finer distinctions and more choices to scan.

**Recommendation.** Use whole numbers from 1 through 10. An unrated game has no score.

**Decision.** Allow ratings from 1 through 10 in half-point increments. An unrated game has no score.

## Question 11 — Can users write a review without a rating?

Should users be able to save a written review without assigning a score?

**Options.** Make reviews and ratings independently optional. Users can write a review without reducing their opinion to a number, or leave a score without writing anything. Alternatively, require a rating when someone writes a review so every review has a score, at the cost of making users choose a number before saving their thoughts.

**Recommendation.** Keep reviews and ratings independently optional.

**Decision.** A written review requires a score. Users can rate a game without writing a review.

## Question 12 — Can users clear a score while a review exists?

When an entry has a review, what should happen if the user tries to clear its score?

**Options.** Keep the score until the user explicitly removes the review, which protects the written text and may require another step. Alternatively, offer to remove the score and review together, which is faster but makes it easier to lose the review.

**Recommendation.** Require explicit removal of the review before the score can be cleared. Allow users to intentionally remove both in the same edit.

**Decision.** Users must explicitly remove the review to clear its score. They can intentionally remove both in the same edit.

## Question 13 — Who can see a collection?

In the first version, should only the account owner be able to see their collection and reviews, or should owners be able to share them?

**Options.** Keep collections private to their owners. Users can track games and write reviews for themselves, with no way to share them through GameFolio. Alternatively, keep collections private by default and offer opt-in sharing through a link. This lets users show their collection to others and requires a way to turn sharing off and make clear which details the link exposes.

**Recommendation.** Keep collections, ratings, and reviews private to their owners in the first version so the initial release can focus on personal collection management.

**Decision.** Collections are private by default. Owners can opt in to sharing through a link and turn sharing off.

## Question 14 — What does a shared collection show?

Should visitors with the link see the game list and selected platforms only, or also see play statuses, scores, and reviews?

**Options.** Share the game list and selected platforms while keeping play activity and opinions private. Alternatively, share the game list, selected platforms, play statuses, scores, and reviews so visitors can see what the owner plays and recommends. This exposes more personal information when the link is enabled.

**Recommendation.** Share the game list and selected platforms in the first version. Tell the owner what visitors will see before they enable the link.

**Decision.** The shared page displays games and selected platforms. Play statuses, scores, and reviews remain private. Explain what visitors will see before the owner enables sharing.

## Question 15 — Do visitors need an account to open a shared link?

Should anyone with the link be able to browse the shared collection, or should visitors have to sign in to GameFolio first?

**Options.** Let anyone with the link browse the collection. This makes sharing easy, and anyone who receives a forwarded link can open it while sharing is enabled. Alternatively, require a GameFolio account. This makes visitors sign in or register, and any signed-in visitor with a forwarded link can still open it.

**Recommendation.** Let anyone with the link browse without signing in. The shared page contains only the game list and selected platforms, and the owner can disable sharing.

**Decision.** Anyone with the sharing link can browse without signing in while sharing is enabled.

## Question 16 — Does re-enabling sharing restore the old link?

After an owner turns sharing off and later turns it back on, should GameFolio issue a fresh link or reactivate the previous one?

**Options.** Issue a fresh link so anyone holding the old link needs the new one. The owner must send it again to people they still want to share with. Alternatively, restore the previous link so existing bookmarks work again, including links forwarded to other people.

**Recommendation.** Issue a fresh link whenever the owner re-enables sharing. Turning sharing off permanently invalidates the old link.

**Decision.** Turning sharing off permanently invalidates the old link. Re-enabling sharing creates a fresh link.

## Question 17 — How do people get an account?

Should people be able to sign up for their own GameFolio account in the first version, or should accounts be created by an administrator for an invited group?

**Options.** Allow self-service sign-up so users can start a collection on their own. This requires a registration flow. Alternatively, have an administrator create accounts for invited users. This suits a small test group, but every new user needs help getting started.

**Recommendation.** Allow self-service sign-up so anyone who wants to manage a collection can get started independently.

**Decision.** Users can create their own accounts through self-service sign-up.

## Question 18 — What do users enter to sign in?

Should users sign in with a username and password or an email address and password?

**Options.** Use a username and password. This fits Django's default sign-in and requires users to choose and remember a unique username. Alternatively, use an email address and password. Users can reuse a familiar identifier, and the app needs to treat email addresses as unique account identifiers.

**Recommendation.** Use email and password so users have one fewer identifier to remember. Decide separately when the app should verify the address and how password resets work.

**Decision.** Users sign in with a unique username and password.

## Question 19 — Is a recovery email required at sign-up?

Should every account have a recovery email, or should users be able to sign up with just a username and password?

**Options.** Require an email so every user can set up self-service password recovery. This adds a field to registration and requires email delivery for resets. Alternatively, make email optional. This lets users register with less personal information, but someone who never adds a recovery address cannot use email to reset a forgotten password.

**Recommendation.** Require a recovery email so users who forget their password have a way back into their collection. Decide separately when to verify the address.

**Decision.** Email is optional at sign-up. Users can create an account with just a username and password.

## Question 20 — Should the first release support password recovery?

Should users who provide an email be able to reset their passwords in the first release, or should email collection and recovery wait until a later release?

**Options.** Offer email-based password recovery in the first release for users who opt in and verify their address. This gives those users a recovery path and requires configuring email delivery and verification. Alternatively, defer both email collection and recovery. This keeps the first release simpler, but users who forget their passwords have no self-service way back into their accounts.

**Recommendation.** Offer recovery in the first release for users who opt in and verify their address. Sign-up remains available with just a username and password.

**Decision.** The first release supports email-based password resets for users who provide and verify an address. Sign-up is available with just a username and password.

## Question 21 — Can users add a game missing from the catalog?

Should every collection entry come from the external game catalog, or can users create an entry when they cannot find a game there?

**Options.** Add games from the catalog only. Each game has a catalog ID the app can use to prevent repeat additions, but users cannot add missing titles. Alternatively, allow manually entered games. Users can track missing titles, but the app needs rules for matching manual entries to catalog games and for supplying genres and platforms.

**Recommendation.** Use catalog results only for the first release. This gives the app a straightforward way to recognize the same catalog game and keeps genre and platform data consistent.

**Decision.** Users can add games from external catalog results only in the first release.

## Question 22 — Do editions and remasters count as separate games?

If the catalog lists the original release and a remaster as separate games, should the same user be able to add both?

**Options.** Treat each distinct catalog game ID as a separate game. Users can track both releases, and the catalog determines which editions get separate entries. Alternatively, group related releases under one game. This keeps the collection shorter but requires reliable edition relationships and gives related releases one shared play status, rating, and review.

**Recommendation.** Use the catalog game ID to determine whether an entry is a duplicate. Separate catalog records can coexist, and the same catalog record can only be added once per user regardless of platform.

**Decision.** Use the catalog game ID to identify duplicates within a user's collection. Editions and remasters with distinct IDs can coexist.

## Question 23 — Should saved collections work during a catalog outage?

Should users still be able to browse and edit games they already added when the external catalog is unavailable?

**Options.** Store the catalog details needed for saved entries, subject to the provider's terms. The collection keeps working during outages, though local details can become stale. Alternatively, fetch catalog details whenever a collection opens. This keeps metadata current when the API is available, but outages can prevent users from seeing their games.

**Recommendation.** Store the core details for saved games locally so users can browse, filter, and edit existing entries during an outage. Searching for new games can wait until the catalog is available again.

**Decision.** Keep the core catalog details for saved games locally, subject to the provider's terms. Users can browse, filter, and edit saved entries when catalog search is unavailable.

## Question 24 — When should saved catalog details refresh?

If the catalog corrects a game's title or adds a genre after someone saves it, should GameFolio refresh the local record on a schedule or when someone next adds that game?

**Options.** Refresh the shared game record when someone next adds that title and fresh catalog data is available. This uses the existing add flow, but games that nobody adds again may stay outdated. Alternatively, refresh on a schedule. This keeps older entries more current but requires a background job and additional API requests.

**Recommendation.** Refresh on add in the first release, within the provider's storage and refresh terms. Keep existing metadata if a refresh fails.

**Decision.** Refresh the shared catalog record when someone adds the game and fresh data is available, subject to the provider's terms. Keep existing metadata if the refresh fails.

## Question 25 — Does the first release need to support commercial use?

Is GameFolio's first release intended as a noncommercial project, or should the catalog integration support monetization from launch?

**Options.** Plan for a noncommercial release and evaluate catalog providers against that use. This keeps the initial scope focused, but a later move to ads or paid features may require different terms or a different provider. Alternatively, require commercial use from launch. This gives the project room to charge or run ads immediately and may limit provider options or add licensing costs.

**Recommendation.** Plan for a noncommercial first release unless monetization is already a launch requirement. Evaluate providers for the intended deployment, local metadata storage, and shared collection pages.

**Decision.** Plan for a noncommercial first release.

## Question 26 — Which game catalog API should the first release use?

Should GameFolio use IGDB or RAWG for game search and metadata?

**Options.** IGDB provides game genres and platforms and explicitly supports storing and serving data to end users. Setup requires a Twitch developer application and token handling. [IGDB API documentation](https://api-docs.igdb.com/)

RAWG uses an API key and offers game, genre, and platform data. It requires linked attribution on pages that use its data, and its API overview lists a redistribution restriction. [RAWG API overview](https://rawg.io/apidocs)

**Recommendation.** Choose IGDB because its documentation explicitly supports the local storage and serving behavior planned for saved collections.

**Decision.** Use IGDB as the external game catalog for the first release.

## Question 27 — Who should the first hosted release serve?

Should the first release be a hosted pilot shared with a small audience, or a public launch promoted to a wider audience?

**Options.** Run a hosted pilot and give the URL to a small audience. Self-service sign-up and collection links work as planned, while fewer people discover the app at first. Alternatively, launch publicly and promote the app. More people can try it immediately, but the launch needs more preparation for account abuse and unexpected traffic.

**Recommendation.** Start with a hosted pilot. It exercises real sign-up, email recovery, and link sharing while giving us a chance to see how the app behaves with a small audience before promoting it more widely.

**Decision.** Start with a hosted pilot for a small audience.

## Question 28 — What happens when a user removes a game?

Should removing a game delete the user's entry, or should it archive the entry so it can be restored later?

**Options.** Delete the user's entry after confirmation. Their status, platform selections, rating, and review are removed, and adding the game again starts a fresh entry. Alternatively, archive the entry so users can restore those details. This requires a way to find and restore archived games.

**Recommendation.** Use confirmed deletion in the first release. Tell users what will be removed before they confirm. Other users' entries for the same game are unaffected.

**Decision.** Delete the owner's entry after confirmation, including its play status, selected platforms, score, and review. Adding the game again creates a fresh entry. Other users' entries are unaffected.

## Question 29 — Can users combine collection filters?

If a user picks Switch and Playing, should the collection show only games that match both, or should users apply one filter at a time?

**Options.** Combine one genre, one platform, and one play status, with each chosen filter narrowing the results. This supports more precise browsing, but combinations can return an empty list. Alternatively, apply one filter at a time. This is simpler, but users must scan for any other criteria themselves.

**Recommendation.** Let users combine filters. Start with one selection per filter and a clear way to reset them.

**Decision.** Users can combine one genre, one platform, and one play status. Results must match every selected filter. Provide a way to reset the filters.

## Question 30 — When should a catalog search run?

Should IGDB search run when the user submits a title, or update automatically while they type?

**Options.** Search when the user clicks Search or presses Enter. This provides a clear request per submission and requires an explicit action. Alternatively, update results after a short pause in typing. This feels more immediate, but can send several requests while a user types and needs handling for responses that arrive out of order.

**Recommendation.** Use explicit submission in the first release. Show title, release year, and platforms when available so users can distinguish similar results.

**Decision.** Search IGDB when the user submits a title. Show title, release year, and platforms when available.

## Question 31 — Should the hosted pilot use SQLite?

Should the hosted pilot use the planned SQLite database on persistent storage, or switch to a managed PostgreSQL database before launch?

**Options.** Use SQLite on one application instance with persistent storage and backups. This keeps the pilot setup smaller but ties writes to one database file and makes it harder to run across several application instances. Alternatively, use managed PostgreSQL. This supports multiple application instances sharing a database, but requires provisioning an additional service and may cost more.

**Recommendation.** Keep SQLite for the small hosted pilot. Run one application instance, store the database on a volume that survives redeployments, and verify that backups can be restored.

**Decision.** Keep SQLite for the hosted pilot. Use one application instance, a persistent database volume, and backups with a verified restore procedure.

## Question 32 — Where should the first release use HTMX?

Should GameFolio use HTMX for catalog search and collection filters only, or also use it for adding, editing, and removing entries?

**Options.** Use Django templates throughout, style them with Tailwind CSS and DaisyUI, and use HTMX to update search and filter results. Use ordinary form submissions for collection changes. Alternatively, extend HTMX to collection changes too so users can stay on the same page, with extra work to handle validation, confirmations, and state updates in page fragments.

**Recommendation.** Start with HTMX for submitted searches and collection filters. Keep ordinary Django forms for account flows and collection changes. Use uv for Python dependencies and Tailwind CSS with DaisyUI for styling.

**Decision.** Use Django templates styled with Tailwind CSS and DaisyUI, and use uv for Python dependencies. Use HTMX for submitted catalog searches and collection filters. Use ordinary Django forms for account flows and collection changes.

## First-release scope

- **Accounts.** Offer self-service registration with a unique username and password. Email is optional. Users who verify an email address can reset their password by email.
- **Catalog.** Search IGDB on submission and show title, release year, and platforms when available. Add games from catalog results. A user can save one entry per IGDB game ID, including separate editions or remasters with distinct IDs. Store core game details locally for browsing, filtering, and editing during outages. Refresh the shared record on add when fresh data is available and keep existing details if the refresh fails.
- **Collection.** Use catalog genres automatically. Let users select zero or more platforms from the game's catalog list. Let users combine one genre, one selected platform, and one play status, and reset the filters. Confirm removal before deleting the owner's entry and its personal details. Re-adding starts a fresh entry.
- **Play status and reviews.** Default to Not Started, with Playing, On Hold, Completed, and Dropped also available. Optional ratings run from 1 through 10 in half-point increments. Show the play status captured when the current score was set or changed. A review requires a score. Clearing that score requires explicitly removing the review, and both can be removed in the same edit.
- **Sharing.** Keep collections private by default. Owners can enable a link that shows games and selected platforms to anyone who has it. Explain what visitors can see before sharing is enabled. Turning sharing off permanently invalidates the link. Turning it on again creates a new link.
- **Technical approach.** Run a noncommercial hosted pilot on one Django application instance with SQLite on a persistent volume and backups with a verified restore procedure. Use uv, Django templates, Tailwind CSS, and DaisyUI. Use HTMX for search and filters, and ordinary forms for account flows and collection changes.

## Pre-implementation research

- **Request.** Research the technical requirements behind the agreed scope using primary sources. Cover IGDB authentication, game searches, rate limits, and data storage. Cover Django relationships, duplicate prevention, and rating validation. Cover HTMX search, filtering, sorting, and pagination. Cover collection privacy, sharing links, authorization, and API outages.
- **Record.** [RESEARCH.md](RESEARCH.md) documents the research questions, findings, sources, and the planning decisions they support. Implementation recommendations are proposals for the agreed scope.
- **Open provider question.** The IGDB FAQ encourages local storage and serving data to users, while the Twitch Developer Services Agreement sets broader limits. Confirm how the terms apply to persistent pilot metadata, backups, and shared collection pages. The IGDB choice and the planned collection behavior remain as recorded, with storage and display subject to provider terms.

## Collection layout prototype

- **Design question.** Which layout makes it easiest to scan, narrow, and inspect a personal collection?
- **Prototype.** Open [prototypes/collection.html](prototypes/collection.html) directly in a browser. The layout buttons and left and right arrow keys switch views. All views share fictional sample data and working title search, sorting, and combined genre, selected platform, and status filters. The preview uses local cover art and plain HTML, CSS, and JavaScript so it runs offline.
- **Card grid.** Large covers help users recognize games and browse visually. Its cards use more screen space, and rows are harder to compare quickly.
- **Compact table.** Aligned columns make platform, status, and rating comparisons fast. Small covers have less visual presence, and narrow screens may need horizontal scrolling.
- **List with detail panel.** Keep the collection visible while inspecting one title's platforms, rating context, or review. This emphasizes one game at a time, and the two areas stack on narrow screens.
- **Recommendation.** Use the card grid as the initial default. It keeps covers and collection essentials visible together and adapts to narrow displays. Consider the table if comparing many entries is the primary task.
- **Decision.** The user selected the visual card grid for the main collection page. The chosen layout gives cover art prominence while keeping selected platforms, play status, and rating context visible on each card. Application implementation remains on hold.

## Product requirements document

- **Request.** Synthesize the approved proposal, planning decisions, technical research, and selected prototype into [prd/gamefolio.md](prd/gamefolio.md). Include the final-project core workflows and both additional features.
- **Scope reconciliation.** The approved proposal supplies wishlist management and atomic transfer to the collection, validated custom cover uploads, and in-place HTMX play-status and wishlist actions. The later decisions govern IGDB, duplicate identity, rating scale, privacy and sharing, and the card grid. HTMX enhances the relevant Django forms with ordinary submissions still available.
- **Open items.** IGDB retention and shared-display terms, upload limits, sort options and page size, and email delivery configuration remain to be confirmed. The PRD traces the course requirements to the approved proposal. A separate grading rubric was unavailable for comparison. Application implementation remains on hold.

## Phased implementation planning

- **Request.** Turn the PRD, research, and selected card grid into a phased implementation plan with tasks, acceptance criteria, automated tests, and manual browser verification for each phase.
- **Project workflow.** Added AGENTS.md and CLAUDE.md. Each implementation phase requires user-confirmed manual review, a commit, and a successful push before the next phase. Durable updates to AGENTS.md are limited to 1–7 changed lines per phase when needed.
- **Breakdown.** Sign-up and first collection card, collection editing and browsing, wishlist transfer, custom covers and sharing, then verified-email recovery and hosted pilot verification. The user requested Phase 1 implementation, and the previously proposed sequence was recorded in [plans/gamefolio.md](plans/gamefolio.md) with tasks and verification gates.

## Phase 1 implementation and verification

- **Request.** Implement Phase 1 continuously through automated verification and stop for the user's manual browser review.
- **Delivered.** Django username/password registration, sign-in, and POST sign-out. The private card grid reads shared game data and user-selected platforms from SQLite. The catalog uses submitted search, server-side Twitch OAuth, rate limiting and cooldown, verified game IDs, and a distinct temporary-unavailable response. New entries default to Not Started. Repeated adds preserve personal data. Successful catalog refreshes preserve other owners' existing platform selections.
- **Implementation choices.** Use a single-process limiter for local development, immediate SQLite transactions for writes, and a separate demo database with fictional catalog records for credential-free review. Build Tailwind and DaisyUI locally. Provider terms remain open for the hosted pilot. Live IGDB was unavailable for verification without credentials, so tests simulate upstream responses.
- **TDD.** The repeated-add test first failed because the placeholder saved zero entries. It passed after the save flow returned one entry with the original platform selection.
- **Checks.** All 11 Django tests passed. Django system checks and migration drift check passed. Ruff lint and format checks passed. The Tailwind and DaisyUI build succeeded.
- **Gate.** The user confirmed that Phase 1 passed manual browser verification and accepted the phase.

## Phase 2 implementation and verification

- **Request.** Close the accepted Phase 1 gate, then implement collection editing, ratings and reviews, and collection browsing. Work through automated checks and stop for the user's browser review.
- **Phase 1 closeout.** Committed the accepted Phase 1 as `5374041` and pushed it to `origin/main` before starting Phase 2.
- **Delivered.** Owners can view, edit, confirm deletion, and re-add games. Ratings accept half points and capture status when a score changes. Reviews require a score. Collection cards support local title search, combined genre, selected platform, and status filters, stable sorting, and pagination. HTMX enhances catalog search, collection browsing, and inline status updates with ordinary forms and links as fallbacks.
- **Implementation choices.** Store ratings as integer half steps with database checks for allowed values and rating context. Preserve historical platform selections until the owner removes them. Use six cards per page and recently added, title A–Z, and highest rated sorts. Build and serve HTMX locally with the stylesheet. Vary fragment responses and disable private history snapshots.
- **TDD.** The status-only edit test first failed because the placeholder left the entry Playing. The implemented edit made it pass by saving Completed while preserving Playing as the rating snapshot.
- **Checks.** All 21 Django tests passed. Django system checks, the migration drift check, the demo database migration, Ruff lint and format checks, and the CSS and HTMX asset build passed. Automated tests exercised full-page and fragment responses, including invalid status feedback and a simulated catalog outage.
- **Gate.** The user confirmed that Phase 2 passed manual browser verification and accepted the phase.

## Phase 3 implementation and verification

- **Request.** Close the accepted Phase 2 gate, then implement the wishlist and in-place transfer flows through automated verification. Stop for the user's browser review.
- **Phase 2 closeout.** Committed the accepted Phase 2 as `7579690` and pushed it to `origin/main` before starting Phase 3.
- **Delivered.** Added a private wishlist with owner-scoped listing, catalog add, removal, and move-to-collection actions. Database uniqueness prevents repeat wishlist entries, and owned games cannot be wishlisted. Adding a game to the collection or moving it removes only the matching owner's wishlist entry in the same transaction. HTMX updates catalog action feedback and wishlist rows and counts. Ordinary forms support the same actions.
- **Implementation choices.** Wishlist actions on known games use stored catalog data. New entries require a verified IGDB game. A move uses the existing collection defaults of Not Started and no selected platforms, which the owner can edit afterward. This keeps the transfer usable during an upstream outage.
- **TDD.** The scoped transfer test first failed because the placeholder created no collection entry. It passed once moving a game created one collection entry, removed the owner's wishlist row, and preserved the other user's row. A rollback test simulated an error after collection creation and verified that the wishlist row remained.
- **Checks.** All 29 Django tests passed. Django system checks, migration drift check, local demo migration, Ruff lint and format checks, and the CSS and HTMX build passed. Tests covered private access, CSRF, duplicate and owned-game prevention, successful and failed transfers, catalog add cleanup, outage handling, and HTMX and ordinary form responses.
- **Gate.** The user confirmed that Phase 3 passed manual browser verification and accepted the phase.

## Phase 4 implementation and verification

- **Request.** Close the accepted Phase 3 gate, then add private custom covers and revocable collection sharing. Complete the automated checks and stop for the user's browser review.
- **Phase 3 closeout.** Committed the accepted Phase 3 as `955a1d5` and pushed it to `origin/main` before starting Phase 4.
- **Delivered.** Owners can upload, replace, or remove a cover, and saved cards fall back to catalog art or a placeholder. Collections remain private until the owner enables sharing. A signed-out visitor with an active link can see only game titles and selected platforms. Disabling sharing revokes the active link, and re-enabling produces a fresh link.
- **Implementation choices.** Validate single-frame JPEG, PNG, and WebP images up to 5 MiB and 4096 pixels per side. Re-encode validated uploads as WebP with a maximum side of 1600 pixels. Serve files through owner-authorized routes and clean up old files after the database commit. Add one durable AGENTS.md instruction to keep covers off public file routes. Use cryptographically random link tokens, a narrow local data projection, and no-store and no-referrer headers for shared views. IGDB storage and shared-display terms remain open for the hosted pilot.
- **TDD.** The revocation test failed while the placeholder returned 200 for the disabled link. It passed when the public view required an active record and disabling removed that record.
- **Checks.** All 37 Django tests passed. Django system checks, migration drift check, demo database migration, Ruff lint and format checks, and the asset build passed. Tests include malformed and oversized uploads, preservation and cleanup, private media access, anonymous field restrictions, and link revocation and reissue.
- **Gate.** The user confirmed that Phase 4 passed manual browser verification and accepted the phase.

## Phase 5 implementation and verification

- **Request.** Close the accepted Phase 4 gate, implement verified-email recovery, prepare and verify pilot operations where possible, and stop for browser review.
- **Phase 4 closeout.** Committed the accepted Phase 4 as `a73eb0e` and pushed it to `origin/main` before starting Phase 5.
- **Delivered.** Registration still works without email. Users can add an optional recovery address at sign-up or from their account, verify it with an expiring owner-bound link, and request a password reset only after verification. Reset requests use the same confirmation for eligible and ineligible addresses. Used tokens and tokens for replaced addresses are invalidated.
- **Implementation choices.** Use Django's reset views with verified-address lookup and token binding. Print development emails to the Django terminal and configure SMTP through environment variables in production. Add single-process Waitress, secure Django settings, an IGDB live-use confirmation guard, a read-only smoke check, and the [pilot runbook](docs/pilot.md).
- **TDD.** The reset-eligibility test first failed when Django's default form sent one message to an unverified address. It passed with the verified-address lookup, then the suite verified confirmation, expiry, replay, uniqueness, and a completed password reset.
- **Checks.** All 43 Django tests passed. Django system checks, migration drift check, the demo migration, Ruff lint and format checks, and the asset build passed. A production-config local smoke exercised Waitress, account and share routes, outage fallback, persistence across restart, and restoring SQLite plus a private cover into an isolated instance. Django's deployment check reported only the documented opt-in HSTS preload warning.
- **Open pilot checks.** A live pilot host, SMTP credentials and test mailbox, and written IGDB storage/display confirmation were unavailable. Hosted deployment, real mail delivery, and live provider approval remain pending. Local demo data supports manual browser review now.
- **Gate.** The user confirmed that Phase 5 passed manual browser verification and accepted the phase and revised search.

## User-directed search correction after Phase 5 manual verification

- **Original concern.** “During manual browser verification, I discovered that the game search feature has a very limited selection. Extremely popular games such as Minecraft and God of War are missing from the search results. This does not meet my expectations for GameFolio as a personal video game collection application.” The user requested a broad, relevant IGDB search and blocked progression pending manual acceptance of the correction. This entry is the source for the implementation override example in REFLECTION.md.
- **Root cause.** The supplied browser review instructions used the explicit offline demo flag. In that mode search returned only eight fictional records from the local fixture and bypassed IGDB. Separately, live IGDB search returned a single page capped at 12 results. IGDB's public catalog lists the requested titles. [Minecraft: Java Edition](https://www.igdb.com/games/121/presskit) · [God of War (2005)](https://www.igdb.com/games/god-of-war) · [God of War (2018)](https://www.igdb.com/games/god-of-war--1)
- **Changes.** Make live IGDB the primary local setup for catalog review, give configured credentials precedence over the demo flag, and label offline fixtures. Use 24-result pages, promote exact and prefix matches within each page, and offer title contains matching with automatic fallback after an empty first similarity page. Keep release IDs distinct, preserve add-by-ID and duplicate prevention, and show separate feedback for missing configuration, an outage, and no matches. Updated the PRD, implementation plan, and research notes. [IGDB search](https://api-docs.igdb.com/#search) · [IGDB pagination](https://api-docs.igdb.com/#pagination)
- **Verification.** All 51 Django tests passed, including eight catalog tests using simulated IGDB responses. The tests cover relevance, later-page releases, adding a later-page result twice, fallback matching, mode selection, and saved collections during outages. Django system and migration checks, Ruff lint and format checks, and the asset build passed. Authenticated live search still needs manual verification with a configured Twitch developer application. Public listings confirm catalog presence only.
- **Manual acceptance.** The user confirmed that the revised game search passed manual verification and accepted it with Phase 5. Preserve the original concern, root cause, changes, and verification results above as the reference for the user-directed override in REFLECTION.md.

## Final project review

- **Request.** Audit GameFolio against the approved proposal, PRD, phased plan, and final requirements. Correct remaining issues, complete reviewer setup and documentation, and stop before committing or pushing.
- **Requirements and scope.** Verified the seven core requirement categories from the approved proposal and both final additional features, HTMX and live IGDB integration. Validated private cover uploads from the original proposal remain implemented. Recorded the catalog, duplicate key, rating scale, sharing, recovery, and search override in the [final review](docs/final-review.md). A separate grading rubric was unavailable for independent comparison.
- **Corrections.** Expired HTMX sessions now go to the full login page without returning private content or redirecting users back to a POST-only action. Added direct database regressions for collection and wishlist uniqueness and the rating range and increments. Added an offline demo seed command with locally generated passwords and a placeholder-only environment example. Completed the README setup, environment reference, and artifact index.
- **Verification.** All 55 Django tests passed. Django system checks, migration drift, Ruff lint and format, and the asset build passed. A fresh database migration and seed smoke test verified both demo accounts and their expected sample data. The production-config deployment check reported only the optional HSTS preload warning. Reviewed tracked configuration and Git history and found no real credentials or API keys. Reviewed the planning and phase records and confirmed CLAUDE.md references AGENTS.md.
- **Open items.** Hosted deployment, live SMTP delivery, and written IGDB storage and sharing confirmation remain open. REFLECTION.md is reserved for the user.
- **Final acceptance.** The user confirmed that the final review and [manual browser verification](docs/final-review.md#manual-browser-checklist) were completed and accepted, and authorized the final review commit and push.

## Final submission and reflection

- **Request.** Preserve the provided student-authored reflection, verify the project deliverables in README.md, and commit and push the remaining changes with the requested final submission message.
- **Deliverables.** Preserved [REFLECTION.md](REFLECTION.md) as supplied and linked it from the README artifact index. Verified that the index points to the requirements, research, prototype, implementation plan, development log, agent instructions, environment example, final review, pilot runbook, and reflection. The accepted search correction remains documented above.
