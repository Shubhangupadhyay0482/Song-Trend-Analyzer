#!/usr/bin/env python3
"""scripts/download_data.py

Utility script for downloading the required Kaggle datasets for the Song Trend Analyzer project.

Features
--------
- Detects whether the Kaggle CLI is installed.
- Verifies that Kaggle authentication credentials are available.
- Downloads the specified datasets into ``data/raw/`` only if they are missing or incomplete.
- Provides clear, beginner‑friendly error messages.
- Does **not** contain any hard‑coded API token – authentication is handled entirely by the Kaggle CLI.

Usage
-----
```powershell
# From the project root directory
python scripts\download_data.py
```

The script will attempt to download the two datasets selected during Milestone 0:

1. **Spotify Charts Daily Updated** – Kaggle dataset containing daily global and country‑level chart data.
2. **Spotify Songs – Audio Features** – Kaggle dataset with Spotify track metadata and audio features.

If you wish to download additional datasets, edit the ``DATASETS`` list below.

Setup Instructions (see ``docs/kaggle_setup.md`` for a step‑by‑step guide)
-------------------
1. **Install the Kaggle CLI** (once):
   ```powershell
   pip install kaggle
   ```
2. **Obtain your API token** from https://www.kaggle.com/account (click **Create New API Token**).
3. **Place the downloaded ``kaggle.json`` file** in the ``%USERPROFILE%\.kaggle`` directory (e.g. ``C:\Users\Shubhang\.kaggle\kaggle.json``).
   - Ensure the file permissions restrict access to you only:
     ```powershell
     icacls "%USERPROFILE%\.kaggle\kaggle.json" /inheritance:r /grant:r "%USERNAME%:R"
     ```
4. **Verify the installation**:
   ```powershell
   kaggle config view
   ```
   You should see your ``username`` and ``key`` listed.

The script performs these checks automatically before attempting any download.
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Configuration – replace these dataset identifiers with the exact Kaggle slugs
# you intend to use. The current identifiers correspond to the datasets discussed
# in Milestone 0.
# ---------------------------------------------------------------------------
DATASETS: List[Tuple[str, str]] = [
    # (kaggle_dataset_slug, friendly_name)
    ("gonzalo1234/spotify-charts-daily-updated", "Spotify Charts Daily Updated"),
    ("zaheenhamidani/spotify-songs", "Spotify Songs – Audio Features"),
]

RAW_DATA_ROOT = Path(__file__).resolve().parents[1] / "data" / "raw"


def is_kaggle_installed() -> bool:
    """Return ``True`` if the ``kaggle`` CLI is available on ``PATH``.

    The function runs ``kaggle --version`` and checks the exit status.
    """
    try:
        subprocess.run(["kaggle", "--version"], check=True, capture_output=True, text=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def has_kaggle_credentials() -> bool:
    """Check for Kaggle authentication.

    Kaggle looks for credentials in one of three places:
    1. Environment variables ``KAGGLE_USERNAME`` and ``KAGGLE_KEY``.
    2. ``%USERPROFILE%\.kaggle\kaggle.json`` on Windows.
    3. ``~/.kaggle/kaggle.json`` on Unix‑like systems.
    """
    if os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"):
        return True
    kaggle_json = Path(os.getenv("USERPROFILE", "")) / ".kaggle" / "kaggle.json"
    return kaggle_json.is_file()


def dataset_already_present(target_dir: Path) -> bool:
    """Heuristic to decide whether a dataset has already been downloaded.

    If the target directory contains at least one non‑empty ``.csv`` file we
    assume the dataset is present. This avoids re‑downloading large archives.
    """
    if not target_dir.is_dir():
        return False
    csv_files = list(target_dir.rglob("*.csv"))
    return any(f.stat().st_size > 0 for f in csv_files)


def download_dataset(slug: str, friendly_name: str) -> None:
    """Download a Kaggle dataset using the CLI.

    The dataset is unpacked directly into ``data/raw/`` under a sub‑folder named
    after the dataset slug (slashes replaced by underscores). If the data
    already exists, the download is skipped.
    """
    target_dir = RAW_DATA_ROOT / slug.replace("/", "_")
    if dataset_already_present(target_dir):
        print(f"[INFO] {friendly_name} already present in '{target_dir}'. Skipping download.")
        return

    # Ensure the target directory exists before invoking the CLI (Kaggle will create it if missing).
    target_dir.mkdir(parents=True, exist_ok=True)
    print(f"[INFO] Downloading {friendly_name} ...")
    try:
        subprocess.run(
            [
                "kaggle",
                "datasets",
                "download",
                "-d",
                slug,
                "-p",
                str(target_dir),
                "--unzip",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        print(f"[SUCCESS] {friendly_name} downloaded to '{target_dir}'.")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed to download {friendly_name}.")
        print("--- stdout ---")
        print(e.stdout)
        print("--- stderr ---")
        print(e.stderr)
        sys.exit(1)


def main() -> None:
    if not is_kaggle_installed():
        print(
            "[ERROR] Kaggle CLI not found. Install it with 'pip install kaggle' and ensure it is on your PATH."
        )
        sys.exit(1)
    if not has_kaggle_credentials():
        print(
            "[ERROR] Kaggle credentials not detected. Follow the instructions in 'docs/kaggle_setup.md' to configure them."
        )
        sys.exit(1)

    for slug, name in DATASETS:
        download_dataset(slug, name)

    print("[INFO] All requested datasets are now available in 'data/raw/'.")


if __name__ == "__main__":
    main()
