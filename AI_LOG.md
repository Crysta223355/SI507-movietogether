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

