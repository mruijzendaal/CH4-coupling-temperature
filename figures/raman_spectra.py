# %% [markdown]
# # Raman spectra behind the temperature profiles (not in the paper)
# For every run, the spectrum at each radial position: the measured spectrum in vertical (⟂)
# polarization, the non-Raman background (the ∥ spectrum, scaled by the fit), and the fit, all
# with the background removed.
#
# Output: `output/raman_spectra/run<NN>.pdf`

# %%
import matplotlib.pyplot as plt

from ch4_coupling.data import load_raman_spectra, load_runs, load_temperature_profile
from ch4_coupling.plotting import savefig

for _, run in load_runs().iterrows():
    run_id = run["run_id"]
    profile = load_temperature_profile(run_id).set_index("r_mm")
    spectra = load_raman_spectra(run_id)
    fig, axes = plt.subplots(len(spectra), 1, figsize=(5, 1.6 * len(spectra)), sharex=True, squeeze=False)
    fig.suptitle(
        f"Run {run_id}: {run['power_W']:.0f} W, {run['pressure_mbar']:.0f} mbar, "
        f"{run['H2_in_slm']:.0f} slm H$_2$ + {run['CH4_in_slm']:.0f} slm CH$_4$"
    )
    for ax, (r_mm, s) in zip(axes[:, 0], spectra.items()):
        T = profile.loc[r_mm]
        ax.plot(s["wavelength_nm"], s["I_bg_removed"], ".", color="r", markersize=2, label="Measured − background")
        ax.plot(s["wavelength_nm"], s["I_fit_bg_removed"], "k-", linewidth=0.8, label="Fit − background")
        ax.set_title(f"r = {r_mm:.0f} mm, T = {T['T_K']:.0f} ± {2 * T['T_err_K']:.0f} K (2σ)", fontsize=8)
        ax.set_ylabel("Intensity [a.u.]")
    axes[0, 0].legend(fontsize=7)
    axes[-1, 0].set_xlabel("Wavelength [nm]")
    fig.tight_layout()
    savefig(f"raman_spectra/run{run_id:02d}")
    plt.close(fig)
