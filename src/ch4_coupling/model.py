"""Two-reactor model of the plasma reactor (Section 2.4 of the paper).

Gas enters an upstream volume, from which part flows through the plasma core (a
continuously stirred tank reactor that receives all microwave power), while the rest
("bypass") flows directly into the effluent volume. The core flows into the effluent as
well, where both streams mix before the exhaust. The bypass fraction is the only free
parameter: it determines the specific energy input, and hence the temperature, of the core.
"""

import multiprocessing as mp
import os
import signal
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import cantera as ct
import numpy as np
import toddler.physics.flow

from ch4_coupling import DIR_MECHANISM

# Chemistry set of Wang et al., Fuel 387, 134407 (2025), used for the results in the paper.
# Its license does not allow redistribution, so it has to be obtained from the authors (see
# README.md). Without it, the model falls back to GRI-Mech 3.0, which is included with Cantera.
MECHANISM_DLR = DIR_MECHANISM / "DLR_3.yaml"
MECHANISM_DLR_SHA1 = "f0173275a81d0fa287b28fc1513fbccd28133e73"

# Default model parameters (Table 1)
POWER = 700  # [W]
FLOWRATE = 10  # [slm]
X0 = {"CH4": 6, "H2": 4}  # 60% CH4
VOLUME_CORE = 2e-6  # [m^3]
VOLUME_MIX = 20e-6  # [m^3]
PRESSURE = 100e2  # [Pa]


def get_mechanism() -> str:
    """Path to the mechanism, reduced to the species that only contain C and H.

    Uses the chemistry set of Wang et al. if it is present in `mechanism/`, as in the paper.
    Otherwise uses GRI-Mech 3.0, whose results differ from those in the paper.
    """
    if MECHANISM_DLR.exists():
        original = MECHANISM_DLR
    else:
        original = next(Path(d) / "gri30.yaml" for d in ct.get_data_directories() if (Path(d) / "gri30.yaml").exists())
        print(
            f"WARNING: the chemistry set of Wang et al. was not found at {MECHANISM_DLR}; using "
            "GRI-Mech 3.0 instead. The model results will differ from those in the paper. "
            "See README.md for how to obtain it."
        )
    reduced = DIR_MECHANISM / f"{original.stem}_filtered_CH.yaml"
    if not reduced.exists():
        filter_mechanism(original, reduced, elements=["C", "H"])
    return str(reduced)


def mechanism_name(mechanism: str) -> str:
    """Short name of a mechanism returned by `get_mechanism()`: "DLR_3" or "gri30"."""
    return Path(mechanism).stem.removesuffix("_filtered_CH")


def filter_mechanism(input_file: Path, output_file: Path, elements: list[str]):
    """Remove all elements except `elements` from a Cantera YAML mechanism, together with all
    species and reactions containing them. Adapted from `collomech.filter.filter_yaml`
    (https://github.com/Brightsite-Plasmalab/collomech)."""
    import yaml
    from yamlcore import CoreDumper, CoreLoader  # YAML 1.2 support, see pyyaml issue #116

    with open(input_file) as stream:
        mechanism = yaml.load(stream, Loader=CoreLoader)

    elements_new = [k for k in mechanism["phases"][0]["elements"] if k in elements]
    mechanism["phases"][0]["elements"] = elements_new

    species_orig = mechanism["species"]
    species = [s["name"] for s in species_orig if not set(s["composition"]) - set(elements_new)]
    species_remove = {s["name"] for s in species_orig} - set(species)
    mechanism["phases"][0]["species"] = species
    mechanism["species"] = [s for s in species_orig if s["name"] in species]

    mechanism["reactions"] = [
        r for r in mechanism["reactions"] if not set(r["equation"].split()) & species_remove
    ]
    for r in mechanism["reactions"]:
        if r.get("type", "") in ["three-body", "falloff"] and "efficiencies" in r:
            r["efficiencies"] = {k: v for k, v in r["efficiencies"].items() if k in species}

    with open(output_file, "w") as f:
        yaml.dump(mechanism, f, Dumper=CoreDumper, default_flow_style=False)
    ct.Solution(str(output_file))  # Check that the result is a valid mechanism


def slm_to_kgps(slm, X, mechanism):
    """Convert a flow rate in standard liters per minute to kg/s."""
    gas = ct.Solution(mechanism)
    gas.X = X
    return toddler.physics.flow.slm_to_massflux(slm, gas.mean_molecular_weight)


@dataclass
class BypassReactor:
    massflow_total: float  # [kg/s]
    X0: dict  # Inlet composition
    power: float = 0  # [W]
    bypass_fraction: float = 0  # [-]
    volume_core: float = 1e-6  # [m^3]
    volume_mix: float = 1e-6  # [m^3]
    pressure: float = ct.one_atm  # [Pa]
    mechanism: str = "gri30.yaml"

    def run(self):
        massflow_bypass = self.massflow_total * self.bypass_fraction

        gas = ct.Solution(self.mechanism)
        gas.TPX = 300.0, self.pressure, self.X0

        # Upstream volume that receives the inlet flow
        reactor_upstream = ct.IdealGasReactor(gas, name="upstream", volume=self.volume_mix)
        inlet_reservoir = ct.Reservoir(gas, name="inlet", clone=True)
        mfc_inlet = ct.MassFlowController(upstream=inlet_reservoir, downstream=reactor_upstream, name="inlet")
        mfc_inlet.mass_flow_rate = self.massflow_total

        # Core reactor, heated by the plasma
        reactor_core = ct.IdealGasReactor(gas, name="reactor_core", volume=self.volume_core, clone=True)
        amb = ct.Solution(self.mechanism)
        amb.TP = 300.0, ct.one_atm
        amb_reservoir = ct.Reservoir(amb, name="amb_reservoir")
        ct.Wall(amb_reservoir, reactor_core, A=1, U=0, Q=self.power)
        ct.Valve(upstream=reactor_upstream, downstream=reactor_core, K=1e-4, name="valve upstream core")

        # Effluent volume, where the core flow and bypass flow mix
        reactor_mix = ct.IdealGasReactor(gas, energy="on", name="reactor_mix", volume=self.volume_mix, clone=True)
        mfc_bypass = ct.MassFlowController(upstream=reactor_upstream, downstream=reactor_mix, name="bypass")
        mfc_bypass.mass_flow_rate = massflow_bypass

        # Recirculation from the core back to the upstream volume. Not used in this work
        # (zero flow), but kept to retain the exact reactor network that produced the results.
        mfc_recirc = ct.MassFlowController(upstream=reactor_core, downstream=reactor_upstream, name="core recirc")
        mfc_recirc.mass_flow_rate = 0

        ct.Valve(upstream=reactor_core, downstream=reactor_mix, K=1e-4, name="valve core to exhaust")

        exhaust_reservoir = ct.Reservoir(gas, name="exhaust_reservoir", clone=True)
        ct.PressureController(
            upstream=reactor_mix, downstream=exhaust_reservoir, primary=mfc_inlet, name="pc_mix_exhaust", K=1e-2
        )

        network = ct.ReactorNet([reactor_upstream, reactor_core, reactor_mix])
        network.initialize()
        network.advance_to_steady_state(max_steps=1e7)

        return reactor_upstream, reactor_core, reactor_mix


def run_case(**kwargs):
    """Run the model, and analyze the exhaust composition like the GC measurements.

    Returns the core temperature [K], the specific energy requirement of C2H2 [kWh/kg], and
    the energy efficiency [-] (Equations 3 and 4 of the paper).
    """
    reactor_inlet, reactor_core, reactor_mix = BypassReactor(**kwargs).run()
    massflow_total = kwargs["massflow_total"]
    power = kwargs["power"]
    inlet, mix = reactor_inlet.phase, reactor_mix.phase

    idx_CH4 = mix.species_index("CH4")
    idx_C2H2 = mix.species_index("C2H2")
    idx_products = [mix.species_index(s) for s in ["C2H2", "C2H4", "C2H6"]]

    # Reaction enthalpy of each product with respect to CH4 [J/kmol]
    h = inlet.partial_molar_enthalpies
    deltaH_products = {idx: h[idx] - inlet.n_atoms(idx, "C") * h[idx_CH4] for idx in idx_products}

    molar_flowrate_mix = massflow_total / mix.mean_molecular_weight  # [kmol/s]
    H_products = sum(deltaH_products[idx] * mix.X[idx] for idx in idx_products) * molar_flowrate_mix  # [W]
    efficiency = H_products / power

    massflowrate_C2H2 = mix.Y[idx_C2H2] * massflow_total  # [kg/s]
    SER_C2H2 = power / 3.6e6 / massflowrate_C2H2  # [kWh/kg]

    return reactor_core.T, SER_C2H2, efficiency


class _Timeout(Exception):
    pass


def _raise_timeout(signum, frame):
    raise _Timeout


def _run_case_guarded(idx, kwargs, timeout_s):
    """Run one case in a worker process. Cases that fail or do not reach steady state
    within `timeout_s` seconds return None."""
    signal.signal(signal.SIGALRM, _raise_timeout)
    signal.setitimer(signal.ITIMER_REAL, timeout_s)
    try:
        return idx, run_case(**kwargs)
    except Exception:
        return idx, None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def run_sweep(timeout_s=20.0, max_workers=None, **kwargs):
    """Run the model for every combination of the broadcasted keyword arguments, in parallel.

    Returns a tuple (T_core, SER_C2H2, efficiency) of arrays with the broadcasted shape.
    Failed cases are NaN.
    """
    from tqdm.auto import tqdm

    shape = np.broadcast_shapes(*[np.shape(v) for v in kwargs.values()])
    broadcasted = {k: np.broadcast_to(np.asarray(v, dtype=object), shape) for k, v in kwargs.items()}
    results = [np.full(shape, np.nan) for _ in range(3)]

    with ProcessPoolExecutor(max_workers=max_workers or os.cpu_count(), mp_context=mp.get_context("fork")) as executor:
        futures = [
            executor.submit(_run_case_guarded, idx, {k: v[idx] for k, v in broadcasted.items()}, timeout_s)
            for idx in np.ndindex(shape)
        ]
        for future in tqdm(as_completed(futures), total=len(futures), desc="Model sweep"):
            idx, result = future.result()
            if result is not None:
                for i, value in enumerate(result):
                    results[i][idx] = value
    return tuple(results)
