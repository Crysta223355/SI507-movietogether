# MovieTogether — SPEC

Status: **final, 2026-12-18.** Every number below comes from `PROGRESS.md`
("Measured results") or `reports/`; timings are from my Mac (macOS 15.5 arm64,
Python 3.12.2) unless marked otherwise. Each claim was checked against the submitted
code on 2026-12-18 (parameter limits in `models.py`, formulas in `scoring.py`, filters
in `candidates.py`, DP in `planner.py`, test names in `tests/`).

## 1. System claim

**Purpose.** Help a group of 1-4 people pick a movie night: exactly k movies (1-3) from a
real catalog that fit a total time budget including breaks, chosen to maximize an
explainable group score.

**Input.**
- A *group*: 1-4 participants. Each gives integer genre weights 0-4 (an unset genre counts
  as 2), hard-excluded genres, and movies already seen. Mode `mean` (average person) or
  `min` (least happy person), applied per movie.
- A *request* (`PlanRequest`): k in 1-3; total minutes T in 30-480, breaks included; break b
  in 0-30 minutes, only *between* movies; locked movie IDs (unique, at most k); minimum
  number of ratings (default 5). Invalid values raise `ValueError` when the request is built,
  so they are never confused with "no lineup fits".
- The catalog: `data/movietogether.db`, built from MovieLens small + IMDb title.basics
  (section 2).

**Output.** A `PlanResult`: exactly k distinct eligible movies (in ID order) containing every
locked movie, with total runtime + (k-1)·b <= T and the highest total score; or an empty
result meaning *no such lineup exists*. Ties: higher total score, then fewer total minutes,
then the smaller sorted ID tuple. The interfaces also show the timeline, each movie's score
breakdown, and both greedy baselines for comparison.

**Interfaces.** `python -m streamlit run app.py` with three interactions: (1) search a title and see its
details and rating adjustment, (2) rank movies for the group with every person's score,
(3) plan the night with the DP next to the greedy baselines. `python -m movietogether demo-plan`
prints the same plan as text.

**Score (integer, 0-10,000).** For movie m with genres G(m):
- U(p, m) = 25 · mean of p's weights over G(m) (0-100); A(m) = mean or min of U over the group.
- B(m) = (n·r + c·μ) / (n + c): the raw mean r of n ratings pulled toward the snapshot mean
  μ = 353,083 / 100,836 ≈ 3.5016 with c = 20; Q(m) = 100 · (B - 0.5) / 4.5.
- S_int = floor(100 · (0.8·A + 0.2·Q) + 0.5), computed exactly with `Fraction` and rounded once,
  halves up. The planner only sees S_int.

**Hard filters before scoring** (`candidates.py`): a movie is dropped if anyone has seen it,
if any of its genres is excluded by anyone, or if it has fewer ratings than the minimum.
Weight 0 only lowers a score. A locked movie that is filtered out raises `LockConflictError`;
a lock never overrides a filter. There is no candidate cap: all 9,054 eligible movies can be
planned (default request: 3,592 candidates).

## 2. Data contracts

Both sources are downloaded by `python -m movietogether fetch` (sha256 recorded in
`data/raw/manifest.json`) and joined by `python -m movietogether build`, which writes the
database in one transaction and swaps it in only if all counts check out.

### MovieLens `ml-latest-small` (GroupLens)
| File | Key | Fields used | Contract (checked 2026-11-29) |
|---|---|---|---|
| movies.csv | movieId (unique) | title, genres (`\|`-separated) | 9,742 rows; 34 `(no genres listed)` -> excluded |
| links.csv | movieId (unique) | imdbId (string) | 9,742 rows; every imdbId 7 characters, 7,589 start with "0", so it is never read as a number |
| ratings.csv | (userId, movieId) unique | rating | 100,836 rows, 610 users; 0.5-5.0 in 0.5 steps (stored as rating_x2 1-10); 1996-03-29 to 2018-09-24 |

A rating outside 0.5-5.0 in half steps or a duplicate (userId, movieId) stops the build with
its line number. Reading imdbId as an integer would match only 2,146 of 9,742 movies.

### IMDb `title.basics.tsv.gz` (non-commercial datasets)
| Key | Fields used | Contract |
|---|---|---|
| tconst (`tt` + at least 7 digits) | titleType, isAdult, runtimeMinutes | 13,005,213 data lines, read line by line with a plain tab split (the file uses no CSV quoting; `csv.reader` would break 30 records). A bad header, a line without 9 fields or a duplicate tconst stops the build. `\N` runtime = missing; no runtime is ever filled in. |

### Join and eligibility (`reports/quality_funnel.csv`)
Left join on IMDb ID, no fuzzy title matching. Each excluded movie is counted once, at the
first rule it fails:

raw 9,742 -> has_imdb_id 9,742 -> in_imdb 9,719 (-23) -> unique_imdb_id 9,719 -> valid_runtime
9,718 (-1) -> is_movie 9,068 (-650: video, tvMovie, short, ...) -> not_adult 9,068 -> has_genres
**9,054 eligible** (92.94% of raw).

Ratings are aggregated per movie *before* joining genres; a direct ratings x genres join would
count 270,592 ratings on eligible movies instead of 99,347 (2.72x). 18 eligible movies have
no ratings (B = μ for them).

## 3. DS&A decision: exact DP instead of greedy

**Problem.** Choose exactly k items maximizing total score with a runtime budget
B = T - (k-1)·b minus locked runtimes: a 0/1 knapsack with an exact-count constraint.

**Choice: dynamic programming** (`planner.py`). dp[c][t] = best (total score, ascending ID
tuple) using exactly c movies whose runtimes sum to exactly t, over the movies processed so
far. Movies are processed in ID order; for each movie c goes from k down to 1, so dp[c-1]
still holds values from before this movie and no movie is used twice (running c forward is
mutation #2 in `reports/mutation_results.md`, caught by 16 tests). The answer scans dp[k][t]
for every t <= B. Locked movies are placed first; the DP fills k - |locked| slots with the
remaining budget, breaks always counted from the full k.

**Alternatives.**
1. *Greedy by score* and *greedy by score per minute* (`baselines.py`): sort, take what fits,
   never undo. Fast, but not correct for this problem:
   - Counterexample A (k=2, T=200, b=0): greedy by score takes 150+50 min for **110**;
     the DP takes 100+100 min for **160**. Counterexample B: greedy by score/min gets 130 vs 200.
   - Real data, default group (Person A Comedy 4 / Horror 0, Person B neutral), k=3, T=240, b=15:
     both greedies find **no lineup** (the top two scores use 176 of 210 movie minutes, and the
     shortest eligible movie is 43 min); the DP finds 18,790 points in exactly 240 minutes.
   - 200 random real requests (`reports/benchmark.md` part 3): the DP found 160 lineups;
     greedy by score missed 35 of them and was worse on 5 more; greedy by score/min was worse
     on 156 (mean gap 8.9%, max 25.2%).
2. *Exhaustive search* (`tests/oracle.py`): try every k-subset. Correct by construction, so it is
   the test oracle, but C(N, k) explodes: C(9,054, 3) = 123,659,163,804 sets.

**Complexity** (N candidates, B movie-minutes budget, k <= 3):

| Method | Time | Space | Correct? |
|---|---|---|---|
| DP | O(N·k·B) state updates (ID tuples add a constant factor for k <= 3); pseudo-polynomial in B | O(k·B) | yes (matches the oracle) |
| Greedy (either) | O(N log N) sort + O(N) scan | O(N) | no (counterexamples above) |
| Exhaustive | O(C(N,k)·k) = O(N^k) | O(k) beyond the input | yes |

Before any of the three runs, the hard filters and the scorer touch every eligible movie
once: O(N·g·p) for g genres per movie and p <= 4 people (9,054 movies scored in 0.157 s,
Claude's workspace). This step is the same for all three methods.

**Measured** (`reports/benchmark.md`, k=3, T=240, b=15, oracle stopped after 10 s):
N=200: DP 0.0033 s, oracle 1.416 s; N=400 (10,586,800 sets): DP 0.0073 s, oracle **timeout**;
all 9,054 movies: DP 0.2066 s. DP and oracle scores agree at every N where the oracle finished.
DP time grows with T as predicted by B: all 9,054 movies, k=3: T=120 0.0072 s, T=240 0.2042 s,
T=480 0.9627 s (the worst case allowed by the request limits).

## 4. Falsification

> **The claim is false if, for any candidate set and valid request (any k in 1-3, T, b and
> locks), `dp_plan` returns a different lineup than the exhaustive oracle — highest total score,
> then fewest minutes, then smallest IDs — or a lineup that breaks the contract (not exactly k
> distinct candidates, a locked movie missing, or runtimes + (k-1)·b > T).**

Checked by `tests/test_planner.py::test_dp_equals_oracle_on_random_inputs_with_locks`
(3,000 random inputs, seed 4242, 483 with locks) and `...without_locks` (1,000 inputs,
seed 2026); every found lineup is also checked from scratch by `assert_valid_lineup`.
Boundary checks: `tests/test_contract.py::test_break_boundary_214_vs_215` (two 100-min movies,
b=15: T=214 no lineup, T=215 lineup) and `tests/test_explore.py::test_dp_finds_a_lineup_exactly_when_min_minutes_fits`.
Run: `python -m pytest tests/test_planner.py -k oracle -v`.

The tests themselves were checked by planting six bugs (`python scripts/run_mutations.py`):
all six are caught (`reports/mutation_results.md`).

## 5. Limits

- **Optimal only for the score model.** The DP is exact for S_int; whether S_int predicts what a
  group enjoys was not evaluated (no user study, no offline recommendation evaluation).
- **`min` mode is per movie.** It sums each movie's least-happy-person score; it does not
  maximize the least happy person's total over the whole night.
- **Genres are the only taste signal.** Two movies with the same genres and ratings get the same
  score; 9,054 movies scored for one group took only 1,614 distinct values, so the tie rules matter.
- **Catalog.** MovieLens small (610 users, ratings 1996-2018) is not a complete or current
  catalog; 650 matched titles are not IMDb `movie` titles and are excluded; runtimes are IMDb's
  single value, not a specific cut.
- **Oracle agreement is tested on small inputs** (at most 8 candidates in the random tests, up to
  N=200 on real data in the benchmark). Larger N relies on the DP argument plus these tests.
- **Pseudo-polynomial.** DP time grows with T; requests are limited to T <= 480 and k <= 3
  (0.9627 s worst measured case). Larger limits were not measured.
- **Local data.** Raw data and the database are not committed; `fetch` downloads about 232 MB
  (IMDb file 231,077,608 bytes) and `build` must run before the app or the real-data tests.
