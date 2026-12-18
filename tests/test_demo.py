"""demo-plan: argument parsing, timeline, and the command on the real database."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from helpers import sm

from movietogether.demo import parse_person, run_demo
from movietogether.models import GroupProfile, PlanRequest, PlanResult

ROOT = Path(__file__).resolve().parents[1]
REAL_DB = ROOT / "data" / "movietogether.db"
needs_db = pytest.mark.skipif(not REAL_DB.exists(), reason="run `python -m movietogether build` first")


def test_parse_person_weights_and_exclusions():
    p = parse_person("Alice: Comedy=4, Horror=0, !War")
    assert p.name == "Alice"
    assert p.weights == {"Comedy": 4, "Horror": 0}
    assert p.excluded_genres == {"War"}
    assert parse_person("Bob:").weights == {}


@pytest.mark.parametrize("bad", [":Comedy=4", "Alice:Comedy", "Alice:Comedy=high", "Alice:Comedy=5"])
def test_parse_person_rejects_bad_specs(bad):
    with pytest.raises(ValueError):
        parse_person(bad)


def test_timeline_puts_breaks_only_between_movies():
    result = PlanResult("dp", (sm(3, 68, 1), sm(1, 73, 1), sm(2, 69, 1)), 15)
    rows = [(start, end, None if m is None else m.movie_id) for start, end, m in result.timeline()]
    assert rows == [(0, 73, 1), (73, 88, None), (88, 157, 2), (157, 172, None), (172, 240, 3)]
    assert rows[-1][1] == result.total_minutes
    assert PlanResult("dp", (), 15).timeline() == []


@needs_db
def test_unknown_genre_is_an_error_not_a_silent_default():
    group = GroupProfile((parse_person("Alice:Comdy=4"),))
    with pytest.raises(ValueError, match="Comdy"):
        run_demo(REAL_DB, group, PlanRequest())


@needs_db
def test_report_on_real_database():
    group = GroupProfile((parse_person("Alice:Comedy=4,Horror=0"), parse_person("Bob:")))
    text = run_demo(REAL_DB, group, PlanRequest(k=3, budget_minutes=240, break_minutes=15))
    assert "Candidates: 3,592 of 9,054" in text
    assert "DP (exact)          18,790 points  240 min  movies [671, 1256, 3310]" in text
    assert "Greedy by score     no lineup found" in text
    assert "2:52-4:00  Kid, The (1921)" in text


@needs_db
def test_command_line_prints_input_errors_with_exit_code_2():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))

    def cli(*args):
        return subprocess.run([sys.executable, "-m", "movietogether", "demo-plan", *args],
                              cwd=ROOT, env=env, capture_output=True, text=True)

    # Movie 12 (Dracula: Dead and Loving It) is Comedy|Horror, and Bob hard-excludes Horror.
    conflict = cli("--person", "Bob:!Horror", "--lock", "12")
    assert conflict.returncode == 2
    assert conflict.stderr.strip() == "error: locked movie 12 is filtered out: excluded_genre"
    bad_k = cli("--k", "4")
    assert bad_k.returncode == 2 and bad_k.stderr.startswith("error: k must be")
    ok = cli("--k", "1", "--budget", "120")
    assert ok.returncode == 0 and "Traceback" not in ok.stderr


@needs_db
def test_report_labels_each_greedy_correctly():
    # k=2 for the default group: greedy by score matches the DP, greedy by score/min is worse.
    group = GroupProfile((parse_person("Alice:Comedy=4,Horror=0"), parse_person("Bob:")))
    text = run_demo(REAL_DB, group, PlanRequest(k=2, budget_minutes=240, break_minutes=15))
    assert "DP (exact)          15,005 points  191 min  movies [1288, 1394]" in text
    assert "Greedy by score     15,005 points  191 min  movies [1288, 1394]" in text
    assert "Greedy by score/min 13,778 points  162 min  movies [3310, 7934]" in text


@needs_db
def test_command_line_reads_every_option_in_the_readme():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    out = subprocess.run([sys.executable, "-m", "movietogether", "demo-plan",
                          "--person", "Alice:Comedy=4", "--k", "2", "--budget", "200", "--break", "20",
                          "--min-ratings", "10", "--mode", "min"],
                         cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "Request: k=2, budget 200 min, break 20 min, locked [], mode min" in out.stdout
