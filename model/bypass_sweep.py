# %% [markdown]
# # Model: bypass fraction sweep (shaded areas in Figure 7)
# Runs the two-reactor model for 50 pressures (50 - 200 mbar) and 100 bypass fractions, at
# the other default parameters of Table 1. Writes `output/model/bypass_sweep_<mechanism>.csv`,
# which has the same format as `data/model/bypass_sweep.csv`. Failed cases (no steady state
# within 20 s) are NaN.
#
# Uses the chemistry set of Wang et al. if present in `mechanism/` (as in the paper), and
# GRI-Mech 3.0 otherwise (see README.md). Takes about 30 min on a 12-core laptop.

# %%
import numpy as np
import pandas as pd

from ch4_coupling import DIR_OUTPUT
from ch4_coupling import model as m

if __name__ == "__main__":
    mechanism = m.get_mechanism()
    pressure = np.linspace(50e2, 200e2, 50)[:, np.newaxis]  # [Pa]
    bypass_fraction = np.linspace(0.99, 0, 100)

    T_core, SER_C2H2, efficiency = m.run_sweep(
        massflow_total=m.slm_to_kgps(m.FLOWRATE, m.X0, mechanism),
        X0=m.X0,
        bypass_fraction=bypass_fraction,
        power=m.POWER,
        pressure=pressure,
        volume_core=m.VOLUME_CORE,
        volume_mix=m.VOLUME_MIX,
        mechanism=mechanism,
    )

    P, BP = np.broadcast_arrays(pressure, bypass_fraction)
    out = pd.DataFrame(
        {
            "pressure_mbar": P.ravel() / 100,
            "bypass_fraction": BP.ravel(),
            "T_core_K": T_core.ravel(),
            "SER_C2H2_kWhpkg": SER_C2H2.ravel(),
            "efficiency_pct": efficiency.ravel() * 100,
        }
    )
    (DIR_OUTPUT / "model").mkdir(parents=True, exist_ok=True)
    out.to_csv(DIR_OUTPUT / "model" / f"bypass_sweep_{m.mechanism_name(mechanism)}.csv", index=False, float_format="%.10g")
    print(f"{len(out)} cases, {out['T_core_K'].isna().sum()} failed")
