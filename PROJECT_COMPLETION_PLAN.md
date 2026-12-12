# BirdClim completion plan

**Status updated:** December 12, 2026
**Final deadline:** December 16, 2026

## Project question

**Primary question:** Among North American bird species, are larger bodies associated with colder June--July temperatures at the locations where birds were observed?

The analysis treats this as an observational association. It does not claim that temperature directly causes body size.

**Current conclusion:** After adjustment for bird family, the available data do not show a detectable body-mass/temperature association. The family-adjusted estimate uses 589 species, has a temperature slope near zero, and has `p = 0.826`. This is a valid result: report the uncertainty rather than trying to recover a significant effect.

## Completed work

### Data pipeline and custom dataset

- [x] Acquired June--July iNaturalist bird observations for the United States and Canada.
- [x] Quality-filtered, de-duplicated, spatially thinned, and privacy-cleaned observations.
- [x] Built the reusable `birdclim.climate` module to locate WorldClim GeoTIFFs, sample the matching month at each observation location, and summarize climate by species.
- [x] Extracted WorldClim 2.1, 5 arc-minute mean temperatures from the June and July rasters.
- [x] Created `data/processed/observations_climate.csv` and `data/processed/species_climate.csv`.
- [x] Joined climate summaries, cleaned species metadata, and AVONET traits into `data/processed/species_analysis.csv`.
- [x] Produced a one-row-per-species analysis table with 609 species and no missing body mass, bill length, or climate values used in the analysis.
- [x] Maintained a data dictionary and documented raw versus processed data locations.

### Analysis and package

- [x] Selected log10 body mass as the primary response because body mass is positive and right-skewed.
- [x] Created focused EDA figures: an unadjusted mass--temperature scatterplot and body-mass boxplots across temperature quartiles.
- [x] Fit the primary family-adjusted model:

  ```python
  log_mass_g ~ tavg_mean_c + C(family)
  ```

  with HC3 heteroskedasticity-robust standard errors.
- [x] Limited family-fixed-effect models to families represented by at least two sampled species, giving 589 modeled species and valid influence diagnostics.
- [x] Added sensitivity checks for median temperature, at least 50 climate observations per species, and a quadratic temperature term.
- [x] Added residual, standardized-residual, Shapiro--Wilk, and Cook's-distance diagnostics.
- [x] Reported an interpretable cold-to-warm predicted percent mass difference with a confidence interval.
- [x] Added `birdclim.fit_family_mass_model()` in `src/birdclim/model.py`, exported it through `birdclim.__init__`, and used it in the analysis.
- [x] Regenerated package reference documentation for `model.fit_family_mass_model`.
- [x] Rendered `analysis.qmd/analysis.qmd` successfully after the updates.

### Report content prepared

- [x] Wrote a clear research question, methods/data description, results section, limitations, and source links in `analysis.qmd/analysis.qmd`.
- [x] Added citations/links for AVONET, iNaturalist, and WorldClim.
- [x] Distinguished association from causation and explained the limits of family fixed effects compared with a phylogenetic model.

## Remaining work: highest priority

### 1. Put the completed analysis into the published technical report

`analysis.qmd/analysis.qmd` is rendered successfully, but it is **not currently a GitHub Pages page**. `_quarto.yml` renders `report.qmd` as the Technical Report page.

- [ ] Copy or adapt the completed methods, two EDA figures, model results, direct conclusion, and limitations from `analysis.qmd/analysis.qmd` into `report.qmd`.
- [ ] Do not duplicate entire code-output tables in the report. Explain the model choices and results in prose.
- [ ] Keep the direct conclusion: the current family-adjusted analysis does not detect a clear body-mass/temperature association.
- [ ] Render `quarto render` from the repository root and verify that the Technical Report link leads to the updated report.

### 2. Finish the Streamlit app

No Streamlit application file is currently present in the repository. This is the largest remaining assignment requirement.

- [ ] Create a small app that reads `data/processed/species_analysis.csv`.
- [ ] Include a family filter and an interactive mass-versus-temperature scatterplot with species hover labels.
- [ ] Add a species selector showing the selected species' body mass, temperature summary, family, and observation count.
- [ ] Explain that temperatures are June--July WorldClim 1970--2000 normals and include the main limitations.
- [ ] Import at least one relevant function from `birdclim` (for example, `fit_family_mass_model`) rather than keeping all logic only in the app file.
- [ ] Deploy the app and add a prominent working link to `index.qmd` and the technical report.

### 3. Complete website, documentation, and tutorial checks

- [ ] Run `uv run --extra dev quartodoc build` after any public-function or docstring changes.
- [ ] Add `fit_family_mass_model` to the tutorial or a short modeling example, then execute the tutorial from a fresh environment.
- [ ] Render the entire site with `quarto render` and inspect the home page, report, tutorial, data dictionary, package reference, repository link, and app link.
- [ ] Verify the README installation and reproduction commands match `pyproject.toml` and `uv.lock`.

### 4. Final data, ethics, and reproducibility audit

- [ ] Confirm public files do not contain observer usernames, private coordinates, or data that cannot be redistributed.
- [ ] Confirm WorldClim redistribution terms are respected; keep download instructions if raw rasters should not be published.
- [ ] Confirm the data dictionary identifies raw, generated, processed, public, and locally required files.
- [ ] Add the team-contribution statement and substantial-AI-assistance disclosure to the published report.
- [ ] Verify every cited source has a working link and the data-access date or pipeline log is available.

## Optional improvements only if time remains

- [ ] Add a coverage map or a compact pipeline/sample-retention table to the report.
- [ ] Add a secondary bill-length analysis only if it is clearly labeled as a different question from the body-mass analysis.
- [ ] Run an alternate spatial-thinning threshold as an additional sensitivity check.
- [ ] Add further tests for the modeling function. Tests are useful but not required for core-credit completion; do not let them delay the app or report.
- [ ] Explore phylogenetic generalized least squares only as a future extension, not as a required late-stage rewrite.

## December 12--16 schedule

| Date | Priority | Evidence of completion |
| --- | --- | --- |
| Dec. 12 | Integrate analysis into `report.qmd`; start the Streamlit app | Rendered report draft and a locally running app |
| Dec. 13 | Finish and deploy the app; add website links | Public app URL and tested navigation |
| Dec. 14 | Tutorial, package docs, data/reproducibility audit | Rendered site and a fresh-environment tutorial run |
| Dec. 15 | Reader-facing review | Checked figures, captions, links, citations, data access, contributions, and AI disclosure |
| Dec. 16 | Submit | GitHub Pages URL, working app, and final repository commit |

## Final submission audit

- [ ] Home page clearly states the question, scope, and purpose.
- [ ] Technical report is visible on the published GitHub Pages site and contains a connected narrative, not only code output.
- [ ] Data sources, acquisition, preparation decisions, limitations, and citations are understandable to a new reader.
- [ ] Final dataset and data dictionary are easy to find.
- [ ] Package documentation includes the public modeling function and tutorial code runs.
- [ ] Streamlit app is live, interactive, uses the project package, and is linked prominently.
- [ ] All website and external links work from a reader's perspective.
- [ ] AI-assistance and team-contribution disclosures are present.
- [ ] The final conclusion is phrased as evidence about association and uncertainty, not causation or proof of no effect.
