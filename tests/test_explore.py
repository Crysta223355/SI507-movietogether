"""explore.py: the logic behind the Streamlit page, tested without a browser."""

import random
from fractions import Fraction
from pathlib import Path

import pytest
from helpers import random_instance, sm
from oracle import exhaustive_plan

from movietogether.explore import min_minutes_needed, plan_night, rank_movies, rating_summary
from movietogether.models import GroupProfile, Movie, ParticipantProfile, PlanRequest
from movietogether.planner import dp_plan
from movietogether.repository import MovieRepository
from movietogether.scoring import PreferenceScorer

REAL_DB = Path(__file__).resolve().parents[1] / "data" / "movietogether.db"
SCORER = PreferenceScorer(Fraction(7, 2))


def movie(movie_id, genres, runtime, n=0, sum_x2=0):
    return Movie(movie_id, f"M{movie_id}", f"tt{movie_id:07d}", frozenset(genres), runtime, 2000, n, sum_x2)


def group(*people, mode="mean"):
    return GroupProfile(tuple(people), mode)


def test_rating_summary_hand_example():
    s = rating_summary(movie(1, {"Comedy"}, 90, n=10, sum_x2=80), SCORER)   # 10 ratings, mean 4.0
    assert s.raw_mean == 4
    assert s.adjusted_mean == Fraction(11, 3)            # (40 + 20 * 3.5) / 30
    assert s.quality == Fraction(1900, 27)               # 70.37
    empty = rating_summary(movie(2, {"Comedy"}, 90), SCORER)
    assert empty.raw_mean is None and empty.adjusted_mean == Fraction(7, 2)


def test_ranking_order_and_ties():
    movies = [movie(1, {"Comedy"}, 100), movie(2, {"Comedy"}, 90), movie(3, {"Comedy"}, 90),
              movie(4, {"Horror"}, 80)]
    g = group(ParticipantProfile("A", {"Comedy": 4, "Horror": 1}))
    ranking = rank_movies(movies, g, SCORER, min_rating_count=0)
    # 1, 2, 3 tie on score: shorter first (2, 3 before 1), then smaller ID (2 before 3).
    assert [m.movie_id for m, _ in ranking.rows] == [2, 3, 1, 4]


def test_ranking_uses_the_planner_filters():
    movies = [movie(1, {"Comedy"}, 90, n=5, sum_x2=40), movie(2, {"Comedy", "Horror"}, 90, n=5, sum_x2=40),
              movie(3, {"War"}, 90, n=5, sum_x2=40), movie(4, {"Drama"}, 90)]
    g = group(ParticipantProfile("A", {"War": 0}),
              ParticipantProfile("B", {}, frozenset({"Horror"}), frozenset({1})))
    ranking = rank_movies(movies, g, SCORER, min_rating_count=1)
    assert [m.movie_id for m, _ in ranking.rows] == [3]          # weight 0 lowers, never removes
    assert ranking.removed == {"seen": 1, "excluded_genre": 1, "few_ratings": 1}
    assert ranking.candidate_count == 1


def test_ranking_scores_come_from_the_scorer_and_top_n_cuts():
    movies = [movie(i, {"Comedy"} if i % 2 else {"Drama"}, 80 + i, n=i, sum_x2=7 * i) for i in range(1, 11)]
    g = group(ParticipantProfile("A", {"Comedy": 4}), ParticipantProfile("B", {"Drama": 3}), mode="min")
    ranking = rank_movies(movies, g, SCORER, min_rating_count=0, top_n=3)
    assert len(ranking.rows) == 3 and ranking.candidate_count == 10
    for scored, breakdown in ranking.rows:
        assert scored.score == breakdown.score_int == SCORER.score(scored.movie, g)
    with pytest.raises(ValueError):
        rank_movies(movies, g, SCORER, top_n=0)


def test_min_minutes_hand_example():
    cands = [sm(1, 90, 1), sm(2, 100, 1), sm(3, 120, 1)]
    assert min_minutes_needed(cands, PlanRequest(k=2, break_minutes=15)) == 205          # 90 + 100 + 15
    assert min_minutes_needed(cands, PlanRequest(k=2, break_minutes=15, locked_ids=(3,))) == 225
    assert min_minutes_needed(cands[:2], PlanRequest(k=3)) is None
    with pytest.raises(ValueError):
        min_minutes_needed(cands, PlanRequest(k=2, locked_ids=(9,)))


def test_dp_finds_a_lineup_exactly_when_min_minutes_fits():
    rng = random.Random(1219)
    outcomes = set()
    for _ in range(2000):
        cands, req = random_instance(rng)
        need = min_minutes_needed(cands, req)
        fits = need is not None and need <= req.budget_minutes
        assert dp_plan(cands, req).found == fits, (cands, req, need)
        outcomes.add(fits)
    assert outcomes == {True, False}


def test_plan_night_break_boundary_204_vs_205():
    movies = [movie(1, {"Comedy"}, 90), movie(2, {"Comedy"}, 100), movie(3, {"Comedy"}, 120)]
    g = group(ParticipantProfile("A", {}))
    short = plan_night(movies, g, PlanRequest(k=2, budget_minutes=204, break_minutes=15, min_rating_count=0), SCORER)
    assert not short.dp.found and short.min_minutes == 205 and short.explanations == ()
    ok = plan_night(movies, g, PlanRequest(k=2, budget_minutes=205, break_minutes=15, min_rating_count=0), SCORER)
    assert ok.dp.movie_ids == (1, 2) and ok.dp.total_minutes == 205


@pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")
def test_plan_night_on_real_data_matches_demo_plan():
    with MovieRepository(REAL_DB) as repo:
        movies = repo.eligible_movies()
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
    g = group(ParticipantProfile("Alice", {"Comedy": 4, "Horror": 0}), ParticipantProfile("Bob", {}))
    plan = plan_night(movies, g, PlanRequest(k=3, budget_minutes=240, break_minutes=15), scorer)
    assert len(plan.pool.candidates) == 3592
    assert plan.dp.movie_ids == (671, 1256, 3310) and plan.dp.total_score == 18790
    assert not plan.greedy_score.found and not plan.greedy_density.found
    assert [b.score_int for b in plan.explanations] == [m.score for m in plan.dp.movies]


def test_plan_night_keeps_each_greedy_under_its_own_name():
    # Counterexample A built from real Movie objects: Comedy (weight 4) scores 9,333, Drama (3)
    # 7,333, Horror (0) 1,333. k=2, T=200: greedy by score takes 1 (150 min) then only 4 fits;
    # greedy by score per minute takes 2 + 3. The two results must not be swapped.
    alice = ParticipantProfile("Alice", {"Comedy": 4, "Drama": 3, "Horror": 0})
    movies = [movie(1, {"Comedy"}, 150), movie(2, {"Drama"}, 100), movie(3, {"Drama"}, 100),
              movie(4, {"Horror"}, 50)]
    plan = plan_night(movies, group(alice), PlanRequest(k=2, budget_minutes=200, break_minutes=0,
                                                         min_rating_count=0), SCORER)
    assert plan.greedy_score.movie_ids == (1, 4)
    assert plan.greedy_density.movie_ids == (2, 3)
    assert plan.dp.movie_ids == (2, 3) and plan.dp.total_score > plan.greedy_score.total_score


@pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")
def test_dp_plans_over_all_9054_movies_without_a_cap():
    # min ratings 0 keeps all 9,054 eligible movies. With k=3, T=150, b=0 a lineup can only
    # use movies of at most T - 2 * (shortest runtime) minutes, so brute force over those few
    # is the exact answer. The best lineup holds movies ranked about 70th, 2,600th and 5,200th
    # by score, so a DP that silently kept only the top 1,000 or 2,000 movies would miss it.
    with MovieRepository(REAL_DB) as repo:
        movies = repo.eligible_movies()
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
    g = group(ParticipantProfile("Alice", {"Comedy": 4, "Horror": 0}), ParticipantProfile("Bob", {}))
    request = PlanRequest(k=3, budget_minutes=150, break_minutes=0, min_rating_count=0)
    plan = plan_night(movies, g, request, scorer)
    assert len(plan.pool.candidates) == 9054
    shortest = min(m.runtime for m in plan.pool.candidates)
    usable = [m for m in plan.pool.candidates if m.runtime <= 150 - 2 * shortest]
    assert plan.dp.movie_ids == exhaustive_plan(usable, request).movie_ids == (25750, 47736, 107999)
    assert (plan.dp.total_score, plan.dp.total_minutes) == (18691, 150)
