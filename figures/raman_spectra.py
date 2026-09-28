# %% [markdown]
# # Raman spectra behind the temperature profiles (not in the paper)
# For every run, the spectrum at each radial position: the measured spectrum in vertical (⟂)
# polarization, the non-Raman background (the ∥ spectrum, scaled by the fit), and the fit, all
# with the background removed.
#
# Output: `output/raman_spectra/run<NN>.pdf`

# %%
import matplotlib.pyplot as plt
import pandas as pd

from ch4_coupling import DIR_DATA
from ch4_coupling.data import load_raman_spectra
from ch4_coupling.plotting import savefig

spectra = load_raman_spectra()
profiles = pd.read_csv(DIR_DATA / "raman_temperature_profiles.csv")

for run_id, run in spectra.groupby("run_id"):
    radii = sorted(run["r_mm"].unique())
    fig, axes = plt.subplots(len(radii), 1, figsize=(5, 1.6 * len(radii)), sharex=True, squeeze=False)
    conditions = profiles[profiles["run_id"] == run_id].iloc[0]
    fig.suptitle(
        f"Run {run_id}: {conditions['power_W']:.0f} W, {conditions['pressure_mbar']:.0f} mbar, "
        f"{conditions['H2_in_slm']:.0f} slm H$_2$ + {conditions['CH4_in_slm']:.0f} slm CH$_4$"
    )
    for ax, r_mm in zip(axes[:, 0], radii):
        s = run[run["r_mm"] == r_mm]
        T = profiles[(profiles["run_id"] == run_id) & (profiles["r_mm"] == r_mm)].iloc[0]
        ax.plot(s["wavelength_nm"], s["I_bg_removed"], ".", color="r", markersize=2, label="Measured − background")
        ax.plot(s["wavelength_nm"], s["I_fit_bg_removed"], "k-", linewidth=0.8, label="Fit − background")
        ax.set_title(f"r = {r_mm:.0f} mm, T = {T['T_K']:.0f} ± {2 * T['T_err_K']:.0f} K (2σ)", fontsize=8)
        ax.set_ylabel("Intensity [a.u.]")
    axes[0, 0].legend(fontsize=7)
    axes[-1, 0].set_xlabel("Wavelength [nm]")
    fig.tight_layout()
    savefig(f"raman_spectra/run{run_id:02d}")
    plt.close(fig)
