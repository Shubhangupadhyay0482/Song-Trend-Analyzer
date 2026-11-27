"""src/data_cleaner.py
Utility functions for cleaning raw music‑chart and metadata tables.
All functions are pure – they never modify the original DataFrame but return a cleaned copy together with a small summary of what was changed. This guarantees that the raw files in ``data/raw`` remain untouched.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _copy(df: pd.DataFrame) -> pd.DataFrame:
    """Return a deep copy of *df*.
    Using a private helper keeps the public API tidy and makes it clear that the original object is never altered.
    """
    return df.copy(deep=True)

# ---------------------------------------------------------------------------
# 1. Duplicate handling
# ---------------------------------------------------------------------------

def remove_duplicates(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Remove exact duplicate rows.
    Returns a cleaned DataFrame and the number of rows removed.
    """
    dup_mask = df.duplicated()
    dup_count = int(dup_mask.sum())
    cleaned = df[~dup_mask].reset_index(drop=True)
    return _copy(cleaned), dup_count

# ---------------------------------------------------------------------------
# 2. Missing‑value handling
# ---------------------------------------------------------------------------

def handle_missing(
    df: pd.DataFrame,
    numeric_strategy: str = "median",
    categorical_strategy: str = "mode",
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Fill missing values.
    Numeric columns: ``median`` (default) or ``mean``.
    Categorical columns: most frequent value (``mode``).
    Returns the cleaned DataFrame and a dict ``{column: filled_count}``.
    """
    cleaned = _copy(df)
    filled: Dict[str, int] = {}
    # Numeric columns
    num_cols = cleaned.select_dtypes(include=[np.number]).columns
    for col in num_cols:
        missing = cleaned[col].isna()
        if missing.any():
            fill_val = cleaned[col].median() if numeric_strategy == "median" else cleaned[col].mean()
            cleaned.loc[missing, col] = fill_val
            filled[col] = int(missing.sum())
    # Categorical / object columns
    cat_cols = cleaned.select_dtypes(include=[object]).columns
    for col in cat_cols:
        missing = cleaned[col].isna()
        if missing.any():
            mode_series = cleaned[col].mode()
            fill_val = mode_series.iloc[0] if not mode_series.empty else "unknown"
            cleaned.loc[missing, col] = fill_val
            filled[col] = int(missing.sum())
    return cleaned, filled

# ---------------------------------------------------------------------------
# 3. Text standardisation (artist / track names)
# ---------------------------------------------------------------------------

def _standardise_string(s: Any) -> Any:
    """Strip whitespace and apply title‑case.
    ``NaN`` values are returned unchanged.
    """
    if pd.isna(s):
        return s
    return " ".join(part.capitalize() for part in str(s).strip().split())


def standardise_text(df: pd.DataFrame, columns: List[str]) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Standardise free‑text columns such as ``artist_name`` and ``track_name``.
    Returns the cleaned DataFrame and a dict ``{column: modified_rows}``.
    """
    cleaned = _copy(df)
    changed: Dict[str, int] = {}
    for col in columns:
        if col not in cleaned.columns:
            continue
        original = cleaned[col].astype(str)
        cleaned[col] = cleaned[col].apply(_standardise_string)
        modified = (original != cleaned[col]) & ~original.isna()
        changed[col] = int(modified.sum())
    return cleaned, changed

# ---------------------------------------------------------------------------
# 4. Date parsing and year extraction
# ---------------------------------------------------------------------------

def parse_date_column(df: pd.DataFrame, column: str, new_column: str | None = None) -> Tuple[pd.DataFrame, int]:
    """Parse a date column using ``pd.to_datetime``.
    Returns a DataFrame with a datetime column (or *new_column*) and the count of entries that could not be parsed.
    """
    cleaned = _copy(df)
    target = new_column or column
    cleaned[target] = pd.to_datetime(cleaned[column],errors="coerce",format="mixed" )
    invalid = int(cleaned[target].isna().sum())
    return cleaned, invalid


def extract_release_year(df: pd.DataFrame, date_column: str, new_column: str = "release_year") -> Tuple[pd.DataFrame, int]:
    """Create a ``release_year`` integer column from a datetime column.
    Returns the cleaned DataFrame and the number of successfully extracted years.
    """
    cleaned = _copy(df)
    if date_column not in cleaned.columns:
        return cleaned, 0
    years = pd.to_datetime(cleaned[date_column], errors="coerce").dt.year
    cleaned[new_column] = years
    extracted = int(years.notna().sum())
    return cleaned, extracted

# ---------------------------------------------------------------------------
# 5. Numeric type conversion
# ---------------------------------------------------------------------------

def convert_numeric(df: pd.DataFrame, columns: List[str]) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Force listed columns to numeric (float64). Non‑convertible entries become ``NaN``.
    Returns the cleaned DataFrame and a dict ``{col: newly_introduced_nans}``.
    """
    cleaned = _copy(df)
    errors: Dict[str, int] = {}
    for col in columns:
        if col not in cleaned.columns:
            continue
        converted = pd.to_numeric(cleaned[col], errors="coerce")
        err = int(converted.isna().sum() - cleaned[col].isna().sum())
        cleaned[col] = converted
        errors[col] = err
    return cleaned, errors

# ---------------------------------------------------------------------------
# 6. Numeric range validation (clipping)
# ---------------------------------------------------------------------------

def validate_numeric_ranges(df: pd.DataFrame, ranges: Dict[str, Tuple[float, float]]) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Clip numeric columns to supplied ``(min, max)`` intervals.
    Returns the cleaned DataFrame and a dict ``{col: clipped_count}``.
    """
    cleaned = _copy(df)
    clipped: Dict[str, int] = {}
    for col, (low, high) in ranges.items():
        if col not in cleaned.columns:
            continue
        mask_low = cleaned[col] < low
        mask_high = cleaned[col] > high
        total = int((mask_low | mask_high).sum())
        cleaned.loc[mask_low, col] = low
        cleaned.loc[mask_high, col] = high
        clipped[col] = total
    return cleaned, clipped

# ---------------------------------------------------------------------------
# 7. Outlier detection (IQR & Z‑score)
# ---------------------------------------------------------------------------

def detect_iqr_outliers(df: pd.DataFrame, columns: List[str]) -> Tuple[pd.DataFrame, Dict[str, List[int]]]:
    """Mark outliers using the IQR method.
    Outlier values are replaced with ``NaN``; returns a dict of row indices per column.
    """
    cleaned = _copy(df)
    outlier_idx: Dict[str, List[int]] = {}
    for col in columns:
        if col not in cleaned.columns:
            continue
        series = cleaned[col].dropna()
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (cleaned[col] < lower) | (cleaned[col] > upper)
        outlier_idx[col] = cleaned[mask].index.tolist()
        cleaned.loc[mask, col] = np.nan
    return cleaned, outlier_idx


def detect_zscore_outliers(
    df: pd.DataFrame,
    columns: List[str],
    threshold: float = 3.0
) -> Tuple[pd.DataFrame, Dict[str, List[int]]]:
    """
    Detect outliers using the robust modified Z-score method.
    Outlier values are replaced with NaN.
    """
    cleaned = _copy(df)
    outlier_idx: Dict[str, List[int]] = {}

    for col in columns:
        if col not in cleaned.columns:
            continue

        series = pd.to_numeric(cleaned[col], errors="coerce")
        valid = series.dropna()

        if len(valid) < 3:
            outlier_idx[col] = []
            continue

        median = valid.median()
        mad = (valid - median).abs().median()

        if mad == 0 or pd.isna(mad):
            outlier_idx[col] = []
            continue

        modified_z = 0.6745 * (series - median) / mad
        mask = modified_z.abs() > threshold

        outlier_idx[col] = cleaned.index[mask.fillna(False)].tolist()
        cleaned.loc[mask.fillna(False), col] = np.nan

    return cleaned, outlier_idx

# ---------------------------------------------------------------------------
# 8. Country‑code standardisation
# ---------------------------------------------------------------------------

def standardise_country_codes(df: pd.DataFrame, column: str = "country_code") -> Tuple[pd.DataFrame, List[int]]:
    """Force country codes to two‑letter ISO‑3166‑1 alpha‑2.
    Invalid codes become ``NaN``; returns cleaned DataFrame and list of corrected row indices.
    """
    cleaned = _copy(df)
    if column not in cleaned.columns:
        return cleaned, []
    mask_invalid = ~cleaned[column].astype(str).str.fullmatch(r"[A-Za-z]{2}")
    idx = cleaned[mask_invalid].index.tolist()
    cleaned.loc[mask_invalid, column] = np.nan
    return cleaned, idx

# ---------------------------------------------------------------------------
# 9. Genre cleaning
# ---------------------------------------------------------------------------

def clean_genre_column(df: pd.DataFrame, column: str = "genre") -> Tuple[pd.DataFrame, int]:
    """Standardise genre values while preserving missing values."""
    cleaned = _copy(df)

    if column not in cleaned.columns:
        return cleaned, 0

    original = cleaned[column].copy()

    cleaned[column] = (
        cleaned[column]
        .astype("string")
        .str.strip()
        .str.lower()
        .str.replace(r"[\\/|]", ",", regex=True)
    )

    modified = int(
        (original.notna() & (original.astype("string") != cleaned[column])).sum()
    )

    return cleaned, modified

# ---------------------------------------------------------------------------
# Public pipeline helper
# ---------------------------------------------------------------------------

def clean_dataset(df: pd.DataFrame, config: Dict[str, Any] | None = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run the full cleaning pipeline.
    ``config`` can enable/disable steps; defaults to the full sequence.
    Returns the cleaned DataFrame and a summary dictionary.
    """
    if config is None:
        config = {}
    summary: Dict[str, Any] = {}
    # 1. Duplicates
    df, dup = remove_duplicates(df)
    summary["duplicates_removed"] = dup
    # 2. Missing values
    df, filled = handle_missing(df)
    summary["missing_filled"] = filled
    # 3. Text standardisation
    text_cols = [c for c in ["artist_name", "track_name", "artist", "track"] if c in df.columns]
    df, txt_changed = standardise_text(df, text_cols)
    summary["text_standardised"] = txt_changed
    # 4. Date parsing
    date_cols = [c for c in ["date", "chart_date", "release_date"] if c in df.columns]
    for col in date_cols:
        df, invalid = parse_date_column(df, col)
        summary[f"{col}_invalid"] = invalid
    # 5. Release year extraction
    if "release_date" in df.columns:
        df, yr_extracted = extract_release_year(df, "release_date")
        summary["release_year_extracted"] = yr_extracted
    # 6. Numeric conversion
    numeric_candidates = [
        "position", "streams", "peak_position", "weeks_on_chart", "popularity",
        "danceability", "energy", "loudness", "speechiness", "acousticness",
        "instrumentalness", "liveness", "valence", "tempo", "duration_ms",
    ]
    nums = [c for c in numeric_candidates if c in df.columns]
    df, conv_err = convert_numeric(df, nums)
    summary["numeric_conversion_errors"] = conv_err
    # 7. Country code cleaning
    df, cc_fixed = standardise_country_codes(df)
    summary["country_code_fixed"] = len(cc_fixed)
    # 8. Genre cleaning
    df, genre_fixed = clean_genre_column(df)
    summary["genre_cleaned"] = genre_fixed
    return df, summary
