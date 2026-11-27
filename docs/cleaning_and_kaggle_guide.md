# Cleaning Architecture Overview

## Why a separate cleaning module?
The raw CSV files we receive from Kaggle are **unchanged copies** of the original data.  They must remain intact so we can always re‑run the pipeline from the original source and audit any transformation.  Therefore all cleaning functions live in **`src/data_cleaner.py`** and **return a new DataFrame** instead of mutating the input.

## `src/data_cleaner.py`
| Function | Responsibility |
|----------|----------------|
| `remove_duplicates` | Detect and drop exact duplicate rows, returning the cleaned DataFrame and the number of rows removed. |
| `handle_missing` | Fill missing values – numeric columns get the *median* (or mean) and categorical columns get the most frequent value (mode). Returns a map of how many values were filled per column. |
| `standardise_text` | Normalise free‑text columns such as `artist_name` and `track_name` – trims whitespace and applies title‑case. |
| `parse_date_column` | Convert a column containing dates (e.g., `date` or `release_date`) to a pandas `datetime64` type, counting entries that could not be parsed. |
| `extract_release_year` | Derive a simple integer `release_year` from a datetime column for easier grouping. |
| `convert_numeric` | Force known numeric columns to proper numeric dtype using `pd.to_numeric`; records conversion errors. |
| `validate_numeric_ranges` | Clip numeric values to sensible bounds (e.g., chart position 1‑200, popularity 0‑100). |
| `detect_iqr_outliers` / `detect_zscore_outliers` | Identify extreme values via the IQR method or Z‑score; outliers are replaced with `NaN` so later imputation can handle them safely. |
| `standardise_country_codes` | Ensure ISO‑3166‑1 alpha‑2 country codes are two‑letter strings; non‑conforming codes become `NaN`. |
| `clean_genre_column` | Normalise the `genre` column – strip whitespace, lower‑case, replace common separators (`/`, `|`) with commas. |
| `clean_dataset` | **Orchestrator** that runs the steps in a sensible order and builds a summary dictionary of actions performed. |

## `src/validation.py`
The validation module works **after** cleaning.  It does **not** modify the DataFrame; it only inspects it and returns a structured report:
* Checks for missing required columns.
* Counts missing values per column.
* Detects duplicate rows.
* Validates that date columns can be parsed.
* Ensures numeric columns fall within defined ranges.
* Verifies country‑code format and optional genre whitelist.
* Reports on `track_id` presence, missing values and duplicates.

## Data Flow
```
Raw CSV (data/raw) → data_loader.load_csv → data_cleaner.clean_dataset →
cleaned DataFrame (kept in memory) → validation.validate_dataset →
reports/data_quality_report.md
```
The raw files never change; all intermediate artefacts are stored only as reports.

---

# Kaggle Setup Guide (Beginner Friendly)

1. **Create a Kaggle account** – go to https://www.kaggle.com and sign‑up.
2. **Generate an API token**:
   * Click on your avatar → *My Account* → *API* → *Create New API Token*.
   * This downloads a file named `kaggle.json` containing `username` and `key`.
3. **Place the token securely**:
   * On Windows the CLI looks for `%USERPROFILE%\.kaggle\kaggle.json`.
   * Open PowerShell and run:
   ```powershell
   mkdir $env:USERPROFILE\.kaggle -Force
   cp <path‑to‑downloaded>\kaggle.json $env:USERPROFILE\.kaggle\
   ```
   * Ensure the file permissions are private (optional but recommended):
   ```powershell
   icacls $env:USERPROFILE\.kaggle\kaggle.json /inheritance:r /grant:r "$env:USERNAME:(R)"
   ```
4. **Install the Kaggle CLI** (once you have Python & pip):
   ```bash
   pip install kaggle
   ```
   The command `kaggle` should now be available in PowerShell.
5. **Test the installation**:
   ```bash
   kaggle datasets list | head
   ```
   If you see a list of datasets, you are ready.
6. **Run the project downloader**:
   ```bash
   python scripts/download_data.py
   ```
   The script will automatically download the two datasets into `data/raw/`.  If the files already exist it will skip the download, so you can re‑run safely.

*If you do not have the Kaggle CLI installed, the script aborts with a clear error message and the rest of the pipeline (cleaning, validation, testing) can still be used with any CSV files you place manually under `data/raw/`.*

