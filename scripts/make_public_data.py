"""Make the shareable version of the cleaned observation data.

iNaturalist observers choose a license for each observation. Records licensed
CC0, CC-BY or CC-BY-NC may be redistributed for non-commercial use with
attribution; records with no license (all rights reserved) and other licenses
may not. This script splits the cleaned observations accordingly.

Run from the repo root, after scripts/build_observations.py:
    uv run python scripts/make_public_data.py

Reads (local only, not committed):
    data/processed/observations_clean.csv    all cleaned observations

Writes (committed):
    data/processed/observations_public.csv   shareable observations
    data/processed/excluded_obs_ids.csv      IDs of the other observations,
                                             viewable at inaturalist.org/observations/<obs_id>
"""

from pathlib import Path

import pandas as pd

from birdclim.clean import drop_private_columns, shareable_subset

PROCESSED = Path("data/processed")
INPUT_FILE = PROCESSED / "observations_clean.csv"
PUBLIC_FILE = PROCESSED / "observations_public.csv"
EXCLUDED_FILE = PROCESSED / "excluded_obs_ids.csv"


def main() -> None:
    observations = drop_private_columns(pd.read_csv(INPUT_FILE))

    public = shareable_subset(observations)
    excluded = observations.loc[~observations["obs_id"].isin(public["obs_id"]),
                                ["obs_id", "taxon_id", "license_code"]]

    public.to_csv(PUBLIC_FILE, index=False)
    excluded.to_csv(EXCLUDED_FILE, index=False)

    print(f"{len(observations):,} cleaned observations of "
          f"{observations['taxon_id'].nunique()} species")
    print(f"  shareable: {len(public):,} ({len(public) / len(observations):.0%}) -> {PUBLIC_FILE}")
    print(f"  excluded:  {len(excluded):,} ({len(excluded) / len(observations):.0%}) -> {EXCLUDED_FILE}")
    print("\nExcluded licenses:")
    print(excluded["license_code"].fillna("none (all rights reserved)").value_counts().to_string())


if __name__ == "__main__":
    main()