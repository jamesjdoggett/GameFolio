# GameFolio

## Run locally

With Python 3.11 or newer, uv, and Node.js available, run:

```powershell
uv sync
npm.cmd ci
npm.cmd run build
$env:GAMEFOLIO_DEMO = "1"
uv run python manage.py migrate
uv run python manage.py runserver
```

Open http://127.0.0.1:8000/ and register. Demo mode uses fictional catalog data and a separate local database. Try searching for `Tide` or `Dust`.

For live catalog search, disable demo mode and set `IGDB_CLIENT_ID` and `IGDB_CLIENT_SECRET` in the server environment. Then run migrations against the live-catalog development database before starting the server. See the [IGDB documentation](https://api-docs.igdb.com/#authentication) and the provider terms question in [RESEARCH.md](RESEARCH.md).

Custom covers accept single-frame JPEG, PNG, and WebP files up to 5 MiB and 4096 pixels per side. Covers are re-encoded as WebP and stored under `private-media-demo/` in demo mode or `private-media/` otherwise. Override the private storage path with `GAMEFOLIO_MEDIA_ROOT`.

## Checks

```powershell
uv run python manage.py test
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run ruff check
uv run ruff format --check
```
