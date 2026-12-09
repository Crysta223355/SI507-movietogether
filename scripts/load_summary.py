"""Load MovieLens + IMDb basics, join by IMDb ID, and print record counts."""
import csv
from pathlib import Path

from movietogether.ingest import join_imdb, read_imdb_basics, read_links

RAW = Path("data/raw")
ML = RAW / "ml-latest-small"

with open(ML / "movies.csv", encoding="utf-8", newline="") as f:
    n_movies = sum(1 for _ in csv.DictReader(f))
with open(ML / "ratings.csv", encoding="utf-8", newline="") as f:
    n_ratings = sum(1 for _ in csv.DictReader(f))
links = read_links(ML / "links.csv")
wanted = {t for _, t in links if t}
imdb = read_imdb_basics(RAW / "title.basics.tsv.gz", wanted)
joined = join_imdb(links, imdb)
matched = [m for m in joined if m.imdb is not None]
with_runtime = [m for m in matched if m.imdb.runtime_minutes is not None]

print(f"MovieLens movies.csv:   {n_movies:,} movies")
print(f"MovieLens ratings.csv:  {n_ratings:,} ratings")
print(f"MovieLens links.csv:    {len(links):,} links, {len(wanted):,} distinct IMDb IDs")
print(f"IMDb title.basics:      {len(imdb):,} titles kept (only MovieLens IDs)")
print(f"Joined by IMDb ID:      {len(matched):,} of {len(joined):,} matched")
print(f"Matched with runtime:   {len(with_runtime):,}")
