"""The exhaustive oracle: right on hand cases, obeys the contract, never worse than greedy."""

import random

import pytest
from helpers import CASE_A, CASE_B, CASE_BLOCKED, assert_valid_lineup, random_instance, sm
from oracle import exhaustive_plan

from movietogether.baselines import greedy_by_density, greedy_by_score
from movietogether.models import PlanRequest


@pytest.mark.parametrize("case, ids, score", [
    (CASE_A, (2, 3), 160), (CASE_B, (2, 3), 200), (CASE_BLOCKED, (2, 3), 100)])
def test_oracle_finds_the_best_lineup_in_the_hand_cases(case, ids, score):
    candidates, request = case
    result = exhaustive_plan(candidates, request)
    assert (result.movie_ids, result.total_score) == (ids, score)
    assert_valid_lineup(result, candidates, request)


def test_equal_scores_prefer_fewer_minutes_then_smaller_ids():
    # {1,2}, {3,4} and {5,6} all score 100; {3,4} and {5,6} are 20 minutes shorter; {3,4} has smaller IDs.
    candidates = [sm(1, 100, 50), sm(2, 100, 50), sm(3, 90, 50), sm(4, 90, 50),
                  sm(5, 90, 50), sm(6, 90, 50)]
    assert exhaustive_plan(candidates, PlanRequest(k=2, budget_minutes=240)).movie_ids == (3, 4)


def test_locked_movies_are_always_in_the_lineup():
    candidates = [sm(1, 100, 90), sm(2, 100, 90), sm(3, 60, 1)]
    request = PlanRequest(k=2, budget_minutes=200, break_minutes=0, locked_ids=(3,))
    assert exhaustive_plan(candidates, request).movie_ids == (1, 3)


@pytest.mark.parametrize("candidates, req", [
    ([sm(1, 90, 50)], PlanRequest(k=2)),                                     # fewer movies than k
    ([sm(1, 120, 50), sm(2, 120, 50)], PlanRequest(k=2, budget_minutes=240, break_minutes=15)),  # break tips it over
    ([sm(1, 200, 50), sm(2, 60, 50)], PlanRequest(k=1, budget_minutes=100, locked_ids=(1,))),    # locked too long
])
def test_no_lineup_when_none_fits(candidates, req):
    assert not exhaustive_plan(candidates, req).found


def test_refuses_inputs_too_large_to_enumerate():
    candidates = [sm(i, 90, 50) for i in range(1, 501)]   # C(500, 3) = 20,708,500
    with pytest.raises(ValueError):
        exhaustive_plan(candidates, PlanRequest(k=3))


def test_oracle_is_never_beaten_by_greedy_on_random_inputs():
    rng = random.Random(507)
    stats = {"instances": 0, "oracle_found": 0, "greedy_worse": 0, "greedy_missed": 0}
    for _ in range(500):
        candidates, request = random_instance(rng)
        best = exhaustive_plan(candidates, request)
        stats["instances"] += 1
        if best.found:
            stats["oracle_found"] += 1
            assert_valid_lineup(best, candidates, request)
        for greedy in (greedy_by_score, greedy_by_density):
            g = greedy(candidates, request)
            if g.found:
                assert_valid_lineup(g, candidates, request)
                assert best.found and best.total_score >= g.total_score
                stats["greedy_worse"] += g.total_score < best.total_score
            else:
                stats["greedy_missed"] += best.found
    print(stats)
    # The random inputs must actually exercise the interesting cases, or this test proves little.
    assert stats["oracle_found"] > 100 and stats["greedy_worse"] > 0 and stats["greedy_missed"] > 0
