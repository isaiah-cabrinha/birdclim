# Data dictionary

All files are produced by `scripts/build_observations.py` unless noted. Collection dates for every iNaturalist pull are recorded in `data/raw/access_log.csv`.

## File overview

| File | Level | In repo? | Unit of observation | Description |
| --- | --- | --- | --- | --- |
| `data/raw/inat/<taxon_id>.json` | Raw | No (too large; rebuilt by the script) | One iNaturalist observation | Cached API responses, one file per species, trimmed to the fields listed below |
| `data/raw/inat_species_list.json` | Raw | No | One species | Cached species-count response from iNaturalist |
| `data/AVONET Supplementary dataset 1.xlsx` | Raw | Yes | One species | AVONET trait database (Tobias et al. 2022), downloaded from figshare |
| `data/wc2.1_5m_tavg/*.tif` | Raw | No (download from WorldClim; redistribution not permitted) | One grid cell (5 arc-minutes) | WorldClim 2.1 monthly average temperature, 1970–2000 |
| `data/raw/access_log.csv` | Raw | No | One API pull | Date, source and record count of each download |
| `data/crosswalk.csv` | Reference (hand-made) | Yes | One candidate name match | iNaturalist-to-AVONET name fixes |
| `data/processed/observations_clean.csv` | Prepared | No (contains records that can't be redistributed) | One observation (after cleaning and thinning) | All cleaned observations; input to the climate step |
| `data/processed/observations_public.csv` | Prepared | Yes | One observation | Shareable subset of `observations_clean.csv` (CC0, CC-BY, CC-BY-NC); same columns |
| `data/processed/excluded_obs_ids.csv` | Generated | Yes | One observation | `obs_id`, `taxon_id` and `license_code` of records that cannot be redistributed |
| `data/processed/species_matched.csv` | Prepared | Yes | One iNaturalist species | Species joined to an AVONET name |
| `data/processed/species_unmatched.csv` | Generated | Yes | One iNaturalist species | Species with no AVONET match (to review) |
| `data/processed/cleaning_log.csv` | Generated | Yes | One cleaning step | Rows removed at each step |
| `data/processed/observations_climate.csv` | Prepared | No (contains records that can't be redistributed, and WorldClim values) | One observation | `observations_clean.csv` plus the WorldClim temperature at each point (`scripts/build_climate.py`) |
| `data/processed/species_climate.csv` | Prepared | Yes | One species | Breeding-season temperature summary per species (`scripts/build_climate.py`) |
| `data/processed/species_analysis.csv` | Prepared | Yes | One species | Final analysis table: climate summary joined to AVONET traits (`scripts/build_final.py`) |

**Coverage:** research-grade iNaturalist bird observations in the United States (place ID 1) and Canada (place ID 6712), observed in June or July of any year, up to 3,000 per species (oldest first by iNaturalist ID).

**Credentials:** none. iNaturalist read access needs no API key, and no environment variables are used.

## `observations_clean.csv` and `observations_public.csv`

| Column | Type | Units / values | Description | Source |
| --- | --- | --- | --- | --- |
| `obs_id` | integer | | iNaturalist observation ID; look up at `inaturalist.org/observations/<obs_id>` | iNaturalist |
| `obs_taxon_id` | integer | | Taxon ID the observation was identified to (may be a subspecies) | iNaturalist |
| `obs_taxon_name` | string | | Scientific name the observation was identified to (may include a subspecies) | iNaturalist |
| `common_name` | string | | English name of `obs_taxon_name`; may be blank for subspecies | iNaturalist |
| `observed_on` | date | YYYY-MM-DD | Date the bird was observed; may be blank if the observer gave no valid date | iNaturalist |
| `latitude` | float | decimal degrees (WGS84) | Observation latitude | iNaturalist |
| `longitude` | float | decimal degrees (WGS84) | Observation longitude | iNaturalist |
| `positional_accuracy_m` | float | meters | Observer-reported location uncertainty; at most 10,000 after cleaning; blank when not reported | iNaturalist |
| `obscured` | boolean | | Whether iNaturalist randomized the location; always `False` after cleaning | iNaturalist |
| `geoprivacy` | string | blank or `open` | Observer's location-privacy setting; obscured and private records are removed | iNaturalist |
| `taxon_geoprivacy` | string | blank or `open` | Location privacy applied because the species is sensitive | iNaturalist |
| `license_code` | string | e.g. `cc0`, `cc-by`, `cc-by-nc`; blank = all rights reserved | Observer's license for the record; `cc0`, `cc-by` and `cc-by-nc` records are published in `observations_public.csv` | iNaturalist |
| `taxon_id` | integer | | Species-level iNaturalist taxon ID (subspecies grouped under their species) | Derived |
| `scientific_name` | string | Genus species | Species-level iNaturalist name | Derived |
| `avonet_name` | string | Genus species | Matching AVONET (eBird taxonomy) species name; **use this as the species key when joining traits**, because several recently split iNaturalist species share one AVONET name | Derived (`clean.harmonize_names`) |

Observer IDs are used only to detect duplicates and are removed before this file is saved.

## `species_matched.csv` and `species_unmatched.csv`

| Column | Type | Description |
| --- | --- | --- |
| `taxon_id` | integer | iNaturalist species taxon ID |
| `scientific_name` | string | iNaturalist species name |
| `common_name` | string | iNaturalist English name |
| `inat_count` | integer | Research-grade June–July observations in the US and Canada at the time of the pull (before cleaning) |
| `avonet_name` | string | Matched AVONET name (matched file only) |
| `match_method` | string | `exact` (same name after normalizing) or `crosswalk` (from `data/crosswalk.csv`) (matched file only) |

## `cleaning_log.csv`

| Column | Type | Description |
| --- | --- | --- |
| `step` | string | Cleaning step, in the order applied |
| `rows_before` | integer | Observations entering the step |
| `rows_after` | integer | Observations remaining |
| `rows_dropped` | integer | Observations removed |

## `crosswalk.csv`

| Column | Type | Description |
| --- | --- | --- |
| `inat_name` | string | iNaturalist species name |
| `avonet_name` | string | Candidate AVONET name; a species may have several rows, and the first one present in AVONET is used |
| `note` | string | Reason: genus change, split (lumped in AVONET), etc. |

## AVONET traits (loaded by `acquire.load_avonet`)

Not saved by this script; joined to observations by `avonet_name` in the analysis.

| Column | Type | Units / values | Description |
| --- | --- | --- | --- |
| `avonet_name` | string | Genus species | Species name, eBird taxonomy |
| `family` | string | | Bird family |
| `mass_g` | float | grams | Body mass |
| `bill_length_mm` | float | millimeters | Bill length, culmen (tip to base of skull) |
| `wing_length_mm` | float | millimeters | Wing length |
| `tarsus_length_mm` | float | millimeters | Tarsus (lower leg) length |
| `migration` | integer | 1 = sedentary, 2 = partial migrant, 3 = migratory | Migratory behavior |
| `habitat` | string | | Primary habitat |
| `trophic_niche` | string | | Primary diet category |

## Fields kept in the raw cache

To keep the cache small, each raw iNaturalist record is trimmed (by `acquire.slim_record`) to: `id`, `taxon.id`, `taxon.name`, `taxon.preferred_common_name`, `location`, `observed_on`, `positional_accuracy`, `obscured`, `geoprivacy`, `taxon_geoprivacy`, `license_code` and `user.id`. Photos, sounds, identification history, comments and the taxon's ancestry are not stored.

## Climate variables

Climate comes from WorldClim 2.1 monthly average temperature (`tavg`) at 5 arc-minute resolution (about 9 km), averaged over 1970–2000. These are long-term climate normals: they describe the typical climate at each location, not the weather on the day of the observation. June observations are matched to the June layer and July observations to the July layer.

### `observations_climate.csv`

All columns of `observations_clean.csv`, plus:

| Column | Type | Units / values | Description |
| --- | --- | --- | --- |
| `climate_month` | integer | 6 or 7 | Month of the observation, used to choose the WorldClim layer |
| `tavg_c` | float | °C | WorldClim average temperature for that month at the observation's location; blank where the point falls outside the raster's land cells (for example, just offshore) |
| `climate_source` | string | | Description of the climate layer used |

### `species_climate.csv`

| Column | Type | Units | Description |
| --- | --- | --- | --- |
| `taxon_id`, `scientific_name`, `avonet_name` | | | Species identifiers (see above) |
| `n_climate_observations` | integer | | Observations with a valid temperature value |
| `breeding_tavg_c` | float | °C | **Median** June–July temperature across the species' observations (used in the sensitivity check) |
| `tavg_mean_c` | float | °C | **Mean** June–July temperature across the species' observations (used in the primary model) |
| `tavg_iqr_c` | float | °C | Interquartile range of temperature (spread of climates the species occupies) |
| `tavg_min_c`, `tavg_max_c` | float | °C | Coldest and warmest observation temperature |

Species with fewer than 20 observations with valid temperatures are excluded.

### `species_analysis.csv`

One row per species: all columns of `species_climate.csv`, plus `common_name` and `match_method` (from `species_matched.csv`) and the AVONET trait columns listed above (`family`, `mass_g`, `bill_length_mm`, `wing_length_mm`, `tarsus_length_mm`, `migration`, `habitat`, `trophic_niche`).