"""app.py driven headless with Streamlit's AppTest: the three interactions on the real database."""

from pathlib import Path

import pytest

testing = pytest.importorskip("streamlit.testing.v1")
ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "data" / "movietogether.db").exists(),
                                reason="run `python -m movietogether build` first")


@pytest.fixture
def app():
    at = testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def test_search_lists_matches_and_details(app):
    hits = app.dataframe[0].value
    assert list(hits["ID"]) == [1, 3114, 78499]                     # "toy story", ordered by title
    assert app.metric[1].value == "215"                              # Toy Story's MovieLens ratings
    app.text_input(key="search").set_value("zzzz no such title").run()
    assert any("No eligible movie matches" in i.value for i in app.info)


def test_ranking_table_comes_from_the_scorer(app):
    table = app.dataframe[1].value
    assert len(table) == 10
    assert list(table.columns[:5]) == ["ID", "Title", "Score", "Person A", "Person B"]
    assert table["Score"].is_monotonic_decreasing


def test_plan_matches_demo_plan_and_hides_stale_results(app):
    app.button(key="plan").click().run()
    assert app.metric[-3].value == "18,790"                          # same as `demo-plan` for this group
    assert app.metric[-2].value == "240 of 240"
    statuses = list(app.dataframe[-1].value["Status"])
    assert statuses == ["found", "greedy_failed_to_construct", "greedy_failed_to_construct"]
    app.selectbox(key="k").set_value(2).run()
    assert any("Inputs changed" in i.value for i in app.info)
    assert "18,790" not in [m.value for m in app.metric]


def test_impossible_request_says_how_much_time_is_missing(app):
    app.slider(key="budget").set_value(60).run()
    app.button(key="plan").click().run()
    assert any("No lineup exists" in e.value for e in app.error)


def test_lock_conflict_is_shown_as_an_error(app):
    app.session_state["locks"] = [12]                                # Dracula: Dead and Loving It (Comedy|Horror)
    app.multiselect(key="never_1").set_value(["Horror"]).run()
    app.button(key="plan").click().run()
    assert any("locked movie 12 is filtered out: excluded_genre" in e.value for e in app.error)
