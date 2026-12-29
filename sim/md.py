"""Step 2: simulate liquids on the GPU with molecular dynamics.

For each fluid: a periodic box of molecules (OpenFF Sage force field, NAGL charges) at 25 C and
1 atm, plus one molecule alone as the vapour. Gives density, heat of vaporisation and dielectric constant.
Run: sim/.env/python.exe sim/md.py [name ...]      (fluids come from sim/fluids.json)
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import openmm as mm
from openff.toolkit import ForceField, Molecule, Topology
from openff.toolkit.utils.nagl_wrapper import NAGLToolkitWrapper
from openff.nagl_models import list_available_nagl_models
from openff.units import unit as offunit
from openmm import app, unit

from progress import report

HERE = Path(__file__).parent
OUT = HERE / "results"
T = 298.15
ATOMS = 3600  # target box size
EQUIL_NS, PROD_NS, GAS_NS = 0.2, float(os.environ.get("PROD_NS", 2.4)), 3.0
DT = 0.004      # ps; safe because hydrogens are made heavier (3 Da) and their bonds are fixed
GAS_DT = 0.002
SQUEEZE = 40    # thousand steps
H_MASS = 3.0
R = 8.314462618e-3  # kJ/mol/K
CHARGES = sorted(p.name for p in list_available_nagl_models() if "am1bcc" in p.name)[-1]
FF = ForceField("openff-2.2.1.offxml")


def blocks(x, n=5):
    """Mean and standard error from n blocks."""
    b = [c.mean() for c in np.array_split(np.asarray(x), n)]
    return float(np.mean(b)), float(np.std(b, ddof=1) / n**0.5)


def molecule(smiles):
    m = Molecule.from_smiles(smiles, allow_undefined_stereo=True)
    m.generate_conformers(n_conformers=1)
    m.assign_partial_charges(CHARGES, toolkit_registry=NAGLToolkitWrapper())
    return m


def grid(m, n, rng):
    """n randomly turned copies on a loose grid; the barostat then compresses the box."""
    x = m.conformers[0].m_as(offunit.nanometer)
    x = x - x.mean(0)
    step = 2 * np.linalg.norm(x, axis=1).max() + 0.25
    side = int(np.ceil(n ** (1 / 3)))
    cells = np.array([(i, j, k) for i in range(side) for j in range(side) for k in range(side)])[:n]
    out = []
    for c in cells:
        q, r = np.linalg.qr(rng.normal(size=(3, 3)))
        out.append(x @ (q * np.sign(np.diag(r)) * (1 if np.linalg.det(q * np.sign(np.diag(r))) > 0 else -1)) + (c + 0.5) * step)
    return np.concatenate(out), side * step


def heavier_hydrogens(system, m, n):
    """Move mass from each heavy atom to its hydrogens. Averages do not depend on mass."""
    for k in range(n):
        for b in m.bonds:
            i, j = b.atom1_index, b.atom2_index
            if m.atoms[i].atomic_number == 1:
                i, j = j, i
            if m.atoms[j].atomic_number != 1:
                continue
            i, j = i + k * m.n_atoms, j + k * m.n_atoms
            mh, mc = (system.getParticleMass(a).value_in_unit(unit.dalton) for a in (j, i))
            system.setParticleMass(j, H_MASS)
            system.setParticleMass(i, mc - (H_MASS - mh))


def gas_energy(m, step_cb):
    top = m.to_topology()
    system = FF.create_openmm_system(top, charge_from_molecules=[m])
    for f in system.getForces():
        if isinstance(f, mm.NonbondedForce):
            f.setNonbondedMethod(mm.NonbondedForce.NoCutoff)
    integ = mm.LangevinMiddleIntegrator(T, 5.0, GAS_DT)
    sim = app.Simulation(top.to_openmm(), system, integ, mm.Platform.getPlatformByName("Reference"))
    sim.context.setPositions(m.conformers[0].m_as(offunit.nanometer))
    sim.minimizeEnergy()
    sim.step(20000)
    e, n = [], int(GAS_NS * 1000 / GAS_DT / 100)
    for i in range(n):
        sim.step(100)
        e.append(sim.context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole))
        if i % 500 == 0:
            step_cb(i / n)
    return blocks(e)


def run(name, smiles, overall):
    m = molecule(smiles)
    n = max(150, round(ATOMS / m.n_atoms))
    top = Topology.from_molecules([m] * n)
    pos, box = grid(m, n, np.random.default_rng(7))
    top.box_vectors = np.eye(3) * box * offunit.nanometer
    say = lambda f, note: report("Simulating on the GPU", name, round(f * 1000), 1000, note, overall)
    say(0, "building the box")
    system = FF.create_openmm_system(top, charge_from_molecules=[m])
    heavier_hydrogens(system, m, n)
    for f in system.getForces():
        if isinstance(f, mm.NonbondedForce):
            q = np.array([f.getParticleParameters(i)[0].value_in_unit(unit.elementary_charge) for i in range(f.getNumParticles())])
    baro = mm.MonteCarloBarostat(200.0, T, 25)  # bar, squeezes the loose grid into a liquid
    system.addForce(baro)
    integ = mm.LangevinMiddleIntegrator(T, 1.0, 0.001)
    sim = app.Simulation(top.to_openmm(), system, integ, mm.Platform.getPlatformByName("CUDA"), {"Precision": "mixed"})
    sim.context.setPositions(pos)
    sim.minimizeEnergy(maxIterations=500)
    sim.context.setVelocitiesToTemperature(T)
    mass = sum(a.mass.m_as(offunit.dalton) for a in m.atoms)

    def check(where):
        """Stop at once if the simulation has blown up; a NaN must never reach the results."""
        pe = sim.context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
        if not np.isfinite(pe) or abs(pe) > 1e7:
            raise FloatingPointError(f"{name}: energy {pe} during {where}")

    volume = lambda s: s.getPeriodicBoxVolume().value_in_unit(unit.nanometer**3)
    # shares of the total work, so the time left is meaningful
    k_sq, k_eq, k_pr, k_gas = SQUEEZE * 1000, EQUIL_NS * 1000 / DT, PROD_NS * 1000 / DT, 60000
    work = k_sq + k_eq + k_pr + k_gas
    a_sq, a_eq, a_pr = k_sq / work, (k_sq + k_eq) / work, (k_sq + k_eq + k_pr) / work
    for i in range(SQUEEZE):
        sim.step(1000)
        check(f"squeezing, step {i}")
        say(a_sq * i / SQUEEZE, "squeezing into a liquid")
    sim.context.setParameter(mm.MonteCarloBarostat.Pressure(), 1.01325)
    integ.setStepSize(DT)
    chunk = 125  # 0.5 ps between samples
    neq, npr = int(EQUIL_NS * 1000 / DT / chunk), int(PROD_NS * 1000 / DT / chunk)
    for i in range(neq // 10):
        sim.step(chunk * 10)
        check(f"settling, step {i}")
        say(a_sq + (a_eq - a_sq) * i / (neq // 10), "settling")
    assert npr >= 200, "too few samples to average"
    e, v, dip, t0 = [], [], [], time.time()
    for i in range(npr):
        sim.step(chunk)
        s = sim.context.getState(getEnergy=True, getPositions=True)
        x = s.getPositions(asNumpy=True).value_in_unit(unit.nanometer)
        e.append(s.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole) / n)
        v.append(volume(s))
        if not np.isfinite(e[-1]):
            raise FloatingPointError(f"{name}: blew up while measuring, sample {i}")
        dip.append(q @ x)
        if i % 50 == 0:
            say(a_eq + (a_pr - a_eq) * i / npr, f"measuring, density {n * mass * 1.66054e-3 / v[-1]:.3f} g/mL")
    speed = PROD_NS / (time.time() - t0) * 86400
    eg, eg_err = gas_energy(m, lambda f: say(a_pr + (1 - a_pr) * f, "vapour molecule"))
    el, el_err = blocks(e)
    rho, rho_err = blocks(n * mass * 1.66054e-3 / np.array(v))
    dip = np.array(dip)
    # fluctuation formula; e^2 nm^2 / (eps0 nm^3 kJ/mol) -> 4 pi * 138.935 kJ nm / (mol e^2)
    pref = 4 * np.pi * 138.935458 / (3 * np.mean(v) * R * T)
    eps = 1 + pref * dip.var(0).sum()
    half = [1 + pref * d.var(0).sum() for d in np.array_split(dip, 2)]
    hv, hv_err = eg - el + R * T, (eg_err**2 + el_err**2) ** 0.5
    return dict(name=name, smiles=smiles, molecules=n, atoms=n * m.n_atoms, molar_mass=round(mass, 2),
                density=round(rho, 4), density_err=round(rho_err, 4), hvap=round(hv, 2), hvap_err=round(hv_err, 2),
                hvap_kj_per_kg=round(hv / mass * 1000, 1), eps_orient=round(float(eps), 3), eps_halves=[round(float(h), 3) for h in half],
                ns_per_day=round(speed), charges=CHARGES)


if __name__ == "__main__":
    fluids = json.loads((HERE / "fluids.json").read_text(encoding="utf-8"))
    want = sys.argv[1:] or list(fluids)
    path = OUT / os.environ.get("MD_OUT", "md.json")
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for i, name in enumerate(want):
        t0 = time.time()
        r = run(name, fluids[name]["smiles"], (i, len(want)))
        r["minutes"] = round((time.time() - t0) / 60, 1)
        done[name] = r
        path.write_text(json.dumps(done, indent=1), encoding="utf-8")
        print(json.dumps(r), flush=True)
    report("Finished", "GPU simulations", 1, 1, f"{len(want)} fluids done", (len(want), len(want)))
