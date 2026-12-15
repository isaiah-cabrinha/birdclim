import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st
from pathlib import Path
from birdclim import fit_family_mass_model


# Add a title and introduction.
st.title("Bird Traits and Climate")

st.write(
    "Explore the relationship between breeding-season temperature "
    "and bird body measurements.")

st.write("Each dot represents one bird species.")


# Read the project dataset relative to the repository root. This works when
# Streamlit starts the app from the repository root or another directory.
project_root = Path(__file__).resolve().parents[1]
data_file = project_root / "data" / "processed" / "species_analysis.csv"
birds = pd.read_csv(data_file)

birds["log_mass_g"] = np.log10(birds["mass_g"])

# Fit the project's family-adjusted model on all species, using the birdclim
# package, before any filtering below changes `birds`.
model_result = fit_family_mass_model(birds)
model_slope = model_result.params["tavg_mean_c"]
model_p = model_result.pvalues["tavg_mean_c"]

# Let the user choose a trait.
trait = st.selectbox(
    "Choose a bird trait:",
    ["Body mass", "Log body mass", "Bill length", "Wing length"])


# Connect the selected trait to the correct column in the dataset.
if trait == "Body mass":
    trait_column = "mass_g"
    y_label = "Body mass (g)"
    
elif trait == "Log body mass":
    trait_column = "log_mass_g"
    y_label = "Log10 body mass"

elif trait == "Bill length":
    trait_column = "bill_length_mm"
    y_label = "Bill length (mm)"

else:
    trait_column = "wing_length_mm"
    y_label = "Wing length (mm)"


# Make a list of bird families.
families = sorted(birds["family"].dropna().unique())

# Add an option to show all families.
family_options = ["All families"] + families

family = st.selectbox(
    "Choose a bird family:",
    family_options)


# Filter the data if one family was selected.
if family != "All families":
    birds = birds[birds["family"] == family]


# Remove rows missing the temperature or selected trait.
birds = birds.dropna(subset=["tavg_mean_c", trait_column])


# Show a message if the selection doesn't have usable data.
if birds.empty:
    st.warning("No data are available for this selection.")

else:
    st.write("Number of species shown:", len(birds))

    # Create the interactive scatterplot.
    fig = px.scatter(
        birds,
        x="tavg_mean_c",
        y=trait_column,
        hover_name="common_name",
        hover_data=["scientific_name", "family", "n_climate_observations"],
        labels={
            "tavg_mean_c": "Mean breeding-season temperature (°C)",
            trait_column: y_label})

    st.plotly_chart(fig)


# Explain how to interpret the figure.
st.write(
    "Temperature is based on WorldClim's 1970–2000 climate averages "
    "at sampled June–July observation locations.")

st.write(
    "This plot shows an unadjusted association. Related species may "
    "share traits, and observation locations may not represent each "
    "species' entire breeding range.")

st.subheader("Family-adjusted result")
st.write(
    f"Across all species, after accounting for bird family, body mass changes by "
    f"{model_slope:.4f} log10 grams per °C (p = {model_p:.3f}). Body mass shows no "
    "detectable association with temperature once family is accounted for. "
    "See the technical report for details."
)