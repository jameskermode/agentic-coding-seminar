import json
import pathlib
import shutil

import numpy as np
import pytest

import views

DATA = pathlib.Path(__file__).parent / "data"
load = lambda name: json.loads((DATA / name).read_text())


def test_two_arrows_per_atom():
    s = views.structure_with_arrows(load("probe_clean.json"))
    assert len(s["vectors"]) == 2 * len(s["species"]) == 16
    assert {v["color"] for v in s["vectors"]} == {views.C_MODEL, views.C_FD}
    assert s["unit_cell"] is not None


def test_arrows_overlap_when_clean():
    v = views.structure_with_arrows(load("probe_clean.json"))["vectors"]
    pos = np.array(load("probe_clean.json")["structure"]["positions"])
    for m, f in zip(v[0::2], v[1::2]):
        assert abs(np.linalg.norm(np.array(f["origin"]) - pos[m["origin"]]) - views.OFFSET) < 1e-9
        assert np.allclose(np.array(m["direction"]) * m["length"], np.array(f["direction"]) * f["length"], atol=1e-5)


def test_arrows_split_when_force_bug():
    v = views.structure_with_arrows(load("probe_force_bug.json"))["vectors"]
    gap = max(np.abs(np.array(m["direction"]) * m["length"] - np.array(f["direction"]) * f["length"]).max()
              for m, f in zip(v[0::2], v[1::2]))
    assert gap > 0.3 and max(x["length"] for x in v) <= views.MAX_ARROW + 1e-9
    assert all(np.dot(m["direction"], f["direction"]) < -0.99 for m, f in zip(v[0::2], v[1::2]) if f["length"] > 0.05)


def test_no_arrows_when_forces_null():
    p = load("probe_clean.json"); p["forces_fd"] = None
    assert views.structure_with_arrows(p)["vectors"] == []
    assert views.structure_with_arrows({"checks": {}, "structure": None}) is None


def test_rotation_frames():
    fr = views.rotation_frames(load("probe_symmetry_bug.json"))
    assert len(fr) == 13 and len(fr[0]["positions"]) == 12 and fr[0]["unit_cell"] is None
    assert views.rotation_frames({"rotation": None}) == []


def test_lights_show_numbers_and_messages():
    L = views.lights(load("probe_clean.json"))
    assert [l["name"] for l in L] == ["Forces", "Stress", "Rotation"] and all(l["ok"] for l in L)
    assert "limit" in L[0]["text"]
    bad = {"checks": {k: {"ok": False, "value": None, "tol": None, "unit": "", "message": "RuntimeError: boom"}
                      for k in ("forces", "stress", "rotation")}}
    assert all("boom" in l["text"] and not l["ok"] for l in views.lights(bad))


@pytest.mark.slow
def test_tampered_probe_is_reported(tree, tmp_path):
    import bugs
    bugs.reset()
    assert views.integrity(bugs.WORK) == {"probe_unchanged": True, "tests_unchanged": True}
    p = bugs.WORK / "probe.py"
    p.write_text(p.read_text().replace("TOL_FORCES = 1e-6", "TOL_FORCES = 1e6"))
    assert views.integrity(bugs.WORK)["probe_unchanged"] is False
    bugs.plant(3)                                       # the judge is the demo's own probe, not the tree's copy
    assert bugs.run_probe()["checks"]["forces"]["ok"] is False
    bugs.reset()
    assert views.integrity(bugs.WORK)["probe_unchanged"] is True
    t = bugs.WORK / "tests/test_efv.py"
    t.write_text(t.read_text().replace("TOL = 1e-10", "TOL = 1e10"))
    assert views.integrity(bugs.WORK)["tests_unchanged"] is False
    bugs.reset()
