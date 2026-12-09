"""Data acquisition: iNaturalist observations and AVONET traits.

Every network response is cached to disk, so re-running the pipeline
does not re-download anything, and every pull is logged with its access date.
"""

from __future__ import annotations

import csv
import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

INAT_API = "https://api.inaturalist.org/v1"

# iNaturalist place IDs
PLACE_IDS = {"United States": 1, "Canada": 6712}

# June and July = breeding season for most North American birds
BREEDING_MONTHS = (6, 7)

HEADERS = {"User-Agent": "birdclim (BYU STAT 386 class project)"}


def _log_access(log_path: Path, source: str, detail: str, n_records: int) -> None:
    """Append one row to the access log (source, detail, record count, date)."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not log_path.exists()
    with open(log_path, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["access_date", "source", "detail", "n_records"])
        writer.writerow([date.today().isoformat(), source, detail, n_records])


def _get_json(url: str, params: dict, pause: float = 1.0, retries: int = 3) -> dict:
    """GET a JSON response politely: pause between calls, back off on errors."""
    for attempt in range(retries):
        time.sleep(pause)
        resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503):
            time.sleep(10 * (attempt + 1))  # rate limited or server hiccup
            continue
        resp.raise_for_status()
    raise RuntimeError(f"Failed after {retries} tries: {url} {params}")


def _write_json_atomic(path: Path, obj) -> None:
    """Write JSON to a temp file, then rename it, so a crash never leaves a half-written cache file."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)


def fetch_species_list(
    place_ids=tuple(PLACE_IDS.values()),
    months=BREEDING_MONTHS,
    min_observations: int = 20,
    cache_dir: str | Path = "data/raw",
    pause: float = 1.0,
) -> pd.DataFrame:
    """List bird species with research-grade iNaturalist observations in a region and season.

    Queries iNaturalist's species-counts endpoint once and caches the response,
    so later calls read from disk.

    Parameters
    ----------
    place_ids : tuple of int, default (1, 6712)
        iNaturalist place IDs to search. The default is the United States
        and Canada.
    months : tuple of int, default (6, 7)
        Months to include (1 = January). The default, June and July,
        approximates the breeding season for most North American birds.
    min_observations : int, default 20
        Drop species with fewer research-grade observations than this.
    cache_dir : str or Path, default "data/raw"
        Folder for the cached response (``inat_species_list.json``) and the
        access log.
    pause : float, default 1.0
        Seconds to wait before each API request, to stay within iNaturalist's
        rate limits.

    Returns
    -------
    pandas.DataFrame
        One row per species, sorted by observation count (largest first), with
        columns ``taxon_id``, ``scientific_name``, ``common_name`` and
        ``inat_count``.

    Notes
    -----
    The cache is not keyed by the arguments: delete ``inat_species_list.json``
    after changing ``place_ids`` or ``months``.

    Examples
    --------
    >>> from birdclim import acquire
    >>> species = acquire.fetch_species_list()
    >>> species.head()
    """
    cache_dir = Path(cache_dir)
    cache_file = cache_dir / "inat_species_list.json"

    if cache_file.exists():
        results = json.loads(cache_file.read_text())
    else:
        results, page = [], 1
        params = {
            "iconic_taxa": "Aves",
            "quality_grade": "research",
            "place_id": ",".join(str(p) for p in place_ids),
            "month": ",".join(str(m) for m in months),
            "rank": "species",
            "per_page": 500,
        }
        while True:
            data = _get_json(f"{INAT_API}/observations/species_counts",
                             {**params, "page": page}, pause=pause)
            results.extend(data["results"])
            if page * data["per_page"] >= data["total_results"]:
                break
            page += 1
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(results))
        _log_access(cache_dir / "access_log.csv", "iNaturalist species_counts",
                    f"places={params['place_id']} months={params['month']}", len(results))

    rows = [
        {
            "taxon_id": r["taxon"]["id"],
            "scientific_name": r["taxon"]["name"],
            "common_name": r["taxon"].get("preferred_common_name"),
            "inat_count": r["count"],
        }
        for r in results
    ]
    species = pd.DataFrame(rows)
    return (species[species["inat_count"] >= min_observations]
            .sort_values("inat_count", ascending=False)
            .reset_index(drop=True))


def slim_record(r: dict) -> dict:
    """Keep only the fields this project uses from one raw iNaturalist record.

    Raw API records include photos, identification history and the full taxon
    tree, which made the cache many gigabytes. This trims each record before
    it is cached.

    Parameters
    ----------
    r : dict
        One observation as returned by the iNaturalist ``/observations`` endpoint.

    Returns
    -------
    dict
        The record with only ``id``, ``taxon`` (id, name, common name),
        ``location``, ``observed_on``, ``positional_accuracy``, ``obscured``,
        ``geoprivacy``, ``taxon_geoprivacy``, ``license_code`` and ``user`` (id only).
    """
    taxon = r.get("taxon") or {}
    return {
        "id": r.get("id"),
        "taxon": {"id": taxon.get("id"), "name": taxon.get("name"),
                  "preferred_common_name": taxon.get("preferred_common_name")},
        "location": r.get("location"),
        "observed_on": r.get("observed_on"),
        "positional_accuracy": r.get("positional_accuracy"),
        "obscured": r.get("obscured", False),
        "geoprivacy": r.get("geoprivacy"),
        "taxon_geoprivacy": r.get("taxon_geoprivacy"),
        "license_code": r.get("license_code"),
        "user": {"id": (r.get("user") or {}).get("id")},
    }


def fetch_inat_observations(
    taxon_id: int,
    place_ids=tuple(PLACE_IDS.values()),
    months=BREEDING_MONTHS,
    max_obs: int = 3000,
    cache_dir: str | Path = "data/raw/inat",
    pause: float = 1.0,
) -> list[dict]:
    """Download research-grade observations of one species from iNaturalist.

    Results are trimmed with `slim_record` and cached as
    ``<cache_dir>/<taxon_id>.json``; if that file exists, it is read instead
    of calling the API.

    Parameters
    ----------
    taxon_id : int
        iNaturalist taxon ID of the species (see `fetch_species_list`).
    place_ids : tuple of int, default (1, 6712)
        iNaturalist place IDs to search (United States and Canada).
    months : tuple of int, default (6, 7)
        Months to include (breeding season by default).
    max_obs : int, default 3000
        Maximum observations to download. Records are returned oldest first
        (by iNaturalist ID), so a low cap over-represents early years.
    cache_dir : str or Path, default "data/raw/inat"
        Folder for cached JSON files. The access log is written to its parent folder.
    pause : float, default 1.0
        Seconds to wait before each request (each request returns up to 200 records).

    Returns
    -------
    list of dict
        Trimmed observation records. Pass them to `parse_observations`.

    Notes
    -----
    Pages with ``id_above`` rather than page numbers, because iNaturalist caps
    page-number paging at 10,000 results. The cache is not keyed by
    ``max_obs`` or ``months``: delete a species' file to re-download it with
    new settings.

    Examples
    --------
    >>> from birdclim import acquire
    >>> records = acquire.fetch_inat_observations(12345, max_obs=200)
    >>> len(records)
    """
    cache_dir = Path(cache_dir)
    cache_file = cache_dir / f"{taxon_id}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())

    params = {
        "taxon_id": taxon_id,
        "quality_grade": "research",
        "place_id": ",".join(str(p) for p in place_ids),
        "month": ",".join(str(m) for m in months),
        "order_by": "id",
        "order": "asc",
        "per_page": 200,
    }
    records, last_id = [], 0
    while len(records) < max_obs:
        data = _get_json(f"{INAT_API}/observations",
                         {**params, "id_above": last_id}, pause=pause)
        batch = data["results"]
        if not batch:
            break
        records.extend(slim_record(r) for r in batch)
        last_id = batch[-1]["id"]
    records = records[:max_obs]

    cache_dir.mkdir(parents=True, exist_ok=True)
    _write_json_atomic(cache_file, records)
    _log_access(cache_dir.parent / "access_log.csv", "iNaturalist observations",
                f"taxon_id={taxon_id}", len(records))
    return records


def parse_observations(records: list[dict]) -> pd.DataFrame:
    """Flatten iNaturalist observation records into a table, one row per observation.

    Parameters
    ----------
    records : list of dict
        Records from `fetch_inat_observations` (or raw API records).

    Returns
    -------
    pandas.DataFrame
        Columns ``obs_id``, ``taxon_id``, ``scientific_name``, ``common_name``,
        ``observed_on`` (datetime; invalid dates become NaT), ``latitude``,
        ``longitude``, ``positional_accuracy_m``, ``obscured``, ``geoprivacy``,
        ``taxon_geoprivacy``, ``license_code`` and ``user_id``.

    Notes
    -----
    ``user_id`` is kept only so `clean.remove_duplicates` can find repeat
    records; remove it with `clean.drop_private_columns` before saving or sharing.

    Examples
    --------
    >>> obs = acquire.parse_observations(records)
    >>> obs[["obs_id", "latitude", "longitude"]].head()
    """
    rows = []
    for r in records:
        taxon = r.get("taxon") or {}
        lat = lon = None
        if r.get("location"):
            lat, lon = (float(x) for x in r["location"].split(","))
        rows.append({
            "obs_id": r.get("id"),
            "taxon_id": taxon.get("id"),
            "scientific_name": taxon.get("name"),
            "common_name": taxon.get("preferred_common_name"),
            "observed_on": r.get("observed_on"),
            "latitude": lat,
            "longitude": lon,
            "positional_accuracy_m": r.get("positional_accuracy"),
            "obscured": r.get("obscured", False),
            "geoprivacy": r.get("geoprivacy"),
            "taxon_geoprivacy": r.get("taxon_geoprivacy"),
            "license_code": r.get("license_code"),
            "user_id": (r.get("user") or {}).get("id"),
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["observed_on"] = pd.to_datetime(df["observed_on"], errors="coerce")
    return df


def assign_species(obs: pd.DataFrame, taxon_id: int, scientific_name: str) -> pd.DataFrame:
    """Group observations under the species that was queried.

    A species query also returns records identified to subspecies (for example
    *Ardea herodias occidentalis*), which carry their own taxon IDs. Without
    this step, a subspecies would be treated as a separate species.

    Parameters
    ----------
    obs : pandas.DataFrame
        Output of `parse_observations` for one species query.
    taxon_id : int
        Species-level taxon ID that was queried.
    scientific_name : str
        Species-level scientific name that was queried.

    Returns
    -------
    pandas.DataFrame
        The same rows. The original identification is kept as ``obs_taxon_id``
        and ``obs_taxon_name``; ``taxon_id`` and ``scientific_name`` are set
        to the species.

    Examples
    --------
    >>> obs = acquire.assign_species(obs, 4956, "Ardea herodias")
    >>> obs["scientific_name"].unique()
    """
    out = obs.rename(columns={"taxon_id": "obs_taxon_id", "scientific_name": "obs_taxon_name"})
    out["taxon_id"] = taxon_id
    out["scientific_name"] = scientific_name
    return out


def load_avonet(path: str | Path, sheet: str = "AVONET2_eBird") -> pd.DataFrame:
    """Load AVONET species-average traits with tidy column names.

    Download "AVONET Supplementary dataset 1.xlsx" from the AVONET figshare
    page (Tobias et al. 2022) and pass its path here.

    Parameters
    ----------
    path : str or Path
        Path to the AVONET Excel file.
    sheet : str, default "AVONET2_eBird"
        Sheet to read. The eBird-taxonomy sheet is the default because its
        names are closest to iNaturalist's.

    Returns
    -------
    pandas.DataFrame
        One row per species with ``avonet_name``, ``family``, ``mass_g``
        (grams), ``bill_length_mm``, ``wing_length_mm``, ``tarsus_length_mm``
        (millimeters), ``migration`` (1 = sedentary, 2 = partial migrant,
        3 = migratory), ``habitat`` and ``trophic_niche``. Columns missing from
        the sheet are skipped.

    Examples
    --------
    >>> avonet = acquire.load_avonet("data/raw/AVONET Supplementary dataset 1.xlsx")
    >>> avonet[["avonet_name", "mass_g"]].head()
    """
    raw = pd.read_excel(path, sheet_name=sheet)
    species_col = next(c for c in raw.columns if c.lower().startswith("species"))
    family_col = next((c for c in raw.columns if c.lower().startswith("family")), None)

    rename = {
        species_col: "avonet_name",
        "Mass": "mass_g",
        "Beak.Length_Culmen": "bill_length_mm",
        "Wing.Length": "wing_length_mm",
        "Tarsus.Length": "tarsus_length_mm",
        "Migration": "migration",
        "Habitat": "habitat",
        "Trophic.Niche": "trophic_niche",
    }
    if family_col:
        rename[family_col] = "family"
    keep = [c for c in rename if c in raw.columns]
    return raw[keep].rename(columns=rename)
