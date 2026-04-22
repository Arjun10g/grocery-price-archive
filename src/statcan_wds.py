"""Vendored StatCan WDS transport — fetches raw bytes only.

This deliberately does NOT import from the main pipeline repo. Parsing
is out of scope here; we snapshot the raw responses for future replay.
If StatCan changes the wire format we'll notice in the main pipeline's
ingest() and update both places.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

BASE_URL = "https://www150.statcan.gc.ca/t1/wds/rest"
TABLE_PRODUCT_ID = 18100245   # Monthly average retail prices
DEFAULT_LATEST_N = 3


class WDSError(RuntimeError):
    pass


def _post(client: httpx.Client, path: str, body: list[dict[str, Any]]) -> bytes:
    # Minimal retry: 3 attempts, 2**n + 0.5s backoff; only transient errors.
    last: Exception | None = None
    for attempt in range(3):
        try:
            resp = client.post(path, json=body, timeout=30.0)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise WDSError(f"transient status {resp.status_code}")
            resp.raise_for_status()
            return resp.content
        except (httpx.TimeoutException, httpx.ConnectError, WDSError) as e:
            last = e
            if attempt == 2:
                break
            time.sleep((2**attempt) + 0.5)
    assert last is not None
    raise last


def get_cube_metadata(client: httpx.Client) -> tuple[bytes, dict[str, Any]]:
    raw = _post(client, "/getCubeMetadata", [{"productId": TABLE_PRODUCT_ID}])
    return raw, _unwrap_single(raw, context="getCubeMetadata")


def get_data(
    client: httpx.Client, *, coordinate: str, latest_n: int
) -> tuple[bytes, dict[str, Any]]:
    raw = _post(
        client,
        "/getDataFromCubePidCoordAndLatestNPeriods",
        [{"productId": TABLE_PRODUCT_ID, "coordinate": coordinate, "latestN": latest_n}],
    )
    return raw, _unwrap_single(raw, context=f"getData coord={coordinate}")


def build_coordinate(geography_member_id: int, product_member_id: int) -> str:
    return f"{geography_member_id}.{product_member_id}.0.0.0.0.0.0.0.0"


def _unwrap_single(raw: bytes, *, context: str) -> dict[str, Any]:
    payload = json.loads(raw)
    if not isinstance(payload, list) or not payload:
        raise WDSError(f"{context}: expected non-empty list, got {payload!r}")
    entry = payload[0]
    if entry.get("status") != "SUCCESS":
        raise WDSError(f"{context}: status={entry.get('status')!r}")
    obj = entry.get("object")
    if not isinstance(obj, dict):
        raise WDSError(f"{context}: missing 'object' dict")
    return obj


def find_ontario_member_id(metadata: dict[str, Any]) -> int:
    for dim in metadata.get("dimension", []):
        if "geography" in dim.get("dimensionNameEn", "").lower():
            for m in dim.get("member", []):
                if m.get("memberNameEn", "").strip().lower() == "ontario":
                    return int(m["memberId"])
    raise WDSError("Ontario not found in cube metadata")


def iter_product_member_ids(metadata: dict[str, Any]) -> list[int]:
    for dim in metadata.get("dimension", []):
        name = dim.get("dimensionNameEn", "").lower()
        if "product" in name or "commodit" in name:
            return [int(m["memberId"]) for m in dim.get("member", [])]
    raise WDSError("products dimension not found in cube metadata")
