"""Minimal benchmark on the real database; writes reports/benchmark.md and .csv.

1. Runtime vs number of candidates N (k=3, T=240, b=15): DP, exhaustive oracle
   (separate process, killed after ORACLE_TIMEOUT seconds), greedy. Where the
   oracle finishes, its score is compared with the DP's.
2. DP runtime vs budget T and vs k on all eligible movies.
3. Greedy vs DP on random real requests: how often greedy is worse or misses a
   lineup that exists, and by how much. The DP is the reference here because it
   matched the oracle on every small random input in tests/test_planner.py.

    python scripts/benchmark.py
"""

from __future__ import annotations

import csv
import math
import multiprocessing as mp
import platform
import random
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))   # tests/oracle.py is test-only code

from movietogether.baselines import greedy_by_density, greedy_by_score  # noqa: E402
from movietogether.candidates import build_candidates  # noqa: E402
from movietogether.models import GroupProfile, ParticipantProfile, PlanRequest  # noqa: E402
from movietogether.planner import dp_plan  # noqa: E402
from movietogether.repository import MovieRepository  # noqa: E402
from movietogether.scoring import PreferenceScorer  # noqa: E402

ORACLE_TIMEOUT = 10.0
SIZES = [10, 25, 50, 100, 200, 400, 800, 1600, 3200, 9054]
RANDOM_REQUESTS = 200


def best_of(fn, repeat=3):
    """Fastest of `repeat` runs (seconds) and the last result."""
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        times.append(time.perf_counter() - start)
    return min(times), result


def _oracle_child(cands, request, queue):
    import oracle
    oracle.MAX_COMBINATIONS = 10**15        # the timeout is the limit here, not the guard
    start = time.perf_counter()
    result = oracle.exhaustive_plan(cands, request)
    queue.put((time.perf_counter() - start, result.total_score))


def timed_oracle(cands, request):
    """(seconds, score), or None if it was still running after ORACLE_TIMEOUT."""
    ctx = mp.get_context("spawn")
    queue = ctx.Queue()
    proc = ctx.Process(target=_oracle_child, args=(cands, request, queue))
    proc.start()
    proc.join(ORACLE_TIMEOUT + 5)          # + process start-up time
    if proc.is_alive() or queue.empty():
        proc.terminate()
        proc.join()
        return None
    seconds, score = queue.get()
    return (seconds, score) if seconds <= ORACLE_TIMEOUT else None


def random_group(rng, genres):
    people = []
    for i in range(rng.randint(1, 4)):
        weights = {g: rng.randint(0, 4) for g in rng.sample(genres, 3)}
        excluded = {rng.choice(genres)} if rng.random() < 0.3 else set()
        people.append(ParticipantProfile(f"p{i}", weights, frozenset(excluded)))
    return GroupProfile(tuple(people), rng.choice(["mean", "min"]))


def main() -> None:
    with MovieRepository(ROOT / "data" / "movietogether.db") as repo:
        movies = repo.eligible_movies()
        scorer = PreferenceScorer.from_rating_totals(*repo.rating_totals())
    genres = sorted(set().union(*(m.genres for m in movies)))
    demo = GroupProfile((ParticipantProfile("Alice", {"Comedy": 4, "Horror": 0}), ParticipantProfile("Bob", {})))
    pool = list(build_candidates(movies, demo, PlanRequest(min_rating_count=0), scorer).candidates)
    rows, md = [], []

    md += ["## 1. Runtime vs number of candidates N (k=3, T=240, b=15)", "",
           f"Random subsets of the {len(pool):,} eligible movies (seed 507). Oracle limit {ORACLE_TIMEOUT:.0f} s.", "",
           "| N | C(N,3) sets | DP s | oracle s | greedy (score) s | DP score = oracle score |", "|---|---|---|---|---|---|"]
    request = PlanRequest(k=3, budget_minutes=240, break_minutes=15, min_rating_count=0)
    rng, oracle_on = random.Random(507), True
    for n in SIZES:
        cands = rng.sample(pool, n)
        dp_s, dp = best_of(lambda: dp_plan(cands, request))
        gr_s, _ = best_of(lambda: greedy_by_score(cands, request))
        oracle = timed_oracle(cands, request) if oracle_on else None
        oracle_text = "timeout" if oracle_on and oracle is None else ("not run" if oracle is None else f"{oracle[0]:.3f}")
        same = "-" if oracle is None else ("yes" if oracle[1] == dp.total_score else "NO")
        oracle_on = oracle_on and oracle is not None          # larger N would only be slower
        md.append(f"| {n:,} | {math.comb(n, 3):,} | {dp_s:.4f} | {oracle_text} | {gr_s:.4f} | {same} |")
        rows.append(["size", n, 3, 240, dp_s, oracle_text, gr_s, same])
        print(md[-1], flush=True)

    md += ["", f"## 2. DP runtime vs budget T and k (all {len(pool):,} movies, b=15)", "",
           "| k | T | DP s |", "|---|---|---|"]
    for k, t in [(3, 60), (3, 120), (3, 240), (3, 360), (3, 480), (1, 480), (2, 480)]:
        req = PlanRequest(k=k, budget_minutes=t, break_minutes=15, min_rating_count=0)
        dp_s, _ = best_of(lambda: dp_plan(pool, req))
        md.append(f"| {k} | {t} | {dp_s:.4f} |")
        rows.append(["budget", len(pool), k, t, dp_s, "", "", ""])
        print(md[-1], flush=True)

    stats = {name: {"found": 0, "worse": 0, "missed": 0, "gaps": []} for name in ("score", "density")}
    dp_found, rng = 0, random.Random(2026)
    for _ in range(RANDOM_REQUESTS):
        group = random_group(rng, genres)
        k = rng.randint(1, 3)
        req = PlanRequest(k=k, budget_minutes=rng.randint(60, 480), break_minutes=rng.choice([0, 10, 15, 30]))
        cands = build_candidates(movies, group, req, scorer).candidates
        best = dp_plan(cands, req)
        dp_found += best.found
        for name, method in (("score", greedy_by_score), ("density", greedy_by_density)):
            g, s = method(cands, req), stats[name]
            assert not g.found or (best.found and g.total_score <= best.total_score)
            s["found"] += g.found
            s["missed"] += best.found and not g.found
            if g.found and g.total_score < best.total_score:
                s["worse"] += 1
                s["gaps"].append(100 * (best.total_score - g.total_score) / best.total_score)
    md += ["", f"## 3. Greedy vs exact DP on {RANDOM_REQUESTS} random real requests", "",
           "Random 1-4 people (weights 0-4 on 3 random genres, 30% chance of one excluded genre), mean or min, "
           "k 1-3, T 60-480, b in {0, 10, 15, 30}, at least 5 ratings (seed 2026). "
           f"The DP found a lineup for {dp_found} of {RANDOM_REQUESTS}.", "",
           "| Greedy | found a lineup | worse than DP | missed a lineup that exists | mean gap when worse | max gap |",
           "|---|---|---|---|---|---|"]
    for name, s in stats.items():
        gaps = s["gaps"]
        mean_gap = f"{sum(gaps) / len(gaps):.1f}%" if gaps else "-"
        max_gap = f"{max(gaps):.1f}%" if gaps else "-"
        md.append(f"| {name} | {s['found']} | {s['worse']} | {s['missed']} | {mean_gap} | {max_gap} |")
        rows.append(["greedy_" + name, RANDOM_REQUESTS, "", "", s["found"], s["worse"], s["missed"], mean_gap])
        print(md[-1], flush=True)

    head = ["# Benchmark", "", f"Generated by `python scripts/benchmark.py` on {date.today().isoformat()}; "
            f"{platform.platform()}, Python {platform.python_version()}. Times are the fastest of 3 runs "
            "(oracle: 1 run). Machine-dependent: compare rows, not absolute values across machines.", ""]
    (ROOT / "reports" / "benchmark.md").write_text("\n".join(head + md) + "\n", encoding="utf-8")
    with open(ROOT / "reports" / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["part", "n", "k", "T", "a", "b", "c", "d"]] + rows)
    print("wrote reports/benchmark.md and reports/benchmark.csv")


if __name__ == "__main__":
    main()
