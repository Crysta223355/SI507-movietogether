"""Two greedy baselines (Roadmap 8.4). Fast, simple, and NOT guaranteed optimal.

They exist to be compared against the exact planner. Roadmap 8.5 gives one input
where each of them returns a worse lineup than the best one, and either can report
"no lineup" when one exists, because a movie taken early can block the rest.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Callable, Iterable

from movietogether.models import PlanRequest, PlanResult, ScoredMovie


def index_candidates(candidates: Iterable[ScoredMovie], request: PlanRequest) -> dict[int, ScoredMovie]:
    """ID -> candidate. Shared input check for every planning method.

    Repeated IDs and locked movies that are not candidates are input errors
    (ValueError), not "no lineup": the caller has to fix the request.
    """
    by_id: dict[int, ScoredMovie] = {}
    for c in candidates:
        if c.movie_id in by_id:
            raise ValueError(f"movie {c.movie_id} appears twice among the candidates")
        by_id[c.movie_id] = c
    missing = [i for i in request.locked_ids if i not in by_id]
    if missing:
        raise ValueError(f"locked movies are not candidates (filtered out or unknown): {missing}")
    return by_id


def _greedy(candidates: Iterable[ScoredMovie], request: PlanRequest, method: str,
            order: Callable[[ScoredMovie], tuple]) -> PlanResult:
    """Take locked movies, then walk the rest in `order`, keeping each one that still fits."""
    by_id = index_candidates(candidates, request)
    chosen = [by_id[i] for i in request.locked_ids]
    minutes_left = request.movie_minutes_budget() - sum(c.runtime for c in chosen)
    if minutes_left < 0:
        return PlanResult(method, (), request.break_minutes)
    rest = sorted((c for i, c in by_id.items() if i not in request.locked_ids), key=order)
    for c in rest:
        if len(chosen) == request.k:
            break
        if c.runtime <= minutes_left:  # never looks back: an early pick is final
            chosen.append(c)
            minutes_left -= c.runtime
    if len(chosen) < request.k:
        return PlanResult(method, (), request.break_minutes)
    return PlanResult(method, tuple(chosen), request.break_minutes)


def greedy_by_score(candidates: Iterable[ScoredMovie], request: PlanRequest) -> PlanResult:
    """Highest score first; ties: shorter runtime, then smaller ID (Roadmap 7.5)."""
    return _greedy(candidates, request, "greedy_score",
                   lambda c: (-c.score, c.runtime, c.movie_id))


def greedy_by_density(candidates: Iterable[ScoredMovie], request: PlanRequest) -> PlanResult:
    """Highest score per minute first (exact Fraction); ties: shorter runtime, then smaller ID."""
    return _greedy(candidates, request, "greedy_density",
                   lambda c: (-Fraction(c.score, c.runtime), c.runtime, c.movie_id))
