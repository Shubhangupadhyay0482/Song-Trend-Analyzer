"""src/validation.py
Utility functions to verify data quality after ingestion and cleaning.
All checks are *read‑only* – they do not modify the DataFrame.
The module mirrors the expectations described in the project brief and
provides a single entry point ``validate_dataset`` that returns a
dictionary of findings which can be rendered into a markdown report.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Dict, Tuple, Any
import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Simple helpers
# ---------------------------------------------------------------------------

def _count_missing(df: pd.DataFrame) -> Dict[str, int]:
    """Return a dict of missing‑value counts per column."""
    return {col: int(df[col].isna().sum()) for col in df.columns}

def _count_duplicates(df: pd.DataFrame) -> int:
    """Return the number of duplicate rows in *df* (exact duplicates)."""
    return int(df.duplicated().sum())

# ---------------------------------------------------------------------------
# Column‑level validation
# ---------------------------------------------------------------------------

def validate_required_columns(df: pd.DataFrame, required: List[str]) -> List[str]:
    """Return a list of required columns that are missing from *df*."""
    return [col for col in required if col not in df.columns]

def validate_date_columns(df: pd.DataFrame, date_cols: List[str]) -> Dict[str, int]:
    """Check that each column in *date_cols* can be parsed as a date.
    Returns ``{column: invalid_count}``.
    """
    invalid: Dict[str, int] = {}
    for col in date_cols:
        if col not in df.columns:
            continue
        parsed = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True)
        invalid[col] = int(parsed.isna().sum())
    return invalid

def validate_numeric_ranges(df: pd.DataFrame, ranges: Dict[str, Tuple[float, float]]) -> Dict[str, int]:
    """Count how many entries fall outside the supplied *(low, high)* bounds.
    Returns ``{column: out_of_range_count}``.
    """
    out_of_range: Dict[str, int] = {}
    for col, (low, high) in ranges.items():
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce")
        mask = (series < low) | (series > high)
        out_of_range[col] = int(mask.sum())
    return out_of_range

def validate_country_codes(df: pd.DataFrame, column: str = "country_code") -> int:
    """Return the number of entries that are *not* two‑letter ISO codes.
    ``NaN`` values are also counted as invalid.
    """
    if column not in df.columns:
        return 0
    pattern = re.compile(r"^[A-Za-z]{2}$")
    invalid = ~df[column].astype(str).apply(lambda x: bool(pattern.fullmatch(x)))
    return int(invalid.sum())

def validate_genre_column(df: pd.DataFrame, column: str = "genre", allowed: List[str] | None = None) -> int:
    """Check genre entries against a whitelist.
    If *allowed* is ``None``, we only verify that the cell is non‑empty.
    Returns count of invalid rows.
    """
    if column not in df.columns:
        return 0
    if allowed is None:
        # treat empty strings / NaN as invalid
        invalid = df[column].astype(str).str.strip().eq("") | df[column].isna()
    else:
        invalid = ~df[column].astype(str).str.lower().isin([g.lower() for g in allowed])
    return int(invalid.sum())

def validate_track_id(df: pd.DataFrame, column: str = "track_id") -> Tuple[int, int]:
    """Return a tuple ``(missing, duplicates)`` for the identifier column.
    ``missing`` counts NaN values, ``duplicates`` counts repeated IDs.
    """
    if column not in df.columns:
        return (0, 0)
    missing = int(df[column].isna().sum())
    duplicates = int(df[column].duplicated().sum())
    return missing, duplicates

# ---------------------------------------------------------------------------
# Main validation entry point
# ---------------------------------------------------------------------------

def validate_dataset(
    df: pd.DataFrame,
    required_columns: List[str] | None = None,
    date_columns: List[str] | None = None,
    numeric_ranges: Dict[str, Tuple[float, float]] | None = None,
    country_column: str = "country_code",
    genre_column: str = "genre",
    allowed_genres: List[str] | None = None,
    track_id_column: str = "track_id",
) -> Dict[str, Any]:
    """Run a suite of validation checks and return a structured report.

    The function is deliberately flexible – callers can pass only the
    checks they need.  Missing arguments default to ``None`` (skip that
    check).
    """
    report: Dict[str, Any] = {}
    # 1. Required columns
    if required_columns is not None:
        report["missing_required_columns"] = validate_required_columns(df, required_columns)
    # 2. Missing values per column
    report["missing_per_column"] = _count_missing(df)
    # 3. Duplicate rows
    report["duplicate_rows"] = _count_duplicates(df)
    # 4. Date parsing validation
    if date_columns:
        report["invalid_dates"] = validate_date_columns(df, date_columns)
    # 5. Numeric range validation
    if numeric_ranges:
        report["numeric_out_of_range"] = validate_numeric_ranges(df, numeric_ranges)
    # 6. Country code format
    report["invalid_country_codes"] = validate_country_codes(df, country_column)
    # 7. Genre validation
    report["invalid_genres"] = validate_genre_column(df, genre_column, allowed_genres)
    # 8. Track ID integrity
    report["track_id_issues"] = {
        "missing": validate_track_id(df, track_id_column)[0],
        "duplicates": validate_track_id(df, track_id_column)[1],
    }
    return report
"""

