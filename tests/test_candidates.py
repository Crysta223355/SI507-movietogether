"""Hard filters: unions across people, thresholds, and locks that cannot bypass a filter."""

from fractions import Fraction
from pathlib import Path

import pytest

from movietogether.candidates import LockConflictError, build_candidates
from movietogether.models import GroupProfile, Movie, ParticipantProfile, PlanRequest
from movietogether.repository import MovieRepository
from movietogether.scoring import PreferenceScorer

REAL_DB = Path(__file__).resolve().parents[1] / "data" / "movietogether.db"
SCORER = PreferenceScorer(Fraction(7, 2))


def mv(movie_id, genres, n):
    return Movie(movie_id, f"M{movie_id}", f"tt{movie_id:07d}", frozenset(genres), 100, 2000, n, 4 * n)


MOVIES = [mv(1, {"Comedy"}, 10), mv(2, {"Drama"}, 50), mv(3, {"Horror", "Comedy"}, 30), mv(4, {"Drama"}, 3)]
ALICE = ParticipantProfile("Alice", {"Comedy": 4}, excluded_genres={"Horror"})
BOB = ParticipantProfile("Bob", {}, seen_movie_ids={2})
GROUP = GroupProfile((ALICE, BOB))


def ids(result):
    return [c.movie_id for c in result.candidates]


def test_hand_example_and_counts_add_up():
    result = build_candidates(MOVIES, GROUP, PlanRequest(min_rating_count=5), SCORER)
    assert ids(result) == [1]
    assert result.removed == {"seen": 1, "excluded_genre": 1, "few_ratings": 1}
    assert len(result.candidates) + sum(result.removed.values()) == len(MOVIES)
    assert result.candidates[0].score == SCORER.score(MOVIES[0], GROUP)


def test_one_persons_exclusion_or_seen_movie_applies_to_the_whole_group():
    only_bob = GroupProfile((BOB,))
    assert 3 in ids(build_candidates(MOVIES, only_bob, PlanRequest(min_rating_count=0), SCORER))
    assert 2 not in ids(build_candidates(MOVIES, only_bob, PlanRequest(min_rating_count=0), SCORER))
    assert 3 not in ids(build_candidates(MOVIES, GROUP, PlanRequest(min_rating_count=0), SCORER))
    # Alice's exclusion must count when she is not listed first.
    bob_first = GroupProfile((BOB, ALICE))
    assert 3 not in ids(build_candidates(MOVIES, bob_first, PlanRequest(min_rating_count=0), SCORER))


def test_seen_filter_can_be_turned_off():
    result = build_candidates(MOVIES, GROUP, PlanRequest(min_rating_count=0), SCORER, exclude_seen=False)
    assert ids(result) == [1, 2, 4]


def test_weight_zero_lowers_the_score_but_does_not_remove():
    dislikes = GroupProfile((ParticipantProfile("Cy", {"Horror": 0, "Comedy": 0}),))
    result = build_candidates(MOVIES, dislikes, PlanRequest(min_rating_count=0), SCORER)
    assert ids(result) == [1, 2, 3, 4]


def test_rating_threshold_is_at_least_and_zero_keeps_unrated():
    unrated = mv(5, {"Drama"}, 0)
    group = GroupProfile((ParticipantProfile("Cy", {}),))
    assert ids(build_candidates(MOVIES + [unrated], group, PlanRequest(min_rating_count=10), SCORER)) == [1, 2, 3]
    assert 5 in ids(build_candidates(MOVIES + [unrated], group, PlanRequest(min_rating_count=0), SCORER))


@pytest.mark.parametrize("locked, reason", [(3, "excluded_genre"), (2, "seen"), (4, "few_ratings"),
                                            (99, "not an eligible movie")])
def test_a_lock_never_overrides_a_hard_filter(locked, reason):
    with pytest.raises(LockConflictError, match=reason):
        build_candidates(MOVIES, GROUP, PlanRequest(min_rating_count=5, locked_ids=(locked,)), SCORER)


def test_lock_on_a_kept_movie_is_fine():
    result = build_candidates(MOVIES, GROUP, PlanRequest(min_rating_count=5, locked_ids=(1,)), SCORER)
    assert ids(result) == [1]


@pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")
def test_real_database_default_request_has_3592_candidates():
    with MovieRepository(REAL_DB) as repo:
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
        movies = repo.eligible_movies()
    result = build_candidates(movies, GroupProfile((ParticipantProfile("Cy", {}),)), PlanRequest(), scorer)
    assert len(result.candidates) == 3_592
    assert result.removed == {"seen": 0, "excluded_genre": 0, "few_ratings": 9_054 - 3_592}


def test_a_movie_failing_several_filters_is_counted_once_at_the_first_rule():
    # Order: seen -> excluded_genre -> few_ratings. Movie 5 fails all three, movie 6 the last two.
    movies = [mv(5, {"Horror"}, 1), mv(6, {"Horror"}, 1), mv(7, {"Drama"}, 1)]
    g = GroupProfile((ALICE, ParticipantProfile("Bob", {}, seen_movie_ids={5})))
    result = build_candidates(movies, g, PlanRequest(min_rating_count=5), SCORER)
    assert result.removed == {"seen": 1, "excluded_genre": 1, "few_ratings": 1}
