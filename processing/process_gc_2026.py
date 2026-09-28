"""Analyze the gas chromatograms of the exhaust (Section 2.3).

Provenance only: this script documents how `data/gc_results.csv` was obtained from the raw
GC data. It requires the raw Agilent 990 Micro GC result files (`*.rslt`) of the measurement
campaign of 16 April 2026 and the GC calibration method `20260424.met` (not included in this
repository, available from the author on request), and the in-house package `gaschrom`
(https://github.com/Brightsite-Plasmalab/gaschrom, currently not public).

Usage:
    python processing/process_gc_2026.py /path/to/260416_1d/GC /path/to/20260424.met
Writes `99_results_gc.pkl` into the GC directory, which `export_processed_data.py` converts to
`data/gc_results.csv`.
"""

import dataclasses
import sys
from pathlib import Path

import gaschrom
import gaschrom.methane
import pandas as pd

if __name__ == "__main__":
    dir_gc = Path(sys.argv[1])
    calibration = gaschrom.get_calibrations(sys.argv[2])

    output = {}
    for measurement in dir_gc.glob("*.rslt"):
        if measurement.stem.endswith("_blank"):
            continue
        blank = measurement.with_stem(measurement.stem + "_blank")
        results = gaschrom.methane.process(measurement, calibration=calibration, f_blank=blank if blank.exists() else None)
        output[measurement.stem] = results

    df = pd.DataFrame([dataclasses.asdict(v) for v in output.values()])
    df.to_pickle(dir_gc / "99_results_gc.pkl")
