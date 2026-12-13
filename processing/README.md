# Processing (provenance)

These scripts document how the files in `../data/` were obtained from the raw measurement data.
They are **not needed to reproduce the figures**, and they cannot be run from this repository
alone: they need the original measurement files (Andor `.sif` spectra and GC `.rslt` results,
available from the author on request) and in-house analysis packages. The exported spectra and
the printed GC reports are included in `data/raw/<run>/`.

| Script | Input | Output | Requires |
|--------|-------|--------|----------|
| `process_raman_2026.py` | Raw Raman spectra of the radial scans (Andor `.sif`) | `99_results_raman.pkl` (temperatures and spectra) | [ramlab](https://github.com/Brightsite-Plasmalab/ramlab), [labctl](https://github.com/Brightsite-Plasmalab/labctl) |
| `process_raman_2025.py` | Raw Raman spectra of the Figure 2 campaign | `Raman.pkl` | ramlab, labctl |
| `process_gc_2026.py` | Raw GC results (`.rslt`) and calibration method (`.met`) | `99_results_gc.pkl` | gaschrom (not public) |
| `export_processed_data.py` | The files above, the GC reports, and the model results | `../data/*` | this package |

The `labctl` package on PyPI is an unrelated project; install the one linked above.

## Environment for the Raman processing

The temperatures in `data/raw/<run>/temperature_profile.csv` were produced on 28 May 2026 with
development versions of the in-house packages. The spectra (`data/raw/<run>/raman_spectrum_r<RR>mm.csv`) were exported later by
refitting the raw data in a reconstruction of that environment, which reproduces the published
temperatures to within 0.01σ (at most 2 K, median 0.015 K). To rebuild it:

| Package | Version |
|---------|---------|
| Python | 3.13 |
| numpy | 2.2.1 (required by h2_rovib_me) |
| scipy, pandas, lmfit, sympy, py3nj, sif_parser, cantera, matplotlib, wedme-plots, ttictoc, tqdm | latest (tested: scipy 1.18.1, pandas 3.0.6, lmfit 1.3.4, sympy 1.14.0, py3nj 0.2.1, sif_parser 0.3.6, cantera 3.2.0) |
| [labctl](https://github.com/Brightsite-Plasmalab/labctl) | commit `7edca22` |
| [ramlab](https://github.com/Brightsite-Plasmalab/ramlab) | commit `9121a58` + `patches/ramlab.patch` |
| [toddler](https://github.com/mruijzendaal/toddler) | commit `e40f9e0` + `patches/toddler.patch` |
| [h2_rovib_me](https://github.com/Brightsite-Plasmalab/H2-PolarizabilityMatrixElements) | commit `3d385a3` + `patches/H2-PolarizabilityMatrixElements.patch` |

Apply a patch in a checkout of the package's commit with `patch -p2 < .../<package>.patch`, and
install the packages with `uv pip install --no-deps <path>`.

The ramlab patch contains one change that matters for the results: the fit residuals are
weighted by `1/sqrt(I)` (in `FitRecipe`). Without this weighting, the temperatures differ by up
to 45 K (median 6 K) and the uncertainties are about 12% smaller.
