"""Metro / Food Basics / Super C — robots.txt only.

Metro Inc. is in main-repo Phase 7 reconnaissance. Snapshotting
robots.txt now establishes a baseline so the main pipeline's
recon-time fetch can detect policy changes against historical
context."""

from __future__ import annotations

from ._http import http_get

ENDPOINTS: list[tuple[str, str]] = [
    ("robots.txt", "https://www.metro.ca/robots.txt"),
]


def fetch_all() -> list[tuple[str, bytes]]:
    out: list[tuple[str, bytes]] = []
    for filename, url in ENDPOINTS:
        out.append((filename, http_get(url)))
    return out
