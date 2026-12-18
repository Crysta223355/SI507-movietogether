"""Contract tests for reading IMDb basics and joining it to MovieLens by ID."""

import gzip

import pytest

from movietogether.ingest import (IMDB_COLUMNS, join_imdb, parse_positive_int,
                                  read_imdb_basics, read_links, to_tconst)

HEADER = "\t".join(IMDB_COLUMNS)


def write_basics(tmp_path, rows, header=HEADER):
    """Write a tiny title.basics.tsv.gz; each row is a list of 9 strings."""
    path = tmp_path / "title.basics.tsv.gz"
    lines = [header] + ["\t".join(r) for r in rows]
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    return path


def test_to_tconst_keeps_leading_zeros():
    assert to_tconst("0114709") == "tt0114709"
    assert to_tconst("114709") == "tt0114709"      # zeros already lost upstream
    assert to_tconst("12345678") == "tt12345678"   # 8-digit IDs are not cut
    assert to_tconst("") is None
    with pytest.raises(ValueError):
        to_tconst("tt0114709")


@pytest.mark.parametrize("raw, expected", [
    ("95", 95), ("\\N", None), ("", None), ("0", None),
    ("-5", None), ("90.5", None), ("abc", None),
])
def test_runtime_must_be_positive_whole_minutes(raw, expected):
    assert parse_positive_int(raw) == expected


def test_reads_only_wanted_ids_and_keeps_quotes(tmp_path):
    path = write_basics(tmp_path, [
        ["tt0000001", "short", "Carmencita", "Carmencita", "0", "1894", "\\N", "1", "Short"],
        ["tt0114709", "movie", "Toy Story", "Toy Story", "0", "1995", "\\N", "81", "Animation"],
        ["tt0000003", "movie", '"Weird" Night', '"Weird" Night', "0", "\\N", "\\N", "\\N", "\\N"],
    ])
    found = read_imdb_basics(path, wanted={"tt0114709", "tt0000003", "tt9999999"})
    assert set(found) == {"tt0114709", "tt0000003"}           # unwanted row skipped
    assert found["tt0114709"].runtime_minutes == 81
    weird = found["tt0000003"]
    assert weird.primary_title == '"Weird" Night'             # quote kept literally
    assert weird.runtime_minutes is None and weird.start_year is None


def test_rejects_wrong_header_and_wrong_field_count(tmp_path):
    with pytest.raises(ValueError, match="header"):
        read_imdb_basics(write_basics(tmp_path, [], header="tconst\ttitle"), {"tt1"})
    bad_row = [["tt0114709", "movie", "Toy Story"]]
    with pytest.raises(ValueError, match="line 2"):
        read_imdb_basics(write_basics(tmp_path, bad_row), {"tt0114709"})


def test_rejects_duplicate_tconst(tmp_path):
    row = ["tt0114709", "movie", "Toy Story", "Toy Story", "0", "1995", "\\N", "81", "Animation"]
    with pytest.raises(ValueError, match="duplicate"):
        read_imdb_basics(write_basics(tmp_path, [row, row]), {"tt0114709"})


def test_read_links_keeps_ids_as_strings(tmp_path):
    path = tmp_path / "links.csv"
    path.write_text("movieId,imdbId,tmdbId\n1,0114709,862\n2,,\n", encoding="utf-8")
    assert read_links(path) == [(1, "tt0114709"), (2, None)]


def test_join_is_a_left_join(tmp_path):
    path = write_basics(tmp_path, [
        ["tt0114709", "movie", "Toy Story", "Toy Story", "0", "1995", "\\N", "81", "Animation"],
    ])
    imdb = read_imdb_basics(path, {"tt0114709", "tt0000404"})
    links = [(1, "tt0114709"), (2, None), (3, "tt0000404")]
    joined = join_imdb(links, imdb)
    assert [m.movie_id for m in joined] == [1, 2, 3]          # nobody dropped
    assert joined[0].imdb.runtime_minutes == 81
    assert joined[1].tconst is None and joined[1].imdb is None   # no ID in MovieLens
    assert joined[2].tconst == "tt0000404" and joined[2].imdb is None  # ID not in IMDb


def test_a_broken_line_stops_the_read_even_if_its_id_is_not_wanted(tmp_path):
    # Skipping unwanted IDs before the field check would be faster but would hide a broken file.
    good = ["tt0114709", "movie", "Toy Story", "Toy Story", "0", "1995", "\\N", "81", "Animation"]
    broken = ["tt9999999", "movie", "Other", "Other", "0", "2000", "\\N", "90"]       # 8 fields
    with pytest.raises(ValueError, match="line 3: expected 9 fields"):
        read_imdb_basics(write_basics(tmp_path, [good, broken]), {"tt0114709"})
