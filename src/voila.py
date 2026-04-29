"""Voilà (Sobeys / Safeway / IGA / FreshCo) — lightweight snapshots.

robots.txt + the sitemap index. Voilà's preflight (recon notes in
the main repo) confirms these are unprotected and friendly to
honest UAs."""

from __future__ import annotations

from ._http import http_get

ENDPOINTS: list[tuple[str, str]] = [
    ("robots.txt",         "https://voila.ca/robots.txt"),
    ("sitemap_index.xml",  "https://voila.ca/sitemaps/sitemap_index.xml"),
]


def fetch_all() -> list[tuple[str, bytes]]:
    out: list[tuple[str, bytes]] = []
    for filename, url in ENDPOINTS:
        out.append((filename, http_get(url)))
    return out
