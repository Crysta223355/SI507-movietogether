"""DP planner: hand table, no reuse, same answer as the exhaustive oracle."""

import dataclasses
import random

import pytest
from helpers import CASE_A, CASE_B, CASE_BLOCKED, assert_valid_lineup, random_instance, sm
from oracle import exhaustive_plan

from movietogether.models import PlanRequest
from movietogether.planner import best_ids, dp_plan


def test_hand_table():
    # The 3-movie table from the walkthrough, 1 unit = 30 minutes: k=2, budget 5 units.
    candidates = [sm(1, 60, 3), sm(2, 90, 4), sm(3, 60, 4)]
    result = dp_plan(candidates, PlanRequest(k=2, budget_minutes=150, break_minutes=0))
    assert (result.movie_ids, result.total_score) == ((2, 3), 8)


def test_a_movie_is_never_used_twice():
    # Movie 1 twice would be 120 min / 200 points; the only real pair is 160 min > 120.
    assert not dp_plan([sm(1, 60, 100), sm(2, 100, 1)], PlanRequest(k=2, budget_minutes=120)).found
    assert best_ids([sm(1, 2, 5)], 2, 10) is None      # one movie cannot fill k = 2


@pytest.mark.parametrize("case", [CASE_A, CASE_B, CASE_BLOCKED])
def test_hand_cases_match_the_oracle(case):
    candidates, request = case
    result = dp_plan(candidates, request)
    assert (result.movie_ids, result.total_score) == ((2, 3), exhaustive_plan(candidates, request).total_score)


def test_breaks_use_the_full_k_and_runtime_equal_to_budget_fits():
    two_long = [sm(1, 120, 50), sm(2, 120, 50)]
    assert not dp_plan(two_long, PlanRequest(k=2, budget_minutes=240, break_minutes=15)).found
    assert dp_plan(two_long, PlanRequest(k=2, budget_minutes=255, break_minutes=15)).total_minutes == 255


def test_ties_prefer_fewer_minutes_then_smaller_ids():
    candidates = [sm(1, 100, 50), sm(2, 100, 50), sm(3, 90, 50), sm(4, 90, 50),
                  sm(5, 90, 50), sm(6, 90, 50)]
    assert dp_plan(candidates, PlanRequest(k=2, budget_minutes=240)).movie_ids == (3, 4)


def test_k_zero_and_negative_budget_edges():
    assert best_ids([sm(1, 60, 5)], 0, 100) == ()
    assert best_ids([sm(1, 60, 5)], 1, -1) is None


def test_dp_equals_oracle_on_random_inputs_without_locks():
    rng = random.Random(2026)
    found = 0
    for _ in range(1000):
        candidates, request = random_instance(rng)
        request = dataclasses.replace(request, locked_ids=())
        got, want = dp_plan(candidates, request), exhaustive_plan(candidates, request)
        assert got.movie_ids == want.movie_ids, (candidates, request)
        if got.found:
            found += 1
            assert_valid_lineup(got, candidates, request)
    assert found > 300


def test_locked_movie_breaks_use_the_full_k():
    # k=3, T=240, b=15, movie 1 locked (100 min): 240 - 2*15 - 100 = 110 minutes for 2 more.
    # Counting breaks for the 2 remaining movies only would allow 125 and pick 2+3 (255 min total).
    candidates = [sm(1, 100, 0), sm(2, 60, 50), sm(3, 65, 50), sm(4, 50, 10), sm(5, 55, 10)]
    result = dp_plan(candidates, PlanRequest(k=3, budget_minutes=240, break_minutes=15, locked_ids=(1,)))
    assert result.movie_ids == (1, 2, 4)
    assert result.total_minutes == 240


def test_all_movies_locked():
    candidates = [sm(1, 100, 5), sm(2, 90, 5), sm(3, 60, 99)]
    fits = PlanRequest(k=2, budget_minutes=200, break_minutes=10, locked_ids=(2, 1))
    assert dp_plan(candidates, fits).movie_ids == (1, 2)
    too_long = PlanRequest(k=2, budget_minutes=199, break_minutes=10, locked_ids=(1, 2))
    assert not dp_plan(candidates, too_long).found


def test_locked_movie_that_is_not_a_candidate_is_an_input_error():
    with pytest.raises(ValueError):
        dp_plan([sm(1, 90, 5), sm(2, 90, 5)], PlanRequest(k=2, locked_ids=(9,)))


def test_dp_equals_oracle_on_random_inputs_with_locks():
    rng = random.Random(4242)
    with_locks = found_with_locks = 0
    for _ in range(3000):
        candidates, request = random_instance(rng)
        got, want = dp_plan(candidates, request), exhaustive_plan(candidates, request)
        assert got.movie_ids == want.movie_ids, (candidates, request)
        if got.found:
            assert_valid_lineup(got, candidates, request)
        if request.locked_ids:
            with_locks += 1
            found_with_locks += got.found
    print({"with_locks": with_locks, "found_with_locks": found_with_locks})
    # Coverage guard, not a result: make sure many inputs really had locks (483 / 258 with seed 4242).
    assert with_locks > 300 and found_with_locks > 100


def test_locked_movie_is_not_picked_again():
    # Movie 1 is locked, short and high-scoring; if it stayed in the DP pool it would fill the
    # second slot too. The only other movie that fits is 3.
    candidates = [sm(1, 60, 100), sm(2, 200, 1), sm(3, 70, 5)]
    result = dp_plan(candidates, PlanRequest(k=2, budget_minutes=200, break_minutes=0, locked_ids=(1,)))
    assert result.movie_ids == (1, 3)


def test_tie_uses_the_sorted_id_tuple_not_the_id_sum():
    # (1, 6) and (2, 3) both score 50 in exactly 150 minutes. The SPEC rule is the smaller
    # sorted ID tuple, compared element by element: (1, 6) < (2, 3). A rule that compared
    # sum(ids) first would pick (2, 3) (5 < 7). Found by the Stage C self-audit.
    candidates = [sm(1, 100, 40), sm(2, 75, 20), sm(3, 75, 30), sm(6, 50, 10)]
    request = PlanRequest(k=2, budget_minutes=150, break_minutes=0)
    assert exhaustive_plan(candidates, request).movie_ids == (1, 6)
    assert dp_plan(candidates, request).movie_ids == (1, 6)
