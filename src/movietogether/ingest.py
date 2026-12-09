"""Read IMDb title.basics and left-join it to MovieLens links by IMDb ID.

Data contract (Roadmap 5.2-5.3, mirrored in SPEC.md):
- IMDb IDs are strings, never ints. MovieLens stores "0114709"; IMDb stores
  "tt0114709". Reading them as numbers would drop the leading zero.
- title.basics (about 13 million rows) is streamed line by line from the .gz
  file. Only rows whose tconst is in the wanted set are kept in memory.
- Fields are split on tabs. The file does not use CSV quoting: titles can
  contain a literal '"', which csv.reader's default quoting would mangle.
- "\\N" is IMDb's missing-value marker and becomes None.
- A runtime is valid only if it is a positive whole number of minutes.
- No fuzzy title matching: a movie whose ID is not in IMDb stays unmatched.
"""

from __future__ import annotations

import csv
import gzip
from dataclasses import dataclass
from pathlib import Path

IMDB_MISSING = "\\N"
IMDB_COLUMNS = ("tconst", "titleType", "primaryTitle", "originalTitle", "isAdult",
                "startYear", "endYear", "runtimeMinutes", "genres")


@dataclass(frozen=True)
class ImdbTitle:
    """The IMDb fields we use. Unknown values are None, never guessed."""
    tconst: str
    title_type: str | None
    primary_title: str | None
    is_adult: str | None          # raw "0"/"1"; eligibility is decided later
    start_year: int | None
    runtime_minutes: int | None


@dataclass(frozen=True)
class LinkedMovie:
    """One MovieLens movie after the left join (one row per links.csv row)."""
    movie_id: int
    tconst: str | None            # None: MovieLens has no IMDb ID for it
    imdb: ImdbTitle | None        # None: no IMDb ID, or ID not in the IMDb file


def to_tconst(imdb_id: str) -> str | None:
    """'0114709' -> 'tt0114709'. Empty -> None. Pads to IMDb's 7-digit minimum."""
    imdb_id = imdb_id.strip()
    if imdb_id == "":
        return None
    if not (imdb_id.isascii() and imdb_id.isdigit()):
        raise ValueError(f"IMDb ID must be digits only, got {imdb_id!r}")
    return "tt" + imdb_id.zfill(7)


def parse_positive_int(raw: str) -> int | None:
    """'95' -> 95. '\\N', '', '0', '-5', '90.5', 'abc' -> None."""
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value > 0 else None


def _text(raw: str) -> str | None:
    return None if raw in ("", IMDB_MISSING) else raw


def read_imdb_basics(path: Path, wanted: set[str]) -> dict[str, ImdbTitle]:
    """Stream title.basics.tsv.gz; return {tconst: ImdbTitle} for wanted IDs only."""
    found: dict[str, ImdbTitle] = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        header = tuple(f.readline().rstrip("\r\n").split("\t"))
        if header != IMDB_COLUMNS:
            raise ValueError(f"unexpected IMDb header: {header}")
        for line_no, line in enumerate(f, start=2):
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != len(IMDB_COLUMNS):
                raise ValueError(f"line {line_no}: expected 9 fields, got {len(fields)}")
            tconst = fields[0]
            if tconst not in wanted:
                continue                      # the common case: skip cheaply
            if tconst in found:
                raise ValueError(f"line {line_no}: duplicate tconst {tconst}")
            found[tconst] = ImdbTitle(
                tconst=tconst,
                title_type=_text(fields[1]),
                primary_title=_text(fields[2]),
                is_adult=_text(fields[4]),
                start_year=parse_positive_int(fields[5]),
                runtime_minutes=parse_positive_int(fields[7]),
            )
    return found


def read_links(path: Path) -> list[tuple[int, str | None]]:
    """Read MovieLens links.csv as strings; return [(movieId, tconst or None)]."""
    with open(path, encoding="utf-8", newline="") as f:
        return [(int(row["movieId"]), to_tconst(row["imdbId"])) for row in csv.DictReader(f)]


def join_imdb(links: list[tuple[int, str | None]],
              imdb_by_tconst: dict[str, ImdbTitle]) -> list[LinkedMovie]:
    """Left join: every MovieLens movie appears exactly once, matched or not."""
    return [LinkedMovie(movie_id, tconst, imdb_by_tconst.get(tconst) if tconst else None)
            for movie_id, tconst in links]
