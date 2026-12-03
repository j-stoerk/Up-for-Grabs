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

`problems/prepare_science_seeds.py` builds five additional snapshots from these downloads:

| Local input | Upstream release | Pinned CSV and changes |
| --- | --- | --- |
| `sxs.zip` | [SXS v3.0.0 ZIP](https://codeload.github.com/sxs-collaboration/sxscatalogdata/zip/refs/tags/v3.0.0), [SXS Collaboration catalog and CC BY 4.0](https://doi.org/10.5281/zenodo.15415231) | `black-hole-spin.csv` retains nearly aligned, nearly circular binaries and projects spins onto the reference orbit axis. Mass and spin bins are held out together. |
| `fusion.csv` | [ITPA DB5.2.3 CSV](https://osf.io/zhwa3/download), [International H-Mode Confinement Public Domain Database](https://osf.io/drwcq/) | `fusion-confinement.csv` selects the standard-flagged rows with complete inputs and converts units. Grouped by tokamak. |
| `sea-level.csv` | [NOAA seasonal-signal-removed CSV](https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/slr/slr_sla_gbl_free_ref_90.csv), [data use policy](https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/LSA_productspolicy.php) | `satellite-sea-level.csv` averages observations by year through 2024. Altimetry data are provided by the NOAA Laboratory for Satellite Altimetry. NOAA may revise the time series, so the repository preserves the frozen round. |
| `coral.csv` | [BCO-DMO v1 CSV](https://erddap.bco-dmo.org/erddap/tabledap/bcodmo_dataset_773466.csv), [van Woesik, Burkepile, Reef Check and NOAA CoRTAD dataset](https://erddap.bco-dmo.org/erddap/info/bcodmo_dataset_773466/index.html), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | `coral-bleaching.csv` selects complete heat stress, depth and bleaching observations. Grouped by marine ecoregion. |
| `perovskite.zip` | [Perovskite Database v1.0.1 ZIP](https://codeload.github.com/Jesperkemist/perovskitedatabase_data/zip/refs/tags/v1.0.1), [Jacobsson et al. snapshot and CC BY 4.0](https://doi.org/10.5281/zenodo.5837035) | `perovskite-voltage.csv` selects complete single-valued photovoltaic device measurements and encodes architecture. Grouped by publication DOI. |

`problems/prepare_supernova_expansion.py` converts the [DES-SN5YR v1.2 unbinned Hubble diagram](https://raw.githubusercontent.com/des-science/DES-SN5YR/95cf14c8e057ef3c2d6bf72ae22cf0d5ee796e1c/4_DISTANCES_COVMAT/DES-SN5YR_HD.csv) into `des-supernova-expansion.csv`. The snapshot filters on redshift and reported distance-modulus uncertainty, harmonizes the redshift factors in the distance convention, and averages distance-modulus residuals from 1,631 supernovae into 32 redshift bands. Each band is one group. [Dark Energy Survey Supernova Working Group release and CC BY 4.0](https://doi.org/10.5281/zenodo.12720778)

`problems/prepare_earthquake_shaking.py` builds `earthquake-shaking.csv` from the exact USGS Community Internet Intensity products in the round's `public/source-products.csv` manifest. The snapshot summarizes intensity by distance band and holds out entire earthquakes. [USGS Did You Feel It?](https://earthquake.usgs.gov/data/dyfi/) · [USGS public domain policy](https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted)

`problems/prepare_heat_tolerance.py` uses openpyxl to extract fixed-temperature chamber runs from the [PSU HEAT workbook](https://zenodo.org/records/10197956/files/COMMSENV-23-1347-T%20Compiled%20Data.xlsx?download=1). `human-heat-tolerance.csv` retains nominal temperature, age cohort, activity condition and vapor pressure converted to kPa. Repeated trials share a participant group. [Wolf et al., data and CC BY 4.0](https://doi.org/10.5281/zenodo.10197956)

`problems/prepare_impact_seeds.py` builds five snapshots from the releases below. All five are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

| Local input | Upstream release | Pinned CSV and changes |
| --- | --- | --- |
| `air.zip` | [Beijing Multi-Site Air-Quality ZIP](https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip), [Shuyi Chen and partner agencies](https://doi.org/10.24432/C5RK5G) | `air-pollution-tomorrow.csv` averages complete hourly observations by station and date, joins consecutive days, and groups by forecast month across the network. |
| `grid.csv` | [Polish electricity CSV](https://zenodo.org/records/20818296/files/biogas_energy_dataset.csv?download=1), [Yurii Kharchenko and Yevhen Batsiun](https://doi.org/10.5281/zenodo.20818296) | `grid-peak-demand.csv` extracts daily national peaks in GW on dates with 24 unique hours, attaches lagged observations, and groups by forecast week. |
| `flood.txt` | [German hourly streamflow events](https://zenodo.org/records/14587215/files/dataset_RR3.txt?download=1), [Larisa Tarasova and Safae Aala](https://doi.org/10.5281/zenodo.14587215) | `storm-streamflow.csv` samples every fifth archived event, selects rainfall and pre-event catchment variables with peak flow, and holds out water years. |
| `crop.zip` | [Kansas maize panel ZIP](https://zenodo.org/records/23279840/files/03_Kansas_Maize_Yield_Recovery_and_Code.zip?download=1), [Zahraa Haider Abbas](https://doi.org/10.5281/zenodo.23279840) | `maize-heat-drought.csv` uses raw gridded yields and weather summaries, calculates the preceding five-season yield median using available years, and holds out seasons. |
| `water.zip` | [Water Treatment Plant ZIP](https://archive.ics.uci.edu/static/public/106/water+treatment+plant.zip), [Manel Poch](https://doi.org/10.24432/C5FS4C) | `wastewater-oxygen-demand.csv` extracts complete dated inlet and outlet records and holds out whole months. |

`problems/prepare_ai_seeds.py` builds four snapshots. The MMLU and HelpSteer3 snapshots retain numerical features and labels derived from the source records.

| Local input | Upstream release | Pinned CSV and changes |
| --- | --- | --- |
| `llm-results.zip` | [Fu et al. results ZIP](https://zenodo.org/records/18610844/files/Results.zip?download=1), [data release and CC BY 4.0](https://doi.org/10.5281/zenodo.18610844) | `llm-confidence.csv` samples questions by text hash in 17 subjects and derives top-choice confidence and correctness from option probabilities. Whole subjects are held out. |
| `gemstones.jsonl` | [Gemstones checkpoint metrics](https://raw.githubusercontent.com/mcleish7/gemstone-scaling-laws/5f420478f6057b0cbb4d13405fb10ca64675bccb/benchmarks/fineweb_edu_losses_combined.jsonl), [MIT license](https://github.com/mcleish7/gemstone-scaling-laws/blob/5f420478f6057b0cbb4d13405fb10ca64675bccb/LICENSE) | `transformer-shape.csv` retains main architecture runs and converts parameters and tokens to billions. All checkpoints for a particular width and depth stay together. `transformer-shape.NOTICE.txt` preserves the upstream MIT license. |
| Generated locally | [LSTM forget gate background](https://doi.org/10.1162/089976600300015015) | `lstm-memory.csv` records how an initial perturbation propagates in two otherwise identical runs. Entire combinations of gate bias, input noise and feedback are held out. |
| `preferences.jsonl.gz` | [Pinned HelpSteer3-Preference training data](https://huggingface.co/datasets/nvidia/HelpSteer3/resolve/f6d145777bcbde96137596340fab89793acd1031/preference/train.jsonl.gz), [NVIDIA data card and CC BY 4.0](https://huggingface.co/datasets/nvidia/HelpSteer3) | `alignment-disagreement.csv` samples English general-domain answer pairs with three individual ratings, derives word statistics and rating disagreement, and groups by normalized conversation. |

Each recipe specifies the SHA-256 digest of its source bytes. The app builds its server-specific group assignments in its state directory. Public data resources are generated from each problem's explicit allowlist.
