"""Reusable statistical models for the birdclim project."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def fit_family_mass_model(
    df: pd.DataFrame,
    *,
    temperature_column: str = "tavg_mean_c",
    family_column: str = "family",
    mass_column: str = "mass_g",
    min_species_per_family: int = 2,
    cov_type: str = "HC3",
):
    """Fit a family-adjusted model of bird body mass and temperature.

    The model predicts log10 body mass from a species-level temperature value
    and includes family fixed effects. Families with fewer than
    ``min_species_per_family`` sampled species are excluded because they do not
    provide a within-family comparison.

    Parameters
    ----------
    df
        Species-level table containing body mass, temperature, and family.
    temperature_column
        Name of the temperature column to use as the predictor.
    family_column
        Name of the bird-family column used for fixed effects.
    mass_column
        Name of the positive body-mass column, measured in grams.
    min_species_per_family
        Minimum number of sampled species required in a family. The default of
        two enables a within-family comparison.
    cov_type
        Statsmodels covariance estimator. ``"HC3"`` gives
        heteroskedasticity-robust standard errors.

    Returns
    -------
    statsmodels.regression.linear_model.RegressionResultsWrapper
        Fitted ordinary least-squares result. The cleaned modeling data are
        available as ``result.model.data.frame``.

    Raises
    ------
    ValueError
        If required columns are missing, mass is nonpositive, or filtering
        leaves no usable species.
    """
    required = {temperature_column, family_column, mass_column}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Input is missing required column(s): {sorted(missing)}")
    if min_species_per_family < 2:
        raise ValueError("min_species_per_family must be at least 2")

    model_df = df.dropna(subset=required).copy()
    if (model_df[mass_column] <= 0).any():
        raise ValueError(f"{mass_column!r} must contain only positive values")

    family_counts = model_df[family_column].value_counts()
    model_df = model_df.loc[
        model_df[family_column].map(family_counts) >= min_species_per_family
    ].copy()
    if model_df.empty:
        raise ValueError("No species remain after filtering families")

    model_df["log_mass_g"] = np.log10(model_df[mass_column])
    formula = f"log_mass_g ~ {temperature_column} + C({family_column})"
    return smf.ols(formula, data=model_df).fit(cov_type=cov_type)
