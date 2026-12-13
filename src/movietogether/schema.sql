-- MovieTogether SQLite schema (Roadmap 6.1). Applied once to a new, empty database.
-- Every connection must run PRAGMA foreign_keys = ON; SQLite leaves it off by default.
-- STRICT tables (SQLite >= 3.37) refuse values of the wrong type, e.g. a REAL 4.5
-- in an INTEGER column, instead of silently storing them.

-- One row per MovieLens movie, eligible or not, so the quality funnel can be
-- rebuilt from this table alone.
CREATE TABLE dim_movie (
    movie_id         INTEGER PRIMARY KEY,                    -- MovieLens movieId
    title            TEXT    NOT NULL CHECK (title <> ''),   -- MovieLens title
    genres_raw       TEXT    NOT NULL,                       -- MovieLens genres, kept for audit
    imdb_id          TEXT    CHECK (imdb_id GLOB 'tt[0-9][0-9][0-9][0-9][0-9][0-9][0-9]*'
                                    AND imdb_id NOT GLOB 'tt*[^0-9]*'),
    title_type       TEXT,                                   -- IMDb titleType
    release_year     INTEGER CHECK (release_year > 0),       -- IMDb startYear
    runtime_minutes  INTEGER CHECK (runtime_minutes > 0),    -- IMDb runtimeMinutes
    eligible         INTEGER NOT NULL CHECK (eligible IN (0, 1)),
    exclusion_reason TEXT    CHECK (exclusion_reason IN ('has_imdb_id', 'in_imdb',
                                    'unique_imdb_id', 'valid_runtime', 'is_movie',
                                    'not_adult', 'has_genres')),
    CHECK ((eligible = 1) = (exclusion_reason IS NULL)),
    CHECK (eligible = 0 OR (imdb_id IS NOT NULL AND runtime_minutes IS NOT NULL
                            AND title_type = 'movie'))
) STRICT;

-- The same IMDb work can never be planned twice.
CREATE UNIQUE INDEX ux_movie_imdb_eligible ON dim_movie (imdb_id) WHERE eligible = 1;

-- MovieLens genre vocabulary. "(no genres listed)" means missing, not a genre.
CREATE TABLE dim_genre (
    genre_id   INTEGER PRIMARY KEY,
    genre_name TEXT NOT NULL UNIQUE
               CHECK (genre_name <> '' AND genre_name <> '(no genres listed)')
) STRICT;

-- Many-to-many: one row per (movie, genre) pair.
CREATE TABLE bridge_movie_genre (
    movie_id INTEGER NOT NULL REFERENCES dim_movie (movie_id),
    genre_id INTEGER NOT NULL REFERENCES dim_genre (genre_id),
    PRIMARY KEY (movie_id, genre_id)
) STRICT;
CREATE INDEX ix_bridge_genre ON bridge_movie_genre (genre_id);

-- One rating per (user, movie). Half stars are stored as integers 1..10.
CREATE TABLE fact_rating (
    user_id   INTEGER NOT NULL CHECK (user_id > 0),
    movie_id  INTEGER NOT NULL REFERENCES dim_movie (movie_id),
    rating_x2 INTEGER NOT NULL CHECK (rating_x2 BETWEEN 1 AND 10),
    rated_at  INTEGER NOT NULL CHECK (rated_at >= 0),        -- Unix seconds, UTC
    PRIMARY KEY (user_id, movie_id)
) STRICT;
CREATE INDEX ix_rating_movie ON fact_rating (movie_id);

-- Which raw snapshot and rules produced this database (key/value pairs).
CREATE TABLE build_info (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT;
