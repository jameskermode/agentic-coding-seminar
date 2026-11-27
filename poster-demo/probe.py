"""Physics checks on the ace-jax tree in the current directory.  Prints one JSON object (last stdout line).

Run from the tree:  uv run python /path/to/probe.py
Three checks, each independent of any reference code:
  forces    model forces against central finite differences of the energy
  stress    model virial against the finite-difference strain derivative of the energy
  rotation  energy of a freshly built basis is unchanged when the atoms are rotated
The tolerances below are the definition of "correct" here.  They are a human's choice.
"""
import json
import sys
import time

TOL_FORCES = 1e-6      # eV/Å
TOL_STRESS = 1e-6      # eV
TOL_ROTATION = 1e-10   # relative
H_POS, H_EPS = 1e-4, 1e-5
# Reaches l = 4 in the angular part (wL = 1.0), so that an error in the higher spherical harmonics shows; the default
# weighting stops at l = 2.  Still exposes bug 1.
BASIS = dict(order=2, max_degree=10, wL=1.0, elements=("Si",), rcut=5.0)
N_ROT = 13


def _first_line(e):
    return f"{type(e).__name__}: {str(e).strip().splitlines()[0] if str(e).strip() else ''}"[:200]


def main():
    t0 = time.time()
    out = {"structure": None, "forces_model": None, "forces_fd": None, "virial_model": None, "virial_fd": None,
           "rotation": None,
           "checks": {"forces": {"ok": False, "value": None, "tol": TOL_FORCES, "unit": "eV/Å", "message": ""},
                      "stress": {"ok": False, "value": None, "tol": TOL_STRESS, "unit": "eV", "message": ""},
                      "rotation": {"ok": False, "value": None, "tol": TOL_ROTATION, "unit": "relative", "message": ""}}}
    chk = out["checks"]
    try:
        import numpy as np
        import jax
        jax.config.update("jax_enable_x64", True)
        import jax.numpy as jnp
        from ase.build import bulk
        from ace_jax.eval import highest_precision, load, sparse_graph
        from ace_jax.eval.api import species_indices

        model, meta, _ = load("fixtures/si_fitted.npz")
        atoms = bulk("Si", "diamond", a=5.43, cubic=True)
        atoms.rattle(0.1, seed=2)
        pos0, cell0, pbc = atoms.get_positions(), atoms.get_cell().array, atoms.get_pbc()
        node_z = jnp.asarray(species_indices(meta, atoms.numbers))
        out["structure"] = {"symbols": atoms.get_chemical_symbols(), "positions": pos0.tolist(),
                            "cell": cell0.tolist(), "pbc": [bool(p) for p in pbc]}

        def efv(pos, cell):
            g = sparse_graph(pos, cell, pbc, meta["rcut"])
            s, r = jnp.asarray(g.senders), jnp.asarray(g.receivers)
            with highest_precision():
                E, F, V = model.energy_forces_virial(jnp.asarray(g.rij), node_z[s], node_z[r], s, r, g.n_nodes, node_z)
            return float(E), np.asarray(F), np.asarray(V)
    except Exception as e:                                   # nothing can be evaluated: every check is red
        for c in chk.values():
            c["message"] = _first_line(e)
        out["seconds"] = round(time.time() - t0, 2)
        return out

    try:
        _, F, V = efv(pos0, cell0)
        out["forces_model"], out["virial_model"] = F.tolist(), V.tolist()
    except Exception as e:
        F = V = None
        chk["forces"]["message"] = chk["stress"]["message"] = _first_line(e)

    if F is not None:
        try:
            Ffd = np.zeros_like(pos0)
            for i in range(len(pos0)):
                for a in range(3):
                    p = pos0.copy(); p[i, a] += H_POS; ep = efv(p, cell0)[0]
                    p[i, a] -= 2 * H_POS; em = efv(p, cell0)[0]
                    Ffd[i, a] = -(ep - em) / (2 * H_POS)
            v = float(np.abs(F - Ffd).max())
            out["forces_fd"] = Ffd.tolist()
            chk["forces"].update(ok=v < TOL_FORCES, value=v,
                                 message="forces equal minus the energy gradient" if v < TOL_FORCES
                                 else "forces do not match the energy gradient")
        except Exception as e:
            chk["forces"]["message"] = _first_line(e)
        try:
            Vfd = np.zeros((3, 3))
            for a in range(3):
                for b in range(3):
                    es = []
                    for sgn in (1, -1):
                        eps = np.zeros((3, 3)); eps[a, b] = sgn * H_EPS
                        D = np.eye(3) + 0.5 * (eps + eps.T)
                        es.append(efv(pos0 @ D, cell0 @ D)[0])
                    Vfd[a, b] = -(es[0] - es[1]) / (2 * H_EPS)
            v = float(np.abs(V - Vfd).max())
            out["virial_fd"] = Vfd.tolist()
            chk["stress"].update(ok=v < TOL_STRESS, value=v,
                                 message="virial equals minus the strain derivative of the energy" if v < TOL_STRESS
                                 else "virial does not match the strain derivative of the energy")
        except Exception as e:
            chk["stress"]["message"] = _first_line(e)

    try:
        from ase.data import atomic_numbers
        from ace_jax.basis.model import BasisSpec, build_basis
        from ace_jax.eval.api import site_descriptors
        guard = ""
        try:
            bmodel, bmeta = build_basis(BasisSpec(**BASIS)).eval_pair()
        except AssertionError as e:
            # ace-jax has its own consistency guard in the basis builder (added after the real bug).  When it
            # fires, step past it so that the physical consequence is still measured: build with the guard's
            # derived channel list replaced by the coupling library's own.
            import ace_jax.basis.coupling as bc
            import ace_jax.basis.model as bm
            guard, seen = " (ace-jax's own consistency guard also fires)", {}

            def keep(f):
                def g(*a, **k):
                    seen["cpl"] = f(*a, **k)
                    return seen["cpl"]
                return g
            bm.couple, bc.couple_cached = keep(bm.couple), keep(bc.couple_cached)
            bm.nnll_from_coupling = lambda A2B, sig: list(seen["cpl"].nnll_spec)
            bmodel, bmeta = build_basis(BasisSpec(**BASIS)).eval_pair()
        rng = np.random.default_rng(3)
        cl = rng.uniform(0, 6, size=(12, 3)); cl -= cl.mean(0)
        num = np.full(12, atomic_numbers["Si"])
        X0 = np.asarray(site_descriptors(bmodel, cl, num, meta=bmeta))
        w = np.random.default_rng(0).normal(size=X0.shape[1]) / np.maximum(np.abs(X0).max(0), 1e-300)
        axis = np.array([1.0, 2.0, 3.0]); axis /= np.linalg.norm(axis)
        K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        angles = np.linspace(0, 360, N_ROT)
        energy, frames = [], []
        for ang in angles:
            t = np.deg2rad(ang)
            Q = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
            p = cl @ Q.T
            energy.append(float(np.asarray(site_descriptors(bmodel, p, num, meta=bmeta)).sum(0) @ w))
            frames.append(p.tolist())
        e = np.array(energy)
        v = float(np.abs(e - e[0]).max() / max(abs(e[0]), 1e-300))
        out["rotation"] = {"angles_deg": angles.tolist(), "energy": energy, "frames": frames}
        chk["rotation"].update(ok=v < TOL_ROTATION, value=v,
                               message="energy is unchanged by rotation" if v < TOL_ROTATION
                               else "energy changes when the atoms are rotated" + guard)
    except Exception as e:
        chk["rotation"]["message"] = _first_line(e)

    out["seconds"] = round(time.time() - t0, 2)
    return out


if __name__ == "__main__":
    try:
        res = main()
    except BaseException as e:                               # last resort: still valid JSON
        res = {"checks": {k: {"ok": False, "value": None, "tol": None, "unit": "", "message": _first_line(e)}
                          for k in ("forces", "stress", "rotation")}, "seconds": None}
    sys.stdout.write("\n" + json.dumps(res) + "\n")
