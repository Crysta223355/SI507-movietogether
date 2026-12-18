"""Eligibility rules and funnel arithmetic, on hand-built movies (no files)."""

from movietogether.ingest import ImdbTitle, LinkedMovie
from movietogether.quality import RULES, first_failed_rule, quality_funnel


def movie(movie_id, tconst="tt0114709", title_type="movie", runtime=81, adult="0", in_imdb=True):
    imdb = ImdbTitle(tconst, title_type, "Some Title", adult, 1995, runtime) if in_imdb else None
    return LinkedMovie(movie_id, tconst, imdb)


def test_eligible_movie_passes_every_rule():
    assert first_failed_rule(movie(1), "Animation|Comedy", set()) is None


def test_each_rule_catches_its_own_failure():
    assert first_failed_rule(movie(1, tconst=None, in_imdb=False), "Drama", set()) == "has_imdb_id"
    assert first_failed_rule(movie(1, in_imdb=False), "Drama", set()) == "in_imdb"
    assert first_failed_rule(movie(1), "Drama", {"tt0114709"}) == "unique_imdb_id"
    assert first_failed_rule(movie(1, runtime=None), "Drama", set()) == "valid_runtime"
    assert first_failed_rule(movie(1, title_type="tvMovie"), "Drama", set()) == "is_movie"
    assert first_failed_rule(movie(1, title_type=None), "Drama", set()) == "is_movie"
    assert first_failed_rule(movie(1, adult="1"), "Drama", set()) == "not_adult"
    assert first_failed_rule(movie(1, adult=None), "Drama", set()) == "not_adult"   # unknown is not 0
    assert first_failed_rule(movie(1), "(no genres listed)", set()) == "has_genres"
    assert first_failed_rule(movie(1), "", set()) == "has_genres"


def test_movie_failing_two_rules_is_counted_at_the_first():
    both = movie(1, runtime=None, title_type="video")
    assert first_failed_rule(both, "(no genres listed)", set()) == "valid_runtime"
    adult_short = movie(2, title_type="short", adult="1")          # is_movie comes before not_adult
    assert first_failed_rule(adult_short, "Drama", set()) == "is_movie"


def test_funnel_counts_add_up():
    joined = [
        movie(1, tconst="tt0000001"),                                   # eligible
        movie(2, tconst="tt0000002"),                                   # eligible
        movie(3, tconst=None, in_imdb=False),                           # no IMDb ID
        movie(4, tconst="tt0000404", in_imdb=False),                    # not in IMDb
        movie(5, tconst="tt0000005", runtime=None),                     # no runtime
        movie(6, tconst="tt0000006", title_type="short"),               # not a movie
        movie(7, tconst="tt0000007"),                                   # no genres
    ]
    genres = {i: "Drama" for i in range(1, 7)} | {7: "(no genres listed)"}
    stages, eligible = quality_funnel(joined, genres)
    assert [name for name, _ in stages] == ["raw", *RULES]
    assert [left for _, left in stages] == [7, 6, 5, 5, 4, 3, 3, 2]
    assert [m.movie_id for m in eligible] == [1, 2]
    assert stages[-1][1] == len(eligible)


def test_two_movies_sharing_an_imdb_id_are_both_excluded():
    joined = [movie(1, tconst="tt0000001"), movie(2, tconst="tt0000001"), movie(3, tconst="tt0000003")]
    stages, eligible = quality_funnel(joined, {1: "Drama", 2: "Drama", 3: "Drama"})
    assert dict(stages)["unique_imdb_id"] == 1
    assert [m.movie_id for m in eligible] == [3]
