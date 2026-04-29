"""Entry point invoked by .github/workflows/snapshot.yml.

For each registered source, fetch the raw API responses and write them
under ``sources/<source>/<YYYY-MM>/<stem>_<hash8>.json``. If a file with
the same content hash already exists, skip it — that's the git-diff
dedup CLAUDE.md mentions ('commits are timestamped snapshots').

Usage
-----
    python -m src.snapshot statcan_wds
    python -m src.snapshot all
"""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

from . import loblaws, metro, statcan_wds, voila, walmart_ca

REPO_ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "grocery-price-archive/0.1 (+https://github.com/Arjun10g/grocery-price-archive)"


def snapshot_statcan_wds() -> int:
    """Fetch StatCan WDS table 18100245 for Ontario and write artifacts.
    Returns the number of files written (new or changed)."""
    out_dir = REPO_ROOT / "sources" / "statcan_wds" / _current_month()
    out_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    written = 0
    with httpx.Client(base_url=statcan_wds.BASE_URL, headers=headers) as client:
        raw_meta, meta = statcan_wds.get_cube_metadata(client)
        if _write_if_new(out_dir, "cube_metadata", raw_meta):
            written += 1

        ontario = statcan_wds.find_ontario_member_id(meta)
        for product_id in statcan_wds.iter_product_member_ids(meta):
            coord = statcan_wds.build_coordinate(ontario, product_id)
            raw_data, _ = statcan_wds.get_data(
                client, coordinate=coord, latest_n=statcan_wds.DEFAULT_LATEST_N
            )
            stem = f"cube_{statcan_wds.TABLE_PRODUCT_ID}_on_{product_id}"
            if _write_if_new(out_dir, stem, raw_data):
                written += 1

    print(f"statcan_wds: {written} new/changed artifacts in {out_dir.relative_to(REPO_ROOT)}")
    return written


# ---------------------------------------------------------------------- #
# Plumbing
# ---------------------------------------------------------------------- #


def _current_month() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def _write_if_new(out_dir: Path, stem: str, content: bytes, *, ext: str = "json") -> bool:
    """Write ``<stem>_<hash8>.<ext>`` if the exact content-hashed file
    doesn't already exist. Returns True iff a file was written.

    ``ext`` defaults to ``json`` for backwards compat with the StatCan
    snapshots; retailer modules pass ``txt`` / ``xml`` for their
    robots and sitemap files."""
    h8 = hashlib.sha256(content).hexdigest()[:8]
    target = out_dir / f"{stem}_{h8}.{ext}"
    if target.exists():
        return False
    target.write_bytes(content)
    return True


def _snapshot_retailer_lite(
    name: str, fetch_all: Callable[[], list[tuple[str, bytes]]]
) -> int:
    """Generic driver for the lightweight retailer modules. Each returns
    [(filename, body), ...]; we infer the extension from the filename
    suffix and store under ``sources/<name>/<YYYY-MM>/``."""
    out_dir = REPO_ROOT / "sources" / name / _current_month()
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    failed = 0
    for filename, body in _safe_iter(name, fetch_all):
        # filename like "robots.txt" or "sitemap-categories.xml"
        stem, _, ext = filename.rpartition(".")
        if not stem:
            stem, ext = filename, "bin"
        if _write_if_new(out_dir, stem, body, ext=ext):
            written += 1
    if failed:
        print(f"{name}: {failed} endpoint(s) failed; {written} new artifacts", file=sys.stderr)
    else:
        print(f"{name}: {written} new/changed artifacts in {out_dir.relative_to(REPO_ROOT)}")
    return written


def _safe_iter(
    name: str, fetch_all: Callable[[], list[tuple[str, bytes]]]
) -> list[tuple[str, bytes]]:
    """Run a retailer module's fetch_all(), logging+swallowing any
    exception so a single endpoint failure doesn't kill the source.
    Returns an empty list on full failure."""
    try:
        return fetch_all()
    except Exception as e:  # noqa: BLE001 — log + continue
        print(f"{name}: fetch_all failed: {e}", file=sys.stderr)
        return []


def snapshot_walmart_ca() -> int:
    return _snapshot_retailer_lite("walmart_ca", walmart_ca.fetch_all)


def snapshot_voila() -> int:
    return _snapshot_retailer_lite("voila", voila.fetch_all)


def snapshot_loblaws() -> int:
    return _snapshot_retailer_lite("loblaws", loblaws.fetch_all)


def snapshot_metro() -> int:
    return _snapshot_retailer_lite("metro", metro.fetch_all)


_SOURCES = {
    "statcan_wds": snapshot_statcan_wds,
    "walmart_ca": snapshot_walmart_ca,
    "voila": snapshot_voila,
    "loblaws": snapshot_loblaws,
    "metro": snapshot_metro,
}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in {"-h", "--help"}:
        names = ", ".join(sorted(_SOURCES))
        print(f"usage: python -m src.snapshot <source|all>\n  sources: {names}")
        return 2
    target = args[0]
    if target == "all":
        runners = list(_SOURCES.values())
    elif target in _SOURCES:
        runners = [_SOURCES[target]]
    else:
        print(f"unknown source: {target!r}", file=sys.stderr)
        return 2
    total = sum(fn() for fn in runners)
    print(f"total new/changed artifacts: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
