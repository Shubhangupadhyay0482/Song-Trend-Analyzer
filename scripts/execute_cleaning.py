"""scripts/execute_cleaning.py
Run the data cleaning pipeline on all raw CSV files and write cleaned versions to ``data/processed``.
The script leverages ``src.data_loader`` and ``src.data_cleaner``.
It works even if only one of the expected datasets is present.
"""
import sys
from pathlib import Path
import pandas as pd

# make project root importable
repo_root = Path(__file__).resolve().parents[1]
sys.path.append(str(repo_root))

from src import data_loader, data_cleaner

def process_and_save(name: str, raw_folder: Path, processed_folder: Path):
    csv_files = list(raw_folder.rglob('*.csv'))
    if not csv_files:
        print(f"[WARN] No CSV files found for {name} in {raw_folder}")
        return
    raw_path = csv_files[0]
    df_raw = data_loader.load_csv(raw_path)
    df_clean, summary = data_cleaner.clean_dataset(df_raw)
    processed_folder.mkdir(parents=True, exist_ok=True)
    cleaned_path = processed_folder / f"{name}_cleaned.csv"
    df_clean.to_csv(cleaned_path, index=False)
    print(f"[INFO] {name}: cleaned data written to {cleaned_path}")
    # also write a short summary log
    log_path = processed_folder / f"{name}_cleaning_summary.txt"
    with open(log_path, 'w', encoding='utf-8') as f:
        for k, v in summary.items():
            f.write(f"{k}: {v}\n")
    print(f"[INFO] {name}: cleaning summary written to {log_path}")

def main():
    base = repo_root
    raw_dir = base / 'data' / 'raw'
    processed_dir = base / 'data' / 'processed'
    for name in ['charts', 'metadata']:
        raw_folder = raw_dir / name
        process_and_save(name, raw_folder, processed_dir)

if __name__ == '__main__':
    main()
