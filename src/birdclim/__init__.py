"""birdclim: build a species-level dataset linking North American bird traits to breeding-season climate."""

from birdclim import acquire, clean, climate, summarize
from birdclim.climate import (
    find_monthly_rasters,
    sample_monthly_climate,
    summarize_species_climate)
from birdclim.summarize import build_analysis_table

__all__ = [
    "acquire",
    "clean",
    "climate",
    "summarize",
    "find_monthly_rasters",
    "sample_monthly_climate",
    "summarize_species_climate",
    "build_analysis_table"
]

__version__ = "0.1.0"
