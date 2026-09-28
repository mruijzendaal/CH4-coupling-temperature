# Chemistry set

The model uses the CH4 pyrolysis chemistry set of Wang et al., Fuel 387, 134407 (2025),
https://doi.org/10.1016/j.fuel.2025.134407. Its license does not allow redistribution, so it is
not included in this repository.

To re-run the model, obtain the Cantera YAML file `DLR_3.yaml` from the authors and place it in
this directory. The results in this work were obtained with the version with SHA-1 checksum
`f0173275a81d0fa287b28fc1513fbccd28133e73` (`shasum DLR_3.yaml`).

On first use, `ch4_coupling.model.get_mechanism()` writes `DLR_3_filtered_CH.yaml` next to it:
the same mechanism reduced to the species and reactions containing only C and H.
