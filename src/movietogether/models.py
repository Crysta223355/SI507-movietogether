"""Domain objects shared by the repository, scoring and the planner."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Movie:
    """One plannable movie, built only from an eligible database row.

    Invariants (checked in __post_init__; a violation raises ValueError):
    - runtime_minutes > 0
    - genres is not empty
    - rating_count <= rating_sum_x2 <= 10 * rating_count, because every rating is
      0.5-5 stars stored doubled as 1-10; a movie with 0 ratings has a sum of 0.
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


DEFAULT_PREFERENCE = 2  # Roadmap 7.1: a genre the user did not set counts as 2 out of 4
AGGREGATION_MODES = ("mean", "min")


def _check_preference(genre: str, weight: object) -> None:
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if type(weight) is not int or not 0 <= weight <= 4:
        raise ValueError(f"preference for {genre!r} must be an integer 0-4, got {weight!r}")


@dataclass(frozen=True)
class ParticipantProfile:
    """One person's genre weights (0-4), hard-excluded genres and already-seen movies.

    Invariant: every weight is an int (not bool) in 0-4; an unset genre counts as 2.

    A low weight and a hard exclusion are separate settings (Roadmap 7.1): weight 0
    only lowers the score, while an excluded genre removes the movie before scoring.
    """
    name: str
    weights: dict[str, int]
    excluded_genres: frozenset[str] = frozenset()
    seen_movie_ids: frozenset[int] = frozenset()

    def __post_init__(self) -> None:
        for genre, weight in self.weights.items():
            _check_preference(genre, weight)
        # Copy so that later changes to the caller's dict cannot change this profile.
        object.__setattr__(self, "weights", dict(self.weights))
        object.__setattr__(self, "excluded_genres", frozenset(self.excluded_genres))
        object.__setattr__(self, "seen_movie_ids", frozenset(self.seen_movie_ids))

    def preference_for(self, genre: str) -> int:
        """The weight this person gave the genre, or DEFAULT_PREFERENCE if unset."""
        return self.weights.get(genre, DEFAULT_PREFERENCE)


@dataclass(frozen=True)
class GroupProfile:
    """1-4 participants plus how per-person scores are combined ("mean" or "min").

    Invariants: 1 <= len(participants) <= 4; mode is "mean" or "min".
    """
    participants: tuple[ParticipantProfile, ...]
    mode: str = "mean"

    def __post_init__(self) -> None:
        object.__setattr__(self, "participants", tuple(self.participants))
        if not 1 <= len(self.participants) <= 4:
            raise ValueError(f"a group has 1-4 participants, got {len(self.participants)}")
        if self.mode not in AGGREGATION_MODES:
            raise ValueError(f"mode must be one of {AGGREGATION_MODES}, got {self.mode!r}")

    def excluded_genres(self) -> frozenset[str]:
        """A genre excluded by anyone is excluded for the whole group."""
        return frozenset().union(*(p.excluded_genres for p in self.participants))

    def seen_movie_ids(self) -> frozenset[int]:
        """Union of everyone's seen movies (default rule in Roadmap 7.1)."""
        return frozenset().union(*(p.seen_movie_ids for p in self.participants))


@dataclass(frozen=True)
class PlanRequest:
    """The hard constraints of one planning request (Roadmap 7.1 and 8.2).

    Invariants (checked in __post_init__): k in 1-3, budget_minutes in 30-480,
    break_minutes in 0-30 (all ints), min_rating_count >= 0, locked_ids unique and
    at most k of them.
    Invalid values raise ValueError here, so "bad input" never reaches the planner
    and is never confused with "valid request, but no lineup fits".
    """
    k: int = 2                     # exactly this many movies, 1-3
    budget_minutes: int = 240      # total time T, 30-480, breaks included
    break_minutes: int = 15        # b, 0-30, only between movies
    locked_ids: tuple[int, ...] = ()
    min_rating_count: int = 5

    def __post_init__(self) -> None:
        object.__setattr__(self, "locked_ids", tuple(self.locked_ids))
        for name, low, high in (("k", 1, 3), ("budget_minutes", 30, 480), ("break_minutes", 0, 30)):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{name} must be an integer {low}-{high}, got {value!r}")
        if type(self.min_rating_count) is not int or self.min_rating_count < 0:
            raise ValueError(f"min_rating_count must be a non-negative integer, got {self.min_rating_count!r}")
        if len(set(self.locked_ids)) != len(self.locked_ids):
            raise ValueError(f"locked movie IDs repeat: {self.locked_ids}")
        if len(self.locked_ids) > self.k:
            raise ValueError(f"{len(self.locked_ids)} locked movies but k = {self.k}")

    def movie_minutes_budget(self) -> int:
        """Minutes left for the movies themselves: T - (k - 1) * b. Uses the full k."""
        return self.budget_minutes - (self.k - 1) * self.break_minutes


@dataclass(frozen=True)
class ScoredMovie:
    """A candidate movie with its fixed S_int, the only input the planners need."""
    movie: Movie
    score: int

    @property
    def movie_id(self) -> int:
        return self.movie.movie_id

    @property
    def runtime(self) -> int:
        return self.movie.runtime_minutes


@dataclass(frozen=True)
class PlanResult:
    """The lineup one method chose. An empty `movies` means it found no lineup.

    Invariant: movies are stored in movie_id order, so two methods that pick the
    same set give equal results and can be compared with ==.
    """
    method: str
    movies: tuple[ScoredMovie, ...]
    break_minutes: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "movies", tuple(sorted(self.movies, key=lambda m: m.movie_id)))

    @property
    def found(self) -> bool:
        return bool(self.movies)

    @property
    def movie_ids(self) -> tuple[int, ...]:
        return tuple(m.movie_id for m in self.movies)

    @property
    def total_score(self) -> int:
        return sum(m.score for m in self.movies)

    @property
    def total_minutes(self) -> int:
        """Movie runtimes plus one break between each pair of movies."""
        if not self.movies:
            return 0
        return sum(m.runtime for m in self.movies) + (len(self.movies) - 1) * self.break_minutes

    def timeline(self) -> list[tuple[int, int, ScoredMovie | None]]:
        """(start minute, end minute, movie) in ID order; None marks a break between movies."""
        rows: list[tuple[int, int, ScoredMovie | None]] = []
        clock = 0
        for i, m in enumerate(self.movies):
            if i:
                rows.append((clock, clock + self.break_minutes, None))
                clock += self.break_minutes
            rows.append((clock, clock + m.runtime, m))
            clock += m.runtime
        return rows
