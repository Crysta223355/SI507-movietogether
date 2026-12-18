"""Logic behind the three Streamlit interactions, kept free of Streamlit so pytest can test it.

1. Search + detail: MovieRepository.search / get, plus `rating_summary` for one movie.
2. Group ranking: `rank_movies` filters and scores every movie for the group, best first.
3. Plan the night: `plan_night` runs the DP next to both greedy baselines.

Every number shown comes from PreferenceScorer and the planners, so the page never
carries its own copy of a formula (Roadmap 10.2).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Sequence

from movietogether.baselines import greedy_by_density, greedy_by_score
from movietogether.candidates import CandidateSet, build_candidates
from movietogether.models import GroupProfile, Movie, PlanRequest, PlanResult, ScoredMovie
from movietogether.planner import dp_plan
from movietogether.scoring import PreferenceScorer, ScoreBreakdown


@dataclass(frozen=True)
class RatingSummary:
    """Rating facts for the detail view. raw_mean is None when nobody rated the movie."""
    count: int
    raw_mean: Fraction | None
    adjusted_mean: Fraction       # B(m): raw mean pulled toward the snapshot mean
    quality: Fraction             # Q(m), 0-100


def rating_summary(movie: Movie, scorer: PreferenceScorer) -> RatingSummary:
    b, q = scorer.rating_terms(movie)
    raw = Fraction(movie.rating_sum_x2, 2 * movie.rating_count) if movie.rating_count else None
    return RatingSummary(movie.rating_count, raw, b, q)


@dataclass(frozen=True)
class Ranking:
    """Top movies for a group, best first, each with its score breakdown."""
    rows: tuple[tuple[ScoredMovie, ScoreBreakdown], ...]
    candidate_count: int          # movies left after the hard filters (before top_n)
    removed: dict[str, int]       # per filter, as in CandidateSet


def rank_movies(movies: Iterable[Movie], group: GroupProfile, scorer: PreferenceScorer,
                min_rating_count: int = 5, top_n: int = 20, exclude_seen: bool = True) -> Ranking:
    """Same hard filters as the planner; order = score desc, runtime asc, ID asc (Roadmap 7.5)."""
    if top_n < 1:
        raise ValueError("top_n must be at least 1")
    # The filter reads only min_rating_count from the request; k, T and b play no part here.
    pool = build_candidates(movies, group, PlanRequest(k=1, min_rating_count=min_rating_count),
                            scorer, exclude_seen)
    order = sorted(pool.candidates, key=lambda m: (-m.score, m.runtime, m.movie_id))
    rows = tuple((m, scorer.explain(m.movie, group)) for m in order[:top_n])
    return Ranking(rows, len(pool.candidates), pool.removed)


def min_minutes_needed(candidates: Sequence[ScoredMovie], request: PlanRequest) -> int | None:
    """Least total minutes (movies + breaks) of any k-lineup that contains every locked movie.

    None if there are fewer than k candidates. A lineup exists exactly when this is
    <= request.budget_minutes, so a "no lineup" page can say how much time is missing.
    """
    by_id = {m.movie_id: m for m in candidates}
    missing = set(request.locked_ids) - set(by_id)
    if missing:
        raise ValueError(f"locked movie(s) {sorted(missing)} are not candidates")
    locked_minutes = sum(by_id[i].runtime for i in request.locked_ids)
    others = sorted(m.runtime for m in candidates if m.movie_id not in request.locked_ids)
    need = request.k - len(request.locked_ids)
    if len(others) < need:
        return None
    return locked_minutes + sum(others[:need]) + (request.k - 1) * request.break_minutes


@dataclass(frozen=True)
class NightPlan:
    """Everything the Plan page shows for one request."""
    pool: CandidateSet
    dp: PlanResult
    greedy_score: PlanResult
    greedy_density: PlanResult
    explanations: tuple[ScoreBreakdown, ...]   # one per DP movie, same order as dp.movies
    min_minutes: int | None


def plan_night(movies: Iterable[Movie], group: GroupProfile, request: PlanRequest,
               scorer: PreferenceScorer, exclude_seen: bool = True) -> NightPlan:
    """Filter, score, run the DP and both greedies. Lock conflicts raise LockConflictError."""
    pool = build_candidates(movies, group, request, scorer, exclude_seen)
    best = dp_plan(pool.candidates, request)
    return NightPlan(pool, best,
                     greedy_by_score(pool.candidates, request),
                     greedy_by_density(pool.candidates, request),
                     tuple(scorer.explain(m.movie, group) for m in best.movies),
                     min_minutes_needed(pool.candidates, request))
