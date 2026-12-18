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

## 2026-12-13 — Day 2 start: request-side models

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Start Day 2: explain the whole day in plain words and then in technical terms, then write the first piece, the objects that describe a planning request (participants, group, constraints), with tests.
- **Kept:** The model's additions to `models.py`: `ParticipantProfile` (genre weights 0-4, unset genre counts as 2, hard-excluded genres and seen movies kept separate from low weights, weights copied so the caller's dict cannot change the profile), `GroupProfile` (1-4 people, `mean` or `min` mode, exclusions and seen movies combined as unions) and `PlanRequest` (k 1-3, T 30-480, b 0-30, unique locked IDs at most k, invalid values rejected at construction, `movie_minutes_budget()` = T - (k - 1) * b using the full k). All values follow Roadmap 7.1 and 8.2, so no new parameter choice was needed in this step.
- **Changed / rejected + why:** Nothing changed in this session.
- **Verification:** `PYTHONPATH=src python3 -m pytest -q` in Claude's workspace (Python 3.10.12): 88 passed (29 new in tests/test_models.py). Mutation checks on a copy of the code: allowing any `isinstance(weight, int)` lets `True` through and fails `test_preference_outside_0_to_4_integers_is_rejected[True]`; using the remaining k for breaks fails `test_break_budget_uses_the_full_k`. Not run on my Mac yet.

## 2026-12-13 — Day 2: scoring.py

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the scorer that turns a group's genre weights and a movie's ratings into the integer score the planner uses, with a hand-computed example and tests.
- **Kept:** The model's `scoring.py`: the Roadmap 7.3-7.4 formulas computed exactly with `Fraction` and rounded once at the end, halves rounded up; mu taken from the full snapshot through `MovieRepository.rating_totals()` (the Roadmap default for the local demo), c = 20, weights 0.8/0.2; `explain()` returns every term and `score()` is built from it, so the shown breakdown can never disagree with the score.
- **Changed / rejected + why:** The model's first version stored per-person scores in a dict keyed by name. Before running anything it noticed that two participants with the same name would overwrite each other, wrote `test_same_names_are_still_counted_as_two_people`, and the test failed on that version (A = 0 instead of 50 for two "Alice"s with Comedy 4 and 0). It changed the field to an ordered list of (name, score) pairs, and the test passes. Nothing else changed.
- **Verification:** My Mac (.venv): `python -m pytest -q` 88 passed before this step (logs/pytest_mac.log). Claude's workspace after scoring: 97 passed (9 new, real-database test ran). Mutation checks: Python `round()`, always-mean and no-prior each fail at least one test. Real data: mu = 3.5016; 9,054 movies scored in 0.157 s; S_int 3,145-7,509 with 1,614 distinct values; all 203 eligible movies with a raw 5.0 mean have at most 2 ratings, and one of them (movieId 148, 1 rating) gets Q 68.29, below Toy Story's 75.23. Scoring not yet run on my Mac.

## 2026-12-16 — Day 2: greedy baselines

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the two greedy baselines (highest score first, highest score per minute first), hand-trace the Roadmap counterexamples, and test them.
- **Kept:** The model's `baselines.py`: one shared greedy loop that takes locked movies first, spends the movie-minutes budget after breaks, never undoes a pick and reports no lineup if fewer than k movies fit; tie-breaks follow Roadmap 7.5 (shorter runtime, then smaller ID); score per minute compared as an exact Fraction; `index_candidates` treats repeated candidate IDs and locked IDs that are not candidates as input errors. Also kept the two small types added to `models.py` so every method returns the same thing: `ScoredMovie` (movie + S_int) and `PlanResult` (movies in ID order, empty = no lineup, total minutes including breaks). The three hand cases live in `tests/helpers.py` for reuse by the oracle and DP tests.
- **Changed / rejected + why:** The first tie-break test could not tell "shorter runtime, then ID" from "ID only", because in its example the shorter movie also had the smaller ID; the mutation run showed both ID-only versions passing. The model replaced it with two tests where the rules give different answers, and both mutations now fail. During the same run one mutation looked caught by the wrong test; the model traced it to Python reusing a stale .pyc (same file size, edited within one second), reran with bytecode writing off, and the mutation was caught by the expected test. No product code changed because of these findings.
- **Verification:** My Mac (.venv), 2026-12-13 after scoring: `python -m pytest -q -rs` 97 passed (logs/pytest_mac.log). Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 111 passed (14 new). Counterexample A: score greedy 110 vs 160; counterexample B: density greedy 130 vs 200; blocked case: both greedies find no lineup although one exists. Five mutations (no breaks, partial lineup, no locks, ID-only ties for each greedy) each fail at least one test. Not run on my Mac yet.

## 2026-12-16 — Day 2: exhaustive oracle

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the brute-force reference planner used to check the DP, hand-count the combinations in counterexample A, and test the oracle against the greedy baselines.
- **Kept:** The model's `tests/oracle.py`: it enumerates every k-subset and checks each complete lineup directly (all locked IDs present, runtimes plus breaks within T) instead of reusing `movie_minutes_budget()` or lock preprocessing, so it shares as little logic as possible with the planner it will check; ties follow Roadmap 7.5; it refuses more than 2,000,000 combinations. Also kept `assert_valid_lineup` (the planner contract checked from scratch) and `random_instance` in `tests/helpers.py`, and the random test's own check that its inputs really produce cases where greedy is worse or misses a lineup.
- **Changed / rejected + why:** The first run of `tests/test_oracle.py` failed at collection because one parametrized test used `request` as a parameter name, which pytest reserves for its built-in fixture; renamed to `req`, no logic changed. Nothing else changed.
- **Verification:** Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 121 passed (10 new). 500 random inputs (seed 507): oracle found 258 lineups, all valid; greedy never beat it, scored lower 50 times and missed an existing lineup 7 times. Four mutations of the oracle (no breaks, no locks, tie without minutes, k-1 movies) each fail at least one test. Timing for k=3: N=50 0.024 s, N=100 0.191 s, N=200 1.534 s; C(3592,3) = 7,717,825,080, which at the measured rate would be about 2.5 hours (estimate, not run). Not run on my Mac yet.

## 2026-12-16 — Day 2: DP planner (without locked movies)

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the exact DP planner without locked movies, hand-trace a small dp table including why the count loop runs backwards, and compare it with the oracle.
- **Kept:** The model's `planner.py`: `best_ids` with dp[c][t] holding (total score, ascending ID tuple) for exactly c movies and exactly t minutes, movies processed in ID order, c updated from k down to 1, ties at the same cell broken by smaller ID tuple and the final choice scanned over every t within budget (score, then minutes, then IDs); `dp_plan` uses the same input check as the other methods and the movie-minutes budget after breaks. Locks raise NotImplementedError until the next step.
- **Changed / rejected + why:** The model's explanation corrected one detail of Roadmap 8.3: only the count loop must run backwards, because row c is read only from row c-1; the time loop direction does not matter. It predicted that reversing the time loop would be an equivalent mutant, and the mutation run confirmed it (all 9 planner tests pass), while reversing the count loop fails 7 tests. The code keeps both loops backwards as in the Roadmap. One mutation was first written so that it crashed with IndexError rather than testing the tie rule; the model redid it properly and it was caught.
- **Verification:** Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 130 passed (9 new); 1,000 random lock-free inputs give exactly the oracle's lineup. Mutations: count loop ascending, same-cell tie with larger IDs, scanning only the full budget, final tie without minutes and ignoring breaks are each caught. Real data (3,592 eligible movies with >= 5 ratings, T=240, b=15): k=2 DP 0.103 s, same pair as the 6.4 s oracle over 6,449,436 pairs (15,005 points); k=3 DP 0.108 s finds 18,790 points in exactly 240 minutes while both greedies find no lineup. Not run on my Mac yet.

## 2026-12-17 — Day 2: DP planner with locked movies

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Add locked movies to the DP planner following Roadmap 8.2, hand-compute the remaining count and budget, and check it against the oracle with random locked inputs.
- **Kept:** The model's `dp_plan`: locked movies go in first, the existing `best_ids` DP fills k - len(locked) slots from the other candidates with T - (k-1)*b - locked runtimes, and breaks are always counted from the full k. The DP itself did not change. Kept the model's argument that merging locked IDs back does not change the tie order (equal-length sorted tuples are ordered by the smallest element of their symmetric difference, which the shared locked IDs do not affect), backed by the oracle comparison.
- **Changed / rejected + why:** The first run failed only on the model's own coverage guard: it expected more than 500 of 3,000 random inputs to have locks and got 483; the DP matched the oracle on all 3,000. The guard was lowered to 300 with a comment that it checks coverage, not correctness. A mutation leaving locked movies in the DP pool was at first caught only by the random test, so the model added `test_locked_movie_is_not_picked_again` to catch that bug directly.
- **Verification:** My Mac (.venv), 2026-12-17 before this step: `python -m pytest -q -rs` 130 passed (logs/pytest_mac.log). Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 135 passed (5 new). 3,000 random inputs (seed 4242, 483 with locks): DP equals the oracle every time. Four lock mutations (breaks from k_left, locked runtime not subtracted, picking k instead of k_left, locked movies left in the pool) are each caught. Real data, k=3, T=240, b=15: no lock 18,790 points in 0.109 s; Toy Story locked gives 15,827 points, 239 minutes, 0.014 s. Not run on my Mac yet.

## 2026-12-17 — Stage A: candidate filter and contract tests

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Write the hard-filter layer that builds planner candidates (excluded genres, seen movies, minimum ratings, lock conflicts) and the remaining Roadmap 13.2 contract tests (break boundary 214/215, exactly k, input order, budget monotonicity).
- **Kept:** The model's `candidates.py`: exclusions and seen movies combined over all participants, one excluded genre is enough to remove a movie, each removed movie counted once at its first failed rule, weight 0 never removes a movie, and a locked movie that is unknown or filtered out raises `LockConflictError` with the reason instead of bypassing the filter. Kept `tests/test_contract.py`, which runs the boundary, exactly-k and shuffle tests on all four methods.
- **Changed / rejected + why:** The model measured DP time on the real data before writing the filter and asked me to choose the candidate cap. I chose no cap (all 9,054 eligible movies) over the Roadmap's 2,000, because 2,000 would reject the default request with 3,592 candidates, and the measured worst case (9,054 movies, k=3, T=480) is 1.48 s. The model removed an unused parameter from `filter_reason`. Its first group-filter test missed the "only the first person's exclusions" mutation because the excluding person was listed first; it added a case with that person listed second, which now catches it.
- **Verification:** My Mac (.venv) before this step: `python -m pytest -q -rs` 135 passed (logs/pytest_mac.log). Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 159 passed (24 new). Real database default request: 3,592 candidates, 5,462 removed for too few ratings. DP time: 9,054 candidates k=3 T=480 1.480 s; 3,592 -> 0.530 s. Five filter mutations and one DP mutation (input order instead of ID order) are each caught. Not run on my Mac yet.

## 2026-12-17 — Stage A: demo-plan command

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Add a `demo-plan` command that runs the whole pipeline on the real database (filter, score, DP) and prints the DP next to both greedy baselines, with the timeline and score explanations.
- **Kept:** The model's `demo.py` (`parse_person` with `Genre=0..4` and `!Genre` for a hard exclusion, `run_demo` returning the report text so it can be tested), `PlanResult.timeline()` in `models.py` (Roadmap section 9 puts the timeline on PlanResult, so the Streamlit page can reuse it), and the CLI rule that input errors print `error: ...` with exit code 2 instead of a traceback. Unknown genre names are rejected with the list of valid genres, because a typo would otherwise silently count as the default weight 2.
- **Changed / rejected + why:** The model's first command-line test accepted either success or an error for a lock request, so it checked almost nothing; after re-reading it, the model replaced it with a fixed conflict (Bob excludes Horror, movie 12 is Comedy|Horror) that must print the exact error and exit with code 2. Nothing else changed.
- **Verification:** Claude's workspace: `PYTHONPATH=src python3 -m pytest -q -rs` 168 passed (9 new). `demo-plan` with Alice (Comedy 4, Horror 0) and Bob, k=3, T=240, b=15: 3,592 candidates; DP 18,790 points in 240 minutes (movies 671, 1256, 3310); both greedies found no lineup. Lock conflict prints `error: locked movie 12 is filtered out: excluded_genre`, exit 2. Three demo mutations (break before the first movie, unknown genres ignored, ValueError not caught) are each caught. Not run on my Mac yet; commit and push not done yet.

## 2026-12-17 — Stage A: commit Day 2 and mutation report

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Check my Mac test run, commit and push, then record the Roadmap 13.3 planted-bug checks (breaks not counted, DP loop forward, at most k, hard exclusion off) as a report in `reports/`.
- **Kept:** The model's `scripts/run_mutations.py`, which regenerates `reports/mutation_results.md` instead of a hand-written table: each mutation is a one-line change applied to a temporary copy (the original text must occur exactly once, so a mutation can never silently miss its target), the full suite runs with bytecode writing off (the stale .pyc problem from 2026-12-16), and the report lists every failing test. Besides the four Roadmap mutations it includes a lock bypassing the filters and a final tie-break without minutes.
- **Changed / rejected + why:** Nothing changed in this session. The model checked that each mutation was caught by the test it was meant for, not just by some test, and pointed out that under "breaks not counted" the oracle's 214/215 case still passes, because the oracle computes breaks independently.
- **Verification:** My Mac (.venv): `python -m pytest -q -rs` 168 passed; `demo-plan` gave the same report as Claude's workspace; commit b3a3afc (19 files, no data/ or logs/) pushed to origin/main. Claude's workspace: `python3 scripts/run_mutations.py` in 15.3 s, unmutated suite 168 passed, all 6 mutations caught (14, 12, 10, 6, 4 and 3 failing tests). Not yet run on my Mac.

## 2026-12-17 — Stage A: minimal benchmark

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Check the Mac mutation run and push, then write the minimal benchmark: DP vs exhaustive search over growing N with a timeout, DP time vs T and k, and how often and by how much the greedy baselines lose on real requests.
- **Kept:** The model's `scripts/benchmark.py`: the oracle runs in its own process and is really stopped after 10 s, so "timeout" is measured rather than estimated; DP and oracle scores are compared wherever the oracle finishes; greedy quality is measured on 200 random real requests (random groups, exclusions, k, T and breaks) against the DP. Output goes to `reports/benchmark.md` and `.csv` with the machine and Python version, and the Mac run is the official one.
- **Changed / rejected + why:** Plots were left out for now, following the Sprint cut order (tables are enough for SPEC and the video; plots only if Stage B leaves time). When the T sweep was not proportional to T (4.5x time for 2.1x budget between T=240 and 480), the model measured the real inner-loop work (sum of B - runtime + 1 over movies: 3.3x) instead of claiming linear growth, and the explanation in PROGRESS uses those numbers.
- **Verification:** My Mac: `python scripts/run_mutations.py` all 6 caught, report dated 2026-12-17, commit 481c1e4 pushed. Claude's workspace benchmark (not the official run): oracle 9.651 s at N=400 and timeout at N=800 while DP took 0.0124 / 0.0240 s; DP 0.3288 s at N=9,054; DP equals the oracle at every N up to 400. DP vs T on 9,054 movies: 0.0072 s (T=60) to 1.4557 s (T=480). 200 random requests: score greedy missed 35 of 160 existing lineups; density greedy was worse on 156 of 160, mean gap 8.9%, max 25.2%. Official run on my Mac (macOS 15.5, Python 3.12.2; logs/benchmark_mac.log; commit 2c211d5 pushed; pytest 168 passed): oracle 1.416 s at N=200 and a timeout already at N=400, where the DP took 0.0073 s; DP 0.2066 s at N=9,054 and 0.9627 s at T=480; DP equals the oracle at every N up to 200; greedy results identical to the trial run.

## 2026-12-17 — Stage B: Streamlit interface and SPEC draft

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Start Stage B: build the Streamlit interface with three interactions (search + detail, group ranking, plan the night with the DP), test it, and write the SPEC.md draft.
- **Kept:** The model's split into `src/movietogether/explore.py` (all logic, tested without a browser) and a thin `app.py`: rankings use the planner's hard filters and the Roadmap 7.5 tie order; `min_minutes_needed` turns "no lineup" into "the shortest lineup needs X minutes", with a test that the DP finds a lineup exactly when that number fits T (2,000 random inputs); the detail view's adjusted mean comes from a new `PreferenceScorer.rating_terms`, which `explain()` now uses too, so the page has no formula of its own. In the app I kept: a plan is shown only for the inputs it was computed for; greedy misses are labelled `greedy_failed_to_construct`; the default group equals the demo-plan group so the page can be checked against the command line (18,790 points). I kept the SPEC draft's four sections plus Limits, with numbers taken only from PROGRESS.md and `reports/`. I added `streamlit` to the dependencies (unpinned until Stage C).
- **Changed / rejected + why:** The first AppTest run found two bugs in the model's `app.py`: the ranking table read `m.title` from a `ScoredMovie` (fixed to `m.movie.title`), and the saved plan used session key "plan", which Streamlit gives to the button with key="plan", so the button's value overwrote it (moved to `last_plan`). The Data page was not built, following the Sprint cut order.
- **Verification:** Claude's workspace (Python 3.10.12, streamlit 1.65.0): `PYTHONPATH=src python3 -m pytest -q -rs` 181 passed (13 new). AppTest plan with the default group: 18,790 points, 240 of 240 minutes, both greedies `greedy_failed_to_construct`. Six mutations (ranking by ID only, min minutes without breaks or ignoring locks, ranking without filters, stale plan shown, greedy label hidden) each fail at least one test. My Mac (.venv, Python 3.12.2, streamlit 1.68.0), 2026-12-18: `python -m pip install -e ".[dev]"` installed streamlit; `python -m pytest -q -rs` 181 passed (logs/pytest_mac.log); `python -m streamlit run app.py` started on localhost:8501 with no errors in logs/streamlit_run.log, and I clicked through the five browser checks (search, ranking, plan, stale result hidden, Toy Story lock).

## 2026-12-18 — Stage C: SPEC final check, README, pinned dependencies

- **Tool / model:** Claude (Opus 5.5), linked to my project folder.
- **Asked:** Start Stage C: check every SPEC.md claim against the code and finish it, write README.md with the exact install / data / test / interface commands, and pin the dependency versions.
- **Kept:** The SPEC check: limits, formulas, filters, the DP description, test names, seeds and benchmark numbers all matched the code and `reports/`; the model marked SPEC final, changed the interface command to `python -m streamlit run app.py`, updated the mutation count for the DP loop to the new suite, and added the filter + scoring step (O(N·g·p)) that all three methods share. The README with step-by-step commands, the expected `build` counts, the 181 vs 169 + 12 skipped explanation and the falsification test command. Pins taken from my Mac environment (requests 2.34.2, pandas 3.1.1, streamlit 1.68.0, pytest 9.2.0). A repo-level `.streamlit/config.toml` that turns off Streamlit's first-run email prompt, so a grader's `streamlit run` does not wait for input. "Invariants:" sections added to the docstrings of `Movie`, `ParticipantProfile`, `GroupProfile`, `PlanRequest` and `PlanResult`, because the Final Deliverables ask for a domain class with its invariants stated in docstrings and `Movie` only enforced them in code.
- **Changed / rejected + why:** Pinning to streamlit 1.68.0 failed in the model's Python 3.10 workspace: streamlit 1.66+ (and pandas 3) require Python 3.11+. So `requires-python` went from >=3.10 to >=3.11 and the README says Python 3.11 or newer, instead of pinning older versions that I never ran on my Mac; the model then tested in a new Python 3.12 venv. Rerunning `scripts/run_mutations.py` on the 181-test suite showed a bug from Stage B: the script copied only src/ and tests/, so the five `test_app.py` tests errored in the "unmutated" run, and the script still treated that run as clean because it only looked for FAILED lines. It now copies `app.py` and counts ERROR as a failure; the unmutated run is 181 passed and all 6 mutations are still caught. The `candidates.py` docstring now quotes the Mac DP time (0.96 s) instead of the earlier workspace time.
- **Verification:** Claude's workspace, Python 3.12.16 with the pinned versions: working tree 181 passed; a `git clone` of d1d5c43 without data 169 passed, 12 skipped; README dry run on a copy (raw files copied because the workspace cannot download): install OK, build 9.26 s with counts 9,742 / 9,054 / 19 / 22,050 / 100,836, pytest 181 passed, `streamlit run` health check ok, `demo-plan` 18,790 points as before; `python scripts/run_mutations.py` unmutated 181 passed, all 6 caught (18 / 16 / 12 / 8 / 5 / 3 failing tests). Not yet run on my Mac; clean clone on my Mac not yet done.
