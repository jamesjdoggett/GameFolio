# GameFolio Product Requirements Document

## Problem Statement

Players who own games across several platforms need one place to see what they own, what they want to buy, and what they are playing. Spreadsheets and separate platform libraries make it hard to find the next game, remember progress, or revisit a rating and review.

## Solution

GameFolio is a personal video game collection, backlog, and wishlist manager. Players find games through IGDB and organize saved entries in the selected visual card grid. They can record their own platforms, play status, rating, and review, upload a personal cover, and share a limited view of their collection by link.

The first release is a noncommercial pilot. The final checklist counts HTMX and external API integration as the two additional features, and the validated custom covers from the original proposal remain in scope. Later planning decisions supersede the proposal's manually maintained catalog, game-and-platform duplicate key, and 1–5 rating scale. HTMX enhances ordinary Django forms for play status and wishlist actions.

## User Stories

1. As a player, I want to register, sign in, and sign out, so that I can manage my collection privately.
2. As an account owner, I want to verify an optional email and reset my password with it, so that I can recover access if I forget my password.
3. As a collector, I want to search a shared catalog by title and distinguish similar releases, so that I save the correct game.
4. As a collector, I want to add, view, edit, and remove my games, so that my collection reflects what I own.
5. As a player, I want to record my platforms and play status, so that I can organize games across systems and resume unfinished titles.
6. As a player, I want to record a rating and a written review, so that I can remember what I thought and how far along I was when I rated the game.
7. As a collector, I want to search, filter, sort, and page through my cards, so that I can find games in a large collection.
8. As a prospective buyer, I want to add or remove wishlist entries and move a game into my collection, so that I can track games I still want to purchase.
9. As a collector, I want to upload, replace, or remove a custom cover for my entry, so that I can personalize my collection.
10. As a player, I want to change play status and manage my wishlist in place, so that I can keep my current view while making quick updates.
11. As an owner, I want to enable or disable a collection link, so that I control when visitors can browse my games and platforms.
12. As a visitor with an active link, I want to browse the shared games and platforms without registering, so that I can see what the owner has chosen to share.
13. As a collector, I want to keep using saved entries when IGDB is unavailable, so that an upstream outage does not interrupt my backlog management.

## Implementation Decisions

### Application and interface

- Use Python, Django authentication, forms, templates, and tests, uv for dependencies, and SQLite for a single application instance. Host the database and uploaded covers on persistent storage and verify restoration from backups. Use Tailwind CSS and DaisyUI for responsive styling, Ruff for lint and format checks, and Git and GitHub for version control.
- Provide self-service registration, username and password login, logout, and password resets for users with a verified optional email. Sign-up remains available without email.
- Use the selected responsive card grid for the main collection page. Cards show a cover or fallback, title, release year when known, genres, selected platforms, current play status, and rating with its recorded play status when present. Provide a collection title search, combined filters, sorting, pagination, and paths to view and edit an entry.
- Provide a catalog search and a private wishlist with list, add, remove, and move-to-collection actions. Use validated Django forms for data entry and confirmation before deleting a collection entry.

### Data relationships

| Entity | Relationships and responsibilities |
|---|---|
| User | Owns many collection entries and wishlist entries. Has optional verified email for recovery and at most one active collection share link. |
| Game | Shared catalog record with a unique IGDB game ID, title, available release metadata, and optional catalog cover reference. Has many genres and available platforms. |
| Genre and Platform | Shared catalog records identified by IGDB IDs. A genre or platform can relate to many games. |
| CollectionEntry | Belongs to one user and one game. Connects users and games many-to-many through entries. Stores selected platforms through a separate many-to-many relationship, play status, optional rating and rating-status snapshot, optional review, and optional custom cover. |
| WishlistEntry | Belongs to one user and one game. Each user can wishlist a given game at most once. |

### Business rules

- Enforce a database uniqueness constraint on owner and game for collection entries. A repeated or concurrent add must preserve the existing entry and its fields. Distinct IGDB IDs can coexist, including separate editions and remasters. Delete only the owner's entry after confirmation, including its personal fields and cover. Re-adding creates a fresh entry.
- Use catalog genres automatically. Allow zero or more selected platforms from the game's catalog list. Platform filters match the owner's selections. Refreshes must preserve existing personal platform selections. New selections must come from current catalog choices.
- Support Not Started, Playing, On Hold, Completed, and Dropped. Default to Not Started and allow changes at add time or later.
- Accept optional ratings from 1 through 10 in half-point increments. Validate in forms and enforce the allowed values in the database, using a nullable integer for twice the displayed score. Capture the resulting play status when a rating is set or changed. Changing status alone preserves the snapshot. Clearing the score clears the snapshot.
- A nonblank review requires a score. A score can exist alone. Clearing a score with a review requires the user to explicitly remove the review, which may be done in the same edit.
- Prevent duplicate wishlist entries and keep owned games out of the wishlist. Adding an owned copy from the catalog or moving a wishlist entry to the collection removes the same user's matching wishlist entry only after the collection entry is saved. Complete the transfer atomically. A failed save preserves the wishlist entry.
- Store a custom cover on the owner's collection entry. Validate the configured file size limit, allowed image formats, and actual image content. A rejected upload preserves the existing cover. The private card prefers the custom cover, then permitted catalog art, then a placeholder.

### Authorization and sharing

- Require authentication for private collection and wishlist routes. Scope every read and change, including HTMX fragments and custom cover retrieval, to the requesting owner. Use CSRF-protected POST forms for all state changes.
- Collections start private. Enable sharing only after explaining the public fields. Use an opaque, securely random bearer link that permits anonymous read-only access while active. Disable permanently revokes it and re-enabling issues a fresh link.
- The public view shows game titles and selected platforms only. Keep play status, ratings, reviews, covers, wishlists, and account details private. Use no-store responses for private and shared content and disable HTMX history snapshots on sensitive pages.

### IGDB integration and availability

- Authenticate server-side with a confidential Twitch developer application and OAuth client credentials. Reuse the app token until near expiry and send the client ID and bearer token to IGDB. Keep credentials out of the browser.
- Submit title searches explicitly to the IGDB games endpoint. Use controlled query clauses and safely encode the search text. Show title, release year, and platforms when available. Resolve additions to a verified catalog ID and use catalog genres and platforms.
- Search the full live IGDB catalog and offer previous and next result pages. Prefer exact and title-prefix matches on each page while preserving IGDB similarity order within equal priority. Offer case-insensitive title contains search, including as a fallback when a similarity query returns no first-page matches. Keep distinct editions selectable by ID, year, and platforms.
- Identify live IGDB and offline demo modes on the search page. Demo mode is for fictional workflow fixtures, and configured live credentials take precedence. Missing credentials must produce setup feedback. A failed live request must show an outage while the saved collection remains usable.
- Enforce the documented budget of four requests per second and eight open requests across workers using the credentials. Use bounded timeouts and retries, respect Retry-After when supplied within the request budget, and renew the token once on an upstream authorization failure before reporting an error.
- Subject to confirmed provider terms, store the core catalog data needed by saved records. Refresh the shared game on add when valid fresh data is available. Keep last-known metadata on failure and apply refreshes atomically. Collection browsing and edits, wishlist maintenance on saved records, and shared reads use local data. Report temporary search outages differently from successful searches with no matches.

### Search, sorting, pagination, and HTMX

- Keep collection title search, genre, selected platform, play status, sort, and page in GET parameters. Combine one value per filter using AND. Reset filters and return to page one when query, filter, or sort changes. Preserve the remaining state in pagination links and use a stable sort with a unique tie-breaker. The prototype demonstrates recently added, title A–Z, and highest rated as candidate sort choices.
- Replace search and filter result fragments with HTMX. Enhance play-status updates and wishlist add, remove, and move actions with HTMX as required by the proposal. Return updated fragments and relevant feedback, including validation errors or temporary catalog unavailability. Ordinary Django forms and navigation provide fallbacks. Account flows and other collection edits use ordinary forms.
- Keep query and pagination state in fragment and full-page navigation. When a URL serves both representations, vary on the HTMX request header and ensure a history restore can load a full page.

## Acceptance Criteria

| Area | Acceptance criteria |
|---|---|
| Accounts | A visitor can register with a unique username and password, log in, and log out without an email. A user with a verified email can request and complete a reset. Unverified or missing email has no email recovery path. |
| Catalog | With IGDB configured, searches for Minecraft and God of War can reach live entries and distinguish releases by title, year, and platforms. Broad searches can navigate past the first page with or without HTMX, and title contains search is available. Selecting a result creates a collection or wishlist record for its verified IGDB ID. Distinct editions with distinct IDs can coexist. Missing configuration, outages, and empty results have distinct feedback. Server-side authentication and request limits apply to searches and refreshes. |
| Collection CRUD and ownership | Users can add, view, change, and remove their own entries through validated forms. Repeat additions produce one entry per owner and game, and different owners may save the same game. Deletion requires confirmation, leaves others' data intact, and permits a fresh add. Unauthorized reads and writes, including fragment and media requests, expose no private data and make no changes. |
| Progress and ratings | A new entry defaults to Not Started and can use any of the five statuses. A blank rating and 1, 7.5, and 10 are accepted. Values such as 0.5, 7.25, and 10.5 are rejected. A status-only change preserves the rating snapshot. A new score captures the resulting status. A review without a score is rejected, and an edit may explicitly clear both. |
| Organization | Cards display the agreed game and personal fields. Title search works with combined genre, platform, and play status filters. A game with no selected platform is still visible without a platform filter. Sorting and pagination are stable, and page links retain search and filter state. |
| Wishlist | Users can add and remove their own wishlist entries and move one into their collection. An owned game cannot be added to the wishlist. A successful collection add removes its matching wishlist entry only for that user. Failure leaves the wishlist entry available. |
| Additional feature 1, HTMX | Submitted catalog search and collection filters refresh results in place. Play-status and wishlist actions update the affected UI without a full reload. Success, validation, and outage feedback appear in the relevant region. The same owner checks apply to enhanced and ordinary requests. |
| Additional feature 2, external API integration | Configured users can search the live IGDB catalog, browse further results, and save a verified game ID. Credentials stay server-side, upstream requests respect the rate budget, and saved collections remain readable during outages. |
| Retained proposal feature, file uploads | A valid cover appears on its owner's card and can be replaced or removed. A disallowed, oversized, or invalid image is rejected and the previous cover is preserved. Another user or shared-link visitor cannot retrieve the custom cover. |
| Sharing | Anonymous visitors can browse an active link and see only game titles and selected platforms. Disabled and superseded links fail. Re-enabling produces a distinct link. Visitors cannot change the collection. |
| Outages and verification | A timeout, rate-limit response, or upstream failure is shown as temporary unavailability when a live lookup is required. Saved entries remain usable within provider terms and failed refreshes preserve metadata. Automated Django tests cover key workflows, validation, failure paths, and access rules. Use TDD where appropriate and verify the responsive grid, forms, and HTMX flows manually in a browser. |

## Out of Scope

- Multiplayer, social messaging, online purchases, achievement synchronization, and account integration with Steam or PlayStation Network.
- Manual game entry, public ratings or reviews, additional production collection layouts, and scheduled catalog refresh in the first release.
- Monetization and multi-instance deployment for the hosted pilot.

## Further Notes

- **IGDB terms remain open.** The official FAQ encourages local storage and serving data, while the Twitch agreement sets broader restrictions. Confirm which fields and cover references may persist, appear on public share pages, and remain in backups, along with refresh, removal, termination and attribution terms for the noncommercial pilot. The approved outage and sharing behavior depends on permitted storage and display. [IGDB documentation](https://api-docs.igdb.com/#business-related-faq) · [Twitch Developer Services Agreement](https://legal.twitch.com/en/legal/developer-agreement/)
- **Pilot parameters remain open.** Set the exact image allowlist and size cap, collection sort options and page size, and email delivery configuration during planning. SQLite's single persistent application instance is the agreed pilot configuration.
- **Catalog limitations.** A missing catalog title cannot be saved. Catalog field availability varies, and refresh-on-add can leave older records stale. During an outage, live search and additions requiring new catalog data may be unavailable.
- **Sharing limitation.** Revocation prevents future access through GameFolio. A visitor may retain a copy they previously viewed.
- **Source coverage.** The approved proposal supplies the course workflow and feature checklist. A separate grading rubric was unavailable for independent comparison. [Planning decisions](../PROMPTS.md) · [Technical research](../RESEARCH.md) · [Selected prototype](../prototypes/collection.html)
