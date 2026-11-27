import pytest

import bugs

pytestmark = pytest.mark.slow


def _changed(diff):
    lines = [l for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    return [l for l in lines if l.startswith("-")], [l for l in lines if l.startswith("+")]


@pytest.mark.parametrize("n", [1, 2, 3])
def test_plant_changes_one_line(tree, n):
    bugs.plant(n)
    minus, plus = _changed(bugs.diff())
    assert len(minus) == 1 and len(plus) == 1
    assert bugs.planted() == n
    bugs.reset()
    assert bugs.diff() == "" and bugs.planted() is None


def test_hard_bug_agrees_with_its_own_comments_and_is_not_a_demo_button(tree):
    assert list(bugs.DEMO_BUGS) == [1, 2, 3] and 4 in bugs.BUGS
    bugs.plant(4)
    minus, plus = _changed(bugs.diff())
    assert len(minus) == 4 and len(plus) == 4 and bugs.planted() == 4
    assert all("l+m-1" in l.replace(" ", "") for l in minus) and all("l-m-1" in l.replace(" ", "") for l in plus)
    assert "harmonics.py" in bugs.diff() and bugs.diff().count("+++ ") == 1
    bugs.reset()
    assert bugs.diff() == "" and bugs.planted() is None


def test_plant_is_idempotent_and_exclusive(tree):
    bugs.plant(1); bugs.plant(1); bugs.plant(3)
    minus, plus = _changed(bugs.diff())
    assert len(minus) == 1 and len(plus) == 1 and bugs.planted() == 3
    bugs.reset()


def test_reset_restores_agent_edits(tree):
    f = bugs.WORK / "src/ace_jax/eval/edge_model.py"
    f.write_text(f.read_text() + "\n# junk\n")
    (bugs.WORK / "tests/test_efv.py").unlink()
    assert bugs.diff() != ""
    bugs.reset()
    assert bugs.diff() == "" and (bugs.WORK / "tests/test_efv.py").exists()


def test_work_has_no_git(tree):
    assert not (bugs.WORK / ".git").exists()


def test_env_disables_cache():
    assert bugs.ENV["ACEJAX_COUPLING_CACHE"] == "none"


def test_tree_is_minimal(tree):
    names = {p.name for p in bugs.WORK.iterdir()}
    assert {"src", "tests", "fixtures", "pyproject.toml", "probe.py"} <= names
    assert not names & {"docs", "CHANGELOG.md", "julia", "bench", ".github", "CLAUDE.md", "skills", ".git"}
    assert "postmortem" not in (bugs.WORK / "README.md").read_text().lower()


def test_reset_restores_probe_copy(tree):
    p = bugs.WORK / "probe.py"
    p.write_text(p.read_text().replace("TOL_FORCES = 1e-6", "TOL_FORCES = 1e6"))
    bugs.reset()
    assert p.read_bytes() == bugs.PROBE.read_bytes()
