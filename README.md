# MovieTogether

A movie-night planner for a group of 1-4 people. Each person rates genres (0-4) and can
hard-exclude genres; the group sets how many movies (exactly k = 1-3), the total time
including breaks, and the break length. MovieTogether scores every eligible movie from a
real catalog (MovieLens ratings and genres joined with IMDb runtimes) and picks the
best lineup with an exact dynamic-programming planner, shown next to two greedy
baselines that can be wrong.

- What the system claims, the data contracts, the algorithm choice and the falsification
  test: [`SPEC.md`](SPEC.md)
- How I used an LLM while building it: [`AI_LOG.md`](AI_LOG.md)

## Requirements

- **Python 3.11 or newer** (tested on Python 3.12.2, macOS 15.5). Check with `python3 --version`.
- git, an internet connection, and about 250 MB of free disk space for the raw data.

Run every command below **from the repository root** (the folder that contains
`README.md`): data paths such as `data/raw/` are relative to it.

## 1. Install

```bash
git clone https://github.com/Crysta223355/SI507-movietogether.git
cd SI507-movietogether
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

This installs the package `movietogether` from `src/` plus the pinned dependencies in
`pyproject.toml` (requests, pandas, streamlit, and pytest for the tests).

## 2. Get the data and build the database

The raw data is not stored in the repository. These commands download it into
`data/raw/` (MovieLens `ml-latest-small`, about 1 MB, and IMDb `title.basics.tsv.gz`,
about 232 MB; IMDb updates this file daily, so its size and hash will differ slightly) and record each file's size and SHA-256 in `data/raw/manifest.json`:

```bash
python -m movietogether fetch --dataset movielens
python -m movietogether fetch --dataset imdb-basics
python -m movietogether build
```

`build` joins the two sources by IMDb ID, applies the eligibility rules in `SPEC.md`
section 2 and writes `data/movietogether.db`. It should end with:

```
movies                9,742
eligible              9,054
genres                   19
movie_genre_pairs    22,050
ratings             100,836
```

An existing file is never downloaded again unless you add `--force`.

## 3. Run the tests

```bash
python -m pytest
```

After `build`, all 193 tests should pass. Without the database, the 15 tests that read
the real data are skipped (178 passed, 15 skipped), so run step 2 first to test everything.

The falsification test from `SPEC.md` section 4 (the DP must pick exactly the same lineup
as brute force on thousands of random inputs) can be run on its own:

```bash
python -m pytest tests/test_planner.py -k oracle -v
```

## 4. Start the interface

```bash
python -m streamlit run app.py
```

The app opens at <http://localhost:8501> (open that address yourself if no browser
window appears). The repository's `.streamlit/config.toml` turns off Streamlit's
first-run email question, so the command does not stop to ask for an email. Stop the
app with `Ctrl+C`.

Set up the group in the sidebar (1-4 people, Love / Like / Dislike / Avoid genre lists,
hard exclusions, `mean` or `min`), then use the three tabs:

Each movie's score is shown as S_int / 100 (0-100); a lineup's total score is the sum of
S_int (see `SPEC.md` section 1). "Avoid" only lowers a genre's score; "Never show" removes it.

1. **Search a movie**: find a title, see its genres, runtime, ratings and how the rating
   mean is adjusted; mark it as seen or lock it into the plan.
2. **Group ranking**: the group's top movies with every person's score.
3. **Plan our night**: exactly k movies within the time budget, chosen by the DP, with a
   timeline, a score breakdown and the two greedy baselines for comparison.

The same planner also runs from the command line:

```bash
python -m movietogether demo-plan --person "Alice:Comedy=4,Horror=0" --person "Bob:" --k 3 --budget 240 --break 15
```

## Optional: reproduce the reports

```bash
python -m movietogether quality-report      # reports/quality_funnel.csv
python scripts/run_mutations.py             # reports/mutation_results.md (16 planted bugs)
python scripts/benchmark.py                 # reports/benchmark.md and .csv, about 3 minutes
```

## Repository layout

```
app.py                      Streamlit interface (three tabs)
src/movietogether/          fetch, ingest, quality, build, repository (data);
                            models, scoring, candidates, baselines, planner (algorithm);
                            explore, demo (interfaces)
tests/                      pytest suite; tests/oracle.py is the brute-force reference planner
scripts/                    mutation report and benchmark
reports/                    generated results used in SPEC.md
SPEC.md, AI_LOG.md          specification and LLM-use log
```

## Data sources

- MovieLens `ml-latest-small` from GroupLens (<https://grouplens.org/datasets/movielens/>),
  used under its research-use license.
- IMDb `title.basics.tsv.gz` from IMDb's non-commercial datasets
  (<https://developer.imdb.com/non-commercial-datasets/>), for personal, non-commercial use.
