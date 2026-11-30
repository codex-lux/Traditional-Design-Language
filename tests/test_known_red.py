"""The known-red list (ruled by Lucas, 30 Nov 2026) and the hook that reads it.

A pin that names a test that does not exist pins nothing, and a hook that turned a pinned failure
into a PASS would be a green tick on a known defect. So the list is held to the tree, and the hook
is driven end to end in a child pytest pointed at a list of its own."""
import ast
import json
import os
import subprocess
import sys
import textwrap

from conftest import ROOT, known_red_verdict, load_known_red

LIST = os.path.join(ROOT, "tests", "fixtures", "known_red.json")


def test_every_pinned_row_names_a_test_in_the_tree_and_says_why():
    doc = json.load(open(LIST, encoding="utf-8"))
    assert doc["ruled"] and doc["how"]
    ids = [r["id"] for r in doc["rows"]]
    assert ids and len(ids) == len(set(ids)), "a row pinned twice"
    for r in doc["rows"]:
        assert r["why"].strip(), r["id"]
        path, _, rest = r["id"].partition("::")
        assert os.path.isfile(os.path.join(ROOT, path)), r["id"]
        names = rest.split("[")[0].split("::")
        tree = ast.parse(open(os.path.join(ROOT, path), encoding="utf-8").read())
        scope = tree.body
        for n in names:
            hit = [d for d in scope if isinstance(d, (ast.FunctionDef, ast.ClassDef)) and d.name == n]
            assert hit, f"{r['id']}: no {n} in {path}"
            scope = hit[0].body


def test_the_verdict_is_xfail_for_a_pinned_failure_and_nothing_for_anything_else():
    k = {"tests/t.py::a": "why"}
    assert known_red_verdict(k, "tests/t.py::a", "call", "failed") == "xfail"
    assert known_red_verdict(k, "tests/t.py::a", "setup", "failed") == "xfail"
    assert known_red_verdict(k, "tests/t.py::a", "call", "passed") == "passed-known"
    assert known_red_verdict(k, "tests/t.py::a", "teardown", "failed") is None
    assert known_red_verdict(k, "tests/t.py::b", "call", "failed") is None
    assert known_red_verdict(k, "tests/t.py::a", "call", "skipped") is None


def _run(tmp_path, known_ids):
    d = tmp_path / "tests"
    d.mkdir()
    # the real conftest, loaded under another name: a probe conftest that imported `conftest` by
    # name would import itself
    (d / "conftest.py").write_text(
        "import importlib.util\n"
        f"_s = importlib.util.spec_from_file_location('tdl_real_conftest', "
        f"{os.path.join(ROOT, 'tests', 'conftest.py')!r})\n"
        "_m = importlib.util.module_from_spec(_s)\n"
        "_s.loader.exec_module(_m)\n"
        "pytest_runtest_makereport = _m.pytest_runtest_makereport\n"
        "pytest_terminal_summary = _m.pytest_terminal_summary\n")
    (d / "test_probe.py").write_text(textwrap.dedent("""
        def test_pinned_red():
            assert False
        def test_pinned_green():
            assert True
        def test_unpinned_red():
            assert False
    """))
    lst = tmp_path / "known.json"
    lst.write_text(json.dumps({"ruled": "x", "how": "x",
                               "rows": [{"id": i, "why": "probe"} for i in known_ids]}))
    env = dict(os.environ, TDL_KNOWN_RED_FILE=str(lst))
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           "tests/test_probe.py", "-rxX"], cwd=tmp_path, env=env,
                          capture_output=True, text=True)


def test_the_hook_pins_a_listed_failure_reports_a_listed_pass_and_fails_the_rest(tmp_path):
    proc = _run(tmp_path, ["tests/test_probe.py::test_pinned_red",
                           "tests/test_probe.py::test_pinned_green"])
    out = proc.stdout
    assert proc.returncode == 1, out                                   # the unpinned red still fails
    assert "1 failed" in out and "1 passed" in out and "1 xfailed" in out, out
    assert "KNOWN RED: 1 pinned row(s) failed" in out, out
    assert "KNOWN RED THAT PASSED: 1" in out and "test_pinned_green" in out, out


def test_with_every_red_pinned_the_run_is_green_and_never_reads_as_passed(tmp_path):
    proc = _run(tmp_path, ["tests/test_probe.py::test_pinned_red",
                           "tests/test_probe.py::test_unpinned_red"])
    assert proc.returncode == 0, proc.stdout
    assert "2 xfailed" in proc.stdout and "1 passed" in proc.stdout, proc.stdout


def test_the_list_the_suite_reads_is_the_committed_one():
    assert load_known_red() == load_known_red(LIST)
