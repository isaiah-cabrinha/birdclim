# Data dictionary

All files are produced by `scripts/build_observations.py` unless noted. Collection dates for every iNaturalist pull are recorded in `data/raw/access_log.csv`.

## File overview

| File | Level | In repo? | Unit of observation | Description |
| --- | --- | --- | --- | --- |
| `data/raw/inat/<taxon_id>.json` | Raw | No (too large; rebuilt by the script) | One iNaturalist observation | Cached API responses, one file per species, trimmed to the fields listed below |
| `data/raw/inat_species_list.json` | Raw | No | One species | Cached species-count response from iNaturalist |
| `data/raw/AVONET Supplementary dataset 1.xlsx` | Raw | No (download from figshare) | One species | AVONET trait database (Tobias et al. 2022) |
| `data/raw/access_log.csv` | Raw | No | One API pull | Date, source and record count of each download |
| `data/crosswalk.csv` | Reference (hand-made) | Yes | One candidate name match | iNaturalist-to-AVONET name fixes |
| `data/processed/observations_clean.csv` | Prepared | No (contains records that can’t be redistributed) | One observation (after cleaning and thinning) | Main analysis input |
| `data/processed/species_matched.csv` | Prepared | Yes | One iNaturalist species | Species joined to an AVONET name |
| `data/processed/species_unmatched.csv` | Generated | Yes | One iNaturalist species | Species with no AVONET match (to review) |
| `data/processed/cleaning_log.csv` | Generated | Yes | One cleaning step | Rows removed at each step |
| `data/processed/observations_public.csv` | Prepared | Yes | One observation | Shareable subset of `observations_clean.csv` (CC0, CC-BY, CC-BY-NC); same columns |
| `data/processed/excluded_obs_ids.csv` | Generated | Yes | One observation | `obs_id`, `taxon_id` and `license_code` of records that cannot be redistributed |

**Coverage:** research-grade iNaturalist bird observations in the United States (place ID 1) and Canada (place ID 6712), observed in June or July of any year, up to 3,000 per species (oldest first by iNaturalist ID).

**Credentials:** none. iNaturalist read access needs no API key, and no environment variables are used.

## `observations_clean.csv`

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
| `license_code` | string | e.g. `cc0`, `cc-by`, `cc-by-nc`; blank = all rights reserved | Observer's license for the record; only `cc0` and `cc-by` allow redistribution | iNaturalist |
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

