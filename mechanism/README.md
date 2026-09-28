# Chemistry set

The results in the paper were obtained with the CH4 pyrolysis chemistry set of Wang et al.,
Fuel 387, 134407 (2025), https://doi.org/10.1016/j.fuel.2025.134407. Its license does not allow
redistribution, so it is not included in this repository.

Without it, the model uses GRI-Mech 3.0 (`gri30.yaml`, included with Cantera). The model then
runs, but its results differ from those in the paper.

To use the chemistry set of the paper, obtain the Cantera YAML file `DLR_3.yaml` from its
authors and place it in this directory. The results in the paper were obtained with the version
with SHA-1 checksum `f0173275a81d0fa287b28fc1513fbccd28133e73` (`shasum DLR_3.yaml`).

On first use, `ch4_coupling.model.get_mechanism()` writes `<name>_filtered_CH.yaml` to this
directory: the mechanism reduced to the species and reactions containing only C and H.
