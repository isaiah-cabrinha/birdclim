# BirdClim completion plan

**Project question:** Do North American birds that breed in colder places tend to have larger bodies and shorter bills, consistent with Bergmann's and Allen's rules?

**Final deadline:** December 16, 2026

## 1. What a finished project must show

The final GitHub Pages site needs to give a new reader one clear route to the full project: the motivating question, reproducible data pipeline, technical report, package documentation, tutorial, final dataset, deployed Streamlit app, and source repository. The project should make defensible association claims, clearly separate them from causal claims, and explain data limitations.

The project already has a strong start:

- 194,601 cleaned and spatially thinned June-July iNaturalist observations;
- 612 matched bird species;
- WorldClim 2.1 monthly GeoTIFF files in `data/world_clim/`;
- acquisition and cleaning package modules, a repeatable observation-building script, a `pyproject.toml`, and cleaning tests;
- documented taxonomic matching and observation-cleaning decisions.

The remaining work is to convert location-level observations and climate rasters into a documented species-level analysis dataset, complete the package, perform and interpret the analysis, and publish a usable project site and app.

## 2. Priority order

Finish work in this order. Do not begin polished website design before the analysis dataset and results are stable.

1. Build and validate climate extraction.
2. Build the species-level analysis table.
3. Run exploratory analysis, models, and sensitivity checks.
4. Turn the analysis into package functions, tests, and a reproducible script.
5. Build the Streamlit app from the same package functions and final table.
6. Write the report, package documentation, and tutorial.
7. Publish the website and perform a reader-facing audit.

## 3. Climate extraction: the immediate next task

### Goal

Create a climate module that adds the appropriate WorldClim mean monthly temperature to each cleaned observation and summarizes breeding-season climate by species.

### Design decision

Use the climate across all cleaned breeding-season observations for a species, rather than calculating one geographic range-center coordinate. For each observation, use the WorldClim raster matching its observation month, then calculate the species median. This uses the spatial-thinning work already completed and does not create an artificial range center for species with discontinuous distributions.

The analysis variable will be called `breeding_tavg_c`: the median June-July WorldClim average temperature across the cleaned locations for a species.

### Implementation checklist

- [ ] Add `rasterio` to the normal project dependencies in `pyproject.toml`, then update `uv.lock`.
- [ ] Create `src/birdclim/climate.py` with small, documented public functions. Suggested functions:
  - `find_monthly_rasters(raster_dir, variable="tavg")`
  - `sample_monthly_climate(observations, raster_paths, month_column="observed_on")`
  - `summarize_species_climate(observations_with_climate, group_column="taxon_id")`
- [ ] Keep raster-directory paths as function arguments. Do not hard-code a local computer path inside the package.
- [ ] Match June observations to `wc2.1_5m_tavg_06.tif` and July observations to `wc2.1_5m_tavg_07.tif`.
- [ ] Confirm the GeoTIFF coordinate reference system and transform before sampling. iNaturalist coordinates are longitude/latitude, so transform coordinates if the raster uses another system.
- [ ] Preserve one row per observation and add a `tavg_c` column. Record missing raster values explicitly instead of silently dropping them.
- [ ] Produce `data/processed/observations_climate.csv` and document that it is generated.
- [ ] Produce `data/processed/species_climate.csv` with one row per species and at least: `taxon_id`, `scientific_name`, `avonet_name`, `n_climate_observations`, `breeding_tavg_c`, `tavg_iqr_c`, and `tavg_min_c` / `tavg_max_c`.

### Validation checklist

- [ ] Confirm every coordinate is sampled with longitude first and latitude second.
- [ ] Report the number and proportion of missing climate values. Investigate any missing values rather than dropping them automatically.
- [ ] Inspect a small table of known locations; southern locations should generally have higher June/July mean temperature than northern locations.
- [ ] Confirm output temperatures are plausible Celsius values. This guards against a scale-factor or no-data-value error.
- [ ] Confirm the final species count remains sensible and report any species lost because climate could not be sampled.
- [ ] Write tests using a tiny artificial GeoTIFF created during the test. Test month selection, coordinate sampling, missing values, and median species summaries without relying on large WorldClim downloads.

### Important interpretation statement

WorldClim 2.1 monthly layers are long-term 1970-2000 climate normals. They describe the typical climate of the sampled breeding locations; they do not measure the weather on the date each iNaturalist observation was submitted. State this in the report, package documentation, and app.

## 4. Build the final analysis dataset

### Goal

Create a single tidy table with one row per species, suitable for analysis and the Streamlit app.

### Required columns

- Species identifiers: `taxon_id`, `scientific_name`, `common_name`, `avonet_name`
- Taxonomy: `family`
- Traits: `mass_g`, `bill_length_mm`, plus optional body-size covariates such as `wing_length_mm`
- Climate: `breeding_tavg_c`, `n_climate_observations`, and a measure of geographic/climate spread such as `tavg_iqr_c`
- Data-quality fields: taxonomy match method, number of cleaned observations, and an inclusion flag if needed

### Steps

- [ ] Load the AVONET eBird sheet through the package's existing `load_avonet` function.
- [ ] Join AVONET traits to `species_climate.csv` using the reviewed `avonet_name` crosswalk.
- [ ] Check for duplicate species, unmatched names, missing mass, missing bill length, missing family, and physically implausible values.
- [ ] Write a documented exclusion table that gives a count and reason for every species removed after the initial 612.
- [ ] Save `data/processed/species_analysis.csv` and add a data dictionary describing each field, its units, source, and derivation.
- [ ] Create a `scripts/build_analysis_dataset.py` command that rebuilds all generated files from the available inputs.

## 5. Analysis plan

### Define the unit of analysis

The unit is one bird species. Climate has been summarized across that species' cleaned June-July North American breeding-season observations.

### Descriptive checks before modeling

- [ ] Report the number of included species and the number with each trait available.
- [ ] Summarize mass, bill length, breeding-season temperature, observations per species, and family sizes.
- [ ] Inspect distributions and identify extreme values. Use a log transformation for body mass if its distribution is strongly right-skewed.
- [ ] Map cleaned observation locations or species-level climate coverage to show the geographic scope and the remaining citizen-science clustering limitations.
- [ ] Make a table of data loss from raw observation records to final analyzed species.

### Primary association models

Treat all models as descriptive associations.

1. **Bergmann's rule:** model `log(mass_g)` as a function of `breeding_tavg_c`.
   - Expected direction: negative if species in colder breeding climates tend to have larger bodies.
   - Report the slope, confidence interval, sample size, and a clear plot.

2. **Allen's rule:** model `bill_length_mm` as a function of `breeding_tavg_c`.
   - Fit a second version that also controls for `log(mass_g)` or another available body-size measure. This distinguishes a temperature association with bill length from a general tendency for larger birds to have larger bills.
   - Report both models clearly; do not overstate a weak or inconsistent result.

### Related-species check

Species within a family share evolutionary history and traits. Include at least one within-family comparison:

- For families with enough species, subtract each family's mean trait and mean temperature from every species, then fit the association on centered values; or
- fit a model with family effects and show whether the climate association is similar.

Present this as a robustness check, not a full phylogenetic analysis. Explain that it reduces, but does not eliminate, non-independence among related species.

### Sensitivity checks

- [ ] Recompute climate summaries using mean instead of median and compare the direction and broad conclusion.
- [ ] Re-run after requiring a higher number of observations per species, such as 30 or 50.
- [ ] Compare the planned 0.5-degree thinning result with one reasonable alternate grid size if time permits.
- [ ] State which conclusions are stable and which depend on the cleaning choices.

## 6. Visual deliverables

Produce a small set of high-quality, interpretable graphics rather than many exploratory charts.

1. **Pipeline and sample table:** observations and species retained after each cleaning and joining step.
2. **Coverage map:** cleaned breeding-season observation locations, optionally colored by extracted temperature or displayed for selected species in the app.
3. **Bergmann figure:** `log(mass_g)` versus `breeding_tavg_c`, fitted line and confidence band, units, sample size, and a caption that describes the association.
4. **Allen figure:** bill length versus `breeding_tavg_c`; include the body-size-adjusted result in the caption or a companion coefficient plot.
5. **Within-family figure:** family-centered association or a coefficient plot comparing families with enough data.

Every figure needs descriptive axis labels, units, a readable caption, and a direct connection to one research question.

## 7. Package requirements

The package should be the single source of truth: scripts, report code, tutorial, and Streamlit app should import its functions rather than copy data-processing logic.

### Package structure to complete

```
src/birdclim/
    acquire.py       # existing API and AVONET acquisition
    clean.py         # existing quality and taxonomy cleaning
    climate.py       # raster discovery, extraction, climate summaries
    summarize.py     # final table creation and descriptive summaries
    analysis.py      # model fitting and result tables
    visualize.py     # reusable project figures
    __init__.py      # deliberate public function exports
scripts/
    build_observations.py
    build_analysis_dataset.py
    run_analysis.py
tests/
    test_clean.py
    test_climate.py
    test_summarize.py
```

### Package quality checklist

- [ ] Each public function has a docstring with inputs, output, units, assumptions, and relevant exceptions.
- [ ] Functions accept useful input paths or DataFrames and do not depend on one hard-coded file location.
- [ ] Add `rasterio`, plotting, and modeling dependencies only when they are actually used.
- [ ] Export intended user-facing functions through `birdclim.__init__`.
- [ ] Keep scripts thin: they should call package functions and write clearly named outputs.
- [ ] Expand tests for all project-specific transformations, especially climate extraction, species summarization, and taxonomy joins.
- [ ] Verify a clean installation and the main data-build command from a fresh environment before submitting.

## 8. Streamlit app

The app must help a visitor explore results; it cannot just show a raw table.

### Minimum useful experience

- [ ] A short explanation of the research question, sources, geography, and 1970-2000 climate-normal interpretation.
- [ ] A trait selector for body mass and bill length.
- [ ] A family filter, with an empty-state message when no species meet the selection.
- [ ] An interactive scatterplot of selected trait versus breeding-season temperature, with a fitted trend and hover labels for species.
- [ ] A species selector that shows the species' traits, climate summary, observation count, and cleaned-location map.
- [ ] A concise limitations panel: citizen-science sampling, broad 5-minute cells, migration/breeding-season approximation, long-term climate normals, and related species.
- [ ] Data and code source links.

The app must import the `birdclim` package for analysis or visualization logic and should load the committed species-level derived dataset rather than rerunning the full iNaturalist pull on each user visit.

## 9. GitHub Pages site, technical report, and tutorial

Use Quarto for the project website unless the team has a documented reason to choose another tool. Give the site a simple top navigation:

- Home
- Technical report
- Package documentation
- Tutorial
- Data and reproducibility
- Streamlit app
- GitHub repository

### Technical report outline

1. Research question, biological motivation, and scope.
2. Data sources: iNaturalist, AVONET, and WorldClim; access dates; licenses; geography; breeding-month choice.
3. Data preparation: quality filtering, duplicate removal, thinning, minimum observation threshold, taxonomy crosswalk, climate extraction, and final joins.
4. Final dataset structure and data-loss table.
5. Exploratory findings and primary figures.
6. Models and within-family check.
7. Direct answer to each question, written as association evidence.
8. Limitations, including sampling bias, climate-normal time period, resolution, breeding-season definition, taxonomy mismatches, and phylogenetic non-independence.
9. Reasonable next steps.
10. Team contributions and a substantial-AI-assistance disclosure.

### Package documentation

For every function a user is expected to call, document its purpose, parameters, returns, units, assumptions, and a short example. Explain installation, required data access, how to run the main script, and which files are generated.

### Tutorial

Write one tutorial that a new user can actually follow in a fresh environment:

1. install `birdclim`;
2. obtain the required source data;
3. run a small climate-extraction example;
4. build or load the species-level dataset;
5. make one trait-climate figure;
6. interpret the output and state its limitation.

Execute the tutorial code before publishing so its shown outputs are real.

## 10. Data sharing, licensing, and reproducibility

- [ ] Keep raw iNaturalist cache files out of Git and continue sharing only data permitted by their licenses.
- [ ] Resolve WorldClim redistribution before publishing. The downloaded readme says the raw rasters may not be redistributed. If that restriction applies, remove raw WorldClim files from the public repository, add their directory to `.gitignore`, provide download instructions or a fetch script, and commit only permitted derived outputs and metadata.
- [ ] Add a data dictionary that labels each source file as raw, processed, generated, public, restricted, or locally required.
- [ ] Record source URLs, data versions, access dates, licenses, and WorldClim resolution in the report and data documentation.
- [ ] Ensure no observer usernames or private coordinates enter processed public files.
- [ ] Include a requirements/setup section in the README and verify it matches `pyproject.toml` and `uv.lock`.
- [ ] Add an `AI_USAGE.md` or report disclosure that describes substantive AI assistance and how the team reviewed and verified it.

## 11. Team workflow

### Micah

- Climate module, raster validation, species-level climate summary.
- Statistical analysis, figures, visualization module, and Streamlit app.

### Ka'i

- Final review of acquisition, cleaning, taxonomy crosswalk, and data dictionary.
- Package documentation and tutorial.

### Both collaborators

- Review each other's pull requests.
- Decide and document exclusions and final model choices.
- Write the technical report sections tied to individual work, then edit the full narrative together.
- Build and audit the GitHub Pages website together.
- Maintain meaningful commits and record each contributor's work.

## 12. Calendar from December 4 through final submission

| Date | Main deliverable | Evidence of completion |
| --- | --- | --- |
| Dec. 4-5 | Climate module and validation | `climate.py`, `test_climate.py`, observation-level climate output, validation table |
| Dec. 6 | Final species table | `species_analysis.csv`, exclusions table, data dictionary |
| Dec. 7 | Analysis and figures | Reproducible analysis script, primary plots, model result tables |
| Dec. 8 | Sensitivity and within-family checks | Written interpretation of stable and unstable conclusions |
| Dec. 9 | Package completion | Public exports, docstrings, tests, clean-install check |
| Dec. 10 | Streamlit app | Deployed interactive app using package functions and final derived data |
| Dec. 11-12 | Website, report, and documentation | Quarto pages, report draft, function docs, executed tutorial |
| Dec. 13 | Peer review and revisions | Resolved review comments and readable narrative |
| Dec. 14 | Reproducibility audit | Fresh setup, pipeline, tutorial, app, and all site links checked |
| Dec. 15 | Final reader-facing pass | Captions, citations, licenses, accessibility, contribution and AI disclosures checked |
| Dec. 16 | Submission | Published Pages URL, working app, final repository commit/release |

## 13. Final submission audit

Before submitting, use this as a strict checklist:

- [ ] The motivating question, population, unit of analysis, and two hypotheses are clear on the home page and report.
- [ ] A reader can trace each final field from its source through cleaning and joining.
- [ ] The final species-level dataset, data dictionary, and source/access information are easy to find.
- [ ] Every reported result can be rebuilt by a documented command or notebook/script that calls package functions.
- [ ] The package installs, tests run, and tutorial runs from a fresh environment.
- [ ] The Streamlit app is live, interactive, understandable, and linked prominently from the website.
- [ ] The technical report has meaningful figures, direct answers, limitations, citations, and team/AI disclosures.
- [ ] All GitHub Pages navigation and external links work.
- [ ] Restricted or unshareable raw data are not publicly redistributed.
- [ ] Each group member can explain the data, code, analyses, conclusions, and remaining uncertainty.
