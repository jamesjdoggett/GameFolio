import json
import re
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings

FIELDS = "id,name,first_release_date,platforms.name,genres.name,cover.image_id"
TIMEOUT = 4
DEMO_GAMES = (
    {
        "id": 900001,
        "name": "Below the Tide",
        "first_release_date": 1704067200,
        "platforms": [{"id": 1, "name": "PC"}, {"id": 2, "name": "Switch"}],
        "genres": [{"id": 1, "name": "Adventure"}],
    },
    {
        "id": 900002,
        "name": "Dust Circuit",
        "first_release_date": 1735689600,
        "platforms": [{"id": 1, "name": "PC"}],
        "genres": [{"id": 2, "name": "Racing"}],
    },
    {
        "id": 900003,
        "name": "Vesper Keep",
        "platforms": [{"id": 1, "name": "PC"}],
        "genres": [{"id": 1, "name": "Adventure"}],
    },
    {
        "id": 900004,
        "name": "Fern & Foundry",
        "platforms": [{"id": 2, "name": "Switch"}],
        "genres": [{"id": 3, "name": "Simulation"}],
    },
    {
        "id": 900005,
        "name": "Signal Beyond Mars",
        "platforms": [{"id": 1, "name": "PC"}],
        "genres": [{"id": 4, "name": "Strategy"}],
    },
    {
        "id": 900006,
        "name": "Winter Crossing",
        "platforms": [{"id": 1, "name": "PC"}, {"id": 2, "name": "Switch"}],
        "genres": [{"id": 1, "name": "Adventure"}],
    },
    {
        "id": 900007,
        "name": "Neon Transfer",
        "platforms": [{"id": 1, "name": "PC"}],
        "genres": [{"id": 2, "name": "Racing"}],
    },
    {
        "id": 900008,
        "name": "The Amber Archive",
        "genres": [{"id": 5, "name": "Puzzle"}],
    },
)


class CatalogUnavailable(Exception):
    pass


def _post(url, body, headers):
    request = Request(url, data=body.encode("utf-8"), headers=headers, method="POST")
    with urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def _retry_delay(header):
    if not header:
        return 1
    try:
        if header.isascii() and header.isdigit():
            return int(header)
        when = parsedate_to_datetime(header)
        return max(0, (when - datetime.now(UTC)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 1


class IGDBClient:
    def __init__(self):
        self._lock = Lock()
        self._credentials = None
        self._token = ""
        self._expires = 0
        self._next_request = 0
        self._retry_at = 0

    def _access_token(self, credentials):
        if self._credentials != credentials or time.monotonic() >= self._expires:
            client_id, secret = credentials
            response = _post(
                "https://id.twitch.tv/oauth2/token",
                urlencode(
                    {
                        "client_id": client_id,
                        "client_secret": secret,
                        "grant_type": "client_credentials",
                    }
                ),
                {"Content-Type": "application/x-www-form-urlencoded"},
            )
            self._token = response["access_token"]
            self._expires = time.monotonic() + max(0, int(response["expires_in"]) - 30)
            self._credentials = credentials
        return self._token

    def query(self, body):
        credentials = (settings.IGDB_CLIENT_ID, settings.IGDB_CLIENT_SECRET)
        if not all(credentials):
            raise CatalogUnavailable

        # The Phase 1 server uses a single process. Serialize upstream calls and
        # space them apart to keep that process within both documented limits.
        with self._lock:
            if time.monotonic() < self._retry_at:
                raise CatalogUnavailable
            try:
                for attempt in range(2):
                    token = self._access_token(credentials)
                    time.sleep(max(0, self._next_request - time.monotonic()))
                    self._next_request = time.monotonic() + 0.26
                    try:
                        rows = _post(
                            "https://api.igdb.com/v4/games",
                            body,
                            {
                                "Client-ID": credentials[0],
                                "Authorization": f"Bearer {token}",
                            },
                        )
                        if not isinstance(rows, list):
                            raise TypeError("Expected a list of catalog records.")
                        return [_normalize(row) for row in rows]
                    except HTTPError as error:
                        if error.code != 401 or attempt:
                            raise
                        self._expires = 0
            except HTTPError as error:
                if error.code in (429, 503):
                    header = error.headers.get("Retry-After") if error.headers else None
                    self._retry_at = time.monotonic() + _retry_delay(header)
                raise CatalogUnavailable from error
            except (
                URLError,
                OSError,
                ValueError,
                TypeError,
                KeyError,
                OverflowError,
            ) as error:
                raise CatalogUnavailable from error


def _normalize(row):
    title = row["name"]
    game_id = row["id"]
    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title) > 300
        or type(game_id) is not int
        or not 0 < game_id <= 2**63 - 1
    ):
        raise ValueError("Invalid catalog game.")
    released = row.get("first_release_date")
    cover = row.get("cover")
    cover_id = cover.get("image_id", "") if isinstance(cover, dict) else ""
    return {
        "id": game_id,
        "title": title,
        "release_year": datetime.fromtimestamp(released, UTC).year
        if released is not None
        else None,
        "cover_id": (
            cover_id
            if isinstance(cover_id, str)
            and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", cover_id)
            else ""
        ),
        "platforms": _related(row.get("platforms", [])),
        "genres": _related(row.get("genres", [])),
    }


def _related(rows):
    related = []
    for row in rows:
        identifier, name = row["id"], row["name"]
        if (
            type(identifier) is not int
            or not 0 < identifier <= 2**63 - 1
            or not isinstance(name, str)
            or not name.strip()
            or len(name) > 200
        ):
            raise ValueError("Invalid catalog relationship.")
        related.append({"id": identifier, "name": name})
    return related


client = IGDBClient()


def search_games(title):
    if settings.IGDB_DEMO:
        return [
            _normalize(row)
            for row in DEMO_GAMES
            if title.casefold() in row["name"].casefold()
        ]
    return client.query(
        f"fields {FIELDS}; search {json.dumps(title, ensure_ascii=False)}; limit 12;"
    )


def find_game(igdb_id):
    if settings.IGDB_DEMO:
        return next(
            (_normalize(row) for row in DEMO_GAMES if row["id"] == igdb_id), None
        )
    if not 0 < igdb_id <= 2**63 - 1:
        return None
    return next(
        iter(client.query(f"fields {FIELDS}; where id = {igdb_id}; limit 1;")), None
    )
