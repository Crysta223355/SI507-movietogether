"""Greedy baselines: they obey the contract, and they are provably not optimal."""

import pytest
from helpers import CASE_A, CASE_B, CASE_BLOCKED, sm

from movietogether.baselines import greedy_by_density, greedy_by_score
from movietogether.models import PlanRequest

BOTH = [greedy_by_score, greedy_by_density]


def test_counterexample_a_beats_score_greedy():
    candidates, request = CASE_A
    assert greedy_by_score(candidates, request).movie_ids == (1, 4)
    assert greedy_by_score(candidates, request).total_score == 110
    assert greedy_by_density(candidates, request).total_score == 160   # this one happens to win here


def test_counterexample_b_beats_density_greedy():
    candidates, request = CASE_B
    assert greedy_by_density(candidates, request).movie_ids == (1, 2)
    assert greedy_by_density(candidates, request).total_score == 130
    assert greedy_by_score(candidates, request).total_score == 200     # and this one wins here


@pytest.mark.parametrize("method", BOTH)
def test_greedy_can_miss_a_lineup_that_exists(method):
    candidates, request = CASE_BLOCKED
    result = method(candidates, request)
    assert not result.found and result.total_minutes == 0


@pytest.mark.parametrize("method", BOTH)
def test_breaks_count_against_the_budget(method):
    # Two 100-minute movies need 200 + 15 = 215 > 200 minutes; only 100 + 85 fits.
    candidates = [sm(1, 100, 90), sm(2, 100, 90), sm(3, 85, 10)]
    result = method(candidates, PlanRequest(k=2, budget_minutes=200, break_minutes=15))
    assert result.movie_ids == (1, 3)
    assert result.total_minutes == 200


@pytest.mark.parametrize("method", BOTH)
def test_locked_movie_is_kept_even_with_a_low_score(method):
    candidates = [sm(1, 100, 90), sm(2, 100, 90), sm(3, 90, 1)]
    result = method(candidates, PlanRequest(k=2, budget_minutes=200, break_minutes=0, locked_ids=(3,)))
    assert 3 in result.movie_ids and len(result.movie_ids) == 2


@pytest.mark.parametrize("method", BOTH)
def test_locked_movies_that_do_not_fit_give_no_lineup(method):
    candidates = [sm(1, 150, 90), sm(2, 100, 90), sm(3, 30, 1)]
    request = PlanRequest(k=2, budget_minutes=240, break_minutes=0, locked_ids=(1, 2))
    assert not method(candidates, request).found


@pytest.mark.parametrize("method", BOTH)
def test_bad_candidate_lists_are_input_errors(method):
    with pytest.raises(ValueError):
        method([sm(1, 90, 5), sm(1, 90, 5)], PlanRequest(k=1))
    with pytest.raises(ValueError):
        method([sm(1, 90, 5)], PlanRequest(k=1, locked_ids=(9,)))


def test_score_ties_go_to_the_shorter_movie_before_the_smaller_id():
    # Both score 50; ID 6 is shorter, so it wins even though ID 2 is smaller.
    candidates = [sm(2, 100, 50), sm(6, 90, 50)]
    assert greedy_by_score(candidates, PlanRequest(k=1, budget_minutes=120)).movie_ids == (6,)


def test_density_ties_go_to_the_shorter_movie_before_the_smaller_id():
    # All four are 0.5 points per minute; the 50-minute ones (4, 5) beat IDs 2 and 3,
    # and between them the smaller ID 4 wins.
    candidates = [sm(2, 100, 50), sm(3, 100, 50), sm(5, 50, 25), sm(4, 50, 25)]
    assert greedy_by_density(candidates, PlanRequest(k=1, budget_minutes=120)).movie_ids == (4,)
