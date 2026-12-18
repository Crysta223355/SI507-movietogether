"""MovieTogether in the browser: `streamlit run app.py` (after `python -m movietogether build`).

Three ways to explore the data:
1. Search: find a movie by title, see its details and how its rating is adjusted.
2. Group ranking: the group's top movies with every person's score.
3. Plan our night: exactly k movies within the time budget, chosen by the DP
   (the algorithm in SPEC.md), next to the two greedy baselines.

The page only collects input and shows results; the logic is in movietogether.explore.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from movietogether.candidates import LockConflictError
from movietogether.explore import plan_night, rank_movies, rating_summary
from movietogether.models import GroupProfile, ParticipantProfile, PlanRequest
from movietogether.repository import MovieRepository
from movietogether.scoring import PreferenceScorer

DB_PATH = Path(os.environ.get("MOVIETOGETHER_DB", Path(__file__).parent / "data" / "movietogether.db"))
# Same group as the demo-plan example, so the page can be checked against the command line.
DEFAULT_WEIGHTS = {0: {"Comedy": 4, "Horror": 0}}
LEVELS = (("Love (4)", 4), ("Like (3)", 3), ("Dislike (1)", 1), ("Avoid (0, still shown)", 0))


@st.cache_resource
def load_catalog(path: str, mtime: float):
    """Eligible movies and the scorer, loaded once per database version (mtime is in the cache key)."""
    with MovieRepository(Path(path)) as repo:
        return repo.eligible_movies(), PreferenceScorer.from_rating_totals(*repo.rating_totals())


def group_from_sidebar(genres: list[str]) -> GroupProfile | None:
    """1-4 people; each genre goes in at most one list, unlisted genres count as 2 ("neutral")."""
    st.sidebar.header("Who is watching?")
    count = st.sidebar.number_input("People", min_value=1, max_value=4, value=2, key="people")
    mode = st.sidebar.radio("Combine people by", ["mean", "min"], key="mode",
                            help="mean: average of everyone's match. min: the least happy person's match.")
    people = []
    for i in range(int(count)):
        name = f"Person {'ABCD'[i]}"
        defaults = DEFAULT_WEIGHTS.get(i, {})
        with st.sidebar.expander(name, expanded=i == 0):
            weights: dict[str, int] = {}
            for label, value in LEVELS:
                picked = st.multiselect(label, genres, key=f"w{value}_{i}",
                                        default=[g for g, w in defaults.items() if w == value])
                for g in picked:
                    if g in weights:
                        st.error(f"{name}: {g} is in two lists.")
                        return None
                    weights[g] = value
            never = st.multiselect("Never show (hard exclude)", genres, key=f"never_{i}")
        # Seen movies are a group-wide union, so storing them on the first person is enough.
        seen = frozenset(st.session_state.seen) if i == 0 else frozenset()
        people.append(ParticipantProfile(name, weights, frozenset(never), seen))
    return GroupProfile(tuple(people), mode)


def search_tab(scorer: PreferenceScorer) -> None:
    text = st.text_input("Title contains", value="toy story", key="search")
    with MovieRepository(DB_PATH) as repo:
        hits = repo.search(text, limit=25) if text.strip() else []
    if not hits:
        st.info("No eligible movie matches. Only movies that passed the data-quality rules are listed.")
        return
    st.dataframe(pd.DataFrame([{"ID": m.movie_id, "Title": m.title, "Year": m.release_year,
                                "Minutes": m.runtime_minutes, "Genres": " | ".join(sorted(m.genres)),
                                "Ratings": m.rating_count} for m in hits]), hide_index=True)
    movie = st.selectbox("Details for", hits, format_func=lambda m: f"{m.title} (#{m.movie_id})", key="detail")
    s = rating_summary(movie, scorer)
    cols = st.columns(4)
    cols[0].metric("Runtime (IMDb)", f"{movie.runtime_minutes} min")
    cols[1].metric("Ratings (MovieLens)", f"{s.count:,}")
    cols[2].metric("Raw mean", "none" if s.raw_mean is None else f"{float(s.raw_mean):.2f}")
    cols[3].metric("Adjusted mean", f"{float(s.adjusted_mean):.2f}")
    st.caption(f"The adjusted mean adds {scorer.prior_strength} imaginary ratings at the mean of all MovieLens ratings "
               f"{float(scorer.prior_mean):.2f}, so a movie with 1-2 ratings cannot jump to the top. "
               f"Quality score {float(s.quality):.1f}/100. IMDb: https://www.imdb.com/title/{movie.imdb_id}/")
    left, right = st.columns(2)
    if left.button("Mark as seen by the group", key="seen_btn"):
        st.session_state.seen.add(movie.movie_id)
        st.rerun()
    if right.button("Lock for tonight's plan", key="lock_btn") and movie.movie_id not in st.session_state.locks:
        st.session_state.locks.append(movie.movie_id)
        st.rerun()


def ranking_tab(movies, scorer: PreferenceScorer, group: GroupProfile) -> None:
    c1, c2 = st.columns(2)
    min_ratings = c1.slider("Minimum number of ratings", 0, 50, 5, key="rank_min")
    top_n = c2.slider("Show top", 5, 50, 10, key="rank_top")
    ranking = rank_movies(movies, group, scorer, min_ratings, top_n)
    removed = ", ".join(f"{k} {v:,}" for k, v in ranking.removed.items())
    st.caption(f"{ranking.candidate_count:,} of {len(movies):,} eligible movies pass the hard filters "
               f"(removed: {removed}). Ties: shorter runtime first, then smaller ID. "
               "Score = S_int / 100 (0-100); 'Avoid' only lowers a score, 'Never show' removes the movie.")
    st.dataframe(pd.DataFrame([{"ID": m.movie_id, "Title": m.movie.title, "Score": b.score_display,
                                **{name: round(float(u), 1) for name, u in b.per_person},
                                f"Group ({b.mode})": round(float(b.preference), 1),
                                "Quality": round(float(b.quality), 1), "Minutes": m.runtime}
                               for m, b in ranking.rows]), hide_index=True)


def clock(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d}"


def plan_tab(movies, scorer: PreferenceScorer, group: GroupProfile) -> None:
    c1, c2, c3, c4 = st.columns(4)
    k = c1.selectbox("Movies (exactly)", [1, 2, 3], index=2, key="k")
    budget = c2.slider("Total minutes, breaks included", 30, 480, 240, step=5, key="budget")
    brk = c3.slider("Break between movies", 0, 30, 15, step=5, key="break")
    min_ratings = int(c4.number_input("Min. ratings", 0, 1000, 5, key="plan_min"))
    by_id = {m.movie_id: m for m in movies}
    locks = tuple(st.session_state.locks)
    if locks:
        st.write("Locked: " + ", ".join(f"{by_id[i].title} (#{i})" for i in locks))
        if st.button("Clear locks", key="clear_locks"):
            st.session_state.locks.clear()
            st.rerun()
    inputs = (group, k, budget, brk, min_ratings, locks)
    if st.button("Plan our night", type="primary", key="plan"):
        try:
            request = PlanRequest(k=k, budget_minutes=budget, break_minutes=brk,
                                  locked_ids=locks, min_rating_count=min_ratings)
            st.session_state.last_plan = (inputs, plan_night(movies, group, request, scorer))
        except ValueError as err:          # bad request or LockConflictError
            st.session_state.last_plan = (inputs, str(err))
    saved = st.session_state.get("last_plan")   # not "plan": that key belongs to the button
    if saved is None:
        return
    if saved[0] != inputs:                 # never show a plan computed for other inputs
        st.info("Inputs changed since the last plan. Press **Plan our night** again.")
        return
    if isinstance(saved[1], str):
        st.error(saved[1])
        return
    show_plan(saved[1], budget)


def show_plan(plan, budget: int) -> None:
    dp = plan.dp
    st.caption(f"{len(plan.pool.candidates):,} candidates after the hard filters.")
    if not dp.found:
        if plan.min_minutes is None:
            st.error(f"No lineup: only {len(plan.pool.candidates)} candidates are left, fewer than the number "
                     "of movies asked for. Lower the minimum ratings or remove an exclusion.")
        else:
            st.error(f"No lineup exists: the shortest possible lineup needs {plan.min_minutes} min (movies + "
                     f"breaks), {plan.min_minutes - budget} more than the {budget} available. Add time, choose "
                     "fewer movies or shorter breaks, or unlock a long movie.")
        return
    c = st.columns(3)
    c[0].metric("Total score (sum of S_int)", f"{dp.total_score:,}")
    c[1].metric("Minutes used", f"{dp.total_minutes} of {budget}")
    c[2].metric("Minutes left", budget - dp.total_minutes)
    st.subheader("Timeline")
    st.table(pd.DataFrame([{"Time": f"{clock(s)}-{clock(e)}",
                            "What": "break" if m is None else f"{m.movie.title} ({m.runtime} min)"}
                           for s, e, m in dp.timeline()]))
    st.subheader("Why these movies (score = 0.8 x group match + 0.2 x quality)")
    st.caption("Each movie's Score is S_int / 100. The total score above is the sum of S_int "
               f"({' + '.join(f'{m.score / 100:.2f}' for m in dp.movies)} = {dp.total_score / 100:.2f}, x 100).")
    st.dataframe(pd.DataFrame([{"Title": m.movie.title, "Genres": " | ".join(sorted(m.movie.genres)),
                                **{name: round(float(u), 1) for name, u in b.per_person},
                                f"Group ({b.mode})": round(float(b.preference), 1),
                                "Ratings": m.movie.rating_count, "Adjusted mean": round(float(b.bayes_mean), 2),
                                "Quality": round(float(b.quality), 1), "Score": b.score_display}
                               for m, b in zip(dp.movies, plan.explanations)]), hide_index=True)
    st.subheader("Exact DP vs greedy baselines")
    st.dataframe(pd.DataFrame([{"Method": label, "Status": "found" if r.found else "greedy_failed_to_construct",
                                "Total score": r.total_score if r.found else None,
                                "Minutes": r.total_minutes if r.found else None,
                                "Movie IDs": ", ".join(map(str, r.movie_ids))}
                               for label, r in (("DP (exact)", dp), ("Greedy by score", plan.greedy_score),
                                                ("Greedy by score per minute", plan.greedy_density))]),
                 hide_index=True)
    st.caption("'greedy_failed_to_construct' means the greedy boxed itself in, not that no lineup exists: "
               "the DP found one above.")


def main() -> None:
    st.set_page_config(page_title="MovieTogether", layout="wide")
    st.title("MovieTogether: plan a movie night for your group")
    if not DB_PATH.exists():
        st.error(f"No database at {DB_PATH}. Run `python -m movietogether fetch --dataset movielens`, "
                 "`python -m movietogether fetch --dataset imdb-basics` and `python -m movietogether build` "
                 "first (see README.md).")
        st.stop()
    st.session_state.setdefault("seen", set())
    st.session_state.setdefault("locks", [])
    movies, scorer = load_catalog(str(DB_PATH), DB_PATH.stat().st_mtime)
    st.caption(f"{len(movies):,} movies from the MovieLens small snapshot (ratings 1996-2018) with IMDb "
               "runtimes. Not a complete or current movie catalog.")
    group = group_from_sidebar(sorted(set().union(*(m.genres for m in movies))))
    if st.session_state.seen:
        st.sidebar.caption(f"Seen by the group (never planned): {sorted(st.session_state.seen)}")
        if st.sidebar.button("Clear seen", key="clear_seen"):
            st.session_state.seen.clear()
            st.rerun()
    if group is None:
        st.stop()
    search, ranking, plan = st.tabs(["1. Search a movie", "2. Group ranking", "3. Plan our night"])
    with search:
        search_tab(scorer)
    with ranking:
        ranking_tab(movies, scorer, group)
    with plan:
        plan_tab(movies, scorer, group)


main()
