"""First data-quality funnel: which joined movies may enter the planner.

Eligibility contract (Roadmap 5.3; choices made 2026-12-08, mirrored in SPEC.md).
A movie is eligible only if every rule holds. Rules are checked in this order
and an excluded movie is counted once, at the first rule it fails, so the
funnel stages add up exactly.
  1. has_imdb_id     MovieLens links.csv gives an IMDb ID
  2. in_imdb         that ID exists in the IMDb title.basics snapshot
  3. unique_imdb_id  no other MovieLens movie points at the same IMDb ID
  4. valid_runtime   IMDb runtime is a positive whole number of minutes
  5. is_movie        IMDb titleType is exactly "movie" (tvMovie, video, short... out)
  6. not_adult       IMDb isAdult is "0"; a missing value is not a confirmed 0
  7. has_genres      MovieLens genres is not "(no genres listed)"
Nothing is filled in: a movie without a runtime is excluded, never given an average.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from movietogether.ingest import LinkedMovie, join_imdb, read_imdb_basics, read_links

ELIGIBLE_TITLE_TYPES = frozenset({"movie"})
NO_GENRES = "(no genres listed)"
RULES = ("has_imdb_id", "in_imdb", "unique_imdb_id", "valid_runtime",
         "is_movie", "not_adult", "has_genres")


def read_genres(path: Path) -> dict[int, str]:
    """movies.csv -> {movieId: raw genres string}."""
    with open(path, encoding="utf-8", newline="") as f:
        return {int(row["movieId"]): row["genres"] for row in csv.DictReader(f)}


def shared_tconsts(joined: list[LinkedMovie]) -> set[str]:
    """IMDb IDs that more than one MovieLens movie points at (a conflict group)."""
    counts = Counter(m.tconst for m in joined if m.tconst)
    return {tconst for tconst, n in counts.items() if n > 1}


def first_failed_rule(movie: LinkedMovie, genres: str, shared: set[str]) -> str | None:
    """Name of the first rule this movie fails, or None if it is eligible."""
    if movie.tconst is None:
        return "has_imdb_id"
    if movie.imdb is None:
        return "in_imdb"
    if movie.tconst in shared:
        return "unique_imdb_id"
    if movie.imdb.runtime_minutes is None:
        return "valid_runtime"
    if movie.imdb.title_type not in ELIGIBLE_TITLE_TYPES:
        return "is_movie"
    if movie.imdb.is_adult != "0":
        return "not_adult"
    if genres.strip() in ("", NO_GENRES):
        return "has_genres"
    return None


def quality_funnel(joined: list[LinkedMovie], genres: dict[int, str]
                   ) -> tuple[list[tuple[str, int]], list[LinkedMovie]]:
    """Return ([("raw", n), (rule, movies left after it), ...], eligible movies)."""
    shared = shared_tconsts(joined)
    failed: Counter[str] = Counter()
    eligible = []
    for movie in joined:
        rule = first_failed_rule(movie, genres.get(movie.movie_id, ""), shared)
        if rule is None:
            eligible.append(movie)
        else:
            failed[rule] += 1
    stages = [("raw", len(joined))]
    for rule in RULES:
        stages.append((rule, stages[-1][1] - failed[rule]))
    return stages, eligible


def run_quality_report(raw_dir: Path, report_path: Path) -> list[tuple[str, int]]:
    """Build the funnel from data/raw/, print it and write it as a small CSV."""
    ml = raw_dir / "ml-latest-small"
    links = read_links(ml / "links.csv")
    imdb = read_imdb_basics(raw_dir / "title.basics.tsv.gz", {t for _, t in links if t})
    stages, _ = quality_funnel(join_imdb(links, imdb), read_genres(ml / "movies.csv"))
    raw = stages[0][1]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["stage", "movies_left", "dropped_here", "pct_of_raw"])
        print(f"{'stage':<16}{'left':>7}{'dropped':>9}{'% of raw':>10}")
        for i, (name, left) in enumerate(stages):
            dropped = 0 if i == 0 else stages[i - 1][1] - left
            pct = 100 * left / raw
            writer.writerow([name, left, dropped, f"{pct:.2f}"])
            print(f"{name:<16}{left:>7,}{dropped:>9,}{pct:>9.2f}%")
    return stages
