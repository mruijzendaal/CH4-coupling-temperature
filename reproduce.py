"""Reproduce all figures and tables of the paper.

    uv run reproduce.py            Figures 2-7, from the data in `data/` (about 30 s)
    uv run reproduce.py --model    Also re-run the chemical kinetic model: Table 1 and the
                                   model results of Figure 7 (15-35 min). Uses GRI-Mech
                                   3.0 unless the chemistry set of the paper is
                                   provided (see README.md).

Results are written to `output/`.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

FIGURES = [
    "figures/fig2_raman_spectrum.py",
    "figures/fig3to6_parameter_scans.py",
    "figures/fig7_performance_vs_temperature.py",
    "figures/raman_spectra.py",
]
MODEL = [
    "model/bypass_sweep.py",
    "model/sensitivity_table1.py",
]


def run(script):
    print(f"Running {script}...", flush=True)
    t0 = time.time()
    # Render without a display; `plt.show()` in the scripts is then a no-op
    env = os.environ | {"MPLBACKEND": "Agg", "PYTHONWARNINGS": "ignore:FigureCanvasAgg is non-interactive:UserWarning"}
    subprocess.run([sys.executable, ROOT / script], cwd=ROOT, env=env, check=True)
    print(f"  done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    for script in FIGURES + (MODEL if "--model" in sys.argv else []):
        run(script)
    print(f"All results are in {ROOT / 'output'}")
