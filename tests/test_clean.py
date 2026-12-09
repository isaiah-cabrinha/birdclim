import pandas as pd

from birdclim import acquire, clean


def make_obs(**overrides):
    base = {
        "obs_id": 1, "taxon_id": 10, "scientific_name": "Turdus migratorius",
        "observed_on": pd.Timestamp("2025-06-15"), "latitude": 40.25,
        "longitude": -111.65, "positional_accuracy_m": 50.0, "obscured": False,
        "geoprivacy": None, "license_code": "cc-by", "user_id": 99,
    }
    base.update(overrides)
    return base


def test_parse_observations_splits_location():
    records = [{"id": 5, "taxon": {"id": 10, "name": "Turdus migratorius"},
                "location": "40.25,-111.65", "observed_on": "2025-06-15",
                "positional_accuracy": 30, "user": {"id": 7}, "license_code": "cc0"}]
    df = acquire.parse_observations(records)
    assert df.loc[0, "latitude"] == 40.25
    assert df.loc[0, "longitude"] == -111.65
    assert df.loc[0, "user_id"] == 7


def test_assign_species_groups_subspecies():
    records = [
        {"id": 1, "taxon": {"id": 4956, "name": "Ardea herodias"}, "location": "40,-111"},
        {"id": 2, "taxon": {"id": 99999, "name": "Ardea herodias occidentalis"},
         "location": "25,-81"},
    ]
    df = acquire.assign_species(acquire.parse_observations(records), 4956, "Ardea herodias")
    assert df["taxon_id"].nunique() == 1
    assert df["scientific_name"].unique().tolist() == ["Ardea herodias"]
    assert df["obs_taxon_name"].tolist() == ["Ardea herodias", "Ardea herodias occidentalis"]


def test_filter_quality_drops_bad_locations():
    df = pd.DataFrame([
        make_obs(obs_id=1),
        make_obs(obs_id=2, obscured=True),
        make_obs(obs_id=3, geoprivacy="private"),
        make_obs(obs_id=4, positional_accuracy_m=50_000),
        make_obs(obs_id=5, positional_accuracy_m=None),
        make_obs(obs_id=6, latitude=None),
    ])
    assert set(clean.filter_quality(df)["obs_id"]) == {1, 5}
    assert set(clean.filter_quality(df, keep_missing_accuracy=False)["obs_id"]) == {1}


def test_remove_duplicates_same_observer_day_place():
    df = pd.DataFrame([
        make_obs(obs_id=1),
        make_obs(obs_id=2, latitude=40.2501),   # same spot, same day, same person
        make_obs(obs_id=3, user_id=100),        # different observer: keep
        make_obs(obs_id=1),                     # exact repeat id
    ])
    assert set(clean.remove_duplicates(df)["obs_id"]) == {1, 3}


def test_thin_spatial_one_per_cell_per_species():
    df = pd.DataFrame([
        make_obs(obs_id=1, latitude=40.1, longitude=-111.1),
        make_obs(obs_id=2, latitude=40.2, longitude=-111.2),   # same 0.5 deg cell
        make_obs(obs_id=3, latitude=41.1, longitude=-111.1),   # different cell
        make_obs(obs_id=4, taxon_id=11, latitude=40.1, longitude=-111.1),  # other species
    ])
    out = clean.thin_spatial(df, cell_deg=0.5)
    assert len(out) == 3
    assert out.groupby("taxon_id").size().to_dict() == {10: 2, 11: 1}


def test_normalize_name():
    assert clean.normalize_name("turdus  Migratorius propinquus") == "Turdus migratorius"
    assert clean.normalize_name("Turdus_migratorius") == "Turdus migratorius"
    assert clean.normalize_name("Turdus") is None


def test_harmonize_names_crosswalk_then_exact():
    inat = pd.DataFrame({"taxon_id": [1, 2, 3],
                         "scientific_name": ["Turdus migratorius",
                                             "Corthylio calendula",
                                             "Madeup bird"]})
    avonet = pd.DataFrame({"avonet_name": ["Turdus migratorius", "Regulus calendula"]})
    crosswalk = pd.DataFrame({"inat_name": ["Corthylio calendula", "Corthylio calendula"],
                              "avonet_name": ["Notinavonet calendula", "Regulus calendula"],
                              "note": ["first candidate missing", "genus change"]})
    matched, unmatched = clean.harmonize_names(inat, avonet, crosswalk)
    methods = dict(zip(matched["taxon_id"], matched["match_method"]))
    assert methods == {1: "exact", 2: "crosswalk"}
    assert unmatched["scientific_name"].tolist() == ["Madeup bird"]


def test_privacy_and_licenses():
    df = pd.DataFrame([make_obs(obs_id=1, license_code="cc-by"),
                       make_obs(obs_id=2, license_code="cc-by-nc"),
                       make_obs(obs_id=3, license_code=None)])
    assert "user_id" not in clean.drop_private_columns(df).columns
    assert clean.shareable_subset(df)["obs_id"].tolist() == [1, 2]
