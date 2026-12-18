"""Request-side domain objects: profiles, group rules and request validation."""

import pytest

from movietogether.models import GroupProfile, ParticipantProfile, PlanRequest


def test_unset_genre_defaults_to_two():
    alice = ParticipantProfile("Alice", {"Comedy": 4, "Horror": 0})
    assert alice.preference_for("Comedy") == 4
    assert alice.preference_for("Horror") == 0
    assert alice.preference_for("Drama") == 2


@pytest.mark.parametrize("bad", [-1, 5, 2.5, "3", True, None])
def test_preference_outside_0_to_4_integers_is_rejected(bad):
    with pytest.raises(ValueError):
        ParticipantProfile("Alice", {"Comedy": bad})


def test_profile_is_not_changed_by_editing_the_callers_dict():
    weights = {"Comedy": 4}
    alice = ParticipantProfile("Alice", weights)
    weights["Comedy"] = 0
    assert alice.preference_for("Comedy") == 4


@pytest.mark.parametrize("size", [0, 5])
def test_group_size_outside_1_to_4_is_rejected(size):
    people = [ParticipantProfile(f"p{i}", {}) for i in range(size)]
    with pytest.raises(ValueError):
        GroupProfile(tuple(people))


def test_unknown_aggregation_mode_is_rejected():
    with pytest.raises(ValueError):
        GroupProfile((ParticipantProfile("Alice", {}),), mode="median")


def test_group_exclusions_and_seen_movies_are_unions():
    alice = ParticipantProfile("Alice", {}, excluded_genres={"Horror"}, seen_movie_ids={1, 2})
    bob = ParticipantProfile("Bob", {}, excluded_genres={"War"}, seen_movie_ids={2, 3})
    group = GroupProfile((alice, bob))
    assert group.excluded_genres() == {"Horror", "War"}
    assert group.seen_movie_ids() == {1, 2, 3}


@pytest.mark.parametrize("field, value", [
    ("k", 0), ("k", 4), ("budget_minutes", 29), ("budget_minutes", 481),
    ("break_minutes", -1), ("break_minutes", 31), ("min_rating_count", -1), ("k", 2.0)])
def test_request_values_outside_the_contract_are_rejected(field, value):
    with pytest.raises(ValueError):
        PlanRequest(**{field: value})


@pytest.mark.parametrize("field, value", [
    ("k", 1), ("k", 3), ("budget_minutes", 30), ("budget_minutes", 480),
    ("break_minutes", 0), ("break_minutes", 30), ("min_rating_count", 0)])
def test_request_boundary_values_are_accepted(field, value):
    PlanRequest(**{field: value})


def test_locked_ids_must_be_unique_and_at_most_k():
    with pytest.raises(ValueError):
        PlanRequest(k=2, locked_ids=(7, 7))
    with pytest.raises(ValueError):
        PlanRequest(k=1, locked_ids=(7, 8))
    assert PlanRequest(k=2, locked_ids=[7, 8]).locked_ids == (7, 8)


def test_break_budget_uses_the_full_k():
    # 3 movies -> 2 breaks of 15 min -> 240 - 30 = 210 minutes for the movies,
    # even when 2 of the 3 movies are already locked.
    assert PlanRequest(k=3, budget_minutes=240, break_minutes=15).movie_minutes_budget() == 210
    assert PlanRequest(k=3, budget_minutes=240, break_minutes=15,
                       locked_ids=(1, 2)).movie_minutes_budget() == 210
    assert PlanRequest(k=1, budget_minutes=100, break_minutes=30).movie_minutes_budget() == 100


def test_default_request_matches_spec():
    r = PlanRequest()
    assert (r.k, r.budget_minutes, r.break_minutes, r.locked_ids, r.min_rating_count) == (2, 240, 15, (), 5)
