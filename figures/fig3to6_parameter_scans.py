# %% [markdown]
# # Figures 3-6: parameter scans
# For each scan, one experimental parameter is varied while the others are fixed:
#
# | Figure | Varied            | Fixed                          |
# |--------|-------------------|--------------------------------|
# | 3      | total flow rate   | 500 W, 100 mbar, 40% CH4       |
# | 4      | power             | 10 slm, 100 mbar, 40% CH4      |
# | 5      | pressure          | 500 W, 10 slm, 40% CH4         |
# | 6      | CH4 fraction      | 500 W, 10 slm, 100 mbar        |
#
# (a) shows the radial temperature profiles, (b) the carbon yields from the GC.
#
# Output: `output/fig{3,4,5,6}{a,b}_*.pdf`

# %%
import matplotlib.pyplot as plt

from ch4_coupling.data import load_runs, select
from ch4_coupling.plotting import new_figure, plot_series, plot_temperature_profile, savefig

runs = load_runs()

# Label format for each varied parameter
LABELS = {
    "total_flow_slm": ("Total flow [slm]", lambda x: f"{x:.0f} slm"),
    "power_W": ("Power [W]", lambda x: f"{x:.0f} W"),
    "pressure_mbar": ("Pressure [mbar]", lambda x: f"{x:.0f} mbar"),
    "CH4_pct": ("CH$_4$ flow [%]", lambda x: f"{x:.0f}% CH$_4$"),
}


def plot_temperature_profiles(varied, **fixed):
    scan = select(runs, **fixed).sort_values(varied)
    new_figure()
    for value, group in scan.groupby(varied):
        (run,) = [run for _, run in group.iterrows()]
        plot_temperature_profile(run, label=LABELS[varied][1](value))
    plt.xlabel("Radial position [mm]")
    plt.xlim(-0.25, 13.25)
    plt.ylim(300)
    plt.ylabel("Temperature [K]")
    plt.legend()


def plot_yields(varied, relative_axis=False, **fixed):
    """Absolute carbon yields in slm C atoms: 2 C atoms per C2Hy molecule. If `relative_axis`,
    a second y-axis shows the yield relative to the CH4 input."""
    scan = select(runs, **fixed)
    new_figure()
    plot_series(scan[varied], scan["yield_C2H2_slm"] * 2, scan["yield_C2H2_slm_unc"] * 2)
    plot_series(scan[varied], scan["yield_C2H4_slm"] * 2, scan["yield_C2H4_slm_unc"] * 2)
    plot_series(scan[varied], scan["Clack"], scan["Clack_unc"])
    plt.xlabel(LABELS[varied][0])
    plt.ylabel("Yield [slm C atoms]")


def add_relative_yield_axis(CH4_in_slm):
    ax1 = plt.gca()
    ax2 = plt.twinx()
    ax2.grid(False)
    ax2.set_ylim(0, ax1.get_ylim()[1] / CH4_in_slm * 100)
    ax2.set_ylabel("Yield [%]", rotation=270, labelpad=7)


LEGEND = ["$C_2H_2$", "$C_2H_4$", "C$_{lack}$"]

# %% Figure 3: flow rate scan
plot_temperature_profiles("total_flow_slm", power_W=500, pressure_mbar=100, CH4_pct=40)
savefig("fig3a_flowrate_scan_temperature")
plt.show()

plot_yields("total_flow_slm", power_W=500, pressure_mbar=100, CH4_pct=40)
plt.ylim(0, 1)
plt.legend(LEGEND)
savefig("fig3b_flowrate_scan_yield")
plt.show()

# %% Figure 4: power scan
plot_temperature_profiles("power_W", pressure_mbar=100, total_flow_slm=10, CH4_pct=40)
savefig("fig4a_power_scan_temperature")
plt.show()

plot_yields("power_W", total_flow_slm=10, pressure_mbar=100, CH4_pct=40)
plt.ylim(0, 1.5)
plt.legend(LEGEND)
add_relative_yield_axis(CH4_in_slm=4)
savefig("fig4b_power_scan_yield")
plt.show()

# %% Figure 5: pressure scan
plot_temperature_profiles("pressure_mbar", power_W=500, total_flow_slm=10, CH4_pct=40)
savefig("fig5a_pressure_scan_temperature")
plt.show()

plot_yields("pressure_mbar", power_W=500, total_flow_slm=10, CH4_pct=40)
plt.legend(LEGEND)
add_relative_yield_axis(CH4_in_slm=4)
savefig("fig5b_pressure_scan_yield")
plt.show()

# %% Figure 6: CH4 fraction scan
plot_temperature_profiles("CH4_pct", power_W=500, total_flow_slm=10, pressure_mbar=100)
savefig("fig6a_CH4_scan_temperature")
plt.show()

plot_yields("CH4_pct", power_W=500, total_flow_slm=10, pressure_mbar=100)
plt.legend(LEGEND)
plt.ylim(0, 1.5)
savefig("fig6b_CH4_scan_yield")
plt.show()
