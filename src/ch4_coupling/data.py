"""Load the measurement data in `data/` into one table with a row per experimental run."""

import numpy as np
import pandas as pd

from ch4_coupling import DIR_DATA


def load_runs() -> pd.DataFrame:
    """Combine the Raman temperature profiles and GC results of every run.

    Returns one row per run. The columns `r_mm`, `T_K` and `T_err_K` hold the radial
    temperature profile as arrays; `T_max` is the peak temperature of that profile and
    `T_max_err` its (1 sigma) fit uncertainty.
    """
    raman = pd.read_csv(DIR_DATA / "raman_temperature_profiles.csv")
    gc = pd.read_csv(DIR_DATA / "gc_results.csv")

    conditions = ["run_id", "power_W", "pressure_mbar", "H2_in_slm", "CH4_in_slm"]
    profiles = pd.DataFrame(
        [
            {**dict(zip(conditions, key)), **{c: group[c].to_numpy() for c in ["r_mm", "T_K", "T_err_K"]}}
            for key, group in raman.groupby(conditions)
        ]
    )
    df = profiles.merge(gc, on=conditions, how="inner", validate="one_to_one")
    assert len(df) == len(profiles) == len(gc), "Raman and GC runs do not match"

    df["total_flow_slm"] = df["H2_in_slm"] + df["CH4_in_slm"]
    df["CH4_pct"] = df["CH4_in_slm"] / df["total_flow_slm"] * 100
    idx_max = df["T_K"].apply(np.argmax)
    df["T_max"] = [T[i] for T, i in zip(df["T_K"], idx_max)]
    df["T_max_err"] = [T_err[i] for T_err, i in zip(df["T_err_K"], idx_max)]
    return df


def select(df: pd.DataFrame, **fixed) -> pd.DataFrame:
    """Select the runs where every given column equals the given value, e.g.
    `select(df, power_W=500, pressure_mbar=100)`."""
    mask = np.ones(len(df), dtype=bool)
    for column, value in fixed.items():
        mask &= np.isclose(df[column], value)
    return df[mask]


def load_model_sweep():
    """Model results on a (pressure, bypass fraction) grid, as 2D arrays indexed [pressure, bypass]."""
    sweep = pd.read_csv(DIR_DATA / "model" / "bypass_sweep.csv")
    pressures = np.unique(sweep["pressure_mbar"])
    grid = {"pressure_mbar": pressures}
    for column in ["bypass_fraction", "T_core_K", "SER_C2H2_kWhpkg", "efficiency_pct"]:
        grid[column] = sweep[column].to_numpy().reshape(len(pressures), -1)
    return grid


def load_raman_spectra() -> pd.DataFrame:
    """Raman spectra behind every temperature in `raman_temperature_profiles.csv`: one row per
    run, radial position and wavelength (see data/README.md)."""
    return pd.read_csv(DIR_DATA / "raman_spectra.csv")
