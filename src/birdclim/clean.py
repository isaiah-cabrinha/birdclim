"""Cleaning steps. Each function does one documented thing and returns a new DataFrame.

`report_step` records how many rows each step removed, which feeds the
"what we dropped and why" table in the technical report.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

# Licenses that allow us to redistribute raw observation records
OPEN_LICENSES = {"cc0", "cc-by"}


def report_step(log: list, step: str, before: pd.DataFrame, after: pd.DataFrame) -> None:
    """Append (step, rows before, rows after, rows dropped) to a cleaning log list."""
    log.append({"step": step, "rows_before": len(before), "rows_after": len(after),
                "rows_dropped": len(before) - len(after)})


def filter_quality(
    df: pd.DataFrame,
    max_accuracy_m: float = 10_000,
    keep_missing_accuracy: bool = True,
) -> pd.DataFrame:
    """Keep observations with usable locations.

    Drops records with missing coordinates, obscured or private locations
    (iNaturalist randomizes these within roughly 20 km), and records whose
    positional accuracy is worse than `max_accuracy_m`. Many observations
    have no accuracy value; `keep_missing_accuracy` controls whether they stay.
    """
    out = df.dropna(subset=["latitude", "longitude"])
    out = out[~out["obscured"].fillna(False).astype(bool)]
    out = out[out["geoprivacy"].isna() | (out["geoprivacy"] == "open")]

    acc = out["positional_accuracy_m"]
    ok = acc <= max_accuracy_m
    if keep_missing_accuracy:
        ok = ok | acc.isna()
    return out[ok].reset_index(drop=True)


def remove_duplicates(df: pd.DataFrame, coord_decimals: int = 3) -> pd.DataFrame:
    """Remove repeat records: same observer, species, day and location.

    Coordinates are rounded (3 decimals is about 100 m) so the same bird logged
    twice from nearly the same spot counts once. Also drops repeated obs_ids.
    """
    out = df.drop_duplicates(subset="obs_id")
    key = out.assign(
        _lat=out["latitude"].round(coord_decimals),
        _lon=out["longitude"].round(coord_decimals),
        _day=out["observed_on"].dt.date,
    )
    keep = ~key.duplicated(subset=["user_id", "taxon_id", "_day", "_lat", "_lon"])
    return out[keep.values].reset_index(drop=True)


def thin_spatial(df: pd.DataFrame, cell_deg: float = 0.5, seed: int = 386) -> pd.DataFrame:
    """Keep one random observation per species per grid cell.

    iNaturalist sightings cluster around cities and parks. Thinning to one
    record per `cell_deg` x `cell_deg` cell stops a species' climate summary
    from being dominated by a few heavily birded places.
    """
    cells = df.assign(
        _cell_lat=np.floor(df["latitude"] / cell_deg),
        _cell_lon=np.floor(df["longitude"] / cell_deg),
    )
    thinned = (cells.sample(frac=1, random_state=seed)
               .drop_duplicates(subset=["taxon_id", "_cell_lat", "_cell_lon"])
               .drop(columns=["_cell_lat", "_cell_lon"])
               .sort_values("obs_id"))
    return thinned.reset_index(drop=True)


def normalize_name(name: str | None) -> str | None:
    """Standardize a scientific name to 'Genus species' (drops subspecies, extra spaces, underscores)."""
    if name is None or (isinstance(name, float) and np.isnan(name)):
        return None
    parts = re.sub(r"[_\s]+", " ", str(name)).strip().split(" ")
    if len(parts) < 2:
        return None
    return f"{parts[0].capitalize()} {parts[1].lower()}"


def harmonize_names(
    inat_species: pd.DataFrame,
    avonet: pd.DataFrame,
    crosswalk: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Match iNaturalist species names to AVONET names.

    Matching order: (1) hand-made crosswalk for known splits, lumps and
    renames (columns `inat_name`, `avonet_name`, `note`); (2) exact match
    after normalizing both names.

    Returns (matched, unmatched). `matched` has taxon_id, scientific_name,
    avonet_name and match_method. Review `unmatched`, add rows to the
    crosswalk CSV, and re-run.
    """
    sp = inat_species.copy()
    sp["_norm"] = sp["scientific_name"].map(normalize_name)
    av_names = set(avonet["avonet_name"].map(normalize_name).dropna())

    sp["avonet_name"] = None
    sp["match_method"] = None

    if crosswalk is not None and not crosswalk.empty:
        # A species may list several candidate AVONET names (one per row);
        # the first candidate that actually exists in AVONET is used.
        cand = crosswalk.assign(_inat=crosswalk["inat_name"].map(normalize_name),
                                _av=crosswalk["avonet_name"].map(normalize_name))
        cand = cand[cand["_av"].isin(av_names)].drop_duplicates("_inat")
        cw = dict(zip(cand["_inat"], cand["_av"]))
        hit = sp["_norm"].isin(cw)
        sp.loc[hit, "avonet_name"] = sp.loc[hit, "_norm"].map(cw)
        sp.loc[hit, "match_method"] = "crosswalk"

    exact = sp["avonet_name"].isna() & sp["_norm"].isin(av_names)
    sp.loc[exact, "avonet_name"] = sp.loc[exact, "_norm"]
    sp.loc[exact, "match_method"] = "exact"

    sp = sp.drop(columns="_norm")
    matched = sp[sp["avonet_name"].notna()].reset_index(drop=True)
    unmatched = sp[sp["avonet_name"].isna()].drop(columns=["avonet_name", "match_method"])
    return matched, unmatched.reset_index(drop=True)


def drop_private_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Remove observer identifiers before saving or sharing data."""
    return df.drop(columns=[c for c in ("user_id", "user_login") if c in df.columns])


def shareable_subset(df: pd.DataFrame) -> pd.DataFrame:
    """Rows whose license allows redistribution (CC0 or CC-BY). Others are shared by obs_id only."""
    lic = df["license_code"].fillna("").str.lower()
    return df[lic.isin(OPEN_LICENSES)].reset_index(drop=True)
