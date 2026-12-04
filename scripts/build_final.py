"""Build the final species-level climate and trait table."""

from pathlib import Path

import pandas as pd

from birdclim.acquire import load_avonet
from birdclim.summarize import build_analysis_table


# File locations used by this project.
AVONET_FILE = Path("data/AVONET Supplementary dataset 1.xlsx")
CLIMATE_FILE = Path("data/processed/species_climate.csv")
SPECIES_FILE = Path("data/processed/species_matched.csv")
OUTPUT_FILE = Path("data/processed/species_analysis.csv")


def main():
    climate = pd.read_csv(CLIMATE_FILE)
    species = pd.read_csv(SPECIES_FILE)
    traits = load_avonet(AVONET_FILE)

    analysis = build_analysis_table(climate, species, traits)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    analysis.to_csv(OUTPUT_FILE, index=False)

    print(f"Species rows: {len(analysis):,}")
    print(f"Wrote: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()