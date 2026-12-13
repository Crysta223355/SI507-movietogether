"""Read-only access to the built database (Roadmap section 9: MovieRepository).

- The connection is opened with mode=ro, so nothing here can change the data.
- Every value from outside goes in as a ? parameter, never pasted into SQL text.
- Ratings are aggregated per movie BEFORE joining genres. Joining fact_rating and
  bridge_movie_genre directly would repeat each rating once per genre.
- Planning is not done here; this module only returns data.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from movietogether.models import Movie

_ELIGIBLE_MOVIES = """
SELECT m.movie_id, m.title, m.imdb_id, m.runtime_minutes, m.release_year,
       COALESCE(r.n, 0), COALESCE(r.sum_x2, 0), g.names
FROM dim_movie AS m
JOIN (SELECT mg.movie_id, group_concat(d.genre_name, '|') AS names
      FROM bridge_movie_genre AS mg JOIN dim_genre AS d USING (genre_id)
      GROUP BY mg.movie_id) AS g USING (movie_id)
LEFT JOIN (SELECT movie_id, COUNT(*) AS n, SUM(rating_x2) AS sum_x2
           FROM fact_rating GROUP BY movie_id) AS r USING (movie_id)
WHERE m.eligible = 1
"""


def _to_movie(row: tuple) -> Movie:
    movie_id, title, imdb_id, runtime, year, n, sum_x2, names = row
    return Movie(movie_id, title, imdb_id, frozenset(names.split("|")), runtime, year, n, sum_x2)


class MovieRepository:
    """Query interface over data/movietogether.db for the app, scoring and tests."""

    def __init__(self, db_path: Path):
        path = Path(db_path).resolve()
        if not path.exists():
            raise FileNotFoundError(f"{path} not found; run `python -m movietogether build`")
        self._conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> MovieRepository:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def eligible_movies(self) -> list[Movie]:
        """Every movie the planner may use, ordered by movie_id."""
        rows = self._conn.execute(_ELIGIBLE_MOVIES + " ORDER BY m.movie_id")
        return [_to_movie(row) for row in rows]

    def get(self, movie_id: int) -> Movie | None:
        """The eligible movie with this ID, or None if it is missing or excluded."""
        row = self._conn.execute(_ELIGIBLE_MOVIES + " AND m.movie_id = ?", (movie_id,)).fetchone()
        return _to_movie(row) if row else None

    def why_excluded(self, movie_id: int) -> str | None:
        """First failed quality rule; None if eligible; KeyError if the ID is unknown."""
        row = self._conn.execute("SELECT exclusion_reason FROM dim_movie WHERE movie_id = ?",
                                 (movie_id,)).fetchone()
        if row is None:
            raise KeyError(movie_id)
        return row[0]

    def search(self, text: str, limit: int = 20) -> list[Movie]:
        """Eligible movies whose title contains text (case-insensitive for ASCII)."""
        pattern = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        rows = self._conn.execute(_ELIGIBLE_MOVIES + " AND m.title LIKE ? ESCAPE '\\'"
                                  " ORDER BY m.title, m.movie_id LIMIT ?", (pattern, limit))
        return [_to_movie(row) for row in rows]

    def rating_totals(self) -> tuple[int, int]:
        """(number of ratings, sum of rating_x2) over the whole snapshot."""
        return self._conn.execute("SELECT COUNT(*), COALESCE(SUM(rating_x2), 0) FROM fact_rating").fetchone()
