"""Extract WorldClim climate values at bird-observation locations."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
import rasterio
from rasterio.crs import CRS
from rasterio.warp import transform

WGS84 = CRS.from_epsg(4326)


def find_monthly_rasters(
    raster_dir: str | Path,
    variable: str = "tavg",
    expected_months: Sequence[int] | None = None,
) -> dict[int, Path]:
    """Find WorldClim monthly GeoTIFFs and return them by month number."""
    raster_dir = Path(raster_dir)
    pattern = re.compile(
        rf"^wc2\.1_5m_{re.escape(variable)}_(\d{{2}})\.tif$"
    )

    paths: dict[int, Path] = {}
    for path in raster_dir.glob(f"wc2.1_5m_{variable}_*.tif"):
        match = pattern.match(path.name)
        if match:
            paths[int(match.group(1))] = path

    if not paths:
        raise FileNotFoundError(
            f"No WorldClim {variable!r} rasters found in {raster_dir}"
        )

    if expected_months is not None:
        missing = sorted(set(expected_months) - set(paths))
        if missing:
            raise FileNotFoundError(
                f"Missing {variable} rasters for month(s): {missing}"
            )

    return paths


def sample_monthly_climate(
    observations: pd.DataFrame,
    raster_paths: Mapping[int, str | Path],
    *,
    date_column: str = "observed_on",
    latitude_column: str = "latitude",
    longitude_column: str = "longitude",
    output_column: str = "tavg_c",
) -> pd.DataFrame:
    """Add the matching month's WorldClim value to every observation.

    Input coordinates are longitude/latitude in WGS84, as provided by
    iNaturalist. Points are transformed when a source raster uses another CRS.
    No-data or outside-raster locations receive ``NaN``.
    """
    required = {date_column, latitude_column, longitude_column}
    missing = required - set(observations.columns)
    if missing:
        raise ValueError(f"Observations missing required columns: {sorted(missing)}")

    out = observations.copy()
    dates = pd.to_datetime(out[date_column], errors="coerce")
    if dates.isna().any():
        raise ValueError(f"{date_column!r} contains invalid or missing dates")

    out["climate_month"] = dates.dt.month
    out[output_column] = np.nan

    unavailable = sorted(set(out["climate_month"]) - set(raster_paths))
    if unavailable:
        raise ValueError(
            f"No raster was provided for observation month(s): {unavailable}"
        )

    for month, row_index in out.groupby("climate_month").groups.items():
        raster_path = Path(raster_paths[int(month)])
        subset = out.loc[row_index]

        with rasterio.open(raster_path) as src:
            if src.crs is None:
                raise ValueError(
                    f"Raster has no coordinate reference system: {raster_path}"
                )

            longitudes = subset[longitude_column].to_numpy()
            latitudes = subset[latitude_column].to_numpy()

            if src.crs == WGS84:
                x_coords, y_coords = longitudes, latitudes
            else:
                x_coords, y_coords = transform(
                    WGS84,
                    src.crs,
                    longitudes.tolist(),
                    latitudes.tolist(),
                )

            scale = (
                src.scales[0]
                if src.scales and src.scales[0] is not None
                else 1.0
            )
            offset = (
                src.offsets[0]
                if src.offsets and src.offsets[0] is not None
                else 0.0
            )

            values = []
            for value in src.sample(zip(x_coords, y_coords), indexes=1, masked=True):
                cell_value = value[0]
                if np.ma.is_masked(cell_value):
                    values.append(np.nan)
                else:
                    values.append(float(cell_value) * scale + offset)

            out.loc[row_index, output_column] = values

    return out


def summarize_species_climate(
    observations_with_climate: pd.DataFrame,
    *,
    group_columns: Sequence[str] = (
        "taxon_id",
        "scientific_name",
        "avonet_name",
    ),
    temperature_column: str = "tavg_c",
    min_observations: int = 20,
) -> pd.DataFrame:
    """Summarize observation-level climate into one row per bird species."""
    required = set(group_columns) | {temperature_column}
    missing = required - set(observations_with_climate.columns)
    if missing:
        raise ValueError(f"Input missing required columns: {sorted(missing)}")

    valid = observations_with_climate.dropna(subset=[temperature_column]).copy()
    if valid.empty:
        raise ValueError("No valid climate values are available to summarize")

    def interquartile_range(values: pd.Series) -> float:
        return values.quantile(0.75) - values.quantile(0.25)

    summary = (
        valid.groupby(list(group_columns), dropna=False)[temperature_column]
        .agg(
            n_climate_observations="size",
            breeding_tavg_c="median",
            tavg_mean_c="mean",
            tavg_iqr_c=interquartile_range,
            tavg_min_c="min",
            tavg_max_c="max",
        )
        .reset_index()
    )

    return (
        summary[summary["n_climate_observations"] >= min_observations]
        .sort_values("taxon_id")
        .reset_index(drop=True)
    )
