"""Functions for building the final species-level analysis table."""

import pandas as pd

from birdclim.clean import normalize_name


def build_analysis_table(
    climate: pd.DataFrame,
    species: pd.DataFrame,
    traits: pd.DataFrame,
) -> pd.DataFrame:
    """Join climate summaries, species metadata, and AVONET traits.

    The returned table has one row per species and includes climate, common
    names, taxonomy-match information, and AVONET measurements.
    """
    metadata = species[["taxon_id", "common_name", "match_method"]]

    traits = traits.copy()
    traits["avonet_name"] = traits["avonet_name"].map(normalize_name)

    analysis = climate.merge(metadata, on="taxon_id", how="left")
    analysis = analysis.merge(traits, on="avonet_name", how="left")

    return analysis
