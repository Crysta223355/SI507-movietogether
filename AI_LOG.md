# AI_LOG

Build log of model assistance, one entry per session (course spec 2.6).

## 2026-11-09 — Project design

- **Tool / model:** Claude (claude.ai chat); exact model not recorded.
- **Asked:** Design MovieTogether from the course specification, check the official MovieLens and IMDb data documentation, and produce a design and roadmap document.
- **Kept:** The overall design: MovieLens + IMDb joined by ID, explicit preference scoring, exact DP planner compared with greedy and exhaustive search.
- **Changed / rejected:** Chose idea 3 (group movie planner) from my earlier ideas and developed it; treated every performance target and resume number in the Roadmap as a placeholder to be replaced by measured results, not as a finding.
- **Verification:** None on real data. No data was downloaded and no project code was written in that session.

## 2026-11-16 — Working method and M0 step 1 (download command)

- **Tool / model:** Claude (Fable 5.2), linked to my project folder.
- **Asked:** A module-by-module build and learning plan with reusable prompts; then the first step of M0: project skeleton and a `fetch` command that downloads MovieLens and IMDb basics and records a manifest.
- **Kept:** The fetch design — never overwrite an existing file without --force, download into a .part file first, record URL/time/size/SHA-256 in manifest.json, keep the IMDb file compressed so it can be streamed.
- **Changed / rejected:** Nothing changed in this session.
- **Verification:** The model ran the three tests in `tests/test_fetch.py` in its own sandbox (no network there). Real downloads on my Mac (2026-11-27, from data/raw/manifest.json): MovieLens 978,202 bytes, sha256 696d65a3...e436; IMDb basics 231,077,608 bytes, sha256 8f28af38...44aa.

## 2026-11-26 — 4-day sprint plan

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Summarize the project from the Roadmap and the course spec; produce a 4-day plan to finish the project while learning each part, reusable prompts, and model recommendations.
- **Kept:** The 4-day structure (data -> core algorithm and tests -> mutation, benchmark and Streamlit -> SPEC, README, review and defense), the explain-first teaching loop for every piece of code, and the model assignment per task type.
- **Changed / rejected:** Model proposed cutting scope vs the Roadmap (SQL analyses 5 -> 2-3; DS offline evaluation becomes a stretch goal; no posters, deployment or user study). I accepted these cuts because the core grading evidence (real data join, DP, oracle and mutation tests, SPEC) stays intact. I also asked the model to change the master prompt so it drafts reference text for these Kept/Changed fields instead of leaving them blank.
- **Verification:** Model inspected the repo (skeleton + `fetch` only, no data yet) and found its own workspace cannot reach the MovieLens/IMDb download hosts, so downloads must run on my Mac. No code was written in this session.

## 2026-11-29 — Checking my results without copy-paste

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Whether Claude can read my terminal and VS Code output directly instead of me pasting it.
- **Kept:** The workflow: Claude runs tests and scripts itself in its workspace on my project folder; anything I must run on my Mac is saved with `2>&1 | tee logs/<name>.log` so Claude reads the file; screenshots of my screen only as a fallback.
- **Changed / rejected:** Nothing changed in the code. Added `logs/` to .gitignore so saved terminal output is never committed.
- **Verification:** Read data/raw/manifest.json (both downloads present). Read .pytest_cache: my Mac run had a collection error in tests/test_fetch.py with 0 tests collected. In Claude's workspace, `pytest -q` -> 3 passed.

## 2026-11-29 — M0 step 2: inspect the MovieLens files

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Check the three MovieLens CSVs (headers, row counts, primary-key uniqueness, invalid values, foreign keys) before writing any cleaning code.
- **Kept:** Ran it as a one-off check instead of committing a script, because the ingest step (M0 step 3 / M1) will rebuild these counts as a reproducible quality funnel. Read every field as a string so IMDb IDs keep their leading zeros.
- **Changed / rejected:** Changed the working rule: the model now writes the Kept and Changed fields of AI_LOG directly instead of leaving TODO(me) drafts, so the log is complete after every session; I still edit an entry if it misstates what happened. Also changed the teaching rule: the model now gives a reference answer right after each of the 3 check questions (with a 100-150 word English model answer for the defense-style one), instead of waiting for my answer first.
- **Verification:** Read logs/pytest_mac.log (my Mac: .venv python, 3 passed). Ran the inspection on data/raw/ml-latest-small/: 9,742 movies, 9,742 links, 100,836 ratings, 610 users; 0 duplicate keys, 0 invalid ratings, 0 broken foreign keys; 7,589 imdbIds start with "0". Full numbers in PROGRESS.md.

## 2026-11-29 — M0 step 3: stream IMDb basics and join by ID

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Continue M0 step 3: stream-read IMDb `title.basics.tsv.gz`, keep only the IDs that appear in MovieLens `links.csv`, and left-join the two by IMDb ID, with tests.
- **Kept:** The model's `ingest.py` design: IMDb IDs stay strings and `to_tconst` pads to 7 digits before adding `tt`; the IMDb file is streamed from the .gz and split on tabs instead of csv.reader, because the model first checked the real file (every line has 9 fields, 36,215 lines contain a `"`); a bad header, a wrong field count or a duplicate tconst raises an error instead of being skipped; the join is a left join that keeps all 9,742 movies and does no fuzzy title matching; deciding which titles are eligible (titleType, isAdult, runtime) is left to step 4.
- **Changed / rejected:** Nothing changed in this session.
- **Verification:** `python -m pytest -q` in Claude's workspace: 16 passed (3 fetch + 13 new in tests/test_ingest.py). Real-data run: 9,719 of 9,742 MovieLens IMDb IDs matched, 23 not found in IMDb, 1 matched title without a valid runtime, 9,068 matched titles have titleType `movie`; streaming the 13,005,213-line IMDb file took 10.0 s with 19 MB peak memory. Counterfactuals: reading imdbId as an integer matches only 2,146 of 9,742; csv.reader with default quoting produces 30 IMDb records that do not have 9 fields. Not run on my Mac yet.


## 2026-12-08 — Check-in demo script

1. Date: 2026-12-08
2. Tool / model: Claude (Opus 5.5), claude.ai with my project folder connected
3. Asked: Which step of my project is enough for the combined proposal/check-in, and help me produce the "one thing that runs today".
4. Kept: `scripts/load_summary.py`, a short script that loads MovieLens, stream-reads IMDb basics, joins by IMDb ID and prints record counts. Its counts match the M0 step 3 numbers already in PROGRESS.md.
5. Changed / rejected + why: Nothing changed in this session.
6. Verification: `PYTHONPATH=src python3 scripts/load_summary.py` in Claude's Linux workspace: 9,742 movies, 100,836 ratings, 9,719 of 9,742 matched, 9,718 with runtime, 10.0 s. pytest not run this session (not installed in that shell).

## 2026-12-08 — M0 step 4: first data-quality funnel

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Continue M0 step 4: count how many MovieLens movies survive each eligibility rule after the IMDb join, and add a command that prints and saves that funnel.
- **Kept:** The model's `quality.py`: seven named rules checked in a fixed order, each excluded movie counted once at the first rule it fails so the stages add up; unknown isAdult or titleType counts as not confirmed; movies sharing an IMDb ID are excluded as a group; no runtime is filled in; a `quality-report` subcommand that prints the funnel and writes `reports/quality_funnel.csv`.
- **Changed / rejected + why:** Two eligibility choices were mine. For titleType I chose `movie` only (9,054 movies) over movie + tvMovie (9,216) or movie + tvMovie + video (9,385), because it matches Roadmap 5.3 and the gain from the other options is small. I chose to exclude the 14 otherwise eligible movies with `(no genres listed)` rather than keep them with a genre match of 0, because 80% of the score is genre match and it cannot be computed for them.
- **Verification:** `python -m pytest -q` in Claude's workspace: 21 passed (5 new in tests/test_quality.py). `python -m movietogether quality-report` on the real data: 9,742 -> 9,742 -> 9,719 -> 9,719 -> 9,718 -> 9,068 -> 9,068 -> 9,054 eligible (92.94%), 10.3 s. Not run on my Mac yet.

## 2026-12-09 — Mac test run fix and Day 1 SQLite schema

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Check my Mac test run, then start Day 1's database work: the SQLite schema for movies, genres and ratings, with tests that bad rows are refused.
- **Kept:** The model's `schema.sql`: STRICT tables; `dim_movie` keeps every MovieLens movie with an `eligible` flag and an `exclusion_reason` limited to the 7 quality rule names; CHECK constraints tie eligibility to having a runtime, titleType `movie` and no reason; a partial unique index on `imdb_id` for eligible movies only; a genre bridge table that never stores `(no genres listed)`; ratings as integers `rating_x2` 1..10 with a (user_id, movie_id) primary key and a foreign key to `dim_movie`. The file sits inside the package so it is found from any working directory.
- **Changed / rejected + why:** My first Mac run failed with ImportError because I ran pytest from `Final_Project/` with the Anaconda base python; rerunning from `movietogether/` with `.venv` activated fixed it with no code change, and PROGRESS now records the correct command. The model's first version of the rating test expected STRICT to reject the text `'9'`; the run showed SQLite converts lossless values (`'9'`, `9.0`) to integer 9, so the test now checks that the stored type is integer and that `'9.5'`, `'nine'` and `4.5` are rejected.
- **Verification:** Mac `python -m pytest -q` (.venv): 21 passed (logs/pytest_mac.log). Claude's workspace after the schema: 36 passed. Mutation check in Claude's workspace: removing STRICT lets 4.5 in as a real; turning foreign keys off lets a rating for nonexistent movie 999 in; both are rejected with the schema as written. Schema not yet run on my Mac.

## 2026-12-09 — Day 1: `build` command (raw files -> SQLite)

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the `build` command that loads all movies (with their eligibility reason), genres and ratings into the SQLite schema, all or nothing, with tests.
- **Kept:** The model's `build.py`: write to a `.tmp` database inside one transaction, check movie and eligible counts against the quality funnel, then `os.replace` it over the old database; ratings converted exactly with `Fraction` to `rating_x2`; genre IDs assigned in sorted name order so rebuilds give the same IDs; `build_info` stores both source SHA-256 values, the rules version and the build time.
- **Changed / rejected + why:** I chose to make a duplicate (userId, movieId) rating stop the build instead of the Roadmap rule of keeping the latest one, because the current snapshot has 0 duplicates and failing loudly is simpler to defend than silently picking a row. The first real build failed in the model's workspace with `disk I/O error` because that mounted folder blocks the deletion SQLite needs for its journal file; the model then claimed a leftover `-journal` file could corrupt the next build and added cleanup code plus a test. When it checked that test against the unfixed code it still passed, and an experiment with a real stale journal showed SQLite handles it safely, so the model removed the cleanup code and the test instead of keeping a change based on a wrong reason. The model also corrected its docstring, which claimed rating counts were compared after loading when the code does not do that.
- **Verification:** Claude's workspace: `python -m pytest -q` 48 passed; real build into its scratch folder: 9,742 movies, 9,054 eligible, 19 genres, 22,050 movie-genre pairs, 100,836 ratings in 10.7 s; exclusion reasons match the funnel; foreign_key_check empty; integrity_check ok. Mutation: writing straight into the real database makes both keeps-the-old-database tests fail. On my Mac (.venv): `python -m pytest -q` 48 passed; `python -m movietogether build` gave the same five counts (logs/build_mac.log), and the model's read-only check of data/movietogether.db found 0 foreign-key violations, integrity_check ok, and build_info hashes equal to the manifest.

## 2026-12-09 — Workflow: Mac commands given directly

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** How to confirm the Mac build is fine, and to make it a rule that whenever something needs confirming on my Mac, the model gives me the terminal commands directly.
- **Kept:** The check list the model uses on my logs and database (test count, the five build counts, foreign-key and integrity checks, build_info hashes against the manifest).
- **Changed / rejected + why:** I asked to add the rule to the prompt. The S0 prompt in the Project doc `MovieTogether_4Day_Sprint.md` now says: give one copy-paste block that cds into movietogether/, activates .venv and tees every command into logs/; I reply "跑好了" and the model reads the logs. The doc also records the 2026-12-13 deadline and that Claude's workspace cannot write SQLite in the mounted folder.
- **Verification:** Read logs/pytest_mac.log (48 passed) and logs/build_mac.log (9,742 / 9,054 / 19 / 22,050 / 100,836); read-only queries on data/movietogether.db as listed above. No code changed.

## 2026-12-09 — Day 1: MovieRepository and Movie

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the read-only query layer over the database (eligible movies, lookup by ID, why a movie was excluded, title search, rating totals) and the `Movie` domain object, with data tests.
- **Kept:** The model's `repository.py`: read-only connection, `?` parameters everywhere with LIKE wildcards escaped, ratings aggregated per movie in a subquery before joining genres, a LEFT JOIN so movies without ratings keep count 0, and `why_excluded` returning the first failed quality rule. `models.py` holds `Movie` with exact integer rating totals and checks for runtime, genres and rating sums. Following Roadmap section 9, `Movie` went into `models.py` in this step because the repository has to return it.
- **Changed / rejected + why:** Nothing changed in this session.
- **Verification:** `python -m pytest -q` in Claude's workspace: 59 passed, including `test_real_database_matches_the_funnel` on my Mac-built database (9,054 eligible, 99,347 ratings on them, 100,836 total). Mutation checks: a direct ratings x genres join and an f-string search each fail their test. Real data: the direct join would count 270,592 ratings on eligible movies (2.72x) and 1,075 for Toy Story instead of 215. On my Mac (2026-12-13, .venv): `python -m pytest -q -rs` 59 passed, 0 skipped.
