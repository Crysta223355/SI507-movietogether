"""Hard filters first, then scoring (Roadmap 7.2).

A movie becomes a planner candidate only if no participant has seen it (when
exclude_seen is on), none of its genres is excluded by anyone, and it has at least
request.min_rating_count ratings. Each removed movie is counted once, at the first
rule it fails, so the counts add up like the data-quality funnel.

There is no cap on the number of candidates: the DP was measured on all 9,054
eligible movies (k=3, T=480: 0.96 s on my Mac, reports/benchmark.md), so every valid request
is planned over the full filtered set instead of a silent top-N cut.

A locked movie must exist and pass the same filters; otherwise LockConflictError
says why. A lock never overrides a hard filter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from movietogether.models import GroupProfile, Movie, PlanRequest, ScoredMovie
from movietogether.scoring import PreferenceScorer

FILTER_ORDER = ("seen", "excluded_genre", "few_ratings")


class LockConflictError(ValueError):
    """A locked movie is unknown, not eligible, or removed by a hard filter."""


@dataclass(frozen=True)
class CandidateSet:
    """Scored candidates in movie_id order, plus how many movies each filter removed."""
    candidates: tuple[ScoredMovie, ...]
    removed: dict[str, int]


def filter_reason(movie: Movie, request: PlanRequest,
                  seen: frozenset[int], excluded: frozenset[str]) -> str | None:
    """The first hard filter this movie fails, or None if it stays."""
    if movie.movie_id in seen:
        return "seen"
    if movie.genres & excluded:
        return "excluded_genre"
    if movie.rating_count < request.min_rating_count:
        return "few_ratings"
    return None


def build_candidates(movies: Iterable[Movie], group: GroupProfile, request: PlanRequest,
                     scorer: PreferenceScorer, exclude_seen: bool = True) -> CandidateSet:
    """Apply the hard filters, check locks against them, score what is left."""
    seen = group.seen_movie_ids() if exclude_seen else frozenset()
    excluded = group.excluded_genres()
    removed = dict.fromkeys(FILTER_ORDER, 0)
    reasons: dict[int, str | None] = {}
    kept: list[ScoredMovie] = []
    for movie in sorted(movies, key=lambda m: m.movie_id):
        reason = filter_reason(movie, request, seen, excluded)
        reasons[movie.movie_id] = reason
        if reason is None:
            kept.append(ScoredMovie(movie, scorer.score(movie, group)))
        else:
            removed[reason] += 1
    for movie_id in request.locked_ids:
        if movie_id not in reasons:
            raise LockConflictError(f"locked movie {movie_id} is not an eligible movie")
        if reasons[movie_id] is not None:
            raise LockConflictError(f"locked movie {movie_id} is filtered out: {reasons[movie_id]}")
    return CandidateSet(tuple(kept), removed)
