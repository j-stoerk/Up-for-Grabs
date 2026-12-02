# Pinned observational data

`Rotmod_LTG.zip` contains the unmodified SPARC rotation-curve mass models from Federico Lelli, Stacy McGaugh and James Schombert. The Zenodo deposit specifies Creative Commons Attribution 4.0 International. The SPARC recipes derive accelerations and apply quality cuts. [Archive and attribution](https://doi.org/10.5281/zenodo.16284118) · [License](https://creativecommons.org/licenses/by/4.0/)

`oni.txt` is a snapshot of the NOAA Climate Prediction Center's Oceanic Niño Index. The practice recipe uses complete calendar years through 2025 and reports the ANOM column. [Source file](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt)

The CSV snapshots below are derived by `problems/prepare_seeds.py` from the cited upstream files and keep only the columns each recipe reads. Every row has an `id` and a `group`; the group is the unit the server assigns to a partition.

- `solar-flux.csv`: monthly observed F10.7 radio flux from the NOAA Space Weather Prediction Center, October 2004 to December 2025, grouped by year. United States government data. [Source](https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json)
- `aftershock-rates.csv`: magnitude 2.5+ events per six-day window in the 720 days after the 2019 Ridgecrest mainshock, from the USGS ANSS Comprehensive Catalog, grouped into 24-day blocks. United States government data. [Catalog](https://earthquake.usgs.gov/data/comcat/)
- `city-growth.csv` and `city-zipf.csv`: U.S. places with at least 20,000 residents in 2020 from the Census Bureau's Vintage 2025 subcounty estimates, grouped by state. United States government data. [Source file](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv)
- `lifespan.csv` and `metabolic-allometry.csv`: mammals rated acceptable or high quality in AnAge, Human Ageing Genomic Resources, grouped by family. CC BY 3.0. [AnAge](https://genomics.senescence.info/species/)
- `superconductivity.csv`: the UCI superconductivity dataset by Kam Hamidieh, derived from NIMS SuperCon, grouped by element set. CC BY 4.0. [UCI](https://archive.ics.uci.edu/dataset/464/superconductivty+data)

`problems/prepare_more_seeds.py` derives the second wave of snapshots. It needs RDKit and openpyxl, which the app itself never imports.

- `esol.csv`: Delaney's aqueous solubility set via DeepChem, with RDKit descriptors, grouped by ring scaffold. [Delaney 2004](https://doi.org/10.1021/ci034243x)
- `freesolv.csv`: FreeSolv hydration free energies by Mobley and Guthrie, CC BY 4.0, with RDKit descriptors. [FreeSolv](https://github.com/MobleyLab/FreeSolv)
- `qm9-polarizability.csv`: a fixed one-seventh sample of QM9 (CC0), with atom counts, grouped by molecular formula. [QM9](https://doi.org/10.1038/sdata.2014.22)
- `alpha-decay.csv`: ground-state alpha emitters from NUBASE2020, with Q(α) from AME2020, grouped by element. [AMDC](https://www-nds.iaea.org/amdc/)
- `ionization.csv`: NIST Atomic Spectra Database ionization energies of all atoms and ions, without bracketed extrapolations. [NIST ASD](https://physics.nist.gov/asd)
- `preston.csv`: Our World in Data life expectancy versus GDP per capita, CC BY 4.0, every tenth year from 1960 plus 2019. [OWID](https://ourworldindata.org/life-expectancy)
- `qt-interval.csv`: normal sinus-rhythm ECGs from PTB-XL with PTB-XL+ 12SL intervals, CC BY 4.0, grouped by patient. [PhysioNet](https://physionet.org/content/ptb-xl-plus/)
- `us-mortality.csv`: ten sex-specific 2022 United States life tables from NCHS. United States government data. [NCHS](https://www.cdc.gov/nchs/products/life_tables.htm)
- `electrolyte-conductivity.csv`: LiPF6 carbonate electrolytes from CALiSol-23 (DTU), CC BY 4.0, grouped by solvent blend. [Dataset](https://doi.org/10.11583/DTU.24559960.v1)
- `solid-electrolytes.csv`: OBELiX solid lithium electrolytes, CC BY 4.0, with composition and lattice descriptors, grouped by structural family. [OBELiX](https://github.com/NRC-Mila/OBELiX)
- `thermal-runaway.csv`: the NREL/NASA Battery Failure Databank, grouped by cell model. Its required notice is in `thermal-runaway.NOTICE.txt`. [Databank](https://www.nlr.gov/transportation/battery-failure.html)

Further snapshots from the same script:

- `concrete.csv`: I-Cheng Yeh's concrete compressive strength data (UCI, CC BY 4.0), grouped by mix.
- `okun.csv`: quarterly real GDP growth (BEA, GDPC1) and unemployment change (BLS, UNRATE) via FRED, grouped by year.
- `running-records.csv`: senior running world records from Wikipedia's list of world records in athletics, CC BY-SA 4.0.
- `bird-eggs.csv` and `incubation.csv`: the Amniote Life History Database by Myhrvold et al. (CC0), grouped by family.
- `heaps.csv` and `zipf-words.csv`: word counts from 45 public-domain Project Gutenberg books, grouped by book.
- `building-heat.csv`: Tsanas and Xifara's building energy efficiency data (UCI, CC BY 4.0), grouped by building shape.
- `airfoil-noise.csv`: NASA's airfoil self-noise measurements (UCI, CC BY 4.0), grouped by test configuration.
- `fuel-economy.csv`: EPA fuel economy ratings of gasoline cars, United States government data, grouped by manufacturer.

Each recipe specifies the SHA-256 digest of its source bytes. The app builds its server-specific group assignments in its state directory. Public data resources are generated from each problem's explicit allowlist.
