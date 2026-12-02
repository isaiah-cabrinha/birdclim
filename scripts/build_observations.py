"""Build the cleaned breeding-season observation table for US and Canadian birds.

Run from the repo root:
    uv run python scripts/build_observations.py --avonet "data/raw/AVONET Supplementary dataset 1.xlsx"

Quick test on a few species first:
    uv run python scripts/build_observations.py --avonet ... --limit 5

Outputs (data/processed/):
    observations_clean.csv   one row per thinned observation, no observer IDs
    species_matched.csv      species that matched AVONET, with match method
    species_unmatched.csv    species to review and add to data/crosswalk.csv
    cleaning_log.csv         rows removed at each cleaning step
"""

import argparse
from pathlib import Path

import pandas as pd

from birdclim import acquire, clean


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--avonet", required=True, help="Path to the AVONET .xlsx file")
    parser.add_argument("--crosswalk", default="data/crosswalk.csv")
    parser.add_argument("--min-obs", type=int, default=20,
                        help="Minimum thinned observations to keep a species")
    parser.add_argument("--max-obs", type=int, default=3000,
                        help="Maximum observations downloaded per species")
    parser.add_argument("--cell-deg", type=float, default=0.5)
    parser.add_argument("--limit", type=int, default=None,
                        help="Only process the first N species (for testing)")
    args = parser.parse_args()

    out_dir = Path("data/processed")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Species list and taxonomy matching (before downloading observations,
    #    so we never pull birds we cannot join to AVONET)
    species = acquire.fetch_species_list(min_observations=args.min_obs)
    avonet = acquire.load_avonet(args.avonet)
    crosswalk = (pd.read_csv(args.crosswalk) if Path(args.crosswalk).exists() else None)
    matched, unmatched = clean.harmonize_names(species, avonet, crosswalk)
    matched.to_csv(out_dir / "species_matched.csv", index=False)
    unmatched.to_csv(out_dir / "species_unmatched.csv", index=False)
    print(f"{len(species)} species found; {len(matched)} matched AVONET "
          f"({len(matched) / len(species):.0%}); {len(unmatched)} unmatched")

    if args.limit:
        matched = matched.head(args.limit)

    # 2. Download and parse observations, one species at a time (cached)
    frames = []
    for i, row in matched.iterrows():
        print(f"[{i + 1}/{len(matched)}] {row['scientific_name']}")
        records = acquire.fetch_inat_observations(row["taxon_id"], max_obs=args.max_obs)
        parsed = acquire.parse_observations(records)
        frames.append(acquire.assign_species(parsed, row["taxon_id"], row["scientific_name"]))
    obs = pd.concat(frames, ignore_index=True)

    # 3. Clean, logging rows removed at each step
    log = []
    steps = [
        ("location quality", lambda d: clean.filter_quality(d)),
        ("duplicates", clean.remove_duplicates),
        (f"spatial thinning ({args.cell_deg} deg)",
         lambda d: clean.thin_spatial(d, cell_deg=args.cell_deg)),
    ]
    for name, func in steps:
        before = obs
        obs = func(obs)
        clean.report_step(log, name, before, obs)

    # 4. Drop species with too few thinned observations
    counts = obs["taxon_id"].value_counts()
    keep = counts[counts >= args.min_obs].index
    before = obs
    obs = obs[obs["taxon_id"].isin(keep)]
    clean.report_step(log, f"species with < {args.min_obs} observations", before, obs)

    # 5. Attach AVONET name, remove private columns, save
    obs = obs.merge(matched[["taxon_id", "avonet_name"]], on="taxon_id", how="left")
    obs = clean.drop_private_columns(obs)
    obs.to_csv(out_dir / "observations_clean.csv", index=False)
    pd.DataFrame(log).to_csv(out_dir / "cleaning_log.csv", index=False)

    print(pd.DataFrame(log).to_string(index=False))
    print(f"\nFinal: {len(obs):,} observations of {obs['taxon_id'].nunique()} species")


if __name__ == "__main__":
    main()
