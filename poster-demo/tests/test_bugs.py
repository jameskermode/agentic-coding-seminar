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
