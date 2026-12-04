"""Extract WorldClim temperature at cleaned bird-observation locations."""

from pathlib import Path

import pandas as pd

from birdclim.climate import (
    find_monthly_rasters,
    sample_monthly_climate,
    summarize_species_climate,
)


# File locations and settings used by this project.
OBSERVATIONS_FILE = Path("data/processed/observations_clean.csv")
RASTER_DIRECTORY = Path("data/world_clim/wc2.1_5m_tavg")
OBSERVATION_OUTPUT = Path("data/processed/observations_climate.csv")
SPECIES_OUTPUT = Path("data/processed/species_climate.csv")
MINIMUM_OBSERVATIONS = 20


def main():
    # Load cleaned June-July bird observations.
    observations = pd.read_csv(
        OBSERVATIONS_FILE,
        parse_dates=["observed_on"],
    )

    # Find the June and July WorldClim temperature rasters.
    raster_paths = find_monthly_rasters(
        RASTER_DIRECTORY,
        variable="tavg",
        expected_months=(6, 7),
    )

    # Add temperature at every bird-observation location.
    observations_climate = sample_monthly_climate(
        observations,
        raster_paths,
    )

    # Record the climate data source in every output row.
    observations_climate["climate_source"] = (
        "WorldClim 2.1 tavg, 5 arc-minutes, 1970-2000"
    )

    # Combine observations into one climate summary per species.
    species_climate = summarize_species_climate(
        observations_climate,
        min_observations=MINIMUM_OBSERVATIONS,
    )

    # Make sure the output folder exists.
    OBSERVATION_OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # Save both useful outputs.
    observations_climate.to_csv(OBSERVATION_OUTPUT, index=False)
    species_climate.to_csv(SPECIES_OUTPUT, index=False)


if __name__ == "__main__":
    main()