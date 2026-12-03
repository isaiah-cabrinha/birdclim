# Project proposal: bird climate and trait analysis

## Research questions

- Do bird species in colder climates tend to have larger bodies, as predicted by Bergmann's rule?
- Do they tend to have shorter bills, as predicted by Allen's rule?

The project will describe associations, not claim causation. It will also compare species within families because related species are not fully independent.

## Data and pipeline

- **Traits:** AVONET, including body mass and bill length.
- **Occurrences:** iNaturalist observations retrieved through its API, building on existing Utah birds acquisition code and caching responses.
- **Climate:** WorldClim climate at each species' range center; Open-Meteo is the fallback if raster processing proves difficult.
- Match species names across sources using AVONET's eBird taxonomy, document unresolved mismatches in a crosswalk, report the match rate, clean occurrence data, spatially thin records, and set minimum observation counts.
- Focus on breeding-season observations for migratory species.
- Summarize species-level traits and climate into one table, then analyze and visualize climate against body mass and bill length.

## Package and deliverables

The package will contain functions/modules for iNaturalist acquisition and caching, AVONET loading, taxonomy matching and cleaning, spatial thinning, climate extraction, species-level summarization, analysis, and visualization. Shared functions will power the technical report, tutorial, and Streamlit app. Cleaning thresholds and thinning grid size should be function arguments. The team will write unit tests, especially for taxonomy matching and thinning; document the package and tutorial; and build the GitHub Pages site together. Code review will happen through GitHub pull requests.

## Roles

- **Ka'i:** data acquisition and cleaning, taxonomy crosswalk, acquire/clean modules, package documentation and tutorial.
- **Micah:** climate extraction, statistical analysis, climate/summarize/visualization modules, and Streamlit app.
- Both will review each other's code, split the technical report by project area, and assemble the website together.

## Known challenges and decisions

- Taxonomies differ: use AVONET's eBird taxonomy as the closest match to iNaturalist, document and manually resolve remaining mismatches.
- iNaturalist rate limits and pagination caps: query one species at a time, cache every response, and begin acquisition early.
- Citizen-science observations cluster near cities and popular species: spatially thin and apply minimum counts; discuss remaining bias.
- Migratory birds use multiple climates: focus on breeding-season observations.
- Related species share traits: compare within families and interpret results as associations.
- `rasterio` can be difficult to install: test early; keep Open-Meteo as a fallback.
- Respect iNaturalist licenses: share observation IDs and derived data; redistribute raw records only when CC0 or CC-BY permits; remove observer usernames.

## Minimum viable project and schedule

The six-week plan targets at least 300 species, two trait-climate relationships, a working package, and a basic Streamlit app. Existing acquisition code and free data sources reduce setup risk. Stretch goals such as phylogenetic models come only after the dataset is finalized (proposal target: November 19). Both collaborators have experience with Quarto and GitHub Pages.

## Climate-data note for current work

The downloaded `wc2.1_5m_tavg` directory contains 12 GeoTIFF rasters, one per month. These are spatial grids; extract values at occurrence coordinates (or the resulting species' range centers), then join the extracted climate values into the species-level table. WorldClim 2.1 monthly normals represent 1970–2000 climate, so use them as long-term climate estimates rather than observation-year weather. The 5-minute resolution is roughly 9 km at the equator. Confirm coordinate reference systems and how the project defines a species' “range center” before extraction.
