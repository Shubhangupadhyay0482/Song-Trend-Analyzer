#!/usr/bin/env python3
"""scripts/clean_synthetic_data.py

Cleaning pipeline for the synthetic music‑trend data.
The script reads the raw CSV files under ``data/raw/synthetic/`` and writes a
cleaned version to ``data/processed/synthetic/``.
All steps are deterministic, idempotent and logged to ``reports/cleaning_log.md``.
A machine‑readable JSON summary is written to ``reports/cleaning_summary.json``.
"""

import json
import shutil
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd
import numpy as np

# Local utilities from the package
import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src import data_cleaner as dc

RAW_ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "synthetic"
PROC_ROOT = Path(__file__).resolve().parents[1] / "data" / "processed" / "synthetic"
REPORTS_ROOT = Path(__file__).resolve().parents[1] / "reports"

# ---------------------------------------------------------------------------
# Helper: backup existing processed files
# ---------------------------------------------------------------------------

def backup_processed() -> None:
    backup_dir = PROC_ROOT.parent / f"processed_backup_{pd.Timestamp.now().strftime('%Y%m%d%H%M%S')}"
    if PROC_ROOT.exists():
        shutil.copytree(PROC_ROOT, backup_dir, dirs_exist_ok=True)
        _log(f"Backup of processed data created at {backup_dir}")

# ---------------------------------------------------------------------------
# Logging utilities
# ---------------------------------------------------------------------------
LOG_LINES: List[str] = []

def _log(msg: str) -> None:
    LOG_LINES.append(msg)
    print(msg)

def _write_log() -> None:
    REPORTS_ROOT.mkdir(parents=True, exist_ok=True)
    log_path = REPORTS_ROOT / "cleaning_log.md"
    log_path.write_text("# Cleaning Log\n\n" + "\n".join(LOG_LINES), encoding="utf-8")

def _write_summary(summary: Dict[str, Any]) -> None:
    REPORTS_ROOT.mkdir(parents=True, exist_ok=True)
    summary_path = REPORTS_ROOT / "cleaning_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

# ---------------------------------------------------------------------------
# 1. Artists
# ---------------------------------------------------------------------------

def clean_artists() -> Dict[str, Any]:
    path = RAW_ROOT / "artists.csv"
    df = pd.read_csv(path)
    original_rows = len(df)
    # Remove duplicate artist_id rows (keep first)
    df = df.drop_duplicates(subset=["artist_id"], keep="first")
    dup_removed = original_rows - len(df)
    # Fill missing values (string columns -> "unknown")
    df, filled = dc.handle_missing(df, numeric_strategy="median", categorical_strategy="mode")
    # Standardise text columns if present
    df, txt_changed = dc.standardise_text(df, [c for c in ["artist_name", "artist"] if c in df.columns])
    # Write out
    out_path = PROC_ROOT / "artists.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    summary = {
        "dataset": "artists",
        "rows_original": original_rows,
        "rows_clean": len(df),
        "duplicates_removed": dup_removed,
        "missing_filled": filled,
        "text_standardised": txt_changed,
    }
    _log(f"Artists cleaned: {summary}")
    return summary

# ---------------------------------------------------------------------------
# 2. Tracks
# ---------------------------------------------------------------------------

def clean_tracks() -> Dict[str, Any]:
    path = RAW_ROOT / "tracks.csv"
    df = pd.read_csv(path)
    original_rows = len(df)
    # Drop duplicate track_id (keep first)
    df = df.drop_duplicates(subset=["track_id"], keep="first")
    dup_removed = original_rows - len(df)
    # Parse release_date (may be string) and create release_year
    if "release_date" in df.columns:
        df, invalid_dates = dc.parse_date_column(df, "release_date", new_column="release_date_parsed")
        df["release_year"] = df["release_date_parsed"].dt.year
    else:
        invalid_dates = 0
    # Standardise text columns
    df, txt_changed = dc.standardise_text(df, [c for c in ["track_name", "artist_name"] if c in df.columns])
    # Numeric conversion for popularity_score if present
    numeric_cols = [c for c in ["popularity_score"] if c in df.columns]
    df, conv_err = dc.convert_numeric(df, numeric_cols)
    # --- Impute missing duration_ms using genre median, fallback to overall median ---
    imputed_duration = 0
    if "duration_ms" in df.columns:
        # overall median (excluding NaN)
        overall_median = df["duration_ms"].median()
        # genre specific medians
        if "genre" in df.columns:
            genre_medians = df.groupby("genre")["duration_ms"].median()
        else:
            genre_medians = pd.Series(dtype=float)
        def fill_duration(row):
            if pd.notna(row["duration_ms"]):
                return row["duration_ms"]
            if "genre" in df.columns and row["genre"] in genre_medians and pd.notna(genre_medians[row["genre"]]):
                return genre_medians[row["genre"]]
            return overall_median
        missing_mask = df["duration_ms"].isna()
        imputed_duration = int(missing_mask.sum())
        df.loc[missing_mask, "duration_ms"] = df[missing_mask].apply(fill_duration, axis=1)
    # Write out
    out_path = PROC_ROOT / "tracks.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Keep original column names; drop the auxiliary parsed date column if exists
    if "release_date_parsed" in df.columns:
        df = df.drop(columns=["release_date_parsed"])
    df.to_csv(out_path, index=False)
    summary = {
        "dataset": "tracks",
        "rows_original": original_rows,
        "rows_clean": len(df),
        "duplicates_removed": dup_removed,
        "release_date_invalid": invalid_dates,
        "text_standardised": txt_changed,
        "numeric_conversion_errors": conv_err,
    }
    _log(f"Tracks cleaned: {summary}")
    return summary

# ---------------------------------------------------------------------------
# 3. Audio features
# ---------------------------------------------------------------------------

def clean_audio_features() -> Dict[str, Any]:
    path = RAW_ROOT / "audio_features.csv"
    df = pd.read_csv(path)
    original_rows = len(df)
    # Ensure unique track_id
    df = df.drop_duplicates(subset=["track_id"], keep="first")
    dup_removed = original_rows - len(df)
    # Convert numeric columns (all except identifiers)
    numeric_cols = [c for c in df.columns if c not in ["track_id"]]
    df, conv_err = dc.convert_numeric(df, numeric_cols)
    # Clip numeric ranges to sensible bounds (example ranges)
    ranges = {
        "danceability": (0.0, 1.0),
        "energy": (0.0, 1.0),
        "loudness": (-60.0, 10.0),
        "speechiness": (0.0, 1.0),
        "acousticness": (0.0, 1.0),
        "instrumentalness": (0.0, 1.0),
        "liveness": (0.0, 1.0),
        "valence": (0.0, 1.0),
        "tempo": (0.0, None),
        "duration_ms": (0, None),
    }
    df, clipped = dc.validate_numeric_ranges(df, ranges)
    # --- Impute missing danceability and energy with column median ---
    imputed_counts = {}
    for col in ["danceability", "energy"]:
        if col in df.columns:
            missing = df[col].isna()
            if missing.any():
                median_val = df[col].median()
                df.loc[missing, col] = median_val
                imputed_counts[col] = int(missing.sum())
            else:
                imputed_counts[col] = 0
    out_path = PROC_ROOT / "audio_features.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    summary = {
        "dataset": "audio_features",
        "rows_original": original_rows,
        "rows_clean": len(df),
        "duplicates_removed": dup_removed,
        "numeric_conversion_errors": conv_err,
        "numeric_clipped": clipped,
        "missing_imputed": imputed_counts,
    }
    _log(f"Audio features cleaned: {summary}")
    return summary

# ---------------------------------------------------------------------------
# 4. Countries (no cleaning needed – just copy)
# ---------------------------------------------------------------------------

def copy_countries() -> Dict[str, Any]:
    src = RAW_ROOT / "countries.csv"
    dst = PROC_ROOT / "countries.csv"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    df = pd.read_csv(dst)
    summary = {"dataset": "countries", "rows": len(df)}
    _log("Countries copied unchanged.")
    return summary

# ---------------------------------------------------------------------------
# 5. Daily charts – the most complex cleaning
# ---------------------------------------------------------------------------

def clean_daily_charts() -> Dict[str, Any]:
    path = RAW_ROOT / "daily_charts.csv"
    df = pd.read_csv(path)
    original_rows = len(df)
    _log(f"Daily charts raw rows: {original_rows}")

    # 5.1 Remove rows with missing chart_date or country_code
    missing_date = df["chart_date"].isna()
    missing_country = df["country_code"].isna()
    rows_before = len(df)
    df = df[~(missing_date | missing_country)].reset_index(drop=True)
    removed_missing = rows_before - len(df)
    _log(f"Removed {removed_missing} rows missing chart_date or country_code")

    # 5.2 Validate country_code against countries.csv
    countries = pd.read_csv(RAW_ROOT / "countries.csv")["country_code"].astype(str).str.upper()
    invalid_fk = ~df["country_code"].astype(str).str.upper().isin(countries)
    invalid_fk_count = int(invalid_fk.sum())
    df = df[~invalid_fk].reset_index(drop=True)
    _log(f"Removed {invalid_fk_count} rows with invalid country_code")

    # 5.3 Convert negative streams to NaN
    negative_mask = df["streams"] < 0
    neg_count = int(negative_mask.sum())
    df.loc[negative_mask, "streams"] = np.nan
    _log(f"Converted {neg_count} negative streams to NaN")

    # 5.4 Impute missing streams (NaN) using median per (track_id, country_code)
    imputed = 0
    unresolved = 0
    # Pre‑compute medians per group
    group_medians = (
        df.groupby(["track_id", "country_code"])['streams']
        .median()
        .reset_index()
        .rename(columns={"streams": "median_streams"})
    )
    # Merge medians back
    df = df.merge(group_medians, on=["track_id", "country_code"], how="left")
    # Fill where median available
    mask_missing = df["streams"].isna()
    fillable = mask_missing & df["median_streams"].notna()
    imputed += int(fillable.sum())
    df.loc[fillable, "streams"] = df.loc[fillable, "median_streams"]
    # For remaining missing, fallback to per‑track median
    remaining = df["streams"].isna()
    if remaining.any():
        track_medians = df.groupby("track_id")["streams"].median().rename("track_median")
        df = df.merge(track_medians, on="track_id", how="left")
        fallback_mask = df["streams"].isna() & df["track_median"].notna()
        imputed += int(fallback_mask.sum())
        df.loc[fallback_mask, "streams"] = df.loc[fallback_mask, "track_median"]
        # Any still missing are unresolved
        unresolved = int(df["streams"].isna().sum())
    # Drop helper columns
    df = df.drop(columns=[col for col in ["median_streams", "track_median"] if col in df.columns])

    _log(f"Streams imputed: {imputed}, still missing: {unresolved}")

    # 5.5 Ensure no duplicate chart_entry_id
    dup_chart = df["chart_entry_id"].duplicated().sum()
    if dup_chart:
        df = df.drop_duplicates(subset=["chart_entry_id"], keep="first")
        _log(f"Removed {dup_chart} duplicate chart_entry_id rows")
    else:
        _log("No duplicate chart_entry_id found")

    # Write out
    out_path = PROC_ROOT / "daily_charts.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    summary = {
        "dataset": "daily_charts",
        "rows_original": original_rows,
        "rows_clean": len(df),
        "removed_missing": int(removed_missing),
        "invalid_country_fk_removed": int(invalid_fk_count),
        "negative_streams_converted": int(neg_count),
        "streams_imputed": int(imputed),
        "streams_unresolved": int(unresolved),
        "duplicate_chart_id_removed": int(dup_chart),
    }
    _log(f"Daily charts cleaned: {summary}")
    return summary

# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def main() -> None:
    _log("=== Starting synthetic data cleaning pipeline ===")
    backup_processed()
    summaries = []
    summaries.append(clean_artists())
    summaries.append(clean_tracks())
    summaries.append(clean_audio_features())
    summaries.append(copy_countries())
    summaries.append(clean_daily_charts())
    _write_log()
    _write_summary({s["dataset"]: s for s in summaries})
    _log("=== Cleaning pipeline completed ===")


if __name__ == "__main__":
    main()
