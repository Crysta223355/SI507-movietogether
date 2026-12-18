"""Acquisition contract tests. None of them touch the network."""

import hashlib
import io
import json
import zipfile

import pytest

from movietogether import fetch as fetch_module


class FakeResponse:
    """Stands in for requests.get(...): serves fixed bytes in small chunks."""

    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        for start in range(0, len(self.payload), 7):  # 7 bytes: forces many chunks
            yield self.payload[start:start + 7]


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):
    """Point the module at an empty temporary data/raw/ folder."""
    monkeypatch.setattr(fetch_module, "RAW_DIR", tmp_path)
    monkeypatch.setattr(fetch_module, "MANIFEST_PATH", tmp_path / "manifest.json")
    return tmp_path


def test_unknown_dataset_is_rejected(raw_dir):
    with pytest.raises(ValueError):
        fetch_module.fetch("netflix")


def test_existing_file_is_not_overwritten_or_redownloaded(raw_dir, monkeypatch):
    existing = raw_dir / "ml-latest-small.zip"
    existing.write_bytes(b"my earlier snapshot")

    def no_network(*args, **kwargs):
        raise AssertionError("fetch must not download when the file already exists")

    monkeypatch.setattr(fetch_module.requests, "get", no_network)

    assert fetch_module.fetch("movielens") == existing
    assert existing.read_bytes() == b"my earlier snapshot"


def test_download_records_exact_size_and_hash_and_unpacks_zip(raw_dir, monkeypatch):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("ml-latest-small/movies.csv", "movieId,title,genres\n")
    payload = buffer.getvalue()
    monkeypatch.setattr(fetch_module.requests, "get", lambda *a, **k: FakeResponse(payload))

    target = fetch_module.fetch("movielens")

    entry = json.loads((raw_dir / "manifest.json").read_text())["movielens"]
    assert target.read_bytes() == payload
    assert entry["bytes"] == len(payload)
    assert entry["sha256"] == hashlib.sha256(payload).hexdigest()
    assert (raw_dir / "ml-latest-small" / "movies.csv").exists()
    assert not (raw_dir / "ml-latest-small.zip.part").exists()


def test_force_downloads_again_and_replaces_the_file(raw_dir, monkeypatch):
    existing = raw_dir / "title.basics.tsv.gz"
    existing.write_bytes(b"old snapshot")
    monkeypatch.setattr(fetch_module.requests, "get", lambda *a, **k: FakeResponse(b"new snapshot"))
    fetch_module.fetch("imdb-basics", force=True)
    assert existing.read_bytes() == b"new snapshot"            # the .gz file is not unpacked
    entry = json.loads((raw_dir / "manifest.json").read_text())["imdb-basics"]
    assert entry["sha256"] == hashlib.sha256(b"new snapshot").hexdigest()
