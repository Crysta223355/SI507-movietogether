"""`python -m movietogether demo-plan`: the whole pipeline on the real database, as text.

repository -> hard filters -> scores -> DP, with both greedy baselines printed next
to the DP so the difference is visible, then the timeline and where each score
came from. Input errors (bad weights, unknown genres, lock conflicts) raise
ValueError so the command line can print them instead of a traceback.
"""

from __future__ import annotations

from pathlib import Path

from movietogether.baselines import greedy_by_density, greedy_by_score
from movietogether.candidates import build_candidates
from movietogether.models import GroupProfile, ParticipantProfile, PlanRequest, PlanResult
from movietogether.planner import dp_plan
from movietogether.repository import MovieRepository
from movietogether.scoring import PreferenceScorer


def parse_person(spec: str) -> ParticipantProfile:
    """'Alice:Comedy=4,Horror=0,!War' -> weights {Comedy: 4, Horror: 0}, War hard-excluded."""
    name, _, body = spec.partition(":")
    if not name.strip():
        raise ValueError(f"person needs a name before ':' in {spec!r}")
    weights: dict[str, int] = {}
    excluded: set[str] = set()
    for item in filter(None, (part.strip() for part in body.split(","))):
        if item.startswith("!"):
            excluded.add(item[1:].strip())
            continue
        genre, eq, value = item.partition("=")
        if not eq or not value.strip().lstrip("-").isdigit():
            raise ValueError(f"expected Genre=0..4 or !Genre, got {item!r}")
        weights[genre.strip()] = int(value)
    return ParticipantProfile(name.strip(), weights, frozenset(excluded))


def _clock(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d}"


def _summary(result: PlanResult) -> str:
    if not result.found:
        return "no lineup found"
    return f"{result.total_score:>6,} points  {result.total_minutes:>3} min  movies {list(result.movie_ids)}"


def run_demo(db_path: Path, group: GroupProfile, request: PlanRequest) -> str:
    """Plan one night and return the report text."""
    with MovieRepository(db_path) as repo:
        movies = repo.eligible_movies()
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
    known = set().union(*(m.genres for m in movies))
    for person in group.participants:
        unknown = (set(person.weights) | person.excluded_genres) - known
        if unknown:
            raise ValueError(f"{person.name}: unknown genre(s) {sorted(unknown)}; known: {sorted(known)}")
    pool = build_candidates(movies, group, request, scorer)
    removed = ", ".join(f"{k} {v:,}" for k, v in pool.removed.items())
    lines = [f"Candidates: {len(pool.candidates):,} of {len(movies):,} eligible (removed: {removed})",
             f"Request: k={request.k}, budget {request.budget_minutes} min, break {request.break_minutes} min, "
             f"locked {list(request.locked_ids)}, mode {group.mode}", ""]
    best = dp_plan(pool.candidates, request)
    for label, result in (("DP (exact)", best),
                          ("Greedy by score", greedy_by_score(pool.candidates, request)),
                          ("Greedy by score/min", greedy_by_density(pool.candidates, request))):
        lines.append(f"  {label:<20}{_summary(result)}")
    lines.append("  (points = sum of S_int, each 0-10,000; the timeline shows each movie's S_int / 100)")
    if not best.found:
        lines += ["", "No set of exactly k candidates fits the time budget."]
        return "\n".join(lines)
    lines += ["", "Timeline:"]
    for start, end, m in best.timeline():
        text = "break" if m is None else f"{m.movie.title} ({m.runtime} min, score {m.score / 100:.2f})"
        lines.append(f"  {_clock(start)}-{_clock(end)}  {text}")
    lines += ["", "Why these scores (S = 0.8 x preference + 0.2 x quality):"]
    for m in best.movies:
        b = scorer.explain(m.movie, group)
        people = ", ".join(f"{name} {float(u):.1f}" for name, u in b.per_person)
        lines.append(f"  {m.movie.title}: genres {'|'.join(sorted(m.movie.genres))}; per person {people}; "
                     f"{group.mode} {float(b.preference):.1f}; {m.movie.rating_count} ratings -> "
                     f"adjusted mean {float(b.bayes_mean):.2f}, quality {float(b.quality):.1f}; S {b.score_display:.2f}")
    return "\n".join(lines)
