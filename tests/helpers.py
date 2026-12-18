"""Hand-made planner inputs shared by the baseline, oracle and planner tests.

Scores here are integer fixtures for the algorithm, not real movie scores.
"""

from movietogether.models import Movie, PlanRequest, ScoredMovie


def sm(movie_id: int, runtime: int, score: int) -> ScoredMovie:
    """A candidate with just the fields the planners use."""
    movie = Movie(movie_id, f"M{movie_id}", f"tt{movie_id:07d}", frozenset({"Drama"}),
                  runtime, 2000, 0, 0)
    return ScoredMovie(movie, score)


# Roadmap 8.5 A: score-first greedy takes A(1) + D(4) = 110; best is B(2) + C(3) = 160.
CASE_A = ([sm(1, 150, 100), sm(2, 100, 80), sm(3, 100, 80), sm(4, 50, 10)],
          PlanRequest(k=2, budget_minutes=200, break_minutes=0))

# Roadmap 8.5 B: per-minute greedy takes A(1) + B(2) = 130; best is B(2) + C(3) = 200.
CASE_B = ([sm(1, 10, 30), sm(2, 60, 100), sm(3, 60, 100), sm(4, 110, 1)],
          PlanRequest(k=2, budget_minutes=120, break_minutes=0))

# Both greedies take movie 1 first and then nothing fits, but 2 + 3 = 100 minutes is a lineup.
CASE_BLOCKED = ([sm(1, 90, 100), sm(2, 50, 50), sm(3, 50, 50)],
                PlanRequest(k=2, budget_minutes=100, break_minutes=0))


def assert_valid_lineup(result, candidates, request) -> None:
    """The planner contract (Roadmap 8.1), checked from scratch on any found lineup."""
    by_id = {c.movie_id: c for c in candidates}
    ids = result.movie_ids
    assert len(ids) == request.k, f"expected exactly {request.k} movies, got {ids}"
    assert len(set(ids)) == len(ids), f"a movie repeats: {ids}"
    assert all(i in by_id for i in ids), f"not a candidate: {ids}"
    assert set(request.locked_ids) <= set(ids), f"locked {request.locked_ids} missing from {ids}"
    minutes = sum(by_id[i].runtime for i in ids) + (request.k - 1) * request.break_minutes
    assert minutes <= request.budget_minutes, f"{minutes} min > budget {request.budget_minutes}"
    assert result.total_minutes == minutes
    assert result.total_score == sum(by_id[i].score for i in ids)


def random_instance(rng, max_n: int = 8):
    """A small random planning input: few distinct runtimes and scores, so ties are common."""
    n = rng.randint(0, max_n)
    ids = rng.sample(range(1, 50), n)
    candidates = [sm(i, rng.choice([45, 60, 90, 95, 120, 150, 200]), rng.choice([0, 10, 50, 50, 80, 100]))
                  for i in ids]
    k = rng.randint(1, 3)
    locked = tuple(rng.sample(ids, rng.randint(0, min(k, n)))) if n and rng.random() < 0.3 else ()
    request = PlanRequest(k=k, budget_minutes=rng.randint(30, 480),
                          break_minutes=rng.choice([0, 10, 15, 30]), locked_ids=locked)
    return candidates, request
