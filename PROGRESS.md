# PROGRESS

Working notes for picking the project up in a new session. Not a graded file.

## Status (updated 2026-12-08)

- Proposal: approved (confirmed by me on 2026-11-16).
- Plan: 4-day sprint (Day 1 data, Day 2 core algorithm + tests, Day 3 mutation/benchmark/Streamlit, Day 4 SPEC/README/review/defense). Full plan in the claude.ai Project doc `MovieTogether_4Day_Sprint.md`.
- Scope cuts vs Roadmap: SQL analyses 5 -> 2-3; DS offline evaluation (M9) is a stretch goal; no posters, deployment or user study.
- Current module: **M0 data feasibility done** (2026-12-08). Next: rest of Day 1 — SQLite schema, build/ingest into the database, repository with parameterized queries, data tests.
- Final deadline: repo + 3-5 min video due 2026-12-13 11:59 PM (accepted without penalty until 2026-12-20). Combined proposal/check-in due 2026-12-08.

## M0 steps

1. [x] Environment + `fetch` command. Both downloads succeeded on my Mac on 2026-11-27 (see Measured results). Mac re-run on 2026-11-29 with the .venv python: 3 passed (logs/pytest_mac.log). Always use `python -m pytest`.
2. [x] Inspect the three MovieLens CSVs: headers, row counts, primary-key uniqueness (one-off check, numbers below).
3. [x] Stream-read IMDb `title.basics.tsv.gz`, keep only MovieLens IDs, join by ID (`src/movietogether/ingest.py`, `tests/test_ingest.py`; numbers below).
4. [x] First quality funnel (`src/movietogether/quality.py`, `tests/test_quality.py`, `python -m movietogether quality-report` -> `reports/quality_funnel.csv`): 9,742 raw -> 9,054 eligible.

## Decisions made so far

- Repo lives in `Final_Project/movietogether/`.
- `fetch` never overwrites an existing file unless `--force` (Roadmap §15.3).
- Dependencies stay unpinned until tested end to end, then pinned before submission.
- IMDb IDs are strings everywhere: `to_tconst` pads to IMDb's 7-digit minimum and adds `tt`; never read imdbId as a number.
- IMDb basics is read with a plain tab split, not csv.reader (the file has no CSV quoting). A bad header, a line without 9 fields or a duplicate tconst stops the build with an error.
- The join is a left join with no fuzzy title matching; eligibility (titleType, isAdult, runtime) is decided in step 4, not in the reader.
- Eligibility (decided 2026-12-08): only IMDb titleType `movie` enters the planner (tvMovie, video, short etc. excluded); MovieLens `(no genres listed)` movies are excluded; isAdult must be exactly "0"; movies sharing an IMDb ID with another movieId are all excluded; no runtime is ever filled in. Each excluded movie is counted once, at the first rule it fails, in the order has_imdb_id -> in_imdb -> unique_imdb_id -> valid_runtime -> is_movie -> not_adult -> has_genres.

## Open questions

- Python: my Mac venv is 3.12.2 (Anaconda); Claude's workspace is 3.10.12. Code must run on both until I pin one.
- How Claude sees output: Claude runs pytest/scripts itself in a Linux workspace that mounts this folder. Commands I must run on my Mac (downloads, final benchmark on my hardware, Streamlit in my browser) go through `2>&1 | tee logs/<name>.log` so Claude can read the log.
- Claude's Linux workspace cannot reach files.grouplens.org or datasets.imdbws.com (proxy allowlist, checked 2026-11-26), so `fetch` must run on my Mac. After that, Claude can process the files in this folder.

## Measured results

Every number in SPEC, README or the resume must come from this section or `reports/`.

- 2026-11-27 downloads (data/raw/manifest.json): MovieLens zip 978,202 bytes, sha256 696d65a3...e436; IMDb title.basics.tsv.gz 231,077,608 bytes, sha256 8f28af38...44aa.
- 2026-11-29 `pytest -q` in Claude's workspace (Python 3.10.12): 3 passed.
- 2026-11-29 Mac `python -m pytest -q`: 3 passed.
- 2026-11-29 MovieLens inspection (all fields read as strings):
  - movies.csv: 9,742 rows; movieId unique; 0 empty titles; 34 `(no genres listed)`; 13 titles without a trailing (year).
  - links.csv: 9,742 rows; movieId unique; every movieId exists in movies; 0 empty imdbId; 8 empty tmdbId; every imdbId is 7 characters; 7,589 start with "0"; 0 imdbIds shared by two movieIds.
  - ratings.csv: 100,836 rows; 0 duplicate (userId, movieId); values 0.5-5.0 in 0.5 steps, 0 invalid; 0 unknown movieIds; 610 users; 9,724 movies have >=1 rating (so 18 have none); timestamps 1996-03-29 to 2018-09-24 (UTC).
- 2026-11-29 M0 step 3 (Claude's Linux workspace, Python 3.10.12):
  - IMDb title.basics: 13,005,213 data lines, every line has 9 tab-separated fields; 36,215 lines contain a `"`.
  - Join: 9,742 links rows, 9,742 with an IMDb ID (all distinct); 9,719 matched in IMDb; 23 IDs not found in IMDb (e.g. movieId 720 -> tt0118114).
  - titleType of the 9,719 matched: movie 9,068; video 170; tvMovie 167; short 104; tvMiniSeries 80; tvSpecial 79; tvEpisode 33; tvShort 11; tvSeries 7.
  - Matched rows with no valid runtime: 1.
  - Streaming read of the full IMDb file: 10.0 s, peak RSS 19 MB (Linux workspace, not my Mac).
  - Counterfactual 1: pandas reads imdbId as int64 (first value 114709); a naive "tt" + str(int) join matches only 2,146 of 9,742.
  - Counterfactual 2: csv.reader with default quoting on the IMDb file gives 30 records that do not have 9 fields.
  - `python -m pytest -q`: 16 passed (3 fetch + 13 ingest).
- 2026-12-08 `PYTHONPATH=src python3 scripts/load_summary.py` (Claude's Linux workspace): 9,742 movies; 100,836 ratings; 9,719 of 9,742 matched in IMDb; 9,718 matched with runtime; 10.0 s wall time. Used as the "one thing that runs today" for the combined proposal/check-in (due 2026-12-08). Final submission due 2026-12-13 (no late penalty until 2026-12-20).
- 2026-12-08 M0 step 4 quality funnel (`python -m movietogether quality-report`, Claude's Linux workspace, 10.3 s wall time):
  - raw 9,742 -> has_imdb_id 9,742 -> in_imdb 9,719 (-23) -> unique_imdb_id 9,719 (-0) -> valid_runtime 9,718 (-1) -> is_movie 9,068 (-650) -> not_adult 9,068 (-0) -> has_genres 9,054 (-14). Eligible: 9,054 (92.94% of raw).
  - Options measured before choosing: movie only 9,054; movie + tvMovie 9,216; movie + tvMovie + video 9,385 (each with valid runtime, isAdult 0 and known genres).
  - All 9,719 matched titles have isAdult "0".
  - Runtime among eligible-type `movie` titles: shortest 43 min, longest 551 min; 9 over 240 min; no upper cap applied (the time budget filters them).
  - `python -m pytest -q`: 21 passed (3 fetch + 13 ingest + 5 quality).
