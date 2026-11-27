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
