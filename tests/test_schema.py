"""The database itself refuses rows that break the data contract."""

import sqlite3
from pathlib import Path

import pytest

import movietogether
from movietogether.quality import RULES

SCHEMA = (Path(movietogether.__file__).parent / "schema.sql").read_text(encoding="utf-8")


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    yield conn
    conn.close()


def add_movie(db, movie_id, imdb_id="tt0114709", runtime=81, title_type="movie",
              eligible=1, reason=None):
    db.execute("INSERT INTO dim_movie VALUES (?, 'Toy Story (1995)', 'Animation', ?, ?, 1995, ?, ?, ?)",
               (movie_id, imdb_id, title_type, runtime, eligible, reason))


def test_valid_rows_are_accepted(db):
    add_movie(db, 1)
    db.execute("INSERT INTO dim_genre VALUES (1, 'Animation')")
    db.execute("INSERT INTO bridge_movie_genre VALUES (1, 1)")
    db.execute("INSERT INTO fact_rating VALUES (7, 1, 9, 964982703)")
    assert db.execute("SELECT rating_x2 FROM fact_rating").fetchone() == (9,)


@pytest.mark.parametrize("rating_x2", [0, 11, 4.5, "9.5", "nine"])
def test_rating_must_be_an_integer_from_1_to_10(db, rating_x2):
    add_movie(db, 1)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO fact_rating VALUES (7, 1, ?, 964982703)", (rating_x2,))


def test_strict_table_stores_lossless_text_as_integer(db):
    # STRICT converts "9" to 9 when no information is lost; what is stored is an integer.
    add_movie(db, 1)
    db.execute("INSERT INTO fact_rating VALUES (7, 1, '9', 964982703)")
    assert db.execute("SELECT rating_x2, typeof(rating_x2) FROM fact_rating").fetchone() == (9, "integer")


def test_rating_needs_an_existing_movie_and_is_unique_per_user(db):
    add_movie(db, 1)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        db.execute("INSERT INTO fact_rating VALUES (7, 999, 8, 0)")
    db.execute("INSERT INTO fact_rating VALUES (7, 1, 8, 0)")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        db.execute("INSERT INTO fact_rating VALUES (7, 1, 6, 1)")


@pytest.mark.parametrize("imdb_id", ["0114709", "tt114709", "tt0114709x"])
def test_imdb_id_must_be_tt_plus_at_least_7_digits(db, imdb_id):
    with pytest.raises(sqlite3.IntegrityError):
        add_movie(db, 1, imdb_id=imdb_id)


def test_eligible_movie_needs_runtime_movie_type_and_no_reason(db):
    for kwargs in [dict(runtime=None), dict(title_type="tvMovie"), dict(reason="is_movie")]:
        with pytest.raises(sqlite3.IntegrityError):
            add_movie(db, 1, **kwargs)
    with pytest.raises(sqlite3.IntegrityError):              # excluded must say why
        add_movie(db, 1, eligible=0, reason=None)


def test_reason_codes_are_exactly_the_quality_rules(db):
    for movie_id, rule in enumerate(RULES, start=1):
        add_movie(db, movie_id, eligible=0, reason=rule)       # all 7 accepted
    with pytest.raises(sqlite3.IntegrityError):
        add_movie(db, 99, eligible=0, reason="too_long")


def test_two_eligible_movies_cannot_share_an_imdb_id(db):
    add_movie(db, 1, eligible=0, reason="unique_imdb_id")
    add_movie(db, 2, eligible=0, reason="unique_imdb_id")     # excluded pair: allowed
    add_movie(db, 3)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_movie(db, 4)


def test_no_genres_marker_is_not_a_genre(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO dim_genre VALUES (1, '(no genres listed)')")
