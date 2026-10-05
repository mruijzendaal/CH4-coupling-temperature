"""Load the measurement data in `data/` into one table with a row per experimental run."""

from pathlib import Path

import numpy as np
import pandas as pd

from ch4_coupling import DIR_DATA

DIR_RAW = DIR_DATA / "raw"


def run_dir(run_id: int) -> Path:
    """Directory with the data of one run, e.g. `data/raw/12_500W_6H2_4CH4_3Ar_100mbar`."""
    (d,) = DIR_RAW.glob(f"{run_id:02d}_*")
    return d


def load_temperature_profile(run_id: int) -> pd.DataFrame:
    """Radial temperature profile of one run: columns `r_mm`, `T_K` and `T_err_K` (1 sigma)."""
    return pd.read_csv(run_dir(run_id) / "temperature_profile.csv")


def load_raman_spectra(run_id: int) -> dict[float, pd.DataFrame]:
    """Raman spectra behind the temperature profile of one run, by radial position [mm]
    (see data/README.md)."""
    profile = load_temperature_profile(run_id)
    return {
        r_mm: pd.read_csv(run_dir(run_id) / f"raman_spectrum_r{r_mm:02.0f}mm.csv") for r_mm in profile["r_mm"]
    }


def load_runs() -> pd.DataFrame:
    """Combine the Raman temperature profiles and GC results of every run.

    Returns one row per run. The columns `r_mm`, `T_K` and `T_err_K` hold the radial
    temperature profile as arrays; `T_max` is the peak temperature of that profile and
    `T_max_err` its (1 sigma) fit uncertainty.
    """
    df = pd.read_csv(DIR_DATA / "gc_results.csv").sort_values("run_id", ignore_index=True)
    profiles = [load_temperature_profile(run_id) for run_id in df["run_id"]]
    for column in ["r_mm", "T_K", "T_err_K"]:
        df[column] = [p[column].to_numpy() for p in profiles]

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

