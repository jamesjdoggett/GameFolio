# Hosted pilot runbook

## Before enabling live catalog data

Record written confirmation from IGDB about persistent catalog fields and cover references, backups, shared display, refresh/removal, and attribution. Public documentation still leaves the noncommercial pilot terms unresolved. Keep IGDB credentials and live catalog records out of the deployed pilot until then. Set `GAMEFOLIO_IGDB_TERMS_CONFIRMED=1` only after recording the confirmation. Use a fresh pilot database or one with approved data. [IGDB storage FAQ](https://api-docs.igdb.com/#business-related-faq) · [Twitch Developer Services Agreement](https://legal.twitch.com/en/legal/developer-agreement/)

## Build and start

Run one Waitress process on the pilot host behind a loopback HTTPS reverse proxy. Route HTTP to HTTPS at the proxy and pass the public `Host` header on HTTPS requests. Serve `/static/` from `staticfiles/`. Keep both the SQLite database and private media on persistent storage outside the static root. Set the proxy upload size limit to allow a 5 MiB image plus form overhead. Keep reset, verification, and sharing tokens out of retained request logs. [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) · [Waitress reverse proxy guidance](https://docs.pylonsproject.org/projects/waitress/en/stable/reverse-proxy.html)

Set these in the service environment from the host's secret and configuration store:

| Setting | Pilot value |
| --- | --- |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | Stable, randomly generated secret |
| `DJANGO_ALLOWED_HOSTS` | Public pilot hostname |
| `GAMEFOLIO_DB` | Absolute path to the SQLite file on the persistent volume |
| `GAMEFOLIO_MEDIA_ROOT` | Absolute private media directory on the persistent volume |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT` | SMTP provider host and port, default port 587 |
| `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_FROM_EMAIL` | SMTP credentials and a provider-verified sender |
| `DJANGO_EMAIL_TLS`, `DJANGO_EMAIL_SSL` | STARTTLS defaults on. Set `DJANGO_EMAIL_SSL=1` for implicit TLS if required. |
| `IGDB_CLIENT_ID`, `IGDB_CLIENT_SECRET`, `GAMEFOLIO_IGDB_TERMS_CONFIRMED` | Configure only after confirming provider terms. |

```sh
uv sync --locked --no-dev
npm ci
npm run build
uv run --locked --no-dev python manage.py migrate --noinput
uv run --locked --no-dev python manage.py collectstatic --noinput
uv run --locked --no-dev python manage.py check --deploy
uv run --locked --no-dev waitress-serve --listen=127.0.0.1:8001 --url-scheme=https --max-request-body-size=8388608 gamefolio.wsgi:application
```

The loopback listener assumes the proxy already terminated HTTPS. Keep it unreachable from the public internet. HSTS preload is an opt-in policy. Enable `DJANGO_HSTS_PRELOAD=1` only if the host's preload policy calls for it. [Waitress runner](https://docs.pylonsproject.org/projects/waitress/en/stable/runner.html) · [Django HSTS settings](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-preload)

## Verify on the pilot

```sh
uv run --locked --no-dev python scripts/pilot_smoke.py https://pilot.example.com
```

With a test mailbox that you control, verify receipt of the address confirmation and reset emails, the HTTPS links, and sign-in with the changed password. Run the core catalog, collection, wishlist, upload, and sharing flows on desktop and at a narrow width. Restart the service and confirm the account, collection, and custom cover are still present. Simulate an upstream outage on an isolated instance using a copy of pilot data and no IGDB credentials. Verify saved browsing and moves, and check that sharing still shows only approved fields.

## Back up and restore

Pause the application before copying the SQLite snapshot and private media so both represent the same moment. Use fresh backup and restore directories outside public routes. Treat backups as private account data. Keep the stable service secret separately in the secret store.

```sh
# After stopping the service, set BACKUP_DIR to a new restricted directory.
umask 077
mkdir "$BACKUP_DIR"
sqlite3 "$GAMEFOLIO_DB" ".backup '$BACKUP_DIR/db.sqlite3'"
cp -a "$GAMEFOLIO_MEDIA_ROOT" "$BACKUP_DIR/private-media"
sqlite3 "$BACKUP_DIR/db.sqlite3" "PRAGMA integrity_check;"

# Restore to an isolated instance before any production replacement.
mkdir "$RESTORE_DIR"
cp "$BACKUP_DIR/db.sqlite3" "$RESTORE_DIR/db.sqlite3"
cp -a "$BACKUP_DIR/private-media" "$RESTORE_DIR/private-media"
```

Point the isolated instance at the restored database and media root. Disable outbound email and catalog credentials for the drill. Confirm the integrity check reports `ok`, then sign in and verify a representative game and its private cover. Confirm a signed-out session cannot read the cover URL. Record the date and result. [SQLite backup interface](https://www.sqlite.org/backup.html)
