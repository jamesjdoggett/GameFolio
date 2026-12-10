# GameFolio

## Run locally

With Python 3.11 or newer, uv, and Node.js available, run:

```powershell
uv sync
npm.cmd ci
npm.cmd run build
```

### Full IGDB catalog

Create a confidential Twitch application with IGDB access and set `IGDB_CLIENT_ID` and `IGDB_CLIENT_SECRET` in the server environment or the git-ignored local `.env` file. Use the same environment for migration and the server. For a local `.env` file, run:

```powershell
uv run --env-file .env python manage.py migrate
uv run --env-file .env python manage.py runserver
```

Open http://127.0.0.1:8000/, register in the live-catalog database, and check that **Find games** shows **Live catalog powered by IGDB**. Search for `Minecraft` or `God of War`, then use **Next results** on a broad search. See [IGDB authentication](https://api-docs.igdb.com/#authentication) and the provider terms question in [RESEARCH.md](RESEARCH.md).

### Offline demo

The **Demo catalog** label identifies fictional sample data in a separate database. Use it for offline workflow review. Without IGDB credentials in the environment, set the explicit demo flag:

```powershell
$env:GAMEFOLIO_DEMO = "1"
uv run python manage.py migrate
uv run python manage.py runserver
```

Try `Tide` or `Dust`. Live credentials take precedence over the demo flag. If neither mode is configured, Find games shows a setup message and saved collections remain available.

Custom covers accept single-frame JPEG, PNG, and WebP files up to 5 MiB and 4096 pixels per side. Covers are re-encoded as WebP and stored under `private-media-demo/` in demo mode or `private-media/` otherwise. Override the private storage path with `GAMEFOLIO_MEDIA_ROOT`.

Development recovery emails are printed in the terminal running Django. Open the verification link while signed in to the requesting account. Password reset links can be opened while signed out.

See the [hosted pilot runbook](docs/pilot.md) for deployment, SMTP, smoke checks, and backup restore.

## Checks

```powershell
uv run python manage.py test
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run ruff check
uv run ruff format --check
```
