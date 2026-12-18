# PROGRESS

Working notes for picking the project up in a new session. Not a graded file.

## Status (updated 2026-12-17)

- Proposal: approved (confirmed by me on 2026-11-16).
- Plan: revised 2026-12-17 to match the Final Deliverables document (see "Revised plan" below and section 3 of the claude.ai Project doc `MovieTogether_4Day_Sprint.md`).
- Scope cuts vs Roadmap (updated 2026-12-17): SQL analyses, DS offline evaluation (M9), case study and resume are dropped for the submission; no posters, deployment or user study.
- Current module: **Day 2 core algorithm, started 2026-12-13.** Day 1 done and confirmed on my Mac (2026-12-13, 59 passed). Day 2 steps: [x] request-side models (`ParticipantProfile`, `GroupProfile`, `PlanRequest` in `models.py`, `tests/test_models.py`) -> [x] `scoring.py` (`tests/test_scoring.py`) -> [x] `baselines.py` (two greedy; `ScoredMovie` + `PlanResult` added to `models.py`; `tests/helpers.py`, `tests/test_baselines.py`) -> [x] `tests/oracle.py` (exhaustive; `tests/test_oracle.py`; `assert_valid_lineup` + `random_instance` in `tests/helpers.py`) -> [x] `planner.py` DP (`best_ids`, `dp_plan` with locks, `tests/test_planner.py`) -> [x] candidate filter (`candidates.py`, `tests/test_candidates.py`) + remaining Roadmap 13.2 contract tests (`tests/test_contract.py`) -> [ ] contract tests -> [x] `demo-plan` command (`demo.py`, `PlanResult.timeline()`, `tests/test_demo.py`). **Day 2 code complete (2026-12-17, 168 passed in Claude's workspace).** Stage A remaining: commit + push Day 2 -> `reports/mutation_results.md` -> minimal benchmark. M0 done 2026-12-08. Day 1 steps: [x] schema (`src/movietogether/schema.sql`, `tests/test_schema.py`) -> [x] `build` command (`src/movietogether/build.py`, `tests/test_build.py`; real `data/movietogether.db` built on my Mac 2026-12-09) -> [x] `repository.py` + `models.py` (`Movie`) with parameterized, read-only queries -> [x] data tests (`tests/test_repository.py`, including a real-database check against the funnel numbers).
- Before Day 2: two study days on the algorithms in a separate chat. Study progress is tracked in its own Claude doc (https://claude.ai/artifact/6pwcGA3AEs9orSR5HgM1YX), not in AI_LOG.md or this file.
- Final submission (Final Deliverables document): on Canvas, the repository link + a 3-5 minute screen-recorded video. Due 2026-12-13 11:59 PM, accepted without penalty until 2026-12-20 11:59 PM; contact the instructor if it cannot be done by 12-20. The peer contract audit is cancelled and the written defense is replaced by the video. README.md is now required. Graders clone the repo and run it on their own computers.

## Revised plan (2026-12-17)

Dates are a guide, not a hard schedule: follow the order. The only fixed date is the 2026-12-20 11:59 PM submission.

Remaining as of 2026-12-17: candidate filter, remaining contract tests, `demo-plan`, all of Day 3, SPEC.md, README.md. Day 2 code (`baselines.py`, `planner.py`, `models.py` changes) is not committed or pushed yet.

- [ ] Stage A (about 12-18): candidate filter (excluded genres, seen union, min ratings, lock conflicts) + contract tests (T=214/215 break boundary, input order, budget monotonicity) + `demo-plan` -> commit and push -> 4 mutations recorded in `reports/mutation_results.md` (the "DP forward" mutation must flip the movie-count loop c) -> minimal benchmark: DP vs exhaustive time and timeouts by N, greedy failure rate and score gap.
- [ ] Stage B (about 12-19): Streamlit with three interaction modes (search + detail, group preference ranking, plan the night with the DP); optional Data page with the quality funnel only -> check in my Mac browser -> SPEC.md draft (the four required sections + Limits; numbers only from this file or `reports/`). SQL analyses are cut.
- [ ] Stage C (about 12-20): finish SPEC and check every claim against the code -> README.md with the exact commands to install, fetch data, build, run tests and start the interface -> pin dependency versions -> clone into an empty folder on my Mac and follow the README -> self-audit in a new chat with the three audit questions, then fix -> read AI_LOG through -> video script, rehearsal and recording (not in the last hour) -> make sure the GitHub repo is visible to the graders -> tag the submitted version (`git tag v1.0-submission`, then `git push origin v1.0-submission`) -> submit repo link and video on Canvas (the tag link `.../SI507-movietogether/tree/v1.0-submission` can be submitted; confirm on Piazza or Canvas that this is accepted).

If behind, cut in this order: interface polish -> number of benchmark sizes -> Data page. Never cut: README and clean-clone check, SPEC, the falsification test, the video, AI_LOG, three interaction modes. Dropped: SQL analyses, DS offline evaluation, case study, resume.

Video, 3-5 minutes, in this order:
1. The system running: start the interface and use each of the three modes.
2. DS&A decision: the choice and the alternative from SPEC.md, plus one input or data size where they differ (counterexample A: score greedy 110 vs DP 160; or a measured size where exhaustive search times out).
3. Falsification line: read it from SPEC.md, show the test and run it (`python -m pytest tests/test_planner.py -k oracle -v`).
4. One limitation from SPEC's Limits.

## After submission (optional)

Nothing was deleted from the design; the full version is still in the Roadmap, so later work adds to the current code rather than rolling anything back.

- Protect the graded version: graders clone the submitted link and may grade after the deadline. Do not push new work to `main` after submitting; work on a branch (`git switch -c v2`) and merge back after grades are out. The `v1.0-submission` tag always restores the submitted code.
- Deferred work that can come back: SQL analyses and product metrics (Roadmap §6.3, §11; DA/BA); offline recommendation evaluation with a temporal split, M0/M1, Recall@10 and NDCG@10 (§12; DS); the full Data & Evaluation page (§10.4); case study, resume bullets and portfolio (§19-20); user trial, posters, deployment (§4.2-4.3).
- Some of it needs schema additions first (for example train-only statistics for the offline evaluation, as in Roadmap's `movie_stats` and `experiment_runs` tables). Update SPEC.md with every new feature and keep logging AI use in AI_LOG.md.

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
- Build (2026-12-09): `python -m movietogether build` writes `data/movietogether.db.tmp` in one transaction, checks movie/eligible counts against the funnel, then swaps it in with os.replace; any failure leaves the previous database untouched. A rating that is not a half star in 0.5-5.0, or a duplicate (userId, movieId), stops the build with its line number (my choice: fail rather than keep the latest).
- Claude's Linux workspace cannot write SQLite inside this mounted folder (SQLite deletes its -journal file and deletion is blocked there: `disk I/O error`, 2026-12-09). Claude builds into its own scratch folder with `--db`; the real `data/movietogether.db` is built on my Mac. A failed attempt left `data/movietogether.db.tmp` and `.tmp-journal`; my Mac build on 2026-12-09 cleared them.
- Repository (2026-12-09): `MovieRepository` opens the database read-only (`mode=ro`), passes every outside value as a `?` parameter (LIKE input escaped so `%` and `_` are literal), and aggregates ratings per movie before joining genres. It returns `Movie` objects (runtime > 0, at least one genre, exact `rating_count` and `rating_sum_x2`). Eligible movies with no ratings are kept with count 0.
- Schema (2026-12-09): `dim_movie` keeps all 9,742 movies with `eligible` and `exclusion_reason` (reason codes = the 7 quality rules); STRICT tables; a partial unique index stops two eligible movies sharing an IMDb ID; `(no genres listed)` is never a row in `dim_genre`; ratings stored as `rating_x2` 1..10; `PRAGMA foreign_keys = ON` on every connection. The schema file lives inside the package (`src/movietogether/schema.sql`, shipped via package-data) so it is found from any working directory; Roadmap's `sql/` folder is left for analysis queries.
- Eligibility (decided 2026-12-08): only IMDb titleType `movie` enters the planner (tvMovie, video, short etc. excluded); MovieLens `(no genres listed)` movies are excluded; isAdult must be exactly "0"; movies sharing an IMDb ID with another movieId are all excluded; no runtime is ever filled in. Each excluded movie is counted once, at the first rule it fails, in the order has_imdb_id -> in_imdb -> unique_imdb_id -> valid_runtime -> is_movie -> not_adult -> has_genres.

- Request models (2026-12-13, Roadmap 7.1 and 9): genre weights are integers 0-4 (bool rejected), unset genre = 2; weight 0 and hard exclusion are separate settings; a group has 1-4 people, mode `mean` or `min`; group exclusions and seen movies are unions over people. `PlanRequest`: k 1-3, T 30-480, b 0-30, min_rating_count >= 0, locked IDs unique and at most k; invalid input raises ValueError at construction so it is never confused with "no lineup fits". Movie-minutes budget is T - (k - 1) * b with the full k, even when some movies are locked.
- Scoring (2026-12-13, Roadmap 7.3-7.4): `PreferenceScorer` computes U, A (mean or min), B, Q and S_int exactly with Fraction and rounds once, halves up (`floor(100*S + 1/2)`, not Python's round-half-even). mu comes from the full snapshot (`MovieRepository.rating_totals()`, Roadmap 7.4 default) = 353083/100836 = 3.5016; c = 20; weights 0.8/0.2. `score()` is defined from `explain()`, so the breakdown always matches the score. Per-person scores are kept as an ordered list of (name, U) pairs, not a name-keyed dict, so two people with the same name both count.
- Baselines (2026-12-16, Roadmap 8.4-8.5): `greedy_by_score` (order: score desc, runtime asc, ID asc) and `greedy_by_density` (exact Fraction score/minute desc, runtime asc, ID asc). Both take locked movies first, spend T - (k-1)*b minus locked runtimes, never undo a pick, and report "no lineup" if fewer than k fit. `index_candidates` is the shared input check: a repeated candidate ID or a locked ID that is not a candidate is a ValueError, not "no lineup". `PlanResult` keeps movies in ID order so results of different methods compare with ==; an empty result means no lineup.
- Oracle (2026-12-16, Roadmap 8.4): `tests/oracle.py` tries every k-subset and checks the complete lineup directly (contains all locked IDs; runtimes + (k-1)*b <= T). On purpose it does not use `movie_minutes_budget()` or lock preprocessing, so a bug there cannot be shared with the DP. Best = highest total score, then fewest movie minutes, then smallest ID tuple (Roadmap 7.5). Refuses more than 2,000,000 combinations so a test cannot hang. Test-only: not shipped in the package.
- DP planner, no locks yet (2026-12-16, Roadmap 8.3): `best_ids(movies, k, minutes)` keeps dp[c][t] = best (score, ascending ID tuple) for exactly c movies summing to exactly t minutes; movies in ascending ID order; c updated from k down to 1; same-state tie = higher score then smaller ID tuple; final scan over every t <= budget with key (score desc, t asc, IDs asc). Finding: only the c loop must run backwards. Row c reads only row c-1, so the t direction does not matter (the t-ascending mutant passes every test, an equivalent mutant); Roadmap 8.3 reverses both, which is safe but not required. Locks (2026-12-17, Roadmap 8.2): `dp_plan` places locked movies first, then runs `best_ids` on the other candidates with k_left = k - len(locked) and minutes_left = T - (k-1)*b - locked runtimes (breaks from the FULL k). Merging locked IDs back keeps the tie order: for equal-length sorted tuples the smaller one is the side holding the smallest element of their symmetric difference, and adding the same locked IDs does not change that difference (score and minutes shift by the same constant too).
- Candidate filter (2026-12-17, Roadmap 7.2): `build_candidates` removes a movie if anyone has seen it (union; `exclude_seen` can turn this off), if any of its genres is excluded by anyone (union; one excluded genre is enough), or if it has fewer than `min_rating_count` ratings; counted once at the first failed rule in the order seen -> excluded_genre -> few_ratings. Genre weight 0 only lowers the score. A locked movie that is unknown or filtered out raises `LockConflictError` (a ValueError) with the reason; a lock never overrides a filter.
- Candidate cap (my choice, 2026-12-17): **no cap** on planner candidates; all 9,054 eligible movies may be planned. Roadmap 7.1 suggested 2,000, which would have rejected the default request (3,592 candidates). Measured DP worst case (Claude's workspace, best of 3): 9,054 candidates, k=3, T=480 -> 1.48 s; 3,592 -> 0.53 s. This number goes into SPEC.
- demo-plan (2026-12-17): `python -m movietogether demo-plan --person "Alice:Comedy=4,Horror=0" --person "Bob:!Horror" --k 3 --budget 240 --break 15 [--lock ID] [--min-ratings 5] [--mode mean|min]` prints candidate counts, DP vs both greedies, the timeline (`PlanResult.timeline()`, breaks only between movies) and each chosen movie's score breakdown. Unknown genre names are an error (a typo would otherwise silently count as weight 2). Input errors (bad request values, lock conflicts, bad person specs, missing database) print `error: ...` and exit with code 2, no traceback.
- Mutation-testing note (2026-12-16): Python can reuse a stale .pyc when a mutated file has the same size and is edited within the same second; run mutation checks with PYTHONDONTWRITEBYTECODE=1 and __pycache__ removed.

## Open questions

- Python: my Mac venv is 3.12.2 (Anaconda); Claude's workspace is 3.10.12. Code must run on both until I pin one.
- Running tests on my Mac: `cd .../Final_Project/movietogether`, `source .venv/bin/activate`, then `python -m pytest -q 2>&1 | tee logs/pytest_mac.log`. Running from `Final_Project/` with the Anaconda `(base)` python fails with ImportError (2026-12-09): `logs/` is not there and the repo folder `movietogether/` is imported as an empty namespace package instead of the installed package.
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
- 2026-12-09 Mac `python -m pytest -q` (.venv, run from movietogether/): 21 passed (logs/pytest_mac.log).
- 2026-12-09 schema (Claude's Linux workspace, SQLite 3.37.2): `python -m pytest -q` -> 36 passed (15 new in tests/test_schema.py).
  - Mutation check: without STRICT, rating_x2 = 4.5 is accepted and stored as real; without `PRAGMA foreign_keys = ON`, a rating for nonexistent movie 999 is accepted. With both, each is rejected with IntegrityError.
  - STRICT stores lossless text/real as integer ('9' and 9.0 -> integer 9); '9.5', 'nine' and 4.5 are rejected.
- 2026-12-09 build (Claude's workspace, `--db` in its scratch folder, 10.7 s wall time): movies 9,742; eligible 9,054; genres 19; movie-genre pairs 22,050; ratings 100,836; database 6,565,888 bytes.
  - Exclusion reasons in dim_movie: is_movie 650, in_imdb 23, has_genres 14, valid_runtime 1 (same as the funnel). `PRAGMA foreign_key_check` empty; `PRAGMA integrity_check` ok.
  - Ratings: rating_x2 1..10, 610 users, 9,724 rated movies; 99,347 ratings are on eligible movies.
  - `python -m pytest -q`: 48 passed (12 new in tests/test_build.py).
  - Mutation check: building straight into the real database instead of the .tmp file makes both `test_bad_rating_fails_and_keeps_the_old_database` cases fail.
- 2026-12-09 Mac (.venv, from movietogether/): `python -m pytest -q` 48 passed (logs/pytest_mac.log); `python -m movietogether build` -> movies 9,742, eligible 9,054, genres 19, movie-genre pairs 22,050, ratings 100,836 (logs/build_mac.log); data/movietogether.db 6,565,888 bytes.
  - Claude's read-only check of that database: exclusion reasons match the funnel; foreign_key_check empty; integrity_check ok; build_info SHA-256 values equal data/raw/manifest.json; rules_version 2026-12-08.
- 2026-12-09 repository (Claude's workspace, reading the Mac-built data/movietogether.db): `eligible_movies()` returns 9,054 movies in 111 ms; `get(1)` 1 ms; 18 eligible movies have 0 ratings; `search("toy story")` -> movieIds 1, 3114, 78499.
  - Ratings on eligible movies: 99,347 when aggregated first; a direct join with the genre bridge counts 270,592 (2.72x). Toy Story: 215 ratings vs 1,075 with the direct join.
  - `python -m pytest -q`: 59 passed (11 new in tests/test_repository.py; the real-database test ran, not skipped).
  - Mutation check: a direct ratings x genres join fails `test_ratings_are_not_multiplied_by_genres`; an f-string LIKE instead of a `?` parameter fails `test_search_treats_input_as_text_not_sql`.
- 2026-12-13 Mac `python -m pytest -q -rs` (.venv, from movietogether/): 59 passed, 0 skipped, so the real-database test ran (logs/pytest_mac.log).
- 2026-12-13 rating means on the Mac-built database (Claude's workspace, read-only): all 100,836 ratings mean 3.5016 (sum rating_x2 706,166); the 99,347 ratings on eligible movies mean 3.4997; 3,592 eligible movies have at least 5 ratings.
- 2026-12-13 request models (Claude's workspace, Python 3.10.12, `PYTHONPATH=src python3 -m pytest -q`): 88 passed (29 new in tests/test_models.py). Mutation checks: accepting any `isinstance(weight, int)` lets `True` in and fails `test_preference_outside_0_to_4_integers_is_rejected[True]`; computing breaks from the remaining k instead of the full k fails `test_break_budget_uses_the_full_k`.
- 2026-12-13 Mac `python -m pytest -q` (.venv): 88 passed (logs/pytest_mac.log).
- 2026-12-13 scoring (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 97 passed (9 new in tests/test_scoring.py; real-database test ran).
  - Hand example (mu set to 3.5 in the test): Comedy|Romance, 10 ratings mean 4.0, weights Comedy 4 and 1 -> U 75 and 37.5, B 11/3, Q 70.37, S_int 5907 (mean) / 4407 (min).
  - Bug found before the first run: per-person scores in a dict keyed by name let two people called "Alice" (Comedy 4 and 0) collapse into one, giving A = 0 instead of 50; `test_same_names_are_still_counted_as_two_people` failed on that version and passes after the fix.
  - Mutation checks: Python round() fails `test_halves_round_up_not_to_even` (4.5 -> 4); always using the mean fails `test_hand_example_min_mode`; dropping the prior (B = raw mean) fails 3 tests including `test_few_ratings_are_pulled_toward_the_prior_more_than_many`.
  - Real data (group: Alice Comedy 4 / Horror 0, Bob all defaults): 9,054 movies scored in 0.157 s; S_int from 3,145 to 7,509 with only 1,614 distinct values, so ties are common. 203 eligible movies have a raw mean of exactly 5.0 and all have at most 2 ratings; e.g. movieId 148 (1 rating) gets B 3.573, Q 68.29, below Toy Story (215 ratings, mean 3.921, B 3.885, Q 75.23, S_int 5905).
- 2026-12-13 Mac `python -m pytest -q -rs` (.venv) after scoring: 97 passed (logs/pytest_mac.log).
- 2026-12-16 baselines (Claude's workspace, Python 3.10.12, `PYTHONPATH=src python3 -m pytest -q -rs`): 111 passed (14 new in tests/test_baselines.py).
  - Roadmap 8.5 A (K=2, T=200, b=0): score greedy picks movies 1+4 = 110; density greedy gets 160. Roadmap 8.5 B (K=2, T=120, b=0): density greedy picks 1+2 = 130; score greedy gets 200. Each greedy loses on one case. Blocked case (K=2, T=100: 90/100, 50/50, 50/50): both greedies return no lineup although 2+3 fits exactly.
  - Mutation checks (5, all caught after one test fix): ignoring breaks, returning a partial lineup, ignoring locks, and ID-only tie-breaks for each greedy. The first version of the tie test did not catch the ID-only tie-breaks because the shorter movie also had the smaller ID; it was split into two tests where the two rules disagree.
- 2026-12-16 oracle (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 121 passed (10 new in tests/test_oracle.py).
  - Hand cases: A -> movies 2+3 = 160; B -> 2+3 = 200; blocked -> 2+3 = 100.
  - 500 random small inputs (seed 507, N 0-8, k 1-3, random T, b and locks): oracle found a lineup in 258; every found lineup passes `assert_valid_lineup`; greedy was never better; a greedy lineup scored lower than the oracle 50 times and a greedy found nothing while the oracle did 7 times (counts over both greedies).
  - Mutation checks on the oracle itself (4, all caught): ignoring breaks, ignoring locks, tie-break without total minutes, choosing k-1 movies.
  - Scale (random runtimes 60-180, k=3, T=480, b=15): N=50 19,600 sets 0.024 s; N=100 161,700 sets 0.191 s; N=200 1,313,400 sets 1.534 s (about 8x per doubling of N, i.e. cubic). Combination counts: 3,592 eligible movies with >=5 ratings -> C(n,2) 6,449,436 and C(n,3) 7,717,825,080; all 9,054 -> C(n,3) 123,659,163,804. Estimate only, not run: at the N=200 rate (856,456 sets/s) C(3592,3) would take about 2.5 hours.
- 2026-12-16 DP planner without locks (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 130 passed (9 new in tests/test_planner.py).
  - Hand table (k=2, 60/3, 90/4, 60/4, T=150): movies 2+3 = 8. 1,000 random lock-free inputs (seed 2026): DP picks exactly the oracle's lineup every time; 525 have a lineup.
  - Mutation checks: c ascending fails 7 tests (hand table returns (3, 3): movie 3 used twice); same-state tie keeping larger IDs, scanning only t == budget, final tie without minutes, and ignoring breaks each fail >= 2 tests. t ascending passes all 9 (equivalent mutant, as predicted). A first version of the minutes-tie mutation crashed with IndexError instead of testing the rule; redone as key (-score, 0, IDs), it fails 2 tests.
  - Real data (ad hoc: 3,592 eligible movies with >= 5 ratings, group Alice Comedy 4 / Horror 0 + Bob defaults, T=240, b=15): k=2 DP 0.103 s -> 1288 This Is Spinal Tap (82 min, 7,509) + 1394 Raising Arizona (94 min, 7,496) = 15,005, 191 min; the oracle over all 6,449,436 pairs took 6.4 s and chose the same pair. Score greedy also 15,005; density greedy 13,778. k=3 DP 0.108 s -> 671 + 1256 + 3310 = 18,790, 73 + 69 + 68 + 30 break = 240 min exactly. Both greedies find NO lineup for k=3: the top two scores use 176 of 210 movie minutes, leaving 34, and the shortest eligible movie is 43 min.
- 2026-12-17 Mac `python -m pytest -q -rs` (.venv) after the lock-free DP: 130 passed (logs/pytest_mac.log).
- 2026-12-17 DP with locks (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 135 passed (5 new in tests/test_planner.py).
  - Hand case (k=3, T=240, b=15, movie 1 locked at 100 min): 110 minutes left -> lineup 1+2+4, 240 min; counting breaks from the remaining k would allow 125 min and pick 1+2+3 = 255 min.
  - 3,000 random inputs (seed 4242), 483 with locks (258 of those have a lineup): DP lineup equals the oracle's every time. The first version of the coverage guard asked for more than 500 lock inputs and failed at 483; lowered to 300 (a coverage guard, not a result).
  - Mutation checks: breaks from k_left, locked runtime not subtracted, DP still picking k movies, and locked movies left in the DP pool each fail at least one test. The last one was first caught only by the random test, so `test_locked_movie_is_not_picked_again` was added; it now fails on that mutant too.
  - Real data (same ad hoc 3,592 candidates and group, k=3, T=240, b=15): no lock 18,790 in 0.109 s; Toy Story (81 min) locked -> 1 + 1029 Dumbo (64) + 8507 Freaks (64) = 15,827, 239 min, 0.014 s. The lock costs 2,963 points.
- 2026-12-17 Mac `python -m pytest -q -rs` (.venv) after locks: 135 passed (logs/pytest_mac.log).
- 2026-12-17 DP time vs candidate count (Claude's workspace, group Alice Comedy 4 / Horror 0 + Bob defaults, b=15, best of 3): min ratings 0 -> 9,054 candidates: k=3 T=480 1.480 s, k=3 T=240 0.325 s, k=2 T=240 0.279 s; min 5 -> 3,592: 0.530 / 0.106 / 0.095 s; min 20 -> 1,291: 0.181 / 0.035 / 0.033 s; min 50 -> 449: 0.056 / 0.011 / 0.009 s.
- 2026-12-17 candidate filter + contract tests (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 159 passed (11 new in tests/test_candidates.py, 13 new in tests/test_contract.py).
  - Real database, one participant with no exclusions, default request (min 5 ratings): 3,592 candidates; removed few_ratings 5,462.
  - Contract (all four methods): T=214 no lineup and T=215 lineup 1+2 for two 100-min movies with b=15; k=2 never returns a single movie; 300 shuffled random inputs give identical results. DP: 1,000 random inputs, a longer T never lowered the best score.
  - Mutation checks: only the first person's exclusions (caught after adding a test with the excluding person listed second; the first test version missed it), seen as intersection, excluding only when all genres are excluded, `<=` threshold, and locks bypassing filters are each caught. DP processing movies in input order instead of ID order fails `test_shuffling_the_input_does_not_change_the_result[dp_plan]`.
- 2026-12-17 demo-plan (Claude's workspace, Python 3.10.12): `PYTHONPATH=src python3 -m pytest -q -rs` 168 passed (9 new in tests/test_demo.py).
  - `demo-plan --person "Alice:Comedy=4,Horror=0" --person "Bob:" --k 3 --budget 240 --break 15`: 3,592 of 9,054 candidates (few_ratings 5,462 removed); DP 18,790 points, 240 min, movies [671, 1256, 3310]; both greedies: no lineup found. Timeline 0:00-1:13 MST3K, break, 1:28-2:37 Duck Soup, break, 2:52-4:00 The Kid. MST3K breakdown: Alice 75.0, Bob 50.0, mean 62.5, 36 ratings, adjusted mean 3.49, quality 66.5, S 63.30.
  - `--person "Bob:!Horror" --lock 12` (Dracula: Dead and Loving It, Comedy|Horror) -> `error: locked movie 12 is filtered out: excluded_genre`, exit 2.
  - Mutation checks: break before the first movie, ignoring unknown genres, and not catching ValueError in the CLI are each caught.
