# %% [markdown]
# # Figure 2: polarization-resolved laser scattering spectrum
# Measured spectrum in both polarizations, and the fitted Raman spectrum of H2, at
# 700 W, 50 mbar, 4 slm H2 + 6 slm CH4. The uncertainty in the legend is 3 sigma.
#
# Output: `output/fig2_raman_spectrum.pdf`

# %%
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import wedme
from matplotlib.ticker import FormatStrFormatter

from ch4_coupling import DIR_DATA
from ch4_coupling.plotting import new_figure, savefig

spectrum = pd.read_csv(DIR_DATA / "raman_spectrum_fig2.csv")
with open(DIR_DATA / "raman_spectrum_fig2.json") as f:
    fit = json.load(f)

# The parallel polarization only contains the non-Raman (unpolarized) signal. It is scaled
# with the fitted background amplitude A_bg.
I_par = spectrum["I_par_counts"] / np.nanmax(spectrum["I_par_counts"]) * fit["A_bg"]

# %%
new_figure(figsize=(wedme.PAPER_SCW * 0.7, wedme.PAPER_DH))
plt.plot(spectrum["wavelength_nm"], I_par, "-", color="#aaa", label=r"Non-Raman ($\parallel$)")
plt.plot(spectrum["wavelength_nm"], spectrum["I_perp"], "r.", label=r"Non-Raman + Raman ($\perp$)")
plt.plot(spectrum["wavelength_nm"], spectrum["I_fit"], "k-", label=f"Fit (T = {fit['T_K']:.0f} ± {3 * fit['T_err_K']:.0f} K)")
plt.xlabel("Wavelength [nm]")
plt.ylabel("Intensity [a.u.]")
plt.xlim(spectrum["wavelength_nm"].min(), spectrum["wavelength_nm"].max())
plt.gca().xaxis.set_major_formatter(FormatStrFormatter("%.0f"))
plt.ylim(0)
plt.legend()
savefig("fig2_raman_spectrum")
plt.show()
