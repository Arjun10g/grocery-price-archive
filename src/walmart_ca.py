"""Walmart Canada — lightweight catalog-shape snapshots.

robots.txt + sitemap-categories.xml. Both unprotected per the main-
repo's preflight check 6: Akamai gates product detail pages but lets
sitemap discovery through with an honest UA from any IP.

Product detail pages are NOT snapshotted here. The main pipeline
handles those with curl_cffi TLS impersonation at bi-weekly cadence;
re-fetching them daily from GitHub Actions runners would (a) burn
the IP score and (b) duplicate work the pipeline already does."""

from __future__ import annotations

from ._http import http_get

ENDPOINTS: list[tuple[str, str]] = [
    # (filename,                  url)
    ("robots.txt",                "https://www.walmart.ca/robots.txt"),
    ("sitemap-categories.xml",    "https://www.walmart.ca/sitemap-categories.xml"),
]


def fetch_all() -> list[tuple[str, bytes]]:
    """Return [(filename, body), ...] for each endpoint that succeeds.
    Per-endpoint failures are propagated; the caller logs + counts."""
    out: list[tuple[str, bytes]] = []
    for filename, url in ENDPOINTS:
        out.append((filename, http_get(url)))
    return out
