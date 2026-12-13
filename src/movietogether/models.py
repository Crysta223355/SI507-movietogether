"""Domain objects shared by the repository, scoring and the planner."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Movie:
    """One plannable movie, built only from an eligible database row.

    Ratings are kept as exact integers: mean rating = rating_sum_x2 / (2 * rating_count).
    """
    movie_id: int
    title: str
    imdb_id: str
    genres: frozenset[str]
    runtime_minutes: int
    release_year: int | None
    rating_count: int
    rating_sum_x2: int

    def __post_init__(self) -> None:
        if self.runtime_minutes <= 0:
            raise ValueError(f"movie {self.movie_id}: runtime must be positive")
        if not self.genres:
            raise ValueError(f"movie {self.movie_id}: at least one genre is required")
        if not self.rating_count <= self.rating_sum_x2 <= 10 * self.rating_count:
            raise ValueError(f"movie {self.movie_id}: rating sum does not fit the count")
