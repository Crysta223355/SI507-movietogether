"""Download raw source files and record exactly what was downloaded.

Acquisition contract (mirrored in SPEC.md, data contract):
- A file that already exists is never overwritten unless force=True.
- Every download is recorded in data/raw/manifest.json with its URL, UTC
  download time, size in bytes and SHA-256 hash, so any later result can
  name the snapshot it was computed from.
- The SHA-256 identifies our local snapshot. It does not prove the file is
  authentic, because we have no publisher-signed hash to compare against.

Run from the repository root:  python -m movietogether fetch --dataset movielens
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

# Where raw files live. Paths are relative to the repository root.
RAW_DIR = Path("data/raw")
MANIFEST_PATH = RAW_DIR / "manifest.json"

# One entry per supported --dataset value.
SOURCES = {
    "movielens": {
        "url": "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip",
        "filename": "ml-latest-small.zip",
    },
    "imdb-basics": {
        "url": "https://datasets.imdbws.com/title.basics.tsv.gz",
        "filename": "title.basics.tsv.gz",
    },
}

CHUNK_BYTES = 1024 * 1024  # download 1 MB at a time instead of the whole file


def fetch(dataset: str, force: bool = False) -> Path:
    """Download one dataset into data/raw/ and return the local file path.

    Raises ValueError for an unknown dataset name and requests.HTTPError
    when the server does not return the file.
    """
    # Block 1: reject dataset names we do not know.
    if dataset not in SOURCES:
        raise ValueError(f"Unknown dataset {dataset!r}; choose from {sorted(SOURCES)}")
    source = SOURCES[dataset]
    target = RAW_DIR / source["filename"]

    # Block 2: reuse an existing file rather than silently replacing it.
    if target.exists() and not force:
        print(f"[skip] {target} already exists; pass --force to download again.")
        return target

    # Block 3: stream the download into a temporary file, hashing as we go.
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    sha256 = hashlib.sha256()
    size = 0
    print(f"[download] {source['url']}")
    with requests.get(source["url"], stream=True, timeout=60) as response:
        response.raise_for_status()
        with open(partial, "wb") as out:
            for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
                out.write(chunk)
                sha256.update(chunk)
                size += len(chunk)
    partial.replace(target)  # only a complete download gets the final name

    # Block 4: unpack zip archives. The IMDb .gz file stays compressed and
    # is read as a stream later, so it never has to fit in memory.
    if target.suffix == ".zip":
        with zipfile.ZipFile(target) as archive:
            archive.extractall(RAW_DIR)

    # Block 5: record this snapshot in the manifest.
    _record(dataset, source["url"], target, size, sha256.hexdigest())
    print(f"[done] {target} ({size:,} bytes)")
    return target


def _record(dataset: str, url: str, path: Path, size: int, sha256_hex: str) -> None:
    """Add or replace one dataset entry in data/raw/manifest.json."""
    manifest = json.loads(MANIFEST_PATH.read_text()) if MANIFEST_PATH.exists() else {}
    manifest[dataset] = {
        "url": url,
        "file": path.name,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": size,
        "sha256": sha256_hex,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
