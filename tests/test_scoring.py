"""PreferenceScorer: hand-computed values, exact rounding and score range."""

from fractions import Fraction
from pathlib import Path

import pytest

from movietogether.models import GroupProfile, Movie, ParticipantProfile
from movietogether.repository import MovieRepository
from movietogether.scoring import PreferenceScorer, to_int_score

REAL_DB = Path(__file__).resolve().parents[1] / "data" / "movietogether.db"
MU_3_5 = PreferenceScorer(Fraction(7, 2))


def movie(genres, n=10, sum_x2=80, movie_id=1):
    """Default: 10 ratings with mean 4.0 stars (sum of rating_x2 = 80)."""
    return Movie(movie_id, "Test (2000)", "tt0000001", frozenset(genres), 100, 2000, n, sum_x2)


def group(*weight_dicts, mode="mean"):
    return GroupProfile(tuple(ParticipantProfile(f"p{i}", w) for i, w in enumerate(weight_dicts)), mode)


def test_hand_example_mean_mode():
    # Alice Comedy 4, Bob Comedy 1, Romance unset (=2): U = 75 and 37.5, A = 56.25.
    # B = (10*4 + 20*3.5) / 30 = 11/3; Q = 100*(11/3 - 1/2)/4.5 = 3800/54 = 70.37...
    # S = 0.8*56.25 + 0.2*70.37... = 59.074... -> 5907
    b = MU_3_5.explain(movie({"Comedy", "Romance"}), group({"Comedy": 4}, {"Comedy": 1}))
    assert list(b.per_person) == [("p0", 75), ("p1", Fraction(75, 2))]
    assert b.preference == Fraction(225, 4)
    assert b.bayes_mean == Fraction(11, 3)
    assert b.quality == Fraction(3800, 54)
    assert b.score_int == 5907
    assert b.score_display == 59.07


def test_hand_example_min_mode():
    g = group({"Comedy": 4}, {"Comedy": 1}, mode="min")
    assert MU_3_5.score(movie({"Comedy", "Romance"}), g) == 4407


def test_same_names_are_still_counted_as_two_people():
    same = GroupProfile((ParticipantProfile("Alice", {"Comedy": 4}),
                         ParticipantProfile("Alice", {"Comedy": 0})))
    assert MU_3_5.explain(movie({"Comedy"}), same).preference == 50


def test_movie_without_ratings_gets_the_prior_mean():
    b = MU_3_5.explain(movie({"Drama"}, n=0, sum_x2=0), group({}))
    assert b.bayes_mean == Fraction(7, 2)


def test_few_ratings_are_pulled_toward_the_prior_more_than_many():
    one_five_star = MU_3_5.explain(movie({"Drama"}, n=1, sum_x2=10), group({}))
    many_five_star = MU_3_5.explain(movie({"Drama"}, n=200, sum_x2=2000), group({}))
    assert Fraction(7, 2) < one_five_star.bayes_mean < many_five_star.bayes_mean < 5


def test_score_reaches_both_ends_of_0_to_10000():
    top = PreferenceScorer(Fraction(5))
    bottom = PreferenceScorer(Fraction(1, 2))
    assert top.score(movie({"Comedy"}, n=3, sum_x2=30), group({"Comedy": 4})) == 10_000
    assert bottom.score(movie({"Comedy"}, n=3, sum_x2=3), group({"Comedy": 0})) == 0


def test_halves_round_up_not_to_even():
    assert to_int_score(Fraction(9, 200)) == 5      # 4.5 -> 5 (round() would give 4)
    assert to_int_score(Fraction(11, 200)) == 6     # 5.5 -> 6
    assert to_int_score(Fraction(449, 10000)) == 4  # 4.49 -> 4


def test_prior_from_rating_totals_and_bad_priors():
    assert PreferenceScorer.from_rating_totals(4, 28).prior_mean == Fraction(7, 2)
    for bad in (Fraction(0), Fraction(11, 2)):
        with pytest.raises(ValueError):
            PreferenceScorer(bad)
    with pytest.raises(ValueError):
        PreferenceScorer.from_rating_totals(0, 0)


@pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")
def test_real_database_scores_are_integers_in_range():
    with MovieRepository(REAL_DB) as repo:
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
        movies = repo.eligible_movies()
    g = group({"Comedy": 4, "Horror": 0}, {})
    scores = [scorer.score(m, g) for m in movies]
    assert len(scores) == 9_054
    assert all(type(s) is int and 0 <= s <= 10_000 for s in scores)


def test_mean_of_three_people_is_the_mean_not_the_median():
    # U = 100, 0, 0: mean 100/3, median 0. With two people the two are always equal.
    b = MU_3_5.explain(movie({"Comedy"}), group({"Comedy": 4}, {"Comedy": 0}, {"Comedy": 0}))
    assert b.preference == Fraction(100, 3)


def test_score_rounds_an_exact_half_up():
    # 0 ratings, so B = mu. mu = 22009/8000 gives Q = 2001/40 exactly; one person with the
    # default weight 2 gives A = 50. 100 * (0.8 * 50 + 0.2 * 2001/40) = 4000 + 1000.5 = 5000.5,
    # which must become 5001 (halves up), not 5000 (Python's round() rounds halves to even).
    scorer = PreferenceScorer(Fraction(22009, 8000))
    b = scorer.explain(movie({"Drama"}, n=0, sum_x2=0), group({}))
    assert (b.preference, b.quality) == (50, Fraction(2001, 40))
    assert b.score_int == 5001
