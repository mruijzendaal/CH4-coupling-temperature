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
# (a) shows the radial temperature profiles, (b) the carbon-based product flows from the GC:
# C2H2, C2H4 and the carbon balance deficit C_def.
#
# Output: `output/fig{3,4,5,6}{a,b}_*.pdf`

# %%
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from ch4_coupling.data import load_runs, select
from ch4_coupling.plotting import MARKERS, new_figure, plot_temperature_profile, savefig

runs = load_runs()

# Label format for each varied parameter
LABELS = {
    "total_flow_slm": ("Flow rate [slm]", lambda x: f"{x:.0f} slm"),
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


def plot_product_flows(varied, **fixed):
    """Carbon-based product flows in slm: the flow of C atoms that end up in each product (2 per
    C2Hy molecule), and the carbon balance deficit C_def."""
    scan = select(runs, **fixed).sort_values(varied)
    x = scan[varied].to_numpy()
    series = [
        ("C$_2$H$_2$", scan["yield_C2H2_slm"] * 2, scan["yield_C2H2_slm_unc"] * 2),
        ("C$_2$H$_4$", scan["yield_C2H4_slm"] * 2, scan["yield_C2H4_slm_unc"] * 2),
        ("C$_{def}$", scan["Clack"], scan["Clack_unc"]),
    ]
    new_figure()
    for label, y, unc in series:
        (line,) = plt.plot(x, y, linestyle="-", marker=MARKERS[0], label=label)
        plt.errorbar(x, y, yerr=unc, fmt="none", ecolor=line.get_color(), zorder=line.get_zorder())
    plt.xticks(x)
    plt.margins(x=0.05)
    plt.xlabel(LABELS[varied][0])
    plt.ylabel("Partial CH$_4$\nconversion rate [slm]")
    plt.legend(ncol=3, loc="upper center")


def add_relative_axis(CH4_in_slm):
    ax1 = plt.gca()
    ax2 = plt.twinx()
    ax2.grid(False)
    ax2.set_ylim(0, ax1.get_ylim()[1] / CH4_in_slm * 100)
    ax2.set_ylabel("Yield [%]", rotation=270, labelpad=7)


# %% Figure 3: flow rate scan
plot_temperature_profiles("total_flow_slm", power_W=500, pressure_mbar=100, CH4_pct=40)
savefig("fig3a_flowrate_scan_temperature")
plt.show()

plot_product_flows("total_flow_slm", power_W=500, pressure_mbar=100, CH4_pct=40)
plt.ylim(0, 1.25)
savefig("fig3b_flowrate_scan_yield")
plt.show()

# %% Figure 4: power scan
plot_temperature_profiles("power_W", pressure_mbar=100, total_flow_slm=10, CH4_pct=40)
savefig("fig4a_power_scan_temperature")
plt.show()

plot_product_flows("power_W", total_flow_slm=10, pressure_mbar=100, CH4_pct=40)
plt.ylim(0, 2.0)
plt.gca().yaxis.set_major_locator(MultipleLocator(0.5))
add_relative_axis(CH4_in_slm=4)
savefig("fig4b_power_scan_yield")
plt.show()

# %% Figure 5: pressure scan
plot_temperature_profiles("pressure_mbar", power_W=500, total_flow_slm=10, CH4_pct=40)
savefig("fig5a_pressure_scan_temperature")
plt.show()

plot_product_flows("pressure_mbar", power_W=500, total_flow_slm=10, CH4_pct=40)
plt.ylim(0, 1.5)
add_relative_axis(CH4_in_slm=4)
savefig("fig5b_pressure_scan_yield")
plt.show()

# %% Figure 6: CH4 fraction scan
plot_temperature_profiles("CH4_pct", power_W=500, total_flow_slm=10, pressure_mbar=100)
savefig("fig6a_CH4_scan_temperature")
plt.show()

plot_product_flows("CH4_pct", power_W=500, total_flow_slm=10, pressure_mbar=100)
plt.ylim(0, 1.75)
savefig("fig6b_CH4_scan_yield")
plt.show()
