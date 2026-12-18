"""Explainable integer scores for the planner (Roadmap 7.3 and 7.4).

    U(p, m) = 25 * mean of person p's weights over the movie's genres     (0-100)
    A(m)    = mean or min of U(p, m) over the group                        (0-100)
    B(m)    = (n * r + c * mu) / (n + c)    rating mean pulled toward mu   (0.5-5)
    Q(m)    = 100 * (B(m) - 0.5) / 4.5                                     (0-100)
    S_int   = floor(100 * (0.8 * A + 0.2 * Q) + 0.5)                      (0-10,000)

Everything is exact (Fraction) until the single rounding step at the end, so the
same input always gives the same integer and no float error can flip a tie.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from movietogether.models import GroupProfile, Movie

PREFERENCE_WEIGHT = Fraction(4, 5)
QUALITY_WEIGHT = Fraction(1, 5)
PRIOR_STRENGTH = 20  # c: how many "average" ratings every movie starts with


def to_int_score(s_raw: Fraction) -> int:
    """0-100 score -> 0-10,000 integer, halves rounded up (not Python's round-half-even)."""
    return math.floor(100 * s_raw + Fraction(1, 2))


@dataclass(frozen=True)
class ScoreBreakdown:
    """Every term behind one movie's score, so the UI can show where it came from."""
    movie_id: int
    per_person: tuple[tuple[str, Fraction], ...]   # (name, U(p, m)) in group order
    mode: str
    preference: Fraction              # A(m)
    bayes_mean: Fraction              # B(m), in stars
    quality: Fraction                 # Q(m)
    score_int: int                    # S_int

    @property
    def score_display(self) -> float:
        """What the app shows: S_int / 100."""
        return self.score_int / 100


class PreferenceScorer:
    """Scores movies for one group against a fixed rating prior mu."""

    def __init__(self, prior_mean: Fraction, prior_strength: int = PRIOR_STRENGTH):
        if not Fraction(1, 2) <= prior_mean <= 5:
            raise ValueError(f"prior mean must be 0.5-5 stars, got {prior_mean}")
        if prior_strength <= 0:
            raise ValueError("prior strength must be positive")
        self.prior_mean = Fraction(prior_mean)
        self.prior_strength = prior_strength

    @classmethod
    def from_rating_totals(cls, count: int, sum_x2: int) -> PreferenceScorer:
        """Build mu from MovieRepository.rating_totals(): mu = sum_x2 / (2 * count)."""
        if count <= 0:
            raise ValueError("need at least one rating to compute the prior mean")
        return cls(Fraction(sum_x2, 2 * count))

    def explain(self, movie: Movie, group: GroupProfile) -> ScoreBreakdown:
        """All terms of the score. score() is defined from this, so they always agree."""
        # A list of pairs, not a dict keyed by name: two people with the same name
        # must still count as two people in the mean and the min.
        per_person = tuple(
            (p.name, Fraction(25 * sum(p.preference_for(g) for g in movie.genres), len(movie.genres)))
            for p in group.participants)
        values = [u for _, u in per_person]
        a = sum(values, Fraction(0)) / len(values) if group.mode == "mean" else min(values)
        b, q = self.rating_terms(movie)
        s_int = to_int_score(PREFERENCE_WEIGHT * a + QUALITY_WEIGHT * q)
        return ScoreBreakdown(movie.movie_id, per_person, group.mode, a, b, q, s_int)

    def rating_terms(self, movie: Movie) -> tuple[Fraction, Fraction]:
        """(B, Q): the group-independent part of the score, also shown on the detail view."""
        # n * r = rating_sum_x2 / 2, kept exact. A movie with 0 ratings gets B = mu.
        n = movie.rating_count
        c = self.prior_strength
        b = (Fraction(movie.rating_sum_x2, 2) + c * self.prior_mean) / (n + c)
        return b, 100 * (b - Fraction(1, 2)) / Fraction(9, 2)

    def score(self, movie: Movie, group: GroupProfile) -> int:
        """S_int in 0-10,000, the only number the planner sees."""
        return self.explain(movie, group).score_int
