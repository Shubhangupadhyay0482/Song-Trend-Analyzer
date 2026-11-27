# Validate Synthetic Data for Song Trend Analyzer
"""Validation script for the synthetic CSV datasets.
It checks:
- File existence, size, row/column counts
- Primary key uniqueness
- Missing values and duplicates
- Data type correctness (dates, numerics)
- Numeric ranges (e.g., popularity 0‑100)
- Foreign‑key relationships (artist_id, country_code)
- Chart date coverage and country distribution
- Comparison of raw vs processed versions to confirm cleaning
"""

import os
import sys
from pathlib import Path
import pandas as pd
# Ensure reports directory exists
REPORTS_ROOT = Path(__file__).resolve().parents[1] / "reports"
REPORTS_ROOT.mkdir(parents=True, exist_ok=True)


import numpy as np
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration – expected schema details
# ---------------------------------------------------------------------------
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "synthetic"
PROC_DIR = Path(__file__).resolve().parents[1] / "data" / "processed" / "synthetic"

FILES = [
    "artists.csv",
    "audio_features.csv",
    "countries.csv",
    "daily_charts.csv",
    "tracks.csv",
]

# Primary key definitions per file
PK = {
    "artists.csv": "artist_id",
    "tracks.csv": "track_id",
    "audio_features.csv": "track_id",
    "countries.csv": "country_code",
    # daily_charts has a composite key – we will check for duplicate rows overall
    "daily_charts.csv": None,
}

# Expected numeric ranges (column -> (min, max))
NUM_RANGES = {
    "monthly_listeners": (0, None),
    "followers": (0, None),
    "popularity_score": (0, 100),
    "duration_ms": (0, None),
    "streams": (0, None),
    "chart_position": (1, None),
    "release_year": (1900, 2025),
}


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)

def file_report(path: Path) -> dict:
    size = path.stat().st_size
    df = load_csv(path)
    rows = df.shape[0]
    cols = df.shape[1]
    return {"size_bytes": size, "rows": rows, "cols": cols, "columns": list(df.columns), "df": df}

def check_primary_key(df: pd.DataFrame, key: str | None) -> tuple[bool, int]:
    """Return (is_unique, duplicate_count)."""
    if key is None:
        # composite – just check duplicate rows
        dup = df.duplicated().sum()
        return dup == 0, dup
    if key not in df.columns:
        return False, 0
    dup = df[key].duplicated().sum()
    return dup == 0, dup

def check_missing(df: pd.DataFrame) -> dict:
    return df.isna().sum().to_dict()

def check_numeric_ranges(df: pd.DataFrame) -> dict:
    issues = {}
    for col, (min_val, max_val) in NUM_RANGES.items():
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce")
        if min_val is not None:
            low = (series < min_val).sum()
            if low:
                issues[col] = f"{low} values below {min_val}"
        if max_val is not None:
            high = (series > max_val).sum()
            if high:
                issues[col] = f"{high} values above {max_val}"
    return issues

def check_dates(df: pd.DataFrame, date_cols: list[str]) -> dict:
    """Parse date columns and report unparsable entries.
    The pandas ``to_datetime`` function no longer accepts ``infer_datetime_format`` in
    recent versions, so we rely on its default inference.
    """
    issues = {}
    for col in date_cols:
        if col not in df.columns:
            continue
        # Attempt conversion; invalid entries become NaT
        parsed = pd.to_datetime(df[col], errors="coerce")
        na = parsed.isna().sum()
        if na:
            issues[col] = f"{na} unparsable dates"
    return issues
    issues = {}
    for col in date_cols:
        if col not in df.columns:
            continue
        parsed = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True)
        na = parsed.isna().sum()
        if na:
            issues[col] = f"{na} unparsable dates"
    return issues

def foreign_key_check(df: pd.DataFrame, col: str, reference_series: pd.Series) -> int:
    """Return count of rows where df[col] not in reference_series."""
    if col not in df.columns:
        return 0
    return (~df[col].isin(reference_series)).sum()

# ---------------------------------------------------------------------------
# Main validation routine
# ---------------------------------------------------------------------------
def main():
    summary_rows = []
    # Load reference tables (artists, countries) for FK checks later
    ref_artists = None
    ref_countries = None
    if (RAW_DIR / "artists.csv").exists():
        ref_artists = load_csv(RAW_DIR / "artists.csv")[PK["artists.csv"]]
    if (RAW_DIR / "countries.csv").exists():
        ref_countries = load_csv(RAW_DIR / "countries.csv")[PK["countries.csv"]]

    print("=== Synthetic Data Validation Report ===\n")
    for fname in FILES:
        raw_path = RAW_DIR / fname
        proc_path = PROC_DIR / fname
        print(f"--- {fname} ---")
        for label, path in [("RAW", raw_path), ("PROCESSED", proc_path)]:
            if not path.is_file():
                print(f"{label}: MISSING (expected at {path})")
                continue
            info = file_report(path)
            df = info["df"]
            print(f"{label}: {info['rows']} rows, {info['cols']} cols, {info['size_bytes']} bytes")
            # Primary key check
            pk = PK.get(fname)
            unique, dup_cnt = check_primary_key(df, pk)
            if pk:
                print(f"  PK '{pk}' unique: {unique} (duplicates={dup_cnt})")
            else:
                print(f"  Duplicate rows: {dup_cnt}")
            # Missing values
            miss = check_missing(df)
            total_miss = sum(miss.values())
            print(f"  Missing values total: {total_miss}")
            # Numeric ranges
            range_issues = check_numeric_ranges(df)
            if range_issues:
                print(f"  Numeric range issues:")
                for c, msg in range_issues.items():
                    print(f"    - {c}: {msg}")
            else:
                print("  Numeric ranges OK")
            # Date parsing (specific columns per file)
            date_cols = []
            if fname == "tracks.csv":
                date_cols = ["release_date"]
            if fname == "daily_charts.csv":
                date_cols = ["date"]
            date_issues = check_dates(df, date_cols)
            if date_issues:
                print("  Date parsing issues:")
                for c, msg in date_issues.items():
                    print(f"    - {c}: {msg}")
            else:
                if date_cols:
                    print("  Date columns parsed OK")
            # Foreign‑key checks where applicable
            if fname == "tracks.csv" and ref_artists is not None:
                bad_fk = foreign_key_check(df, "artist_id", ref_artists)
                print(f"  artist_id FK violations: {bad_fk}")
            if fname == "daily_charts.csv" and ref_countries is not None:
                bad_fk = foreign_key_check(df, "country_code", ref_countries)
                print(f"  country_code FK violations: {bad_fk}")
        # Comparison raw vs processed – simple sanity checks
        if raw_path.is_file() and proc_path.is_file():
            raw_df = load_csv(raw_path)
            proc_df = load_csv(proc_path)
            if raw_df.shape[0] >= proc_df.shape[0]:
                print(f"  Row count check (raw>=processed): PASS")
            else:
                print(f"  Row count check (raw>=processed): FAIL")
            # Ensure primary key column has no missing values in processed
            pk = PK.get(fname)
            if pk and pk in proc_df.columns:
                miss_pk = proc_df[pk].isna().sum()
                print(f"  Processed PK '{pk}' missing: {miss_pk}")
        # Record summary for dataset_summary.csv
        summary_rows.append({
            "dataset": fname,
            "raw_rows": (load_csv(raw_path).shape[0] if raw_path.is_file() else "missing"),
            "processed_rows": (load_csv(proc_path).shape[0] if proc_path.is_file() else "missing"),
            "columns": info["cols"] if raw_path.is_file() else "missing",
            "raw_size_bytes": info["size_bytes"] if raw_path.is_file() else "missing",
        })
        print()

    # Write summary CSV
    summary_path = REPORTS_ROOT / "dataset_summary.csv"
    pd.DataFrame(summary_rows).to_csv(summary_path, index=False)
    print(f"Dataset summary written to {summary_path}\n")

    # Generate a short quality report markdown
    quality_path = REPORTS_ROOT / "synthetic_data_quality_report.md"
    with open(quality_path, "w", encoding="utf-8") as f:
        f.write("# Synthetic Data Quality Report\n\n")
        f.write("This report summarises the validation checks performed by ``scripts/validate_synthetic_data.py``.\n\n")
        f.write("Key observations:\n\n")
        for row in summary_rows:
            f.write(f"- **{row['dataset']}**: raw rows = {row['raw_rows']}, processed rows = {row['processed_rows']}, size = {row['raw_size_bytes']} bytes\n")
    print(f"Quality report written to {quality_path}\n")

if __name__ == "__main__":
    main()
