"""Exact planner: 0/1 knapsack DP with an exact-count constraint (Roadmap 8.1-8.3).

dp[c][t] = best (total score, ID tuple) using exactly c movies whose runtimes sum
to exactly t minutes, over the movies processed so far; None = unreachable.

Each movie updates c from k down to 1, so dp[c - 1] still holds values from
BEFORE this movie and a movie can never be used twice. (Only the c order matters:
row c is read from row c - 1 and never from itself, so the t order is free.)

Time O(N * k * B) state updates, space O(k * B), where B is the movie-minutes
budget. That is pseudo-polynomial: it grows with the number B, not just with N.
ID tuples have at most k entries, so with k <= 3 they add only a constant factor.
"""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

from movietogether.baselines import index_candidates
from movietogether.models import PlanRequest, PlanResult, ScoredMovie

State = Optional[tuple[int, tuple[int, ...]]]  # (total score, ascending movie IDs)


def best_ids(movies: Sequence[ScoredMovie], k: int, minutes: int) -> tuple[int, ...] | None:
    """IDs of the best set of exactly k movies with runtimes summing to <= minutes.

    Best = highest total score, then fewest minutes, then smallest ID tuple
    (Roadmap 7.5). Returns None if no such set exists; () if k == 0.
    """
    if minutes < 0:
        return None
    dp: list[list[State]] = [[None] * (minutes + 1) for _ in range(k + 1)]
    dp[0][0] = (0, ())
    # Ascending IDs: every stored tuple is sorted, and two tuples of the same length
    # compare the same way after the same later (larger) IDs are appended to both.
    for m in sorted(movies, key=lambda x: x.movie_id):
        for c in range(k, 0, -1):
            row, prev_row = dp[c], dp[c - 1]
            for t in range(minutes, m.runtime - 1, -1):
                prev = prev_row[t - m.runtime]
                if prev is None:
                    continue
                new = (prev[0] + m.score, prev[1] + (m.movie_id,))
                old = row[t]
                # Same c and t, so runtime is equal: higher score wins, then smaller IDs.
                if old is None or new[0] > old[0] or (new[0] == old[0] and new[1] < old[1]):
                    row[t] = new
    best_key = None
    for t, state in enumerate(dp[k]):        # every allowed total, not only t == minutes
        if state is not None:
            key = (-state[0], t, state[1])
            if best_key is None or key < best_key:
                best_key = key
    return None if best_key is None else best_key[2]


def dp_plan(candidates: Iterable[ScoredMovie], request: PlanRequest) -> PlanResult:
    """The exact best lineup for the request, or an empty result if none fits.

    Locked movies (Roadmap 8.2) are placed first; the DP fills the rest with
        k_left       = k - len(locked)
        minutes_left = T - (k - 1) * b - runtime of locked movies
    Breaks use the FULL k: the final lineup has k movies and k - 1 breaks no matter
    which of them were locked. Merging the locked IDs back in keeps the tie order:
    adding the same IDs to two equal-length sorted tuples does not change which of
    them is smaller, and adding the same score and minutes does not either.
    """
    by_id = index_candidates(candidates, request)   # locked IDs must be candidates
    locked = [by_id[i] for i in request.locked_ids]
    locked_ids = set(request.locked_ids)
    k_left = request.k - len(locked)
    minutes_left = request.movie_minutes_budget() - sum(m.runtime for m in locked)
    rest = [m for i, m in by_id.items() if i not in locked_ids]
    ids = best_ids(rest, k_left, minutes_left)      # None if minutes_left < 0 or too few movies
    if ids is None:
        return PlanResult("dp", (), request.break_minutes)
    return PlanResult("dp", tuple(locked) + tuple(by_id[i] for i in ids), request.break_minutes)
