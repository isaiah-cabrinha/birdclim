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


def fetch_species_list(
    place_ids=tuple(PLACE_IDS.values()),
    months=BREEDING_MONTHS,
    min_observations: int = 20,
    cache_dir: str | Path = "data/raw",
    pause: float = 1.0,
) -> pd.DataFrame:
    """List bird species with research-grade observations in the given places and months.

    Returns one row per species: taxon_id, scientific_name, common_name,
    family (when available) and the iNaturalist observation count.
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
    """Keep only the fields the project uses from one raw iNaturalist record.

    Raw records include photos, identification history and the full taxon
    tree, which makes the cache many gigabytes. This keeps it small.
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


def _write_json_atomic(path: Path, obj) -> None:
    """Write JSON to a temp file, then rename it, so a crash never leaves a half-written cache file."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)


def fetch_inat_observations(
    taxon_id: int,
    place_ids=tuple(PLACE_IDS.values()),
    months=BREEDING_MONTHS,
    max_obs: int = 1000,
    cache_dir: str | Path = "data/raw/inat",
    pause: float = 1.0,
) -> list[dict]:
    """Download research-grade observations for one species (cached as JSON).

    Pages with `id_above` instead of page numbers, because iNaturalist caps
    page-number paging at 10,000 results. Stops at `max_obs` per species so
    very common birds don't dominate download time.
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
    """Flatten raw iNaturalist JSON into a tidy table, one row per observation.

    Observer IDs are kept only so `clean.remove_duplicates` can use them;
    `clean.drop_private_columns` removes them before anything is saved publicly.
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
    Ardea herodias occidentalis), which carry their own taxon IDs. The original
    IDs are kept as `obs_taxon_id` / `obs_taxon_name`; `taxon_id` and
    `scientific_name` become the species, so every later step works at species level.
    """
    out = obs.rename(columns={"taxon_id": "obs_taxon_id", "scientific_name": "obs_taxon_name"})
    out["taxon_id"] = taxon_id
    out["scientific_name"] = scientific_name
    return out


def load_avonet(path: str | Path, sheet: str = "AVONET2_eBird") -> pd.DataFrame:
    """Load AVONET traits (eBird taxonomy sheet by default) with tidy column names.

    Download "AVONET Supplementary dataset 1.xlsx" from the AVONET figshare
    page and pass its path here. The eBird sheet is used because its names
    are closest to iNaturalist's taxonomy.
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
