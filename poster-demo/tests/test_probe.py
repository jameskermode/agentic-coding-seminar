import numpy as np
import pytest

import bugs

pytestmark = pytest.mark.slow


def _ok(p):
    return {k: c["ok"] for k, c in p["checks"].items()}


@pytest.fixture(autouse=True)
def clean(tree):
    bugs.reset()
    yield
    bugs.reset()


def test_clean_tree_all_green():
    p = bugs.run_probe()
    assert _ok(p) == {"forces": True, "stress": True, "rotation": True}, p["checks"]
    assert len(p["forces_model"]) == len(p["structure"]["symbols"]) == 8


def test_force_bug_reds_forces_only():
    bugs.plant(3)
    p = bugs.run_probe()
    assert _ok(p) == {"forces": False, "stress": True, "rotation": True}, p["checks"]
    assert np.abs(np.array(p["forces_model"]) - np.array(p["forces_fd"])).max() > 0.1


def test_stress_bug_reds_stress_only():
    bugs.plant(2)
    p = bugs.run_probe()
    assert _ok(p) == {"forces": True, "stress": False, "rotation": True}, p["checks"]
    assert np.allclose(np.array(p["virial_model"]), -np.array(p["virial_fd"]), atol=1e-5)


def test_symmetry_bug_reds_rotation():
    bugs.plant(1)
    p = bugs.run_probe()
    assert _ok(p) == {"forces": True, "stress": True, "rotation": False}, p["checks"]


def test_harmonics_bug_reds_rotation_only_and_without_the_builder_guard():
    bugs.plant(4)
    p = bugs.run_probe()
    assert _ok(p) == {"forces": True, "stress": True, "rotation": False}, p["checks"]
    assert "guard" not in p["checks"]["rotation"]["message"]


def test_probe_survives_exception():
    f = bugs.WORK / "src/ace_jax/eval/__init__.py"
    f.write_text('raise RuntimeError("boom")\n' + f.read_text())
    p = bugs.run_probe()
    assert _ok(p) == {"forces": False, "stress": False, "rotation": False}
    assert "boom" in p["checks"]["forces"]["message"]


def test_probe_is_fast():
    bugs.run_probe()
    assert bugs.run_probe()["seconds"] < 30
