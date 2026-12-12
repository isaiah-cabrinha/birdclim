"""birdclim: build a species-level dataset linking North American bird traits to breeding-season climate."""

from birdclim import acquire, clean, climate, model, summarize
from birdclim.acquire import (
    assign_species,
    fetch_inat_observations,
    fetch_species_list,
    load_avonet,
    parse_observations,
)
from birdclim.clean import (
    drop_private_columns,
    filter_quality,
    harmonize_names,
    remove_duplicates,
    shareable_subset,
    thin_spatial,
)
from birdclim.climate import (
    find_monthly_rasters,
    sample_monthly_climate,
    summarize_species_climate,
)
from birdclim.model import fit_family_mass_model
from birdclim.summarize import build_analysis_table

__all__ = [
    "acquire",
    "clean",
    "climate",
    "summarize",
    "model",
    "fetch_species_list",
    "fetch_inat_observations",
    "parse_observations",
    "assign_species",
    "load_avonet",
    "filter_quality",
    "remove_duplicates",
    "thin_spatial",
    "harmonize_names",
    "drop_private_columns",
    "shareable_subset",
    "find_monthly_rasters",
    "sample_monthly_climate",
    "summarize_species_climate",
    "build_analysis_table",
    "fit_family_mass_model",
]

__version__ = "0.1.0"
