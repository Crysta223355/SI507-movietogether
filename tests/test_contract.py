"""Planner contract tests from Roadmap 13.2 that apply to every planning method."""

import dataclasses
import random

import pytest
from helpers import assert_valid_lineup, random_instance, sm
from oracle import exhaustive_plan

from movietogether.baselines import greedy_by_density, greedy_by_score
from movietogether.models import PlanRequest
from movietogether.planner import dp_plan

ALL_METHODS = [dp_plan, exhaustive_plan, greedy_by_score, greedy_by_density]


@pytest.mark.parametrize("method", ALL_METHODS)
def test_break_boundary_214_vs_215(method):
    # Two 100-minute movies and one 15-minute break need exactly 215 minutes.
    two = [sm(1, 100, 50), sm(2, 100, 50)]
    assert not method(two, PlanRequest(k=2, budget_minutes=214, break_minutes=15)).found
    result = method(two, PlanRequest(k=2, budget_minutes=215, break_minutes=15))
    assert result.movie_ids == (1, 2) and result.total_minutes == 215


@pytest.mark.parametrize("method", ALL_METHODS)
def test_exactly_k_not_at_most_k(method):
    # Movie 1 alone fits and scores high, but k=2 and no pair fits: "no lineup", never (1,).
    candidates = [sm(1, 100, 1000), sm(2, 200, 1)]
    assert not method(candidates, PlanRequest(k=2, budget_minutes=250, break_minutes=0)).found


@pytest.mark.parametrize("method", ALL_METHODS)
def test_shuffling_the_input_does_not_change_the_result(method):
    rng = random.Random(11)
    for _ in range(300):
        candidates, request = random_instance(rng)
        expected = method(candidates, request)
        shuffled = candidates[:]
        rng.shuffle(shuffled)
        assert method(shuffled, request) == expected


def test_more_time_never_lowers_the_best_score():
    rng = random.Random(99)
    checked = 0
    for _ in range(1000):
        candidates, request = random_instance(rng)
        longer = dataclasses.replace(request, budget_minutes=min(480, request.budget_minutes + rng.randint(1, 120)))
        short_best, long_best = dp_plan(candidates, request), dp_plan(candidates, longer)
        if short_best.found:
            checked += 1
            assert long_best.found and long_best.total_score >= short_best.total_score
            assert_valid_lineup(long_best, candidates, longer)
    assert checked > 300   # coverage guard: enough inputs had a lineup to compare
