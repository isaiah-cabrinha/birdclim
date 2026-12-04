"""Extract WorldClim temperature at cleaned bird-observation locations."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from birdclim.climate import (
    find_monthly_rasters,
    sample_monthly_climate,
    summarize_species_climate,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--observations",
        default="data/processed/observations_clean.csv",
    )
    parser.add_argument(
        "--raster-dir",
        default="data/world_clim/wc2.1_5m_tavg",
    )
    parser.add_argument(
        "--observation-output",
        default="data/processed/observations_climate.csv",
    )
    parser.add_argument(
        "--species-output",
        default="data/processed/species_climate.csv",
    )
    parser.add_argument("--min-obs", type=int, default=20)
    args = parser.parse_args()

    observations = pd.read_csv(args.observations, parse_dates=["observed_on"])
    raster_paths = find_monthly_rasters(
        args.raster_dir,
        variable="tavg",
        expected_months=(6, 7),
    )

    observations_climate = sample_monthly_climate(observations, raster_paths)
    observations_climate["climate_source"] = (
        "WorldClim 2.1 tavg, 5 arc-minutes, 1970-2000"
    )
    species_climate = summarize_species_climate(
        observations_climate,
        min_observations=args.min_obs,
    )

    observation_output = Path(args.observation_output)
    species_output = Path(args.species_output)
    observation_output.parent.mkdir(parents=True, exist_ok=True)
    species_output.parent.mkdir(parents=True, exist_ok=True)

    observations_climate.to_csv(observation_output, index=False)
    species_climate.to_csv(species_output, index=False)

    missing = observations_climate["tavg_c"].isna().sum()
    print(f"Observation rows: {len(observations_climate):,}")
    print(
        f"Missing climate values: {missing:,} "
        f"({missing / len(observations_climate):.2%})"
    )
    print(f"Species with >= {args.min_obs} climate values: {len(species_climate):,}")
    print(f"Wrote: {observation_output}")
    print(f"Wrote: {species_output}")


if __name__ == "__main__":
    main()
