A perovskite absorber's optical band gap sets an upper limit on the cell's voltage. Recombination and the way the device is built leave many cells well below that limit. Can a simple equation beat a fixed voltage-loss rule on devices reported by other labs?

## The round

The Perovskite Database Project assembled experimental results from published papers. This round uses single-valued reports of absorber band gap `gap` in electronvolts, absorber `thickness` in nanometres and device architecture `inverted` (1 for p-i-n and 0 for n-i-p). The target `voltage` is the database's default reported open-circuit voltage from a current–voltage scan. The voltage deficit in volts is numerically `gap - voltage` with these units.

Submit a formula for `voltage` in volts. Rows from the same publication are kept together. The score is root-mean-square error on devices from held-out papers. A fixed voltage deficit is the baseline. Explain what your result says about thickness and architecture given the variation in absorber composition, interfaces, fabrication and reporting across studies.

[Perovskite Database snapshot](https://doi.org/10.5281/zenodo.5837035) · [Jacobsson et al.](https://doi.org/10.1038/s41560-021-00941-3) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
