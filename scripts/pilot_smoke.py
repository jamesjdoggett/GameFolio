"""Check a running pilot without creating accounts or sending email."""

import argparse
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen


def check(base, path, marker, *, status=200):
    try:
        response = urlopen(f"{base}{path}", timeout=10)
    except HTTPError as error:
        response = error
    with response:
        if response.status != status or marker not in response.read():
            raise SystemExit(f"Smoke check failed for {path} (HTTP {response.status}).")
        if path == "/" and urlsplit(response.url).path != "/accounts/login/":
            raise SystemExit("Private collection did not require sign-in.")
    print(f"OK {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    parser.add_argument("--local-backend", action="store_true")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    url = urlsplit(base)
    if args.local_backend:
        if url.scheme != "http" or url.hostname not in {
            "127.0.0.1",
            "localhost",
            "::1",
        }:
            parser.error("--local-backend requires an HTTP loopback URL.")
    elif url.scheme != "https" or not url.hostname:
        parser.error("Use the configured pilot's HTTPS URL.")
    if url.path or url.query or url.fragment or url.username is not None:
        parser.error("Supply the site origin without a path, query, or credentials.")

    check(base, "/", b"Sign in")
    check(base, "/accounts/signup/", b"Create an account")
    check(base, "/accounts/password-reset/", b"verified recovery email")
    check(
        base,
        "/share/nonexistent-smoke-link/",
        b"Collection link unavailable",
        status=404,
    )
    if not args.local_backend:
        check(base, "/static/collection/app.css", b"daisyUI")
        check(base, "/static/collection/htmx.min.js", b"htmx")


if __name__ == "__main__":
    main()
