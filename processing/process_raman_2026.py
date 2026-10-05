"""Fit the gas temperature to the polarization-resolved Raman spectra of the radial scans.

Provenance only: this script documents how the temperature profiles in
`data/raw/<run>/temperature_profile.csv` were obtained from the raw spectra. It requires the raw
Andor .sif files of the measurement campaign of 16 April 2026 (not included in this repository,
available from the author on request) and the in-house packages
    ramlab   https://github.com/Brightsite-Plasmalab/ramlab       (Raman spectrum simulation and fitting, [31])
    labctl   https://github.com/Brightsite-Plasmalab/labctl       (experiment control and raw data parsing)
Note that the `labctl` package on PyPI is an unrelated project.

Usage:
    python processing/process_raman_2026.py /path/to/260416_1d /path/to/output_dir
Writes `99_results_raman.pkl` into the output directory, which `export_processed_data.py`
converts to `data/raw/<run>/temperature_profile.csv` and `raman_spectrum_r<RR>mm.csv`.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import toddler
from labctl.experiments import PolarisedTranslationStageExperiment
from ramlab.fit.modifiers import MeasurementSpectrum, WavelengthAxisCorrection
from ramlab.fit.recipe_unpolarised_bg import UnpolarisedBackgroundFit
from ramlab.molecules.H2 import H2
from ramlab.molecules.polarisation import Polarisation
from ramlab.simulate.linespreadfunction import Voigt
from ramlab.simulate.raw import RawBinnedSimulationMethod

LAMBDA_START = 672e-9  # [m]
LAMBDA_END = 685e-9  # [m]

# Measurements excluded from the analysis (run 07 was repeated as run 10)
SKIP = ["01_1d_500W_6H2_4CH4_50mbar", "07_1d_700W_6H2_4CH4_150mbar"]


def get_spectra(results, x_mm):
    """Median horizontally (∥) and vertically (⟂) polarized spectra at radial position x_mm."""
    x_str = f"x_{f'{x_mm:.3f}'.replace('.', '_')}mm"
    s_hor = results[f"{x_str}_hor"][0].c.median(axis=2).squeeze().slice(LAMBDA_START, LAMBDA_END)
    s_ver = results[f"{x_str}_ver"][0].c.median(axis=2).squeeze().slice(LAMBDA_START, LAMBDA_END)
    return s_hor, s_ver


def create_fit():
    """Fit of the vibrational Stokes Q-branch of H2 on top of an unpolarized background (Eq. 1)."""
    return UnpolarisedBackgroundFit(
        molecule=H2,
        transitions=H2.get_all_transitions(laser_wavelength=532e-9).filter(dv=1),
        polarisation=Polarisation.COMBINED,
        lineshape=Voigt(w_g=0.1, w_l=0.1),
        meas_modifiers=[WavelengthAxisCorrection(2)],
        simulation_method=RawBinnedSimulationMethod(N_bin=4),
    )


if __name__ == "__main__":
    dir_data = Path(sys.argv[1])
    dir_out = Path(sys.argv[2])
    fit = create_fit()

    # Step 1: determine the line shape and wavelength axis on a spectrum with a strong signal
    results, _ = PolarisedTranslationStageExperiment.postprocess(dir_data / "02_1d_300W_6H2_4CH4_100mbar.sif")
    s_hor, s_ver = get_spectra(results, 6.0)
    fit.prepare(s_hor)
    calibration = fit.fit(MeasurementSpectrum(s_ver))

    # Step 2: fit all spectra with these fixed line widths and wavelength axis (except its offset)
    meas = []
    for measurement, (num, P, slmH2, slmCH4, p) in toddler.files.filenames.glob(
        dir_data, "*.sif", r"^(\d+)_", r"(\d+)W", r"(\d+)H2", r"(\d+)CH4", r"(\d+)mbar"
    ):
        if P is None or measurement.stem in SKIP:
            continue

        results, info = PolarisedTranslationStageExperiment.postprocess(measurement)
        x = info["translation_loc"]
        T = np.zeros_like(x, dtype=float)
        T_err = np.zeros_like(x, dtype=float)
        spectra = {}

        for i, xi in enumerate(x):
            s_hor, s_ver = get_spectra(results, xi)
            if np.any(np.isnan(s_hor.sdata)) or np.any(np.isnan(s_ver.sdata)) or np.all(s_hor.sdata == 0) or np.all(s_ver.sdata == 0):
                print(f"Skipping {measurement.stem} at x={xi:.3f} mm due to missing data")
                continue

            fit.apply_parameters(
                calibration.fit_params,
                vary_l=False, vary_g=False, vary_w=False, vary_q=False,
                vary_wl=[True, False, False, False],
            )
            if int(num) == 17 and xi == 10.0:
                # Mask pixels above 60000 counts in this spectrum
                s_ver.data[s_ver.data > 60e3] = np.nan

            fit.fitparameters["T"].set(3000)
            fit.prepare(s_hor)
            fitresults = fit.fit(MeasurementSpectrum(s_ver))
            T[i] = fitresults.T
            T_err[i] = fitresults.T_err
            # Spectra on the corrected wavelength axis of the fit. The ⟂ spectrum is normalized to
            # its maximum; the ∥ spectrum (the non-Raman background) is scaled by the fitted A_bg.
            data = fitresults.to_dict()
            spectra[xi] = {
                "wavelength_nm": data["data"]["lambda"],
                "I_perp": data["data"]["data"],
                "I_bg": s_hor.c.normalize(axis=0).sdata * fitresults.fit_params["A_bg"].value,
                "I_fit": data["fit"]["data"],
                "I_perp_counts": data["data_orig"]["data"],
                "I_par_counts": s_hor.sdata,
            }

        meas.append({"path": measurement.stem, "P": P, "slmH2": slmH2, "slmCH4": slmCH4, "p": p, "x": x, "T": T, "T_err": T_err, "spectra": spectra})

    dir_out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(meas).to_pickle(dir_out / "99_results_raman.pkl")
