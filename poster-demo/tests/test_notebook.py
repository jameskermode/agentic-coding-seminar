import pathlib
import subprocess

import pytest

NB = pathlib.Path(__file__).resolve().parent.parent / "demo.py"


def test_notebook_has_inline_deps():
    head = NB.read_text().split("# ///")
    assert NB.read_text().startswith("# /// script") and "marimol" in head[1] and "marimo" in head[1]
    assert "ace-jax" not in head[1] and "jax" not in head[1]        # the physics never runs in the notebook's sandbox


def test_notebook_checks():
    r = subprocess.run(["uvx", "-q", "marimo", "check", str(NB)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.slow
def test_notebook_exports(tree, tmp_path):
    import bugs
    bugs.reset()
    out = tmp_path / "demo.html"
    r = subprocess.run(["uvx", "-q", "marimo", "export", "html", "--sandbox", str(NB), "-o", str(out), "-f"],
                       capture_output=True, text=True, env=bugs.ENV, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    html = out.read_text()
    assert "marimo-error" not in html and "Traceback" not in html and "The code is correct" in html


STATIC = NB.parent / "static"


def test_static_notebook_checks_and_cannot_reach_the_machine():
    src = (STATIC / "demo_static.py").read_text()
    r = subprocess.run(["uvx", "-q", "marimo", "check", str(STATIC / "demo_static.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not any(w in src for w in ("subprocess", "import bugs", "import agent", "run_agent"))   # recorded only
    assert "Recorded on" in src                                     # and the page says so


def test_static_assets_are_one_consistent_recording():
    import json
    import bugs
    pub = STATIC / "public"
    titles = json.loads((pub / "bugs.json").read_text())
    assert {int(k) for k in titles} == set(bugs.DEMO_BUGS)
    assert all(titles[str(n)]["title"] == b.title for n, b in bugs.DEMO_BUGS.items())
    failing = lambda n: sorted(k for k, c in json.loads((pub / f"probe_{n}.json").read_text())["checks"].items() if not c["ok"])
    assert failing(0) == [] and all(len(failing(n)) == 1 for n in bugs.DEMO_BUGS)
    assert (pub / "views.py.txt").read_text() == (NB.parent / "views.py").read_text()      # rerun build_static.py if not
    assert (pub / "guards.png").read_bytes() == (NB.parent / "results" / "guards.png").read_bytes()
    for n in bugs.DEMO_BUGS:
        rows = [json.loads(l) for l in (pub / f"bug{n}.jsonl").read_text().splitlines()]
        assert rows[-1]["event"].get("type") == "result" and not rows[-1]["event"].get("is_error")
