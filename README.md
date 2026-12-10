# GameFolio

GameFolio is a Django app for organizing a private game collection and wishlist. Track what you play, rate and review games, add private cover art, and optionally share a read-only view of your titles and selected platforms.

## Local setup

Use Python 3.11 or newer, uv, and Node.js with npm. The commands below use PowerShell.

```powershell
uv sync --locked
npm.cmd ci
npm.cmd run build
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uv run --env-file .env python manage.py migrate
```

### Offline demo and demonstration accounts

The [example environment file](.env.example) enables the offline demo with IGDB credentials blank. Seed two accounts and start the server:

```powershell
uv run --env-file .env python manage.py seed_demo
uv run --env-file .env python manage.py runserver
```

Open <http://127.0.0.1:8000/> and sign in using the password printed by the seed command for each account.

| Account | Sample data |
| --- | --- |
| `demo_collector` | Seven entries across two collection pages, varied statuses and platforms, a 7.5 rating and review, and The Amber Archive on the wishlist. |
| `demo_visitor` | Empty collection and wishlist for checking privacy or starting a second walkthrough. |

Passwords are generated locally when the accounts are created. Rerunning the command preserves existing passwords and data. Use `uv run --env-file .env python manage.py changepassword demo_collector` if you need to set a new local password. The fictional catalog includes eight games. Try searching for `Tide` or `Dust`. For a sample upload, use an image under 5 MiB, such as the [prototype art sheet](prototypes/collection-covers.png).

### Full IGDB catalog

Register a confidential Twitch application with IGDB access. Put its ID and secret in the local, git-ignored `.env` file or set them in the server environment. Use the same configuration for migration and the server:

```powershell
uv run --env-file .env python manage.py migrate
uv run --env-file .env python manage.py runserver
```

Register a user in the live-catalog database. **Find games** should show **Live catalog powered by IGDB**. Search for `Minecraft` and `God of War`, and use **Next results** on a broad search. Live credentials take precedence over the demo flag. The default live and demo databases are separate. [IGDB authentication](https://api-docs.igdb.com/#authentication)

## Environment variables

| Variable | Use |
| --- | --- |
| `GAMEFOLIO_DEMO` | Set to `1` for the fictional offline catalog with both IGDB variables blank. |
| `IGDB_CLIENT_ID`, `IGDB_CLIENT_SECRET` | Server-side credentials for live search. |
| `GAMEFOLIO_DB`, `GAMEFOLIO_MEDIA_ROOT` | Optional SQLite file and private upload directory. Defaults are `db.demo.sqlite3` and `private-media-demo/` for demo and `db.sqlite3` and `private-media/` otherwise. |
| `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECRET_KEY` | Development mode, accepted hosts, and signing secret. A strong secret and the real hostname are required for the hosted pilot. |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_FROM_EMAIL`, `DJANGO_EMAIL_TLS`, `DJANGO_EMAIL_SSL` | Hosted SMTP connection, sender, and TLS settings. |
| `GAMEFOLIO_IGDB_TERMS_CONFIRMED`, `DJANGO_HSTS_PRELOAD` | Hosted options for confirming the IGDB terms and opting into HSTS preload. |

Development recovery email appears in the Django terminal. Verify an address while signed in to the requesting account. Open password reset links while signed out. Covers accept single-frame JPEG, PNG, and WebP up to 5 MiB and 4096 pixels per side. Stored covers are normalized to WebP and served only to the owner.

## Verification

```powershell
uv run python manage.py test
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run ruff check
uv run ruff format --check
npm.cmd run build
```

The automated suite uses local fixtures or mocked upstream responses. For the browser walkthrough, use the [final verification checklist](docs/final-review.md#manual-browser-checklist).

## Project artifacts

| Artifact | Location |
| --- | --- |
| Proposal reconciliation, planning decisions, phase history, and user-directed search correction | [PROMPTS.md](PROMPTS.md) |
| Product requirements and acceptance criteria | [prd/gamefolio.md](prd/gamefolio.md) |
| Technical findings | [RESEARCH.md](RESEARCH.md) |
| Selected card-grid prototype and layout alternatives | [prototypes/collection.html](prototypes/collection.html) |
| Phased implementation plan | [plans/gamefolio.md](plans/gamefolio.md) |
| Project-wide agent instructions | [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) |
| Final requirement audit, scope changes, limitations, and manual checklist | [docs/final-review.md](docs/final-review.md) |
| Deployment, SMTP, smoke checks, and backup restore | [docs/pilot.md](docs/pilot.md) |
| Local configuration template | [.env.example](.env.example) |
| Student-authored reflection | `REFLECTION.md`, reserved for the project author. The [search correction log](PROMPTS.md#user-directed-search-correction-after-phase-5-manual-verification) contains the reference example. |
