# %% [markdown]
# # Table 1: model sensitivity
# Sensitivity of the model energy efficiency to a ±25% change of each input parameter,
# relative to the default values. For each parameter, the efficiency-temperature curve
# (obtained by sweeping the bypass fraction) is compared with the default curve, and the
# largest deviation within a temperature window is expressed relative to the average
# default efficiency in that window.
#
# Writes `output/table1_model_sensitivity_<mechanism>.csv`. Uses the chemistry set of Wang et
# al. if present in `mechanism/` (as in the paper), and GRI-Mech 3.0 otherwise (see README.md).
#
# NOTE: this script does NOT reproduce the values in Table 1 of the submitted manuscript; the
# code state that produced them has not been preserved. Result of this script with the
# chemistry set of Wang et al. (efficiency, %):
#
#   T window [K]  Power  Flow rate  CH4 fraction  V_core  V_effluent  Pressure
#   2100-2500         9         18            12      13           1        24
#   2500-3500         7          8             7       2           1         3
#
# Furthermore, the original sensitivity code scaled the CH4 mole *number* (6) instead of the
# CH4 fraction, which gives a negative H2 fraction that Cantera clips to 0: both the -25% and
# +25% cases were pure CH4. `--original-ch4-bug` reproduces that behaviour (CH4 column: 24 and 9);
# the default is the corrected calculation (45% and 75% CH4).

# %%
import sys

import numpy as np
import pandas as pd

from ch4_coupling import DIR_OUTPUT
from ch4_coupling import model as m

T_WINDOWS = [(2100, 2500), (2500, 3500)]  # [K]
BYPASS_FRACTION = np.linspace(0.99, 0, 40)


def efficiency_curve(**overrides):
    """Efficiency versus core temperature for the default parameters, with `overrides`."""
    kwargs = dict(
        massflow_total=massflow_default,
        X0=m.X0,
        power=m.POWER,
        pressure=m.PRESSURE,
        volume_core=m.VOLUME_CORE,
        volume_mix=m.VOLUME_MIX,
        mechanism=mechanism,
    ) | overrides
    T, _, eff = m.run_sweep(bypass_fraction=BYPASS_FRACTION, **kwargs)
    valid = np.isfinite(T) & np.isfinite(eff)
    order = np.argsort(T[valid])
    return T[valid][order], eff[valid][order]


def max_deviation(T_ref, eff_ref, T_case, eff_case, T_min, T_max):
    """Largest absolute efficiency difference in the overlapping part of the temperature window."""
    T_low = max(T_ref.min(), T_case.min(), T_min)
    T_high = min(T_ref.max(), T_case.max(), T_max)
    if T_high <= T_low:
        return np.nan
    T_common = np.linspace(T_low, T_high, 300)
    return np.max(np.abs(np.interp(T_common, T_case, eff_case) - np.interp(T_common, T_ref, eff_ref)))


def CH4_fraction_case(factor, original_ch4_bug):
    CH4_default = m.X0["CH4"] / sum(m.X0.values())  # 0.6
    if original_ch4_bug:
        # Original calculation: scales the CH4 mole *number* (6) instead of the fraction.
        # This gives a negative H2 fraction, which Cantera clips to 0: i.e. pure CH4.
        CH4 = factor * m.X0["CH4"]
    else:
        CH4 = factor * CH4_default
    X0 = {"CH4": CH4, "H2": 1 - CH4}
    return {"X0": X0, "massflow_total": m.slm_to_kgps(m.FLOWRATE, X0, mechanism)}


if __name__ == "__main__":
    original_ch4_bug = "--original-ch4-bug" in sys.argv
    mechanism = m.get_mechanism()
    massflow_default = m.slm_to_kgps(m.FLOWRATE, m.X0, mechanism)

    parameters = {
        "Power": lambda f: {"power": f * m.POWER},
        "Flow rate": lambda f: {"massflow_total": f * massflow_default},
        "CH4 fraction": lambda f: CH4_fraction_case(f, original_ch4_bug),
        "V_core": lambda f: {"volume_core": f * m.VOLUME_CORE},
        "V_effluent": lambda f: {"volume_mix": f * m.VOLUME_MIX},
        "Pressure": lambda f: {"pressure": f * m.PRESSURE},
    }

    T_ref, eff_ref = efficiency_curve()
    curves = {name: [efficiency_curve(**case(f)) for f in (0.75, 1.25)] for name, case in parameters.items()}

    rows = []
    for T_min, T_max in T_WINDOWS:
        in_window = (T_ref >= T_min) & (T_ref <= T_max)
        eff_avg = np.mean(eff_ref[in_window])
        row = {"T_window_K": f"{T_min}-{T_max}"}
        for name, cases in curves.items():
            deviation = np.nanmax([max_deviation(T_ref, eff_ref, T, eff, T_min, T_max) for T, eff in cases])
            row[name] = round(deviation / eff_avg * 100)
        rows.append(row)

    table = pd.DataFrame(rows).set_index("T_window_K")
    print("max |Δη/η0| [%]" + (" (with original CH4 fraction bug)" if original_ch4_bug else ""))
    print(table.to_string())
    DIR_OUTPUT.mkdir(exist_ok=True)
    name = f"table1_model_sensitivity_{m.mechanism_name(mechanism)}" + ("_original_ch4_bug" if original_ch4_bug else "")
    table.to_csv(DIR_OUTPUT / f"{name}.csv")
