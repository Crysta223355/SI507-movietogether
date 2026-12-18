"""Run the planted-bug (mutation) checks and write reports/mutation_results.md.

Each mutation copies src/, tests/ and app.py into a temporary folder, replaces exactly one
line of code (the replaced text must occur exactly once), runs the full pytest
suite there and records which tests fail. A mutation is "caught" if at least one
test fails. The real source files are never modified.

    python scripts/run_mutations.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "mutation_results.md"

# (name, file, original text, mutated text, what should catch it)
MUTATIONS = [
    ("Breaks not counted", "src/movietogether/models.py",
     "return self.budget_minutes - (self.k - 1) * self.break_minutes", "return self.budget_minutes",
     "break boundary 214/215; DP vs oracle"),
    ("DP count loop runs forward (a movie can be reused)", "src/movietogether/planner.py",
     "for c in range(k, 0, -1):", "for c in range(1, k + 1):",
     "hand table; a movie is never used twice"),
    ("At most k instead of exactly k", "src/movietogether/planner.py",
     "for t, state in enumerate(dp[k]):", "for t, state in ((t, s) for row in dp[1:] for t, s in enumerate(row)):",
     "exactly k, not at most k"),
    ("Hard genre exclusion turned off", "src/movietogether/candidates.py",
     "if movie.genres & excluded:", "if False:",
     "hard-filter tests"),
    ("A lock bypasses the hard filters", "src/movietogether/candidates.py",
     "if reasons[movie_id] is not None:", "if False:",
     "a lock never overrides a hard filter"),
    ("Final tie-break ignores total minutes", "src/movietogether/planner.py",
     "key = (-state[0], t, state[1])", "key = (-state[0], 0, state[1])",
     "tie tests; DP vs oracle"),
    # Added after the Stage C self-audit: each of these survived the suite until a test was added.
    ("Group mean replaced by the median", "src/movietogether/scoring.py",
     'a = sum(values, Fraction(0)) / len(values) if group.mode == "mean" else min(values)',
     'a = __import__("statistics").median(values) if group.mode == "mean" else min(values)',
     "mean of three people"),
    ("Score rounded with round() (halves to even)", "src/movietogether/scoring.py",
     "s_int = to_int_score(PREFERENCE_WEIGHT * a + QUALITY_WEIGHT * q)",
     "s_int = round(100 * (PREFERENCE_WEIGHT * a + QUALITY_WEIGHT * q))",
     "an exact half rounds up"),
    ("Same-cell tie compares ID sums first", "src/movietogether/planner.py",
     "if old is None or new[0] > old[0] or (new[0] == old[0] and new[1] < old[1]):",
     "if old is None or new[0] > old[0] or (new[0] == old[0] and (sum(new[1]), new[1]) < (sum(old[1]), old[1])):",
     "sorted ID tuple, not ID sum"),
    ("DP keeps only the top 2,000 movies by score", "src/movietogether/planner.py",
     "rest = [m for i, m in by_id.items() if i not in locked_ids]",
     "rest = sorted((m for i, m in by_id.items() if i not in locked_ids), key=lambda m: (-m.score, m.movie_id))[:2000]",
     "all 9,054 movies, no cap (real database)"),
    ("Greedy labels swapped in demo-plan", "src/movietogether/demo.py",
     '("Greedy by score", greedy_by_score(pool.candidates, request)),',
     '("Greedy by score", greedy_by_density(pool.candidates, request)),',
     "each greedy under its own name (real database)"),
    ("--break option renamed", "src/movietogether/__main__.py",
     'plan_cmd.add_argument("--break", dest="break_minutes"',
     'plan_cmd.add_argument("--gap", dest="break_minutes"',
     "every option in the README command"),
    ("Field count checked only on wanted IMDb lines", "src/movietogether/ingest.py",
     "if len(fields) != len(IMDB_COLUMNS):",
     "if len(fields) != len(IMDB_COLUMNS) and fields[0] in wanted:",
     "a broken unwanted line stops the read"),
    ("Build count check turned off", "src/movietogether/build.py",
     'if counts["movies"] != stages[0][1] or counts["eligible"] != stages[-1][1]:',
     "if False:",
     "counts that disagree keep the old database"),
    ("fetch --force ignored", "src/movietogether/fetch.py",
     "if target.exists() and not force:", "if target.exists():",
     "force downloads again"),
    ("Adult titles reach not_adult before is_movie", "src/movietogether/quality.py",
     "if movie.imdb.title_type not in ELIGIBLE_TITLE_TYPES:",
     'if movie.imdb.title_type not in ELIGIBLE_TITLE_TYPES and movie.imdb.is_adult == "0":',
     "rule order: is_movie before not_adult"),
]


def run_suite(folder: Path) -> tuple[str, list[str]]:
    """Run pytest in `folder`; return the summary line and the failing test IDs."""
    env = dict(os.environ, PYTHONPATH=str(folder / "src"), PYTHONDONTWRITEBYTECODE="1")
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                         cwd=folder, env=env, capture_output=True, text=True).stdout
    # ERROR counts too: a test that cannot even start (e.g. a missing file) is not a pass.
    failed = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", out, flags=re.M)))
    summary = out.strip().splitlines()[-1] if out.strip() else "no output"
    return summary, failed


def copy_project(dest: Path) -> None:
    for part in ("src", "tests"):
        shutil.copytree(ROOT / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "app.py", dest / "app.py")   # tests/test_app.py drives the real app.py
    db = ROOT / "data" / "movietogether.db"
    if db.exists():   # so the real-database tests run instead of skipping
        (dest / "data").mkdir()
        shutil.copy2(db, dest / "data" / db.name)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base"
        copy_project(base)
        baseline, base_failed = run_suite(base)
        if base_failed:
            sys.exit(f"unmutated suite fails, fix that first: {base_failed}")
        rows = []
        for name, rel, old, new, expect in MUTATIONS:
            work = Path(tmp) / f"m{len(rows)}"
            shutil.copytree(base, work)
            path = work / rel
            text = path.read_text(encoding="utf-8")
            if text.count(old) != 1:
                sys.exit(f"{name}: expected exactly one match of {old!r} in {rel}")
            path.write_text(text.replace(old, new), encoding="utf-8")
            summary, failed = run_suite(work)
            rows.append((name, rel, old, new, expect, summary, failed))
            print(f"{'CAUGHT ' if failed else 'MISSED '} {name}: {summary}")
    lines = [f"# Mutation results", "",
             f"Generated by `python scripts/run_mutations.py` on {date.today().isoformat()}.",
             f"Unmutated suite: {baseline}.", "",
             "| # | Planted bug | One-line change | Expected to be caught by | Result | Failing tests |",
             "|---|---|---|---|---|---|"]
    for i, (name, rel, old, new, expect, summary, failed) in enumerate(rows, 1):
        tests = "<br>".join(f"`{t.split('::', 1)[1]}`" for t in failed) or "none"
        verdict = f"caught ({summary})" if failed else f"**missed** ({summary})"
        lines.append(f"| {i} | {name} | `{Path(rel).name}`: `{old}` -> `{new}` | {expect} | {verdict} | {tests} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
