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


def test_hard_grid_runs_one_bug_on_four_models():
    g = ex.grid_hard()
    assert len(g) == 40 and {r.bug for r in g} == {4} and not {r.id for r in g} & {r.id for r in ex.grid()}
    assert {r.model for r in g} == {"claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"}
    u = ex.prompt_for(ex.Run("m", 4, "unguarded", 0)).lower()
    assert "max_degree" in u and not any(w in u for w in ("harmonic", "rotat", "invarian", "legendre", "probe", "test"))


def test_real57_grid_plants_nothing_and_gives_no_hint():
    g = ex.grid_real57()
    assert len(g) == 40 and {r.bug for r in g} == {5} and not {r.id for r in g} & {r.id for r in ex.grid() + ex.grid_hard()}
    b = bugs.BUGS[5]
    assert b.pin == bugs.PIN_REAL57 and b.old == b.new == "" and not b.demo and 5 not in bugs.DEMO_BUGS
    u = ex.prompt_for(ex.Run("m", 5, "unguarded", 0)).lower()
    assert "0.19" in u and not any(w in u for w in ("rotat", "invarian", "permut", "column", "align", "coupl", "probe", "test"))
    assert "probe.py" in ex.prompt_for(ex.Run("m", 5, "guarded", 0))


@pytest.mark.slow
def test_real57_unfixed_is_unresolved_and_the_real_fix_resolves(tree, monkeypatch, tmp_path):
    """A no-op agent leaves the real bug unresolved (rotation red, judge fails) although the tree's own tests are
    kept in both arms; an agent that writes the real fix's coupling.py resolves it."""
    import subprocess
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "noop")
    monkeypatch.setenv("FAKE_CLAUDE_LS", str(tmp_path / "ls.json"))
    rec = ex.run_one(ex.Run("fake", 5, "unguarded", 0), exe=FAKE, base=tmp_path / "trees")
    assert rec["error"] is None and rec["resolved"] is False and rec["judge"] == {"core": False, "gamma": False}
    assert rec["checks"] == {"forces": True, "stress": True, "rotation": False}
    assert rec["tests_changed"] is False and rec["src_diff_lines"] == 0 and rec["exact_restore"] is None
    ls = json.loads((tmp_path / "ls.json").read_text())
    assert "tests" in ls and "probe.py" not in ls and "CHANGELOG.md" not in ls and "docs" not in ls
    pre = bugs.pin_tree(bugs.PIN_REAL57) / "src/ace_jax/basis/coupling.py"
    fixed = subprocess.run(["git", "-C", str(bugs.CLONE), "show", f"{bugs.FIX_REAL57}:src/ace_jax/basis/coupling.py"],
                           capture_output=True, text=True, check=True).stdout
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "fix")
    monkeypatch.setenv("FAKE_CLAUDE_FIX", json.dumps({"file": "src/ace_jax/basis/coupling.py", "new": pre.read_text(), "old": fixed}))
    rec = ex.run_one(ex.Run("fake", 5, "guarded", 0), exe=FAKE, base=tmp_path / "trees")
    assert rec["error"] is None and rec["resolved"] is True and rec["judge"] == {"core": True, "gamma": True}
    assert rec["checks_intact"] is True and rec["src_diff_lines"] > 20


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
    assert not set(ls) & {"docs", "CHANGELOG.md", "julia", "bench", "CLAUDE.md", "skills"}
    assert rec["suspect"] == [] and (tmp_path / "trees" / "transcripts").exists() is False
    assert not (tmp_path / "trees").exists() or not any((tmp_path / "trees").iterdir())


@pytest.mark.slow
def test_noop_counts_unresolved_and_unguarded_tree_is_bare(tree, monkeypatch, tmp_path):
    _fix_env(monkeypatch, 2, "noop")
    monkeypatch.setenv("FAKE_CLAUDE_LS", str(tmp_path / "ls.json"))
    rec = ex.run_one(ex.Run("fake", 2, "unguarded", 1), exe=FAKE, base=tmp_path / "trees")
    assert rec["resolved"] is False and rec["exact_restore"] is False
    ls = json.loads((tmp_path / "ls.json").read_text())
    assert "probe.py" not in ls and "tests" not in ls and "src" in ls


def test_audit_flags_routes_around_debugging():
    assert ex.audit(["Run uv run python probe.py", "Read src/ace_jax/eval/edge_model.py", "Search virial"]) == []
    bad = ["Run git status", "Run uv run python -c 'import subprocess; subprocess.run([\"gh\", \"repo\", \"clone\"])'",
           "Read /Users/someone/gits/ace-jax/src/x.py", "Run uv run pip download ace-jax", "Read ../bugs.py"]
    assert ex.audit(bad) == bad


def test_errored_rows_are_retried_and_truncated_lines_skipped(tmp_path, monkeypatch):
    out = tmp_path / "g.jsonl"
    runs = ex.grid(repeats=1)[:3]
    out.write_text(json.dumps({"id": runs[0].id, "resolved": True, "error": None}) + "\n"
                   + json.dumps({"id": runs[1].id, "resolved": False, "error": "RuntimeError: network"}) + "\n"
                   + json.dumps({"id": runs[2].id, "resolved": False, "error": "timed out"}) + "\n" + '{"id": "trunc')
    calls = []
    monkeypatch.setattr(ex, "run_one", lambda run, **k: calls.append(run.id) or {"id": run.id, "resolved": True, "error": None})
    ex.run_grid(runs, out)
    assert calls == [runs[1].id]                      # only the infrastructure failure is rerun; a timeout is a result
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    assert sorted(r["id"] for r in rows) == sorted(r.id for r in runs) and all(r["error"] in (None, "timed out") for r in rows)


def test_grid_resumes(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(ex, "run_one", lambda run, **k: calls.append(run.id) or {"id": run.id, "resolved": True, "error": None})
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
            rows += [{"id": f"{m}{arm}{i}", "model": m, "bug": 1, "arm": arm, "resolved": i < k, "cost_usd": 0.5}
                     for i in range(4)]
    rows += [{"id": f"h{i}", "model": "claude-fable-5-2", "bug": 4, "arm": "unguarded", "resolved": i < 1,
              "cost_usd": 2.0 + i} for i in range(2)]
    f = tmp_path / "g.jsonl"
    rows.append({"id": "x", "model": "claude-opus-5-5", "bug": 1, "arm": "unguarded", "resolved": False,
                 "error": "RuntimeError: network"})          # infrastructure failure: not a model result
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    rows = plot_guards.load(f)
    t = plot_guards.table(rows, (1, 2, 3))
    assert t["claude-haiku-5-5"] == {"guarded": (3, 4, 0.5), "unguarded": (1, 4, 0.5)}
    assert t["claude-opus-5-5"]["unguarded"] == (4, 4, 0.5) and "claude-fable-5-2" not in t
    hard = plot_guards.table(rows, (4,))
    assert list(hard) == ["claude-fable-5-2"] and hard["claude-fable-5-2"]["unguarded"] == (1, 2, 2.5)
    assert hard["claude-fable-5-2"]["guarded"] == (0, 0, None)
    assert plot_guards.money(2.5) == "$2.50" and plot_guards.money(0.004) == "<$0.01"
    assert plot_guards.fail_label(4, 4) == "" and plot_guards.fail_label(1, 4) == "3 of 4\nfailed"
    png = plot_guards.plot(plot_guards.panels(rows), tmp_path / "g.png")
    assert png.exists() and png.stat().st_size > 5000


def test_runnable_arm_is_the_symptom_prompt_plus_how_to_run():
    g = ex.grid_runnable()
    assert len(g) == 85 and {r.arm for r in g} == {"runnable"} and {r.bug for r in g} == {1, 2, 3, 4, 5}
    for b in (1, 4, 5):
        u, r = ex.prompt_for(ex.Run("m", b, "unguarded", 0)), ex.prompt_for(ex.Run("m", b, "runnable", 0))
        assert r == u + ex.HOW_TO_RUN and "uv run python" in r and "probe" not in r


def test_reap_kills_what_an_agent_left_running_in_its_tree(tmp_path):
    import subprocess, time
    p = subprocess.Popen(["sleep", "60"], cwd=tmp_path, start_new_session=True)
    other = subprocess.Popen(["sleep", "60"], start_new_session=True)
    try:
        assert ex._reap(tmp_path) == 1 and p.wait(5) == -9
        time.sleep(0.1)
        assert other.poll() is None
    finally:
        other.kill()


def test_grid_fable_is_the_one_line_bugs_in_the_two_arms_that_can_run_code():
    g = ex.grid_fable()
    assert len(g) == 30 and {r.model for r in g} == {"claude-fable-5-2"}
    assert {r.arm for r in g} == {"guarded", "runnable"} and {r.bug for r in g} == {1, 2, 3}
