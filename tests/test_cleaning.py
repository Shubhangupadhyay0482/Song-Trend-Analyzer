"""tests/test_cleaning.py
Simple unit tests for the data_cleaner module.
All tests use tiny synthetic DataFrames – they do **not** rely on the real
datasets and are therefore safe to run even when the Kaggle download has not
happened.
"""

import pandas as pd
import numpy as np


from src.data_cleaner import (
    remove_duplicates,
    handle_missing,
    standardise_text,
    parse_date_column,
    extract_release_year,
    convert_numeric,
    standardise_country_codes,
    clean_genre_column,
    detect_iqr_outliers,
    detect_zscore_outliers,
)


def test_remove_duplicates():
    df = pd.DataFrame({"a": [1, 2, 2, 3], "b": ["x", "y", "y", "z"]})
    cleaned, dup = remove_duplicates(df)
    assert dup == 1  # one exact duplicate row
    assert cleaned.shape[0] == 3
    assert not cleaned.duplicated().any()


def test_handle_missing_numeric_and_categorical():
    df = pd.DataFrame({
        "num": [1, np.nan, 3, np.nan],
        "cat": ["a", None, "b", None],
    })
    cleaned, filled = handle_missing(df, numeric_strategy="median", categorical_strategy="mode")
    # median of [1,3] is 2
    assert cleaned["num"].iloc[1] == 2
    assert cleaned["num"].iloc[3] == 2
    # mode of cat column is 'a' and 'b' tie – pandas picks first alphabetically 'a'
    assert cleaned["cat"].iloc[1] == "a"
    assert cleaned["cat"].iloc[3] == "a"
    assert filled == {"num": 2, "cat": 2}


def test_standardise_text():
    df = pd.DataFrame({"artist_name": ["  the beatles", "queen ", None]})
    cleaned, changed = standardise_text(df, ["artist_name"])
    assert cleaned["artist_name"].iloc[0] == "The Beatles"
    assert cleaned["artist_name"].iloc[1] == "Queen"
    # None stays None
    assert pd.isna(cleaned["artist_name"].iloc[2])
    assert changed["artist_name"] == 2


def test_parse_date_and_extract_year():
    df = pd.DataFrame({"date": ["2020-01-01", "02/15/2021", "invalid"]})
    parsed, invalid = parse_date_column(df, "date")
    assert invalid == 1
    assert pd.api.types.is_datetime64_any_dtype(parsed["date"])
    # Extract year
    extracted, count = extract_release_year(parsed, "date")
    assert count == 2  # two valid years extracted
    assert extracted["release_year"].iloc[0] == 2020
    assert extracted["release_year"].iloc[1] == 2021
    assert pd.isna(extracted["release_year"].iloc[2])


def test_convert_numeric_and_range_validation():
    df = pd.DataFrame({"position": ["1", "2", "bad", "4"]})
    converted, errors = convert_numeric(df, ["position"])
    assert errors["position"] == 1  # 'bad' becomes NaN
    assert pd.isna(converted["position"].iloc[2])
    assert converted["position"].dtype == "float64"


def test_standardise_country_codes():
    df = pd.DataFrame({"country_code": ["us", "IN", "UK", "Invalid", None]})
    cleaned, idx = standardise_country_codes(df)
    # valid codes keep original case, invalid become NaN
    assert cleaned["country_code"].iloc[0] == "us"
    assert cleaned["country_code"].iloc[1] == "IN"
    assert cleaned["country_code"].iloc[2] == "UK"
    # indices for invalid entries
    assert idx == [3, 4]
    assert pd.isna(cleaned["country_code"].iloc[3])
    assert pd.isna(cleaned["country_code"].iloc[4])


def test_clean_genre_column():
    df = pd.DataFrame({"genre": ["Pop/Rock", "Hip-Hop | Rap", "  Jazz ", None]})
    cleaned, modified = clean_genre_column(df)
    assert cleaned["genre"].iloc[0] == "pop,rock"
    assert cleaned["genre"].iloc[1] == "hip-hop , rap"
    assert cleaned["genre"].iloc[2] == "jazz"
    # None becomes string 'nan' after astype; still counted as modified
    assert modified == 3


def test_outlier_detection_iqr_and_zscore():
    data = [10, 12, 11, 13, 1000]
    df = pd.DataFrame({"numeric": data})
    iqr_cleaned, iqr_outliers = detect_iqr_outliers(df, ["numeric"])
    assert iqr_outliers["numeric"] == [4]
    assert pd.isna(iqr_cleaned["numeric"].iloc[4])
    z_cleaned, z_outliers = detect_zscore_outliers(df, ["numeric"], threshold=3)
    assert z_outliers["numeric"] == [4]
    assert pd.isna(z_cleaned["numeric"].iloc[4])
