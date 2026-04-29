"""Loblaws — robots.txt only.

The Loblaws web banner is the consumer-facing site for the PC Express
mobile API surface (which has no public web endpoint of its own).
Snapshotting robots.txt catches policy changes that would inform the
main pipeline's future PCX-banner reconnaissance."""

from __future__ import annotations

from ._http import http_get

ENDPOINTS: list[tuple[str, str]] = [
    ("robots.txt", "https://www.loblaws.ca/robots.txt"),
]


def fetch_all() -> list[tuple[str, bytes]]:
    out: list[tuple[str, bytes]] = []
    for filename, url in ENDPOINTS:
        out.append((filename, http_get(url)))
    return out
