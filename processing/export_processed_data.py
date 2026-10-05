"""Export the intermediate analysis results to the plain-text files in `data/`.

This script documents how the files in `data/` were produced. It is NOT needed to
reproduce the figures, and it cannot be run without the original working directory
of the author (which contains the pickled intermediate results listed below).

Usage:
    uv run processing/export_processed_data.py /path/to/original/CH4_H2 /path/to/refit/99_results_raman.pkl

Inputs (relative to the original working directory):
    experiment_2026/260416_1d/99_results_raman.pkl   Raman temperature profiles (process_raman_2026.py)
    experiment_2026/260416_1d/GC/99_results_gc.pkl   GC analysis results (process_gc_2026.py)
    experiment_2026/260416_1d/GC/*.rslt/*_MCR.pdf    GC reports of every injection
    results_processed/Raman.pkl                      2025 Raman fits, source of the Fig. 2 spectrum
    model_bypass_sweep_C2H2_2_20.pkl                 Model sweep (model/bypass_sweep.py)
and the output of a refit with the current `process_raman_2026.py`, which also contains the
spectra.

Per run, `data/raw/<run>/` gets the temperature profile, the spectrum at every radial position
and the GC reports. Run directories are named like the GC measurements, e.g.
`12_500W_6H2_4CH4_3Ar_100mbar`.
"""

import json
import pickle
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DIR_DATA = Path(__file__).resolve().parents[1] / "data"
DIR_RAW = DIR_DATA / "raw"

# Run 07 was excluded from the analysis; its conditions were repeated in run 10.
EXCLUDED_RUNS = [7]

GC_SPECIES = ["H2", "Ar", "CH4", "C2H2", "C2H4", "C2H6", "C3H6"]


def run_dirs(dir_orig: Path) -> dict[int, Path]:
    """Output directory of every used run, named like its GC measurement."""
    df = pd.read_pickle(dir_orig / "experiment_2026/260416_1d/GC/99_results_gc.pkl")
    dirs = {int(path.split("_")[0]): DIR_RAW / path for path in df["path"]}
    return {run_id: d for run_id, d in sorted(dirs.items()) if run_id not in EXCLUDED_RUNS}


def export_raman_profiles(dir_orig: Path):
    """`raw/<run>/temperature_profile.csv`: the temperatures used in the paper."""
    dirs = run_dirs(dir_orig)
    df = pd.read_pickle(dir_orig / "experiment_2026/260416_1d/99_results_raman.pkl")
    for _, run in df.iterrows():
        run_id = int(run["path"].split("_")[0])
        if run_id in EXCLUDED_RUNS:
            continue
        profile = pd.DataFrame(
            {"r_mm": run["x"], "T_K": np.round(run["T"], 3), "T_err_K": np.round(run["T_err"], 3)}
        ).sort_values("r_mm")
        dirs[run_id].mkdir(parents=True, exist_ok=True)
        profile.to_csv(dirs[run_id] / "temperature_profile.csv", index=False)
    print(f"Raman: {len(dirs)} temperature profiles")


def export_gc_results(dir_orig: Path):
    df = pd.read_pickle(dir_orig / "experiment_2026/260416_1d/GC/99_results_gc.pkl")
    rows = []
    for _, run in df.iterrows():
        run_id = int(run["path"].split("_")[0])
        if run_id in EXCLUDED_RUNS:
            continue
        row = {
            "run_id": run_id,
            "power_W": run["power_W"],
            "pressure_mbar": run["pressure_mbar"],
            "H2_in_slm": run["flowrates_in"]["H2"],
            "CH4_in_slm": run["flowrates_in"]["CH4"],
            "Ar_in_slm": run["flowrates_in"]["Ar"],
        }
        for sp in GC_SPECIES:
            row[f"{sp}_out_slm"] = run["flowrates_out"][sp]
            row[f"{sp}_out_unc_rel"] = run["flowrates_out_unc_rel"][sp]
        # All derived scalar quantities (yields, efficiency, SER, ...) with their uncertainties
        for col in df.columns:
            if col.startswith(("conversion", "yield", "P_c2", "efficiency", "SER", "Clack", "selectivity")):
                row[col] = run[col]
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("run_id")
    out.to_csv(DIR_DATA / "gc_results.csv", index=False, float_format="%.6g")
    print(f"GC: {len(out)} runs")


def export_raman_spectrum(dir_orig: Path):
    with open(dir_orig / "results_processed/Raman.pkl", "rb") as f:
        results = pickle.load(f)
    # Fig. 2: 700 W, 50 mbar, 4 slm H2 + 6 slm CH4
    (r,) = [r for r in results if r["pressure"] == 50 and r["slmH2"] == 4 and r["slmCH4"] == 6]
    assert np.array_equal(r["data"]["lambda"], r["fit"]["lambda"])
    pd.DataFrame(
        {
            "wavelength_nm": r["data"]["lambda"],
            "I_perp": r["data"]["data"],
            "I_par_counts": r["s_hor"]["data"],
            "I_fit": r["fit"]["data"],
        }
    ).to_csv(DIR_DATA / "raman_spectrum_fig2.csv", index=False, float_format="%.8g")
    meta = {
        "source_file": r["filename"],
        "power_W": r["power"],
        "pressure_mbar": r["pressure"],
        "H2_in_slm": r["slmH2"],
        "CH4_in_slm": r["slmCH4"],
        "T_K": r["T"],
        "T_err_K": r["T_err"],
        "A_bg": r["fitparameters"]["A_bg"].value,
    }
    with open(DIR_DATA / "raman_spectrum_fig2.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Spectrum: T = {r['T']:.0f} K")


def export_model_sweep(dir_orig: Path):
    with open(dir_orig / "model_bypass_sweep_C2H2_2_20.pkl", "rb") as f:
        obj = pickle.load(f)
    P, BP = np.broadcast_arrays(obj["pressure"], obj["bypass_fraction"])
    out = pd.DataFrame(
        {
            "pressure_mbar": P.ravel() / 100,
            "bypass_fraction": BP.ravel(),
            "T_core_K": obj["T_core"].ravel(),
            "SER_C2H2_kWhpkg": obj["SER_C2H2"].ravel(),
            "efficiency_pct": obj["efficiency"].ravel(),
        }
    )
    out.to_csv(DIR_DATA / "model" / "bypass_sweep.csv", index=False, float_format="%.10g")
    print(f"Model: {len(out)} cases, {out['T_core_K'].isna().sum()} failed")


def export_raman_spectra(dir_orig: Path, f_refit: Path):
    """`raw/<run>/raman_spectrum_r<RR>mm.csv`: the spectrum at every radial position, from the
    output of process_raman_2026.py."""
    dirs = run_dirs(dir_orig)
    df = pd.read_pickle(f_refit)
    n = 0
    for _, run in df.iterrows():
        run_id = int(run["path"].split("_")[0])
        for r_mm, s in run["spectra"].items():
            spectrum = pd.DataFrame(
                {
                    "wavelength_nm": s["wavelength_nm"],
                    "I_raw": s["I_perp"],
                    "I_bg": s["I_bg"],
                    "I_bg_removed": s["I_perp"] - s["I_bg"],
                    "I_fit": s["I_fit"],
                    "I_fit_bg_removed": s["I_fit"] - s["I_bg"],
                    "I_perp_counts": s["I_perp_counts"],
                    "I_par_counts": s["I_par_counts"],
                }
            ).sort_values("wavelength_nm", kind="stable")
            spectrum.to_csv(dirs[run_id] / f"raman_spectrum_r{float(r_mm):02.0f}mm.csv", index=False, float_format="%.6g")
            n += 1
    print(f"Spectra: {n}")


def export_gc_reports(dir_orig: Path):
    """`raw/<run>/gc_reports/` (and `gc_reports/blank/`): the GC report of every injection."""
    dirs = run_dirs(dir_orig)
    n = 0
    for f in sorted((dir_orig / "experiment_2026/260416_1d/GC").glob("*.rslt/*_MCR.pdf")):
        name = f.parent.name.removesuffix(".rslt")
        run_id = int(name.split("_")[0])
        if run_id not in dirs:
            continue
        m = re.match(r"(\d{4}-\d\d-\d\d) (\d\d-\d\d-\d\d) \(GMT \+02-00\).*-Rep(\d+)_\d+_MCR\.pdf", f.name)
        dest = dirs[run_id] / "gc_reports" / ("blank" if name.endswith("_blank") else "")
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest / f"{m[1]}_{m[2]}_Rep{m[3]}.pdf")
        n += 1
    print(f"GC reports: {n}")


if __name__ == "__main__":
    dir_orig = Path(sys.argv[1])
    export_raman_profiles(dir_orig)
    export_raman_spectra(dir_orig, Path(sys.argv[2]))
    export_gc_reports(dir_orig)
    export_gc_results(dir_orig)
    export_raman_spectrum(dir_orig)
    export_model_sweep(dir_orig)
