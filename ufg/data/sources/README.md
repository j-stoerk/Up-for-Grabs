# Pinned observational data

`Rotmod_LTG.zip` contains the unmodified SPARC rotation-curve mass models from Federico Lelli, Stacy McGaugh and James Schombert. The Zenodo deposit specifies Creative Commons Attribution 4.0 International. The SPARC recipes derive accelerations and apply quality cuts. [Archive and attribution](https://doi.org/10.5281/zenodo.16284118) · [License](https://creativecommons.org/licenses/by/4.0/)

`oni.txt` is a snapshot of the NOAA Climate Prediction Center's Oceanic Niño Index. The practice recipe uses complete calendar years through 2025 and reports the ANOM column. [Source file](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt)

The CSV snapshots below are derived by `problems/prepare_seeds.py` from the cited upstream files and keep only the columns each recipe reads. Every row has an `id` and a `group`; the group is the unit the server assigns to a partition.

- `solar-flux.csv`: monthly observed F10.7 radio flux from the NOAA Space Weather Prediction Center, October 2004 to December 2025, grouped by year. United States government data. [Source](https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json)
- `aftershock-rates.csv`: magnitude 2.5+ events per six-day window in the 720 days after the 2019 Ridgecrest mainshock, from the USGS ANSS Comprehensive Catalog, grouped into 24-day blocks. United States government data. [Catalog](https://earthquake.usgs.gov/data/comcat/)
- `city-growth.csv` and `city-zipf.csv`: U.S. places with at least 20,000 residents in 2020 from the Census Bureau's Vintage 2025 subcounty estimates, grouped by state. United States government data. [Source file](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv)
- `lifespan.csv` and `metabolic-allometry.csv`: mammals rated acceptable or high quality in AnAge, Human Ageing Genomic Resources, grouped by family. CC BY 3.0. [AnAge](https://genomics.senescence.info/species/)
- `superconductivity.csv`: the UCI superconductivity dataset by Kam Hamidieh, derived from NIMS SuperCon, grouped by element set. CC BY 4.0. [UCI](https://archive.ics.uci.edu/dataset/464/superconductivty+data)

Each recipe specifies the SHA-256 digest of its source bytes. The app builds its server-specific group assignments in its state directory. Public data resources are generated from each problem's explicit allowlist.
