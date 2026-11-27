"""scripts/generate_synthetic_data.py
Synthetic data generator for the Song Trend Analyzer project.
All random operations are seeded with 42 for reproducibility.
The script creates raw CSV files under ``data/raw/synthetic`` and
processes them with the project's cleaning pipeline, storing the cleaned
versions under ``data/processed/synthetic``.
"""

from __future__ import annotations

import pathlib
import random
import sys
from typing import List, Tuple

import numpy as np
import pandas as pd

# Project imports – adjust path if script is run from project root
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.data_loader import load_csv, write_report
from src.data_cleaner import clean_dataset

RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "synthetic"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "synthetic"
REPORTS_DIR = PROJECT_ROOT / "reports"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _print_status(message: str) -> None:
    print(f"[synthetic_data] {message}")

def _maybe_introduce_missing(series: pd.Series, missing_fraction: float) -> pd.Series:
    mask = np.random.rand(len(series)) < missing_fraction
    series = series.copy()
    series[mask] = np.nan
    return series

def _duplicate_rows(df: pd.DataFrame, duplicate_fraction: float) -> pd.DataFrame:
    n_dup = int(len(df) * duplicate_fraction)
    if n_dup == 0:
        return df
    dup_rows = df.sample(n=n_dup, random_state=RANDOM_SEED)
    df_dup = pd.concat([df, dup_rows], ignore_index=True)
    return df_dup

# ---------------------------------------------------------------------------
# 1. Artists
# ---------------------------------------------------------------------------

def generate_artists(n_artists: int = 120) -> pd.DataFrame:
    artist_ids = [f"art{idx:04d}" for idx in range(1, n_artists + 1)]
    first_names = ["Ari", "Bri", "Caro", "Duke", "Eli", "Faye", "Gus", "Hana", "Ira", "Jax"]
    last_names = ["Smith", "Johnson", "Lee", "Patel", "Garcia", "Brown", "Khan", "Miller", "Nguyen", "Davis"]
    artist_names = [f"{random.choice(first_names)} {random.choice(last_names)}" for _ in artist_ids]
    # Add extra whitespace to a few names deliberately
    for i in random.sample(range(n_artists), k=5):
        artist_names[i] = f" {artist_names[i]} "
    countries = ["IN", "US", "GB", "CA", "AU"]
    artist_countries = [random.choice(countries) for _ in artist_ids]
    genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical", "Folk", "Country"]
    primary_genres = [random.choice(genres) for _ in artist_ids]
    debut_years = np.random.randint(1990, 2022, size=n_artists)
    monthly_listeners = np.random.randint(5_000, 5_000_000, size=n_artists)
    followers = np.random.randint(1_000, 10_000_000, size=n_artists)
    popularity_score = np.random.randint(30, 100, size=n_artists)
    df = pd.DataFrame({
        "artist_id": artist_ids,
        "artist_name": artist_names,
        "country": artist_countries,
        "primary_genre": primary_genres,
        "debut_year": debut_years,
        "monthly_listeners": monthly_listeners,
        "followers": followers,
        "popularity_score": popularity_score,
    })
    # Introduce intentional missing values (2% of numeric fields)
    for col in ["monthly_listeners", "followers"]:
        df[col] = _maybe_introduce_missing(df[col], 0.02)
    # Duplicate a small fraction of rows (1%)
    df = _duplicate_rows(df, 0.01)
    return df

# ---------------------------------------------------------------------------
# 2. Tracks
# ---------------------------------------------------------------------------

def generate_tracks(artists_df: pd.DataFrame, n_tracks: int = 500) -> pd.DataFrame:
    track_ids = [f"trk{idx:05d}" for idx in range(1, n_tracks + 1)]
    track_names = [f"Track {i}" for i in range(1, n_tracks + 1)]
    # Add extra whitespace to a few track names
    for i in random.sample(range(n_tracks), k=7):
        track_names[i] = f" {track_names[i]} "
    artist_ids = np.random.choice(artists_df["artist_id"], size=n_tracks)
    album_names = [f"Album {random.randint(1, 200)}" for _ in range(n_tracks)]
    # Release dates spread over past 5 years
    start_date = np.datetime64('2018-01-01')
    end_date = np.datetime64('2023-12-31')
    release_dates = pd.to_datetime(
        np.random.randint(start_date.astype('int64'), end_date.astype('int64'), size=n_tracks)
    ).date
    genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical", "Folk", "Country"]
    track_genres = [random.choice(genres) for _ in range(n_tracks)]
    # Introduce inconsistent capitalization for some genres
    for i in random.sample(range(n_tracks), k=10):
        track_genres[i] = track_genres[i].lower()
    duration_ms = np.random.randint(150_000, 300_000, size=n_tracks)  # 2.5‑5 min
    explicit = np.random.choice([True, False], size=n_tracks, p=[0.2, 0.8])
    popularity_score = np.random.randint(30, 100, size=n_tracks)
    df = pd.DataFrame({
        "track_id": track_ids,
        "track_name": track_names,
        "artist_id": artist_ids,
        "album_name": album_names,
        "release_date": release_dates,
        "genre": track_genres,
        "duration_ms": duration_ms,
        "explicit": explicit,
        "popularity_score": popularity_score,
    })
    # Missing values (1% of release_date, duration_ms)
    df["release_date"] = _maybe_introduce_missing(df["release_date"], 0.01)
    df["duration_ms"] = _maybe_introduce_missing(df["duration_ms"], 0.01)
    # Duplicate a few rows (set to 0% to ensure unique track IDs)
    df = _duplicate_rows(df, 0.0)
    return df
    track_ids = [f"trk{idx:05d}" for idx in range(1, n_tracks + 1)]
    track_names = [f"Track {i}" for i in range(1, n_tracks + 1)]
    # Add extra whitespace to a few track names
    for i in random.sample(range(n_tracks), k=7):
        track_names[i] = f" {track_names[i]} "
    artist_ids = np.random.choice(artists_df["artist_id"], size=n_tracks)
    album_names = [f"Album {random.randint(1, 200)}" for _ in range(n_tracks)]
    # Release dates spread over past 5 years
    start_date = np.datetime64('2018-01-01')
    end_date = np.datetime64('2023-12-31')
    release_dates = pd.to_datetime(
        np.random.randint(start_date.astype('int64'), end_date.astype('int64'), size=n_tracks)
    ).date
    genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical", "Folk", "Country"]
    track_genres = [random.choice(genres) for _ in range(n_tracks)]
    # Introduce inconsistent capitalization for some genres
    for i in random.sample(range(n_tracks), k=10):
        track_genres[i] = track_genres[i].lower()
    duration_ms = np.random.randint(150_000, 300_000, size=n_tracks)  # 2.5‑5 min
    explicit = np.random.choice([True, False], size=n_tracks, p=[0.2, 0.8])
    popularity_score = np.random.randint(30, 100, size=n_tracks)
    df = pd.DataFrame({
        "track_id": track_ids,
        "track_name": track_names,
        "artist_id": artist_ids,
        "album_name": album_names,
        "release_date": release_dates,
        "genre": track_genres,
        "duration_ms": duration_ms,
        "explicit": explicit,
        "popularity_score": popularity_score,
    })
    # Missing values (1% of release_date, duration_ms)
    df["release_date"] = _maybe_introduce_missing(df["release_date"], 0.01)
    df["duration_ms"] = _maybe_introduce_missing(df["duration_ms"], 0.01)
    # Duplicate a few rows (0.5%)
    df = _duplicate_rows(df, 0.005)
    return df

# ---------------------------------------------------------------------------
# 3. Audio Features (one per track)
# ---------------------------------------------------------------------------

def generate_audio_features(tracks_df: pd.DataFrame) -> pd.DataFrame:
    n = len(tracks_df)
    df = pd.DataFrame({
        "track_id": tracks_df["track_id"].values,
        "danceability": np.round(np.random.rand(n), 3),
        "energy": np.round(np.random.rand(n), 3),
        "loudness": np.round(np.random.uniform(-60, 0, n), 2),
        "speechiness": np.round(np.random.rand(n), 3),
        "acousticness": np.round(np.random.rand(n), 3),
        "instrumentalness": np.round(np.random.rand(n), 3),
        "liveness": np.round(np.random.rand(n), 3),
        "valence": np.round(np.random.rand(n), 3),
        "tempo": np.round(np.random.uniform(60, 180, n), 2),
        "key": np.random.randint(0, 12, n),
        "mode": np.random.randint(0, 2, n),
        "time_signature": np.random.choice([3, 4, 5], n, p=[0.1, 0.8, 0.1]),
    })
    # Introduce a few out‑of‑range values deliberately (e.g., tempo > 300)
    outlier_idx = np.random.choice(df.index, size=3, replace=False)
    df.loc[outlier_idx, "tempo"] = np.random.uniform(300, 400, size=3)
    # Missing values in a couple of audio columns (1%)
    for col in ["danceability", "energy"]:
        df[col] = _maybe_introduce_missing(df[col], 0.01)
    return df

# ---------------------------------------------------------------------------
# 4. Countries
# ---------------------------------------------------------------------------

def generate_countries() -> pd.DataFrame:
    return pd.DataFrame({
        "country_code": ["IN", "US", "GB", "CA", "AU"],
        "country_name": ["India", "United States", "United Kingdom", "Canada", "Australia"],
        "region": ["Asia", "North America", "Europe", "North America", "Oceania"],
        "population_group": ["Large", "Large", "Medium", "Medium", "Medium"],
    })

# ---------------------------------------------------------------------------
# 5. Daily Charts (12 months ~ 365 days * 5 countries * avg 50 tracks per day)
# ---------------------------------------------------------------------------

def generate_daily_charts(tracks_df: pd.DataFrame, countries_df: pd.DataFrame) -> pd.DataFrame:
    # Define date range: 12 months ending yesterday
    end_date = pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    start_date = end_date - pd.DateOffset(months=12) + pd.Timedelta(days=1)
    dates = pd.date_range(start_date, end_date, freq='D')
    records: List[dict] = []
    entry_id = 1
    for date in dates:
        for _, crow in countries_df.iterrows():
            # Fixed 80 tracks per country‑date to hit target size
            n_tracks_day = 80
            selected_tracks = tracks_df.sample(n=n_tracks_day, random_state=RANDOM_SEED)
            # Assign positions 1..80 (shuffle to simulate rankings)
            positions = list(range(1, n_tracks_day + 1))
            random.shuffle(positions)
            for track_id, position in zip(selected_tracks["track_id"], positions):
                base_streams = np.random.randint(5_000, 200_000)
                streams = int(base_streams * (1.0 / position) * np.random.uniform(0.8, 1.2))
                if position > 50 and random.random() < 0.02:
                    streams *= random.randint(5, 10)
                peak_position = max(1, position - random.randint(0, 5))
                weeks_on_chart = random.randint(1, 30)
                records.append({
                    "chart_entry_id": f"ch{entry_id:07d}",
                    "track_id": track_id,
                    "chart_date": date.date(),
                    "country_code": crow["country_code"],
                    "chart_position": position,
                    "streams": streams,
                    "peak_position": peak_position,
                    "weeks_on_chart": weeks_on_chart,
                })
                entry_id += 1
    df = pd.DataFrame.from_records(records)
    # Intentional data quality issues
    # 1. Missing streams for ~0.5% rows
    mask_missing_streams = np.random.rand(len(df)) < 0.005
    df.loc[mask_missing_streams, "streams"] = np.nan
    # 2. Invalid country codes for a handful of rows
    invalid_codes_idx = df.sample(n=5, random_state=RANDOM_SEED).index
    df.loc[invalid_codes_idx, "country_code"] = "XXX"
    # 3. Invalid dates (non‑parseable) for a few rows
    invalid_dates_idx = df.sample(n=5, random_state=RANDOM_SEED + 1).index
    df.loc[invalid_dates_idx, "chart_date"] = "invalid-date"
    # 4. Negative streams for a couple of rows (should be caught)
    neg_idx = df.sample(n=3, random_state=RANDOM_SEED + 2).index
    df.loc[neg_idx, "streams"] = -1000
    return df
    # Define date range: 12 months ending yesterday
    end_date = pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    start_date = end_date - pd.DateOffset(months=12) + pd.Timedelta(days=1)
    dates = pd.date_range(start_date, end_date, freq='D')
    records: List[dict] = []
    entry_id = 1
    for date in dates:
        for _, crow in countries_df.iterrows():
            # Choose a random subset of tracks for this country‑date (30‑80)
            n_tracks_day = random.randint(30, 80)
            selected_tracks = tracks_df.sample(n=n_tracks_day, random_state=RANDOM_SEED)
            # Assign positions 1..n_tracks_day (shuffle to simulate rankings)
            positions = list(range(1, n_tracks_day + 1))
            random.shuffle(positions)
            for track_id, position in zip(selected_tracks["track_id"], positions):
                # Streams correlated with position (higher position -> more streams)
                base_streams = np.random.randint(5_000, 200_000)
                streams = int(base_streams * (1.0 / position) * np.random.uniform(0.8, 1.2))
                # Introduce occasional viral spikes (position > 50)
                if position > 50 and random.random() < 0.02:
                    streams *= random.randint(5, 10)
                # Peak position and weeks on chart – simple simulation
                peak_position = max(1, position - random.randint(0, 5))
                weeks_on_chart = random.randint(1, 30)
                records.append({
                    "chart_entry_id": f"ch{entry_id:07d}",
                    "track_id": track_id,
                    "chart_date": date.date(),
                    "country_code": crow["country_code"],
                    "chart_position": position,
                    "streams": streams,
                    "peak_position": peak_position,
                    "weeks_on_chart": weeks_on_chart,
                })
                entry_id += 1
    df = pd.DataFrame.from_records(records)
    # Intentional data quality issues
    # 1. Missing streams for ~0.5% rows
    mask_missing_streams = np.random.rand(len(df)) < 0.005
    df.loc[mask_missing_streams, "streams"] = np.nan
    # 2. Duplicate a few rows (0.2%)
    dup_frac = 0.002
    n_dup = int(len(df) * dup_frac)
    dup_rows = df.sample(n=n_dup, random_state=RANDOM_SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)
    # 3. Invalid country codes for a handful of rows
    invalid_codes_idx = df.sample(n=5, random_state=RANDOM_SEED).index
    df.loc[invalid_codes_idx, "country_code"] = "XXX"
    # 4. Invalid dates (non‑parseable) for a few rows
    invalid_dates_idx = df.sample(n=5, random_state=RANDOM_SEED + 1).index
    df.loc[invalid_dates_idx, "chart_date"] = "invalid-date"
    # 5. Negative streams for a couple of rows (should be caught)
    neg_idx = df.sample(n=3, random_state=RANDOM_SEED + 2).index
    df.loc[neg_idx, "streams"] = -1000
    return df

# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main() -> None:
    _print_status("Generating synthetic artists")
    artists_df = generate_artists()
    _print_status(f"Artists: {len(artists_df)} rows")
    _print_status("Generating synthetic tracks")
    tracks_df = generate_tracks(artists_df)
    _print_status(f"Tracks: {len(tracks_df)} rows")
    _print_status("Generating synthetic audio features")
    audio_df = generate_audio_features(tracks_df)
    _print_status(f"Audio features: {len(audio_df)} rows")
    _print_status("Generating countries reference table")
    countries_df = generate_countries()
    _print_status(f"Countries: {len(countries_df)} rows")
    _print_status("Generating daily chart entries (this may take a moment)")
    charts_df = generate_daily_charts(tracks_df, countries_df)
    _print_status(f"Daily charts: {len(charts_df)} rows")

    # Save raw CSVs (do not overwrite existing files unless they are missing)
    def _save_if_missing(df: pd.DataFrame, filename: str) -> None:
        path = RAW_DIR / filename
        if path.exists():
            _print_status(f"{filename} already exists – skipping write (to avoid overwrite).")
        else:
            df.to_csv(path, index=False)
            _print_status(f"Saved raw {filename} ({df.shape[0]} rows, {df.shape[1]} cols)")

    _save_if_missing(artists_df, "artists.csv")
    _save_if_missing(tracks_df, "tracks.csv")
    _save_if_missing(audio_df, "audio_features.csv")
    _save_if_missing(countries_df, "countries.csv")
    _save_if_missing(charts_df, "daily_charts.csv")

    # Produce a generation report
    gen_report_path = REPORTS_DIR / "synthetic_data_generation_report.md"
    with gen_report_path.open("w", encoding="utf-8") as f:
        f.write("# Synthetic Data Generation Report\n\n")
        f.write(f"Generated on: {pd.Timestamp.now().isoformat()}\n\n")
        f.write(f"* Artists: {len(artists_df)} rows\n")
        f.write(f"* Tracks: {len(tracks_df)} rows\n")
        f.write(f"* Audio features: {len(audio_df)} rows\n")
        f.write(f"* Countries: {len(countries_df)} rows\n")
        f.write(f"* Daily chart entries: {len(charts_df)} rows\n\n")
        f.write("All files are stored under `data/raw/synthetic/`.\n")
    _print_status("Generation report written.")

    # -------------------------------------------------------------------
    # Processed data – use the project's cleaning pipeline on each file.
    # -------------------------------------------------------------------
    _print_status("Running cleaning pipeline on synthetic raw files")
    for filename in ["artists.csv", "tracks.csv", "audio_features.csv", "countries.csv", "daily_charts.csv"]:
        raw_path = RAW_DIR / filename
        if not raw_path.exists():
            _print_status(f"Raw file {filename} missing – skipping cleaning.")
            continue
        df = load_csv(raw_path)
        cleaned_df, summary = clean_dataset(df)
        processed_path = PROCESSED_DIR / filename
        cleaned_df.to_csv(processed_path, index=False)
        # Write a simple summary report per file
        summary_path = REPORTS_DIR / f"synthetic_{filename.rstrip('.csv')}_quality_report.md"
        with summary_path.open("w", encoding="utf-8") as f:
            f.write(f"# Quality Report for {filename}\n\n")
            f.write(f"Rows before cleaning: {df.shape[0]}\n")
            f.write(f"Rows after cleaning: {cleaned_df.shape[0]}\n\n")
            f.write("## Summary of cleaning actions\n")
            for key, val in summary.items():
                f.write(f"- {key}: {val}\n")
        _print_status(f"Cleaned {filename} → {processed_path.name} and written quality report.")

    _print_status("All synthetic data generated and cleaned.")

if __name__ == "__main__":
    main()
