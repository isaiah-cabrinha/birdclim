# birdclim: bird body size and breeding-season climate

Do North American birds that breed in colder places have larger bodies, as Bergmann's rule predicts? `birdclim` is a Python package that builds a species-level dataset to test this, by joining three sources that do not exist together anywhere else:

- **iNaturalist**: research-grade bird observations in the United States and Canada, June and July (breeding season)
- **AVONET**: body mass, bill length and other traits for every bird species (eBird taxonomy)
- **WorldClim**: June and July average temperature at each observation

**Project website:** https://isaiah-cabrinha.github.io/birdclim/ (technical report, package documentation and tutorial)
**Streamlit app:** [birdclim.streamlit.app](https://birdclim.streamlit.app)

STAT 386 final project, Fall 2026, by Isaiah Cabrinha and Micah Pew. It extends Isaiah's earlier Utah birds data-acquisition homework (`utah-birds` repo) to the US and Canada, and adds climate data, a reusable package and a full analysis.

## Install

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/isaiah-cabrinha/birdclim.git
cd birdclim
uv sync --extra dev   # creates the environment from uv.lock, including test and docs tools
uv run pytest         # checks the install (all tests should pass)
```

Then in Python:

```python
import birdclim
from birdclim import acquire, clean, climate, summarize
```

No API keys, passwords or environment variables are needed: iNaturalist's read API is open.

## Use the dataset (no download needed)

You do not need to run the pipeline to use the data. The finished files are already in `data/processed/`:

| File | One row per | Use it for |
| --- | --- | --- |
| `species_analysis.csv` | species | The main analysis table: breeding-season temperature joined to AVONET traits (body mass, bill length, family and more) |
| `species_climate.csv` | species | Temperature summaries per species |
| `observations_public.csv` | observation | Cleaned, thinned iNaturalist observations with coordinates and dates. Contains the 77% of records licensed CC0, CC-BY or CC-BY-NC; the rest are listed by `obs_id` in `excluded_obs_ids.csv` |
| `species_matched.csv` | species | Every candidate species and its matching AVONET name |
| `cleaning_log.csv` | cleaning step | How many observations each cleaning step removed |

Column definitions, units and sources are in the [data dictionary](data/DATA_DICTIONARY.md).

```python
import pandas as pd

species = pd.read_csv("data/processed/species_analysis.csv")
species[["common_name", "breeding_tavg_c", "mass_g", "bill_length_mm"]].head()
```

You can also download any file directly from GitHub without cloning: open it in the `data/processed/` folder and click **Download raw file**.

The species-level files were computed from all 194,601 cleaned observations, including records that cannot be redistributed. To reproduce them exactly, rebuild the data from the sources as described below.

## Reproduce the dataset

Only needed if you want to rebuild the data from the original sources. The full iNaturalist download takes many hours, so most users should start from the files above.

1. **Get AVONET.** Download `AVONET Supplementary dataset 1.xlsx` from the AVONET figshare page and save it to `data/`.
2. **Test on five species** (a few minutes):
   ```bash
   uv run python scripts/build_observations.py --avonet "data/AVONET Supplementary dataset 1.xlsx" --limit 5
   ```
3. **Run the full pull.** It downloads up to 3,000 observations per species for about 750 species and takes many hours, so run it overnight with sleep turned off. Responses are cached: if it stops, rerun the same command and it resumes where it left off. Keep the project outside OneDrive or other synced folders while it runs.
   ```bash
   uv run python scripts/build_observations.py --avonet "data/AVONET Supplementary dataset 1.xlsx"
   ```
4. **Get WorldClim.** Download WorldClim 2.1 historical monthly **average temperature (tavg) at 5 minutes** from <https://worldclim.org/data/worldclim21.html> and unzip it so the files are at `data/wc2.1_5m_tavg/wc2.1_5m_tavg_01.tif` and so on. WorldClim's terms do not allow redistribution, so these files are not in the repository.
5. **Add climate values and build the species-level analysis table:**
   ```bash
   uv run python scripts/build_climate.py    # writes observations_climate.csv and species_climate.csv
   uv run python scripts/build_final.py      # writes species_analysis.csv
   ```
6. **Create the shareable observation files:**
   ```bash
   uv run python scripts/make_public_data.py   # writes observations_public.csv and excluded_obs_ids.csv
   ```

Useful options for `build_observations.py`: `--max-obs` (observations per species, default 3,000), `--min-obs` (minimum thinned observations to keep a species, default 20), `--cell-deg` (thinning grid size in degrees, default 0.5).

## Build the website

The website (report, tutorial and package docs) is a Quarto project that renders to `docs/` for GitHub Pages. It needs [Quarto](https://quarto.org) 1.4 or newer.

```bash
uv run quartodoc build     # generates reference/ from the docstrings
uv run quarto render       # renders the site to docs/ (runs the tutorial code)
```

Rendering the tutorial downloads about 400 iNaturalist records, so it needs an internet connection the first time.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/birdclim/` | The package (reusable code) |
| `scripts/` | Command-line scripts that use the package to build the data |
| `tests/` | pytest tests |
| `data/AVONET Supplementary dataset 1.xlsx` | **Raw** AVONET traits (downloaded from figshare) |
| `data/crosswalk.csv` | **Reference**: hand-made iNaturalist-to-AVONET name fixes |
| `data/processed/` | **Prepared and generated** files (see the table above) |
| `data/DATA_DICTIONARY.md` | Every file and column, with types, units and sources |
| `data/raw/` | **Raw** iNaturalist cache and access log. Not committed (rebuilt by the scripts) |
| `data/wc2.1_5m_tavg/` | **Raw** WorldClim rasters. Not committed (download from WorldClim) |
| `data/processed/observations_clean.csv`, `observations_climate.csv` | Full observation files. Not committed (include records that cannot be redistributed) |
| `_quarto.yml`, `*.qmd` | Quarto source for the project website |
| `reference/` | Package docs generated by quartodoc |
| `docs/` | Rendered website (served by GitHub Pages) |

## Modules

| Module | What it does | Main functions |
| --- | --- | --- |
| `acquire` | Download and load source data, with rate limiting, caching and access-date logging | `fetch_species_list`, `fetch_inat_observations`, `parse_observations`, `assign_species`, `load_avonet` |
| `clean` | Quality filtering, de-duplication, spatial thinning, taxonomy matching, privacy and license handling | `filter_quality`, `remove_duplicates`, `thin_spatial`, `harmonize_names`, `drop_private_columns`, `shareable_subset` |
| `climate` | Sample WorldClim rasters at observation locations; summarize climate by species | `find_monthly_rasters`, `sample_monthly_climate`, `summarize_species_climate` |
| `summarize` | Join climate summaries, species metadata and AVONET traits | `build_analysis_table` |
| `model` | Fit the family-adjusted body-mass model | `fit_family_mass_model` |

Full documentation with arguments, return values and examples is on the [project website](https://isaiah-cabrinha.github.io/birdclim/reference/).

## Cleaning decisions

| Step | Rule | Why | Rows removed |
| --- | --- | --- | --- |
| Location quality | Drop missing, obscured or private coordinates, and accuracy worse than 10 km | Obscured points are randomized by about 20 km and would blur climate values | 87,591 (8%) |
| Duplicates | Same observer, species, day and location (about 100 m) | One bird logged twice should count once | 70,611 (7%) |
| Spatial thinning | One observation per species per 0.5° grid cell | Sightings cluster near cities and parks; thinning makes each place count once | 741,511 (79%) |
| Minimum sample | At least 20 thinned observations per species | Climate summaries from a handful of points are unstable | 1,376 (1%) |
| Taxonomy | Hand crosswalk first (first candidate found in AVONET wins), then exact name match | iNaturalist and AVONET use different taxonomies | — |

Raw: 1,095,690 observations. Final: 194,601 observations of 612 species. All 787 candidate species matched AVONET (756 exactly, 31 through the crosswalk).

Other decisions:
- Records identified to subspecies are grouped under their species.
- Downloads are capped at 3,000 per species. Records come back oldest first, so a lower cap would over-represent early iNaturalist years.
- Some recently split species (for example, Chihuahuan Meadowlark) are still one species in AVONET, so the analysis groups species by `avonet_name`.
- Climate values are WorldClim 1970–2000 averages: they describe the typical climate at each location, not the weather on the day of the observation.

## Data sharing, privacy and ethics

- Observer IDs are used only to find duplicates and are removed before anything is saved. No usernames or profile details are stored.
- The raw cache keeps only the fields the analysis uses (no photos, sounds, comments or identification history).
- Each iNaturalist observation carries its observer's chosen license. Records licensed CC0, CC-BY or CC-BY-NC (148,973, or 77%) are published for non-commercial use with attribution; the rest (mostly "all rights reserved") are used in the analysis but published only as observation IDs, which link back to the original records.
- WorldClim data is free for academic use but may not be redistributed, so the rasters are not in the repository.
- The iNaturalist API was used single-threaded at under 60 requests per minute, within iNaturalist's published limits. iNaturalist recommends its GBIF export for large-scale data use, which would be the preferred route for a larger or ongoing version of this project.
- Every download is logged with its access date in `data/raw/access_log.csv`.

## Sources

- iNaturalist. Research-grade observations accessed through the iNaturalist API, December 2026. <https://www.inaturalist.org>
- Tobias, J. A., et al. (2022). AVONET: morphological, ecological and geographical data for all birds. *Ecology Letters*, 25, 581–597.
- Fick, S. E., & Hijmans, R. J. (2017). WorldClim 2: new 1-km spatial resolution climate surfaces for global land areas. *International Journal of Climatology*, 37, 4302–4315.
