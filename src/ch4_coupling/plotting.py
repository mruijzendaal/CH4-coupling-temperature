"""Shared plotting helpers, using the `wedme-plots` paper style."""

from pathlib import Path

import lmfit
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import wedme

from ch4_coupling import DIR_OUTPUT

# Half the single-column width of the journal, in golden ratio. Equivalent to
# `wedme.figure.paper_hscw_hsch()` in later versions of wedme-plots.
SIZE_HALF_COLUMN = (wedme.PAPER_HSCW, wedme.PAPER_HSCW / wedme.GOLDEN_RATIO)

MARKERS = ["s", "o", "^", "v", "<", ">", "p", "h"]


def new_figure(figsize=SIZE_HALF_COLUMN):
    fig = wedme.figure.paper(figsize=figsize)
    # Part of the paper style in later versions of wedme-plots
    plt.rcParams["axes.labelpad"] = 1
    return fig


def savefig(name: str):
    """Save the current figure as `output/<name>.pdf` and `.png`."""
    wedme.savefig(Path(DIR_OUTPUT) / name, dpi=300)


def errorbar_points(x, y, xerr, yerr, colors, marker, label=None):
    """Plot every point as a separate errorbar, so that each can have its own color."""
    for i in range(len(x)):
        plt.errorbar(
            x=x[i],
            y=y[i],
            xerr=xerr[i],
            yerr=yerr[i],
            c=colors[i],
            marker=marker,
            label=label if i == 0 else None,
        )


def plot_series(x, y, yerr):
    """A line with markers and error bars, in the next color of the color cycle."""
    order = np.argsort(x, kind="stable")
    x, y, yerr = np.asarray(x)[order], np.asarray(y)[order], np.asarray(yerr)[order]
    (line,) = plt.plot(x, y, linestyle="-", marker=MARKERS[0])
    color = line.get_color()
    errorbar_points(x, y, np.zeros_like(x), yerr, [color] * len(x), MARKERS[0])


def generalized_gaussian(r, Tmax, s, a, T_edge=300):
    return T_edge + (Tmax - T_edge) * np.exp(-0.5 * np.power(np.abs(np.array(r) / s), a))


def fit_temperature_profile(r, T, T_err):
    """Fit a generalized gaussian to a radial temperature profile, to guide the eye."""

    def weighted_residuals(params):
        T_fit = generalized_gaussian(r, params["Tmax"], params["s"], params["a"])
        return (T_fit - T) / T_err

    return lmfit.minimize(weighted_residuals, params=lmfit.create_params(Tmax=1000, s=5, a=2))


def plot_temperature_profile(run: pd.Series, label=None):
    """Measured profile with 2 sigma error bars, and a generalized gaussian fit (dashed outside
    the measured range). Profiles with any uncertainty above 400 K are left out."""
    r, T, T_err = run["r_mm"], run["T_K"], run["T_err_K"]
    fit = fit_temperature_profile(r, T, T_err)
    if np.any(T_err > 400):
        return

    r_fit_int = np.linspace(0, 10, 100)
    r_fit_ext = np.linspace(10, 13, 100)
    (l,) = plt.plot(r, T, "s", label=label)
    plt.errorbar(r, T, yerr=2 * T_err, fmt="none", ecolor=l.get_color())
    plt.plot(r_fit_int, generalized_gaussian(r_fit_int, **fit.params), "-", c=l.get_color(), alpha=0.5, zorder=1)
    plt.plot(r_fit_ext, generalized_gaussian(r_fit_ext, **fit.params), "--", c=l.get_color(), alpha=0.5, zorder=1)
