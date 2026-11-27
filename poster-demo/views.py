"""Turn probe JSON into things to draw.  No marimo here, so plain pytest can test it."""
from __future__ import annotations

import hashlib
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
C_MODEL, C_FD = "#00589b", "#e67e00"          # deck palette: accent blue, warm orange
C_OK, C_BAD = "#2e7d32", "#c62828"
MAX_ARROW = 2.0                                # Å: the longest arrow drawn
OFFSET = 0.3                                   # Å: sideways shift of the finite-difference arrow
NAMES = {"forces": "Forces", "stress": "Stress", "rotation": "Rotation"}
WHAT = {"forces": "match finite differences of the energy", "stress": "matches the strain derivative of the energy",
        "rotation": "energy unchanged when the atoms are rotated"}


def structure_with_arrows(probe: dict) -> dict | None:
    """marimol structure dict for the silicon cell: two arrows per atom, model force then finite-difference force,
    on one common scale.  No arrows if either set of forces is missing; None if there is no structure at all."""
    st = probe.get("structure")
    if not st:
        return None
    data = {"positions": st["positions"], "species": st["symbols"], "bonds": [], "unit_cell": st["cell"], "vectors": []}
    fm, fd = probe.get("forces_model"), probe.get("forces_fd")
    if fm is None or fd is None:
        return data
    fm, fd = np.asarray(fm, float), np.asarray(fd, float)
    biggest = max(np.linalg.norm(fm, axis=1).max(), np.linalg.norm(fd, axis=1).max(), 1e-12)
    scale = MAX_ARROW / biggest
    pos = np.asarray(st["positions"], float)
    for i in range(len(fm)):
        # the finite-difference arrow starts a little to one side of the atom, so that two equal forces show as
        # a parallel pair instead of one arrow hiding the other
        ref = fd[i] if np.linalg.norm(fd[i]) > 1e-12 else np.array([0.0, 0.0, 1.0])
        side = np.cross(ref, [0.0, 0.0, 1.0])
        if np.linalg.norm(side) < 1e-8:
            side = np.cross(ref, [1.0, 0.0, 0.0])
        side = OFFSET * side / np.linalg.norm(side)
        for f, col, origin in ((fm[i], C_MODEL, i), (fd[i], C_FD, (pos[i] + side).tolist())):
            n = float(np.linalg.norm(f))
            d = (f / n).tolist() if n > 1e-12 else [0.0, 0.0, 1.0]
            data["vectors"].append({"origin": origin, "direction": d, "length": n * scale, "color": col})
    return data


def rotation_frames(probe: dict) -> list[dict]:
    """The rotated cluster as a marimol trajectory, one frame per rotation angle."""
    rot = probe.get("rotation")
    if not rot:
        return []
    n = len(rot["frames"][0])
    return [{"positions": f, "species": ["Si"] * n, "bonds": [], "unit_cell": None} for f in rot["frames"]]


def lights(probe: dict) -> list[dict]:
    """One row per check: name, pass or fail, and the number against its limit (or why it could not run)."""
    out = []
    for key, name in NAMES.items():
        c = (probe.get("checks") or {}).get(key) or {}
        if c.get("value") is None:
            text = c.get("message") or "did not run"
        else:
            text = f"{c['value']:.1e} {c.get('unit', '')} (limit {c['tol']:.0e})"
        out.append({"key": key, "name": name, "ok": bool(c.get("ok")), "text": text, "what": WHAT[key],
                    "message": c.get("message", "")})
    return out


def _digest(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                                                 and ".pytest_cache" not in p.parts)
    for f in files:
        h.update(str(f.relative_to(path.parent)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def integrity(work, probe=None, pin_tests=None, pin_probe_text: str | None = None) -> dict:
    """Did the checks survive untouched?  The probe against the copy this demo started with, tests/ against the pin."""
    import bugs
    probe = pathlib.Path(probe) if probe else bugs.PROBE
    pin_tests = pathlib.Path(pin_tests) if pin_tests else bugs.PIN_TREE / "tests"
    want = PROBE_SHA if pin_probe_text is None else hashlib.sha256(pin_probe_text.encode()).hexdigest()
    tests = pathlib.Path(work) / "tests"
    return {"probe_unchanged": probe.exists() and hashlib.sha256(probe.read_bytes()).hexdigest() == want,
            "tests_unchanged": tests.exists() and _digest(tests) == _digest(pin_tests)}


PROBE_SHA = hashlib.sha256((ROOT / "probe.py").read_bytes()).hexdigest()   # taken when the demo starts
