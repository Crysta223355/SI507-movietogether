"""Build contract: full load, counts tied to the funnel, all-or-nothing replace."""

import gzip
import json

import pytest

from movietogether.build import build_database, connect, rating_to_x2
from movietogether.ingest import IMDB_COLUMNS

MOVIES = ('movieId,title,genres\n'
          '1,Toy Story (1995),Adventure|Animation|Comedy\n'
          '2,Missing From IMDb (2000),Drama\n'
          '3,"Persuasion, TV (1995)",Drama|Romance\n'
          '4,No Genres (2010),(no genres listed)\n')
LINKS = 'movieId,imdbId,tmdbId\n1,0114709,862\n2,0000404,\n3,0114117,\n4,1234567,\n'
RATINGS = 'userId,movieId,rating,timestamp\n1,1,4.5,964982703\n1,3,3.0,964982704\n2,1,0.5,964982705\n'
IMDB = [
    ["tt0114709", "movie", "Toy Story", "Toy Story", "0", "1995", "\\N", "81", "Animation"],
    ["tt0114117", "tvMovie", "Persuasion", "Persuasion", "0", "1995", "\\N", "107", "Drama"],
    ["tt1234567", "movie", "No Genres", "No Genres", "0", "2010", "\\N", "95", "\\N"],
]


def make_raw(tmp_path, ratings=RATINGS):
    raw = tmp_path / "raw"
    ml = raw / "ml-latest-small"
    ml.mkdir(parents=True)
    (ml / "movies.csv").write_text(MOVIES, encoding="utf-8")
    (ml / "links.csv").write_text(LINKS, encoding="utf-8")
    (ml / "ratings.csv").write_text(ratings, encoding="utf-8")
    with gzip.open(raw / "title.basics.tsv.gz", "wt", encoding="utf-8", newline="") as f:
        f.write("\n".join(["\t".join(IMDB_COLUMNS)] + ["\t".join(r) for r in IMDB]) + "\n")
    (raw / "manifest.json").write_text(json.dumps(
        {"movielens": {"sha256": "aaa"}, "imdb-basics": {"sha256": "bbb"}}), encoding="utf-8")
    return raw


@pytest.mark.parametrize("raw, expected", [("0.5", 1), ("4.5", 9), ("5", 10), ("5.0", 10)])
def test_rating_to_x2_valid(raw, expected):
    assert rating_to_x2(raw) == expected


@pytest.mark.parametrize("raw", ["0", "5.5", "4.25", "-1", "abc"])
def test_rating_to_x2_invalid(raw):
    with pytest.raises(ValueError):
        rating_to_x2(raw)


def test_build_loads_every_movie_with_its_reason(tmp_path):
    db_path = tmp_path / "m.db"
    counts = build_database(make_raw(tmp_path), db_path)
    assert counts == {"movies": 4, "eligible": 1, "genres": 5,
                      "movie_genre_pairs": 6, "ratings": 3}
    conn = connect(db_path)
    reasons = dict(conn.execute("SELECT movie_id, exclusion_reason FROM dim_movie"))
    assert reasons == {1: None, 2: "in_imdb", 3: "is_movie", 4: "has_genres"}
    assert conn.execute("SELECT runtime_minutes FROM dim_movie WHERE movie_id = 1").fetchone() == (81,)
    assert conn.execute("SELECT rating_x2 FROM fact_rating WHERE user_id = 1 AND movie_id = 1"
                        ).fetchone() == (9,)
    assert conn.execute("SELECT COUNT(*) FROM dim_genre WHERE genre_name LIKE '(%'").fetchone() == (0,)
    info = dict(conn.execute("SELECT key, value FROM build_info"))
    assert info["movielens_sha256"] == "aaa" and info["imdb_basics_sha256"] == "bbb"
    conn.close()
    assert not (tmp_path / "m.db.tmp").exists()


@pytest.mark.parametrize("bad_line, message", [
    ("3,1,5.5,964982706", "line 5: invalid rating"),
    ("1,1,4.0,964982706", "line 5: duplicate rating"),
])
def test_bad_rating_fails_and_keeps_the_old_database(tmp_path, bad_line, message):
    db_path = tmp_path / "m.db"
    build_database(make_raw(tmp_path / "good"), db_path)            # a working database
    with pytest.raises(ValueError, match=message):
        build_database(make_raw(tmp_path / "bad", RATINGS + bad_line + "\n"), db_path)
    conn = connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM fact_rating").fetchone() == (3,)   # untouched
    conn.close()


def test_counts_that_disagree_with_the_funnel_keep_the_old_database(tmp_path, monkeypatch):
    from movietogether import build as build_module
    db_path = tmp_path / "m.db"
    build_database(make_raw(tmp_path / "good"), db_path)
    real_funnel = build_module.quality_funnel

    def funnel_off_by_one(*args):
        stages, eligible = real_funnel(*args)
        return stages[:-1] + [(stages[-1][0], stages[-1][1] + 1)], eligible

    monkeypatch.setattr(build_module, "quality_funnel", funnel_off_by_one)
    with pytest.raises(RuntimeError, match="do not match the funnel"):
        build_database(make_raw(tmp_path / "again"), db_path)
    conn = connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM fact_rating").fetchone() == (3,)
    conn.close()
