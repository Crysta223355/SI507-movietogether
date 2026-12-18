"""Exhaustive reference planner, used only in tests (Roadmap 8.4: "oracle").

It tries every set of exactly k candidates, so it is obviously correct but costs
O(C(N, k) * k). It is written to share as little logic as possible with the real
planner: it does not use PlanRequest.movie_minutes_budget() or any lock
preprocessing, it simply checks each complete lineup against the request.
"""

from __future__ import annotations

import math
from itertools import combinations

from movietogether.baselines import index_candidates
from movietogether.models import PlanRequest, PlanResult, ScoredMovie

MAX_COMBINATIONS = 2_000_000  # stop a test from silently running for minutes


def exhaustive_plan(candidates: list[ScoredMovie], request: PlanRequest) -> PlanResult:
    """Best lineup by: highest total score, then fewest movie minutes, then smallest ID tuple."""
    by_id = index_candidates(candidates, request)       # same input errors as the other methods
    n_sets = math.comb(len(by_id), request.k)
    if n_sets > MAX_COMBINATIONS:
        raise ValueError(f"{n_sets:,} combinations is too many for the exhaustive oracle")
    ordered = [by_id[i] for i in sorted(by_id)]          # so every combination is an ID-sorted tuple
    locked = set(request.locked_ids)
    best_key, best = None, ()
    for lineup in combinations(ordered, request.k):
        ids = tuple(m.movie_id for m in lineup)
        if not locked.issubset(ids):
            continue
        movie_minutes = sum(m.runtime for m in lineup)
        if movie_minutes + (request.k - 1) * request.break_minutes > request.budget_minutes:
            continue
        key = (-sum(m.score for m in lineup), movie_minutes, ids)   # smaller key = better
        if best_key is None or key < best_key:
            best_key, best = key, lineup
    return PlanResult("oracle", best, request.break_minutes)
