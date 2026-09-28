# Processing (provenance)

These scripts document how the files in `../data/` were obtained from the raw measurement data.
They are **not needed to reproduce the figures**, and they cannot be run from this repository
alone: they need the raw spectra and chromatograms (available from the author on
request) and in-house analysis packages.

| Script | Input | Output | Requires |
|--------|-------|--------|----------|
| `process_raman_2026.py` | Raw Raman spectra of the radial scans (Andor `.sif`) | `99_results_raman.pkl` | [ramlab](https://github.com/Brightsite-Plasmalab/ramlab), [labctl](https://github.com/Brightsite-Plasmalab/labctl) |
| `process_raman_2025.py` | Raw Raman spectra of the Figure 2 campaign | `Raman.pkl` | ramlab, labctl |
| `process_gc_2026.py` | Raw GC results (`.rslt`) and calibration method (`.met`) | `99_results_gc.pkl` | gaschrom (not public) |
| `export_processed_data.py` | The three files above, and the model results | `../data/*` | this package |

The `labctl` package on PyPI is an unrelated project; install the one linked above.
