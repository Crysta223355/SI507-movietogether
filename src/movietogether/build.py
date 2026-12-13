"""Build the SQLite database from data/raw/ in one all-or-nothing step.

Build contract (Roadmap 5.2 and 15.2, mirrored in SPEC.md):
- The new database is written to "<name>.tmp" first. It replaces the old
  database only after every check passes, so a failed build never leaves a
  half-written database and never damages the previous one.
- Every MovieLens movie is stored, eligible or not, with the first quality
  rule it fails. Genres come from the MovieLens vocabulary only.
- Ratings are stored as rating_x2 = 2 x rating. A rating that is not a half
  star from 0.5 to 5.0, or a second rating by the same user for the same
  movie, stops the build with the line number (decided 2026-12-09).
- After loading, the movie and eligible counts must equal the quality funnel.
  Every rating row is either inserted or stops the build, so none is dropped.
"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from movietogether.ingest import join_imdb, read_imdb_basics, read_links
from movietogether.quality import NO_GENRES, first_failed_rule, quality_funnel, shared_tconsts

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DB_PATH = Path("data/movietogether.db")
RULES_VERSION = "2026-12-08"      # date of the eligibility rules in quality.py


def connect(path: Path) -> sqlite3.Connection:
    """Open a database with foreign keys enforced (SQLite's default is off)."""
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def rating_to_x2(raw: str) -> int:
    """'4.5' -> 9. Anything that is not a half star from 0.5 to 5.0 raises ValueError."""
    x2 = Fraction(raw) * 2
    if x2.denominator != 1 or not 1 <= x2 <= 10:
        raise ValueError(f"invalid rating {raw!r}")
    return int(x2)


def rating_rows(path: Path):
    """Yield (user_id, movie_id, rating_x2, rated_at); stop on a bad or repeated row."""
    seen: set[tuple[int, int]] = set()
    with open(path, encoding="utf-8", newline="") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            key = (int(row["userId"]), int(row["movieId"]))
            if key in seen:
                raise ValueError(f"ratings.csv line {line_no}: duplicate rating {key}")
            seen.add(key)
            try:
                x2 = rating_to_x2(row["rating"])
            except ValueError as err:
                raise ValueError(f"ratings.csv line {line_no}: {err}") from None
            yield (*key, x2, int(row["timestamp"]))


def build_database(raw_dir: Path, db_path: Path) -> dict[str, int]:
    """Load raw files into a fresh database at db_path; return row counts."""
    ml = raw_dir / "ml-latest-small"
    with open(ml / "movies.csv", encoding="utf-8", newline="") as f:
        movies = {int(r["movieId"]): (r["title"], r["genres"]) for r in csv.DictReader(f)}
    links = read_links(ml / "links.csv")
    if {movie_id for movie_id, _ in links} != set(movies):
        raise ValueError("movies.csv and links.csv list different movieIds")
    joined = join_imdb(links, read_imdb_basics(raw_dir / "title.basics.tsv.gz",
                                                {t for _, t in links if t}))
    genres_raw = {movie_id: g for movie_id, (_, g) in movies.items()}
    stages, _ = quality_funnel(joined, genres_raw)
    shared = shared_tconsts(joined)
    names = sorted({g for g in "|".join(genres_raw.values()).split("|") if g not in ("", NO_GENRES)})
    genre_id = {name: i for i, name in enumerate(names, start=1)}
    manifest = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))

    tmp = db_path.with_name(db_path.name + ".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    if tmp.exists():
        tmp.unlink()
    conn = connect(tmp)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        with conn:                                   # one transaction: commit or roll back
            for m in joined:
                reason = first_failed_rule(m, genres_raw[m.movie_id], shared)
                i = m.imdb                     # None when the movie is not in IMDb
                conn.execute("INSERT INTO dim_movie VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (m.movie_id, movies[m.movie_id][0], genres_raw[m.movie_id], m.tconst,
                              i.title_type if i else None, i.start_year if i else None,
                              i.runtime_minutes if i else None,
                              int(reason is None), reason))
            conn.executemany("INSERT INTO dim_genre VALUES (?, ?)", [(i, n) for n, i in genre_id.items()])
            conn.executemany("INSERT INTO bridge_movie_genre VALUES (?, ?)",
                             [(movie_id, genre_id[g]) for movie_id, raw in genres_raw.items()
                              for g in raw.split("|") if g in genre_id])
            conn.executemany("INSERT INTO fact_rating VALUES (?, ?, ?, ?)", rating_rows(ml / "ratings.csv"))
            conn.executemany("INSERT INTO build_info VALUES (?, ?)", [
                ("movielens_sha256", manifest["movielens"]["sha256"]),
                ("imdb_basics_sha256", manifest["imdb-basics"]["sha256"]),
                ("rules_version", RULES_VERSION),
                ("built_at_utc", datetime.now(timezone.utc).isoformat(timespec="seconds"))])
        count = lambda sql: conn.execute(sql).fetchone()[0]
        counts = {"movies": count("SELECT COUNT(*) FROM dim_movie"),
                  "eligible": count("SELECT COUNT(*) FROM dim_movie WHERE eligible = 1"),
                  "genres": count("SELECT COUNT(*) FROM dim_genre"),
                  "movie_genre_pairs": count("SELECT COUNT(*) FROM bridge_movie_genre"),
                  "ratings": count("SELECT COUNT(*) FROM fact_rating")}
        if counts["movies"] != stages[0][1] or counts["eligible"] != stages[-1][1]:
            raise RuntimeError(f"database counts {counts} do not match the funnel {stages}")
    finally:
        conn.close()
    os.replace(tmp, db_path)                         # atomic swap on the same disk
    return counts
