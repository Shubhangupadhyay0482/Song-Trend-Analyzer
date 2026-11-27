"""scripts/run_cleaning.py
Run the data‑cleaning pipeline on all raw CSV files and produce a data‑quality report.
The script works even when the real Kaggle datasets are not yet present – it will
operate on whatever CSVs exist under ``data/raw`` (including the dummy files
used for testing).
"""
import sys
import os
from pathlib import Path
import pandas as pd

# Add repository root to sys.path so we can import src modules
repo_root = Path(__file__).resolve().parents[1]
sys.path.append(str(repo_root))

from src import data_loader, data_cleaner, validation

def process_dataset(name: str, folder: Path) -> dict:
    """Load the first CSV in *folder*, clean it, validate it and return a summary.
    The function does **not** write the cleaned data back to disk – the cleaned
    DataFrame is kept in memory for reporting purposes only, respecting the
    requirement to keep raw files untouched.
    """
    csv_files = list(folder.rglob('*.csv'))
    if not csv_files:
        return {"status": "missing", "message": f"No CSV files found in {folder}"}
    raw_path = csv_files[0]
    df_raw = data_loader.load_csv(raw_path)
    original_rows = df_raw.shape[0]
    # Clean the data using the default pipeline
    df_clean, clean_summary = data_cleaner.clean_dataset(df_raw)
    cleaned_rows = df_clean.shape[0]
    # Validation – we use a generic set of expectations; for a real run the
    # caller can customise these lists.
    required = [
        "track_id", "track_name", "artist_name", "position", "date", "country_code",
        "streams", "peak_position", "weeks_on_chart", "release_date", "genre",
        "popularity", "danceability", "energy", "loudness", "speechiness",
        "acousticness", "instrumentalness", "liveness", "valence", "tempo",
        "duration_ms",
    ]
    date_cols = ["date", "release_date"]
    numeric_ranges = {
        "position": (1, 200),
        "peak_position": (1, 200),
        "weeks_on_chart": (0, 200),
        "popularity": (0, 100),
        "danceability": (0.0, 1.0),
        "energy": (0.0, 1.0),
        "loudness": (-60.0, 10.0),
        "speechiness": (0.0, 1.0),
        "acousticness": (0.0, 1.0),
        "instrumentalness": (0.0, 1.0),
        "liveness": (0.0, 1.0),
        "valence": (0.0, 1.0),
        "tempo": (0.0, 300.0),
        "duration_ms": (0, 1_000_000),
    }
    validation_report = validation.validate_dataset(
        df_clean,
        required_columns=required,
        date_columns=date_cols,
        numeric_ranges=numeric_ranges,
        country_column="country_code",
        genre_column="genre",
    )
    return {
        "status": "processed",
        "raw_path": raw_path,
        "original_rows": original_rows,
        "cleaned_rows": cleaned_rows,
        "clean_summary": clean_summary,
        "validation_report": validation_report,
    }

def main():
    base = repo_root
    raw_dir = base / 'data' / 'raw'
    report_path = base / 'reports' / 'data_quality_report.md'
    sections = []
    for name in ['charts', 'metadata']:
        folder = raw_dir / name
        result = process_dataset(name, folder)
        if result["status"] == "missing":
            sections.append(f"## {name.capitalize()} dataset\n\n*No CSV files found.*")
            continue
        sections.append(f"## {name.capitalize()} dataset")
        sections.append(f"**Raw file**: `{result['raw_path']}`")
        sections.append(f"**Original rows**: {result['original_rows']}")
        sections.append(f"**Rows after cleaning**: {result['cleaned_rows']}")
        sections.append("\n### Cleaning actions")
        for key, val in result['clean_summary'].items():
            sections.append(f"- {key}: {val}")
        sections.append("\n### Validation findings")
        for v_key, v_val in result['validation_report'].items():
            sections.append(f"- {v_key}: {v_val}")
        sections.append("---")
    report_md = "# Data Quality Report\n\n" + "\n".join(sections)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding='utf-8')
    print(f"Data quality report written to {report_path}")

if __name__ == '__main__':
    main()

