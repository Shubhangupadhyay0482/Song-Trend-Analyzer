"""scripts/verify_data.py
Generate an ingestion summary for each downloaded dataset.
The script expects the raw data layout created by ``download_data.py``:
    data/raw/charts/*.csv
    data/raw/metadata/*.csv
It uses the helper functions from ``src.data_loader`` to load the CSVs, inspect the schema, and write a markdown report under ``reports/ingestion_report.md``.
"""
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from pathlib import Path
from src import data_loader

def find_csv_files(folder: Path):
    """Return a list of CSV files inside *folder* (recursively)."""
    return list(folder.rglob('*.csv'))

def main():
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / 'data' / 'raw'
    report_path = base_dir / 'reports' / 'ingestion_report.md'

    sections = []
    for name in ['charts', 'metadata']:
        folder = raw_dir / name
        csv_files = find_csv_files(folder)
        if not csv_files:
            sections.append(f"## {name.capitalize()} dataset\n\n*No CSV files found in `{folder}`.*")
            continue
        # For simplicity, process the first CSV file (most datasets contain a single main file).
        csv_path = csv_files[0]
        try:
            df = data_loader.load_csv(csv_path)
        except Exception as e:
            sections.append(f"## {name.capitalize()} dataset\n\nError loading `{csv_path}`: {e}")
            continue
        # Define required columns based on our earlier assessment.
        required = [
            'track_id', 'track_name', 'artist_name', 'position', 'date', 'country_code',
            'streams', 'peak_position', 'weeks_on_chart'
        ] if name == 'charts' else [
            'track_id', 'track_name', 'artist_name', 'release_date', 'genre', 'popularity',
            'danceability', 'energy', 'loudness', 'speechiness', 'acousticness',
            'instrumentalness', 'liveness', 'valence', 'tempo', 'duration_ms'
        ]
        summary_md = data_loader.generate_summary(
            name.capitalize(), csv_path, df, required, id_column='track_id'
        )
        sections.append(summary_md)
    # Combine sections and write the report.
    report_md = "# Ingestion Report\n\n" + "\n---\n\n".join(sections)
    data_loader.write_report(report_md, report_path)
    print(f'Ingestion report written to {report_path}')

if __name__ == '__main__':
    main()
