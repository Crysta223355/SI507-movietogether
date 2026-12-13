"""MovieRepository: right numbers, safe queries, read-only access."""

import sqlite3
from pathlib import Path

import pytest

from movietogether.build import SCHEMA_PATH, connect
from movietogether.models import Movie
from movietogether.repository import MovieRepository

REAL_DB = Path(__file__).resolve().parents[1] / "data" / "movietogether.db"


@pytest.fixture
def repo(tmp_path):
    """Four movies: 1 (3 genres, 2 ratings), 2 (no ratings), 3 (excluded), 4 ('%' in title)."""
    path = tmp_path / "m.db"
    conn = connect(path)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    with conn:
        conn.executemany("INSERT INTO dim_movie VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            (1, "Toy Story (1995)", "Adventure|Animation|Comedy", "tt0114709", "movie", 1995, 81, 1, None),
            (2, "Heat (1995)", "Crime", "tt0113277", "movie", 1995, 170, 1, None),
            (3, "Persuasion (1995)", "Drama", "tt0114117", "tvMovie", 1995, 107, 0, "is_movie"),
            (4, "100% Wolf (2020)", "Animation", "tt7343762", "movie", 2020, 96, 1, None)])
        conn.executemany("INSERT INTO dim_genre VALUES (?, ?)",
                         [(1, "Adventure"), (2, "Animation"), (3, "Comedy"), (4, "Crime"), (5, "Drama")])
        conn.executemany("INSERT INTO bridge_movie_genre VALUES (?, ?)",
                         [(1, 1), (1, 2), (1, 3), (2, 4), (3, 5), (4, 2)])
        conn.executemany("INSERT INTO fact_rating VALUES (?, ?, ?, ?)",
                         [(1, 1, 9, 0), (2, 1, 1, 0), (1, 3, 6, 0)])
    conn.close()
    with MovieRepository(path) as r:
        yield r


def test_only_eligible_movies_in_id_order(repo):
    assert [m.movie_id for m in repo.eligible_movies()] == [1, 2, 4]


def test_ratings_are_not_multiplied_by_genres(repo):
    toy = repo.get(1)
    assert toy.genres == frozenset({"Adventure", "Animation", "Comedy"})
    assert (toy.rating_count, toy.rating_sum_x2) == (2, 10)        # not (6, 30)


def test_movie_without_ratings_is_kept_with_zero(repo):
    heat = repo.get(2)
    assert (heat.rating_count, heat.rating_sum_x2) == (0, 0)


def test_get_and_why_excluded(repo):
    assert repo.get(3) is None and repo.why_excluded(3) == "is_movie"
    assert repo.get(999) is None and repo.why_excluded(1) is None
    with pytest.raises(KeyError):
        repo.why_excluded(999)


def test_search_treats_input_as_text_not_sql(repo):
    assert [m.movie_id for m in repo.search("story")] == [1]
    assert [m.movie_id for m in repo.search("%")] == [4]                # literal %, not "anything"
    assert repo.search("'; DROP TABLE dim_movie; --") == []
    assert len(repo.eligible_movies()) == 3                            # table still there


def test_repository_cannot_write(repo):
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        repo._conn.execute("DELETE FROM fact_rating")


def test_totals_and_missing_database(repo, tmp_path):
    assert repo.rating_totals() == (3, 16)
    with pytest.raises(FileNotFoundError, match="movietogether build"):
        MovieRepository(tmp_path / "nope.db")


@pytest.mark.parametrize("kwargs", [dict(runtime_minutes=0), dict(genres=frozenset()),
                                    dict(rating_count=1, rating_sum_x2=11)])
def test_movie_rejects_impossible_values(kwargs):
    fields = dict(movie_id=1, title="T", imdb_id="tt0000001", genres=frozenset({"Drama"}),
                  runtime_minutes=90, release_year=None, rating_count=0, rating_sum_x2=0)
    with pytest.raises(ValueError):
        Movie(**(fields | kwargs))


@pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")
def test_real_database_matches_the_funnel():
    """Numbers measured 2026-12-09 (PROGRESS.md); a rebuild of the same snapshot must agree."""
    with MovieRepository(REAL_DB) as r:
        movies = r.eligible_movies()
        assert len(movies) == 9054
        assert sum(m.rating_count for m in movies) == 99347
        assert r.rating_totals()[0] == 100836
        assert r.why_excluded(720) == "in_imdb"
        toy = r.get(1)
        assert (toy.imdb_id, toy.runtime_minutes) == ("tt0114709", 81)
