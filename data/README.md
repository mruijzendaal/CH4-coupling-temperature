# Data

The data are plain-text CSV (comma-separated, header row, `.` as decimal separator), JSON, and
the PDF reports of the gas chromatograph. They are licensed under [CC BY 4.0](LICENSE).

The measurements were done in a forward-vortex microwave plasma reactor (26 mm inner diameter
quartz tube, 2.45 GHz) fed with CH4/H2 mixtures; see Section 2 of the paper. Each experimental
condition is a *run*, identified by `run_id`.

```
raw/<run>/                      One directory per run, e.g. 12_500W_6H2_4CH4_3Ar_100mbar
    temperature_profile.csv     Radial gas temperature profile from Raman scattering
    raman_spectrum_r<RR>mm.csv  The Raman spectrum behind each temperature, at radius RR mm
    gc_reports/                 GC reports of the exhaust (and of the blank, in blank/)
gc_results.csv                  Exhaust composition and performance metrics of all runs
raman_spectrum_fig2.csv/.json   The spectrum of Figure 2
model/bypass_sweep.csv          Results of the chemical kinetic model
```

Run directories are named `<run_id>_<power>W_<H2>H2_<CH4>CH4_<Ar>Ar_<pressure>mbar`, with the
flow rates in slm (Ar is the GC internal standard, see below).

| Run | Power [W] | Pressure [mbar] | H2 [slm] | CH4 [slm] | Used in figure |
|----:|----------:|----------------:|---------:|----------:|----------------|
| 1   | 300 | 50  | 6  | 4  | 7 |
| 2   | 300 | 100 | 6  | 4  | 4, 7 |
| 3   | 700 | 100 | 6  | 4  | 4, 7 |
| 4   | 700 | 50  | 6  | 4  | 7 |
| 5   | 300 | 150 | 6  | 4  | 7 |
| 6   | 500 | 150 | 6  | 4  | 5, 7 |
| 8   | 500 | 100 | 8  | 2  | 6, 7 |
| 9   | 500 | 100 | 4  | 6  | 6, 7 |
| 10  | 700 | 150 | 6  | 4  | 7 |
| 11  | 500 | 100 | 12 | 8  | 3, 7 |
| 12  | 500 | 100 | 6  | 4  | 3, 4, 5, 6, 7 |
| 13  | 500 | 100 | 18 | 12 | 3, 7 |
| 14  | 500 | 50  | 4  | 6  | 7 |
| 15  | 500 | 150 | 4  | 6  | 7 |
| 16  | 500 | 200 | 4  | 6  | (7: left out, peak temperature uncertainty > 250 K) |
| 17  | 500 | 200 | 6  | 4  | 5, 7 |
| 18  | 500 | 50  | 6  | 4  | 5, 7 |

Run 7 (700 W, 150 mbar, 6 slm H2, 4 slm CH4) was excluded from the analysis; its conditions
were repeated in run 10. Its data are not included.

## `raw/<run>/temperature_profile.csv`

Gas temperature from Raman scattering on H2, at several radial positions. These are the
temperatures used in the paper.

| Column | Unit | Description |
|--------|------|-------------|
| `r_mm` | mm | Radial position of the measurement, relative to the tube axis |
| `T_K` | K | Gas temperature, from a fit of the polarization-resolved Raman spectrum (Section 2.2) |
| `T_err_K` | K | 1σ uncertainty of `T_K`, from the fit |

## `raw/<run>/raman_spectrum_r<RR>mm.csv`

The spectrum behind the temperature at radial position `RR` mm: one row per wavelength pixel
(489 pixels, 672–685 nm). Each spectrum is the median over the camera frames recorded at that
position. The fit follows Eq. 1 of the paper:
`I_fit = I_bg + (simulated H2 Raman spectrum at temperature T)`.

| Column | Unit | Description |
|--------|------|-------------|
| `wavelength_nm` | nm | Wavelength, after the wavelength-axis correction of the fit |
| `I_raw` | a.u. | Measured spectrum in vertical (⟂) polarization: Raman + non-Raman signal, normalized to its maximum |
| `I_bg` | a.u. | Non-Raman background: the measured horizontal (∥) spectrum, normalized to its maximum and scaled by the fitted background amplitude |
| `I_bg_removed` | a.u. | `I_raw - I_bg`: the Raman signal |
| `I_fit` | a.u. | Fitted spectrum, including the background |
| `I_fit_bg_removed` | a.u. | `I_fit - I_bg`: the fitted Raman spectrum |
| `I_perp_counts` | counts | `I_raw` before normalization, on the same pixels |
| `I_par_counts` | counts | Measured ∥ spectrum before normalization, on the same pixels |

These spectra were exported by refitting the raw data (`processing/process_raman_2026.py`); the
refitted temperatures agree with `temperature_profile.csv` to within 0.01σ (at most 2 K).

## `raw/<run>/gc_reports/`

The reports printed by the gas chromatograph (Agilent 990 Micro GC) for every injection, from
which `gc_results.csv` was calculated: chromatograms of both channels, retention times, peak
areas and concentrations. There are 5 injections per run (`Rep1`–`Rep5`); file names start
with the acquisition time. `blank/` holds the blank measurement used for background correction;
run 8 has none. The blank of run 3 is the blank of run 1, which was used for run 3 as well.

## `gc_results.csv`

Exhaust composition from gas chromatography, and the performance metrics derived from it
(Section 2.3). One row per run. Argon (`Ar_in_slm`) was added downstream of the reactor,
before the GC sample point, as internal standard; it is not part of the reactor feed.

Every quantity `X` has an absolute uncertainty `X_unc` (1σ, propagated from the GC
measurement and calibration uncertainties), except the outlet flow rates, which have a
relative uncertainty `<species>_out_unc_rel`.

| Column | Unit | Description |
|--------|------|-------------|
| `run_id` | | Run identifier |
| `power_W` | W | Absorbed microwave power |
| `pressure_mbar` | mbar | Reactor pressure |
| `H2_in_slm`, `CH4_in_slm` | slm | H2 and CH4 feed flow rates |
| `Ar_in_slm` | slm | Argon internal standard flow rate |
| `<species>_out_slm` | slm | Outlet flow rate of H2, Ar, CH4, C2H2, C2H4, C2H6 and C3H6 (Eq. 2) |
| `conversion_CH4` | – | Fraction of the CH4 feed that was converted |
| `conversion_CH4_abs_slm` | slm | Converted CH4 flow rate |
| `yield_C2H2_slm`, `yield_C2H4_slm` | slm | Produced flow rate of C2H2 and C2H4 (molecules; multiply by 2 for carbon atoms) |
| `yield_H2_slm` | slm | Net produced H2 flow rate |
| `yield_C2H2_rel`, `yield_C2H4_rel`, `yield_Clack_rel` | – | Carbon yields relative to the CH4 feed |
| `Clack` | slm | Carbon lack: flow rate of carbon atoms not detected by the GC |
| `P_c2h2`, `P_c2h4` | W | Chemical power stored in C2H2 and C2H4 |
| `efficiency` | – | Energy efficiency η (Eq. 3) |
| `SER_C2H2_kWhpkg` | kWh/kg | Specific energy requirement of C2H2 (Eq. 4) |
| `SER_C2H4_kWhpkg`, `SER_H2_kWhpkg` | kWh/kg | As above, for C2H4 and H2 |
| `SER_CH4_conv_kJpmol` | kJ/mol | Energy per converted mole of CH4 |
| `selectivity_C2H2`, `selectivity_C2H4`, `selectivity_Clack` | – | Carbon selectivity of the converted CH4 |

## `raman_spectrum_fig2.csv` and `raman_spectrum_fig2.json`

The spectrum shown in Figure 2 (700 W, 50 mbar, 4 slm H2, 6 slm CH4; measured in an earlier
campaign than the radial profiles, in the reactor center).

| Column | Unit | Description |
|--------|------|-------------|
| `wavelength_nm` | nm | Wavelength, after the wavelength-axis correction of the fit |
| `I_perp` | a.u. | Measured spectrum in vertical (⟂) polarization, normalized to its maximum |
| `I_par_counts` | counts | Measured spectrum in horizontal (∥) polarization, on the same pixels |
| `I_fit` | a.u. | Fitted spectrum (Eq. 1) |

The JSON file holds the fitted temperature `T_K`, its 1σ uncertainty `T_err_K` (Figure 2 shows
3σ), and the fitted amplitude `A_bg` of the non-Raman background: the ∥ spectrum in Figure 2 is
`I_par_counts / max(I_par_counts) * A_bg`.

## `model/bypass_sweep.csv`

Results of the two-reactor model (Section 2.4) for 50 pressures and 100 bypass fractions, at
700 W, 10 slm, 60% CH4, V_core = 2 cm³ and V_effluent = 20 cm³, with the chemistry set of
Wang et al. (see `../mechanism/README.md`). Generated by `model/bypass_sweep.py`. Cases where the model did not reach steady state within 20 s of
computation time are empty (NaN).

| Column | Unit | Description |
|--------|------|-------------|
| `pressure_mbar` | mbar | Reactor pressure |
| `bypass_fraction` | – | Fraction of the flow that bypasses the plasma core |
| `T_core_K` | K | Temperature of the core reactor |
| `SER_C2H2_kWhpkg` | kWh/kg | Specific energy requirement of C2H2 (Eq. 4) |
| `efficiency_pct` | % | Energy efficiency (Eq. 3) |
