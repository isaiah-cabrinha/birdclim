# birdclim

Do North American birds that breed in colder places have larger bodies and shorter bills (Bergmann's and Allen's rules)? This package builds the dataset to test it by joining three sources:

- **iNaturalist**: research-grade bird observations in the US and Canada, June and July (breeding season)
- **AVONET**: body mass, bill length and other traits (eBird taxonomy sheet)
- **WorldClim**: temperature at each observation (climate module, in progress)

## Install

```bash
uv sync            # or: pip install -e ".[dev]"
uv run pytest      # run the tests
```

## Build the observation dataset

1. Download `AVONET Supplementary dataset 1.xlsx` from the AVONET figshare page and save it to `data/raw/`.
2. Test on five species:
   ```bash
   uv run python scripts/build_observations.py --avonet "data/raw/AVONET Supplementary dataset 1.xlsx" --limit 5
   ```
3. Run the full pull (roughly 1 to 3 hours; responses are cached, so you can stop and restart):
   ```bash
   uv run python scripts/build_observations.py --avonet "data/raw/AVONET Supplementary dataset 1.xlsx"
   ```
4. Check `data/processed/species_unmatched.csv`, add fixes to `data/crosswalk.csv`, and re-run (fast, since downloads are cached).

## Modules

| Module | Functions |
| --- | --- |
| `acquire` | `fetch_species_list`, `fetch_inat_observations`, `parse_observations`, `load_avonet` |
| `clean` | `filter_quality`, `remove_duplicates`, `thin_spatial`, `normalize_name`, `harmonize_names`, `drop_private_columns`, `shareable_subset`, `report_step` |

## Cleaning decisions

| Step | Rule | Why |
| --- | --- | --- |
| Location quality | Drop missing, obscured or private coordinates and accuracy worse than 10 km | Obscured points are randomized about 20 km and would blur climate values |
| Duplicates | Same observer, species, day and location (about 100 m) | One bird logged twice should count once |
| Spatial thinning | One observation per species per 0.5 degree cell | Sightings cluster near cities and parks |
| Minimum sample | At least 20 thinned observations per species | Climate medians from a handful of points are unstable |
| Taxonomy | Hand crosswalk first, then exact name match | iNaturalist and AVONET use different taxonomies |

## Data sharing and privacy

- Observer IDs are used only to find duplicates and are removed before saving.
- Raw observation records are redistributed only under CC0 or CC-BY licenses; all others are shared by iNaturalist observation ID.
- Every download is logged with its access date in `data/raw/access_log.csv`.
- Cite AVONET: Tobias et al. (2022), *Ecology Letters* 25: 581–597.
