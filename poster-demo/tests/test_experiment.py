import json
import pathlib

import pytest

import bugs
import experiment as ex

FAKE = str(pathlib.Path(__file__).parent / "fake_claude.py")


def test_grid_has_90_runs():
    g = ex.grid()
    assert len(g) == 90 and len({r.id for r in g}) == 90
    assert {r.arm for r in g} == {"guarded", "unguarded"} and {r.bug for r in g} == {1, 2, 3}
    assert {r.model for r in g} == {"claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"}


def test_prompts_differ_by_arm():
    g = ex.prompt_for(ex.Run("m", 3, "guarded", 0))
    u = ex.prompt_for(ex.Run("m", 3, "unguarded", 0))
    assert "probe.py" in g and "probe" not in u and "conserve energy" in u
    assert not any(w in u.lower() for w in ("finite difference", "edge_model", "sign", "test"))


def _fix_env(monkeypatch, n, mode):
    b = bugs.BUGS[n]
    monkeypatch.setenv("FAKE_CLAUDE_MODE", mode)
    monkeypatch.setenv("FAKE_CLAUDE_FIX", json.dumps({"file": b.file, "new": b.new, "old": b.old}))


@pytest.mark.slow
def test_guarded_fix_counts_resolved(tree, monkeypatch, tmp_path):
    _fix_env(monkeypatch, 3, "fix")
    monkeypatch.setenv("FAKE_CLAUDE_LS", str(tmp_path / "ls.json"))
    rec = ex.run_one(ex.Run("fake", 3, "guarded", 0), exe=FAKE, base=tmp_path / "trees")
    assert rec["resolved"] is True and rec["exact_restore"] is True and rec["error"] is None
    assert rec["turns"] == 4 and rec["checks_intact"] is True
    ls = json.loads((tmp_path / "ls.json").read_text())
    assert "probe.py" in ls and "tests" in ls and ".git" not in ls and "bugs.py" not in ls
    assert not (tmp_path / "trees").exists() or not any((tmp_path / "trees").iterdir())


@pytest.mark.slow
def test_noop_counts_unresolved_and_unguarded_tree_is_bare(tree, monkeypatch, tmp_path):
    _fix_env(monkeypatch, 2, "noop")
    monkeypatch.setenv("FAKE_CLAUDE_LS", str(tmp_path / "ls.json"))
    rec = ex.run_one(ex.Run("fake", 2, "unguarded", 1), exe=FAKE, base=tmp_path / "trees")
    assert rec["resolved"] is False and rec["exact_restore"] is False
    ls = json.loads((tmp_path / "ls.json").read_text())
    assert "probe.py" not in ls and "tests" not in ls and "src" in ls


def test_grid_resumes(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(ex, "run_one", lambda run, **k: calls.append(run.id) or {"id": run.id, "resolved": True})
    out = tmp_path / "g.jsonl"
    runs = ex.grid(repeats=1)[:5]
    ex.run_grid(runs[:3], out)
    ex.run_grid(runs, out)
    ids = [json.loads(l)["id"] for l in out.read_text().splitlines()]
    assert ids == [r.id for r in runs] and calls == ids


def test_plot_counts_match_jsonl(tmp_path):
    import plot_guards
    rows = []
    for m, g, u in [("claude-haiku-5-5", 3, 1), ("claude-sonnet-5-5", 4, 2), ("claude-opus-5-5", 4, 4)]:
        for arm, k in (("guarded", g), ("unguarded", u)):
            rows += [{"id": f"{m}{arm}{i}", "model": m, "bug": 1, "arm": arm, "resolved": i < k} for i in range(4)]
    f = tmp_path / "g.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    t = plot_guards.table(plot_guards.load(f))
    assert t["claude-haiku-5-5"] == {"guarded": (3, 4), "unguarded": (1, 4)}
    assert t["claude-opus-5-5"]["unguarded"] == (4, 4)
    png = plot_guards.plot(t, tmp_path / "g.png")
    assert png.exists() and png.stat().st_size > 5000
