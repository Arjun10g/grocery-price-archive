"""Shared HTTP helper for the lightweight retailer snapshots.

Honest UA + 30 s timeout. Retailer sources here only fetch unprotected
endpoints (robots.txt, sitemaps) that preflight has confirmed work
from datacenter IPs with a polite identified UA. The TLS-impersonation
posture used by the main pipeline lives at a different layer and is
NOT replicated here — running it from GitHub Actions would burn the
runner IPs against the same anti-bot stack the pipeline carefully
sidesteps."""

from __future__ import annotations

import httpx

USER_AGENT = "grocery-price-archive/0.1 (+https://github.com/Arjun10g/grocery-price-archive)"
TIMEOUT_S = 30.0


def http_get(url: str) -> bytes:
    """One GET. Raises on non-2xx so the caller can decide whether the
    failure is fatal for that source's run."""
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    with httpx.Client(timeout=TIMEOUT_S, follow_redirects=True) as client:
        r = client.get(url, headers=headers)
        r.raise_for_status()
        return r.content
