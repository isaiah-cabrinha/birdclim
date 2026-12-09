"""Cleaning steps. Each function does one documented thing and returns a new DataFrame.

`report_step` records how many rows each step removed, which feeds the
"what we dropped and why" table in the technical report.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

# Observation licenses that allow redistribution for non-commercial use with attribution
OPEN_LICENSES = {"cc0", "cc-by", "cc-by-nc"}


def report_step(log: list, step: str, before: pd.DataFrame, after: pd.DataFrame) -> None:
    """Record how many rows a cleaning step removed.

    Parameters
    ----------
    log : list
        List to append to (modified in place). Turn it into a table with
        ``pandas.DataFrame(log)``.
    step : str
        Name of the cleaning step.
    before, after : pandas.DataFrame
        Data before and after the step.

    Returns
    -------
    None
        Appends a dict with ``step``, ``rows_before``, ``rows_after`` and ``rows_dropped``.

    Examples
    --------
    >>> log = []
    >>> cleaned = clean.filter_quality(obs)
    >>> clean.report_step(log, "location quality", obs, cleaned)
    >>> pd.DataFrame(log)
    """
    log.append({"step": step, "rows_before": len(before), "rows_after": len(after),
                "rows_dropped": len(before) - len(after)})


def filter_quality(
    df: pd.DataFrame,
    max_accuracy_m: float = 10_000,
    keep_missing_accuracy: bool = True,
) -> pd.DataFrame:
    """Keep observations whose locations are precise enough to link to climate data.

    Drops records with missing coordinates, obscured or private locations
    (iNaturalist randomizes these by roughly 20 km), and records whose
    positional accuracy is worse than ``max_accuracy_m``.

    Parameters
    ----------
    df : pandas.DataFrame
        Observations with ``latitude``, ``longitude``, ``obscured``,
        ``geoprivacy`` and ``positional_accuracy_m`` columns (as from
        `acquire.parse_observations`).
    max_accuracy_m : float, default 10000
        Largest allowed location uncertainty, in meters.
    keep_missing_accuracy : bool, default True
        Whether to keep observations with no reported accuracy. Many
        iNaturalist records lack one, so dropping them loses a lot of data.

    Returns
    -------
    pandas.DataFrame
        The rows that pass, with a fresh index.

    Examples
    --------
    >>> good = clean.filter_quality(obs, max_accuracy_m=5000)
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
    """Remove repeat records of the same bird.

    A record is a duplicate if it has the same observation ID as another, or
    the same observer, species, day and rounded location.

    Parameters
    ----------
    df : pandas.DataFrame
        Observations with ``obs_id``, ``user_id``, ``taxon_id``,
        ``observed_on`` (datetime), ``latitude`` and ``longitude``.
    coord_decimals : int, default 3
        Decimal places to round coordinates to before comparing. Three
        decimals is about 100 m.

    Returns
    -------
    pandas.DataFrame
        The first record of each duplicate group, with a fresh index.

    Notes
    -----
    Needs ``user_id``, so run it before `drop_private_columns`.

    Examples
    --------
    >>> deduped = clean.remove_duplicates(good)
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
    """Keep one randomly chosen observation per species per grid cell.

    iNaturalist sightings cluster around cities and parks. Thinning makes each
    place count once, so a species' climate summary reflects its range rather
    than where birders live.

    Parameters
    ----------
    df : pandas.DataFrame
        Observations with ``taxon_id``, ``obs_id``, ``latitude`` and ``longitude``.
    cell_deg : float, default 0.5
        Grid cell size in degrees (0.5 degrees is about 55 km north to south).
    seed : int, default 386
        Random seed, so the same observations are kept every run.

    Returns
    -------
    pandas.DataFrame
        At most one row per species per cell, sorted by ``obs_id``.

    Examples
    --------
    >>> thinned = clean.thin_spatial(deduped, cell_deg=1.0)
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
    """Standardize a scientific name to "Genus species".

    Parameters
    ----------
    name : str or None
        A scientific name, possibly with a subspecies, extra spaces,
        underscores or inconsistent capitalization.

    Returns
    -------
    str or None
        "Genus species", or None if the input is missing or has fewer than two words.

    Examples
    --------
    >>> clean.normalize_name("turdus  Migratorius propinquus")
    'Turdus migratorius'
    """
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
    """Match iNaturalist species names to AVONET species names.

    Matching order: (1) the hand-made crosswalk, for genus changes and splits;
    (2) an exact match after `normalize_name`.

    Parameters
    ----------
    inat_species : pandas.DataFrame
        Species with ``taxon_id`` and ``scientific_name`` (as from
        `acquire.fetch_species_list`).
    avonet : pandas.DataFrame
        AVONET traits with an ``avonet_name`` column (as from `acquire.load_avonet`).
    crosswalk : pandas.DataFrame, optional
        Columns ``inat_name``, ``avonet_name`` and ``note``. A species may
        have several candidate rows; the first candidate that exists in
        AVONET is used, and candidates not in AVONET are ignored.

    Returns
    -------
    matched : pandas.DataFrame
        Input rows plus ``avonet_name`` and ``match_method`` (``"crosswalk"`` or ``"exact"``).
    unmatched : pandas.DataFrame
        Input rows with no match. Add rows for these to the crosswalk and re-run.

    Notes
    -----
    Several iNaturalist species can match one AVONET species when AVONET
    still lumps a recent split, so group by ``avonet_name`` in species-level analysis.

    Examples
    --------
    >>> crosswalk = pd.read_csv("data/crosswalk.csv")
    >>> matched, unmatched = clean.harmonize_names(species, avonet, crosswalk)
    >>> len(matched) / len(species)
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
    """Remove observer identifiers before saving or sharing data.

    Parameters
    ----------
    df : pandas.DataFrame
        Observations, possibly with ``user_id`` or ``user_login`` columns.

    Returns
    -------
    pandas.DataFrame
        The same data without those columns.

    Examples
    --------
    >>> public = clean.drop_private_columns(thinned)
    """
    return df.drop(columns=[c for c in ("user_id", "user_login") if c in df.columns])


def shareable_subset(df: pd.DataFrame) -> pd.DataFrame:
    """Keep observations whose license allows redistribution.

    Parameters
    ----------
    df : pandas.DataFrame
        Observations with a ``license_code`` column.

    Returns
    -------
    pandas.DataFrame
        Rows licensed CC0, CC-BY or CC-BY-NC, which may be shared for
        non-commercial use with attribution to iNaturalist and the observers.
        Records with no license (all rights reserved) are excluded; share
        those by ``obs_id`` only.

    Examples
    --------
    >>> public = clean.shareable_subset(clean.drop_private_columns(thinned))
    """
    lic = df["license_code"].fillna("").str.lower()
    return df[lic.isin(OPEN_LICENSES)].reset_index(drop=True)
