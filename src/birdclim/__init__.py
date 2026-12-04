"""birdclim: build a species-level dataset linking North American bird traits to breeding-season climate."""

from birdclim import acquire, clean, climate
from birdclim.climate import (
    find_monthly_rasters,
    sample_monthly_climate,
    summarize_species_climate,
)

__all__ = [
    "acquire",
    "clean",
    "climate",
    "find_monthly_rasters",
    "sample_monthly_climate",
    "summarize_species_climate",
]

__version__ = "0.1.0"