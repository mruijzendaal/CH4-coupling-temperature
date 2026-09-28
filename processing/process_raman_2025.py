"""Fit the gas temperature to the Raman spectrum shown in Figure 2.

Provenance only: this script documents how `data/raman_spectrum_fig2.*` was obtained from the
raw spectra of the measurement campaign of 7 January 2025. It requires the raw Andor .sif files
and their `_idx.pkl` index files (not included in this repository, available from the author on
request) and the in-house packages `ramlab` and `labctl` (see process_raman_2026.py).

Usage:
    python processing/process_raman_2025.py /path/to/250107
Writes `Raman.pkl` into that directory, which `export_processed_data.py` converts to
`data/raman_spectrum_fig2.csv` and `.json`.
"""

import pickle
import re
import sys
from pathlib import Path

import toddler
from labctl.experiments import PolarisationFilterExperiment
from ramlab.fit.modifiers import MeasurementSpectrum, WavelengthAxisCorrection
from ramlab.fit.recipe_unpolarised_bg import UnpolarisedBackgroundFit
from ramlab.molecules.H2 import H2
from ramlab.molecules.polarisation import Polarisation
from ramlab.simulate.linespreadfunction import Voigt
from ramlab.simulate.raw import RawBinnedSimulationMethod

# Spectrum used to determine the line shape and the wavelength axis
CALIBRATION = "06_16slmH2_04slmCH4_01slmAr_075mbar_0700W"


def get_spectra(f_data: Path, f_index: Path):
    """Vertically (⟂) and horizontally (∥) polarized spectrum of a measurement."""
    results = PolarisationFilterExperiment.postprocess(f_data, f_index)
    s_ver = results["ver"][-1].squeeze().c.bin2(1, method="mean", axis=0)
    s_hor = results["hor"][-1].squeeze().c.bin2(1, method="mean", axis=0)
    return s_ver, s_hor


if __name__ == "__main__":
    dir_data = Path(sys.argv[1])
    fit = UnpolarisedBackgroundFit(
        molecule=H2,
        transitions=H2.get_all_transitions(laser_wavelength=532e-9).filter(dv=1),
        polarisation=Polarisation.COMBINED,
        lineshape=Voigt(w_g=0.1, w_l=0.1),
        meas_modifiers=[WavelengthAxisCorrection(2)],
        simulation_method=RawBinnedSimulationMethod(N_bin=1),
    )

    # Determine the line shape and wavelength axis, then fix them (except the wavelength offset)
    s_ver, s_hor = get_spectra(dir_data / f"{CALIBRATION}.sif", dir_data / f"{CALIBRATION}_idx.pkl")
    fit.prepare(s_hor)
    calibration = fit.fit(MeasurementSpectrum(s_ver))
    fit.apply_parameters(
        calibration.fit_params,
        vary_l=False, vary_g=False, vary_w=False, vary_q=False,
        vary_wl=[True, False, False, False],
    )
    fit.prepare(s_hor)
    fit.fit(MeasurementSpectrum(s_ver))

    # Fit all spectra of the campaign sequentially (each fit starts from the previous result),
    # as in the original analysis. Figure 2 shows 05_04slmH2_06slmCH4_01slmAr_050mbar_0700W.
    results_summary = []
    for f, (slmH2, slmCH4, pressure, power) in toddler.files.filenames.glob(
        dir_data, "*.sif", r"(\d+)slmH2", r"(\d+)slmCH4", r"(\d+)mbar", r"(\d+)W"
    ):
        if None in (slmH2, slmCH4, pressure, power) or "bb" in f.name or "bg" in f.name:
            continue
        f_index = f.with_stem(f.stem + "_idx").with_suffix(".pkl")
        # Spectra recorded with a different grating/center wavelength are skipped, except g3c675
        if "g3c675" in f.name:
            f_index = f_index.with_name(f_index.name.replace("_g3c675", ""))
        elif re.findall(r"g\dc\d{3}", f.name):
            continue
        if not f_index.exists():
            continue

        s_ver, s_hor = get_spectra(f, f_index)
        fit.prepare(s_hor)
        fitresults = fit.fit(MeasurementSpectrum(s_ver))
        print(f"{f.name}: T = {fitresults.T:.0f} ± {fitresults.T_err:.0f} K (1 sigma)")
        results_summary.append({
            **fitresults.to_dict(),
            "s_hor": s_hor.to_dict(),
            "s_ver": s_ver.to_dict(),
            "filename": f.name,
            "power": power,
            "pressure": pressure,
            "slmH2": slmH2,
            "slmCH4": slmCH4,
        })

    with open(dir_data / "Raman.pkl", "wb") as f:
        pickle.dump(results_summary, f)
