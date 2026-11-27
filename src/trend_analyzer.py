"""src/trend_analyzer.py
Utility module that calculates a transparent *trend score* for songs and artists.
The implementation works on cleaned DataFrames produced by ``src.data_cleaner``.
All calculations are based only on columns that are guaranteed to exist after cleaning.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from typing import List, Dict

# ---------------------------------------------------------------------------
# Helper: min‑max normalisation (ignores NaN). Returns a series aligned with the input index.
# ---------------------------------------------------------------------------
def _min_max_norm(series: pd.Series) -> pd.Series:
    """Normalise *series* to the 0‑1 range using min‑max scaling.
    If the series is empty or has constant/NaN values, returns a series of zeros.
    """
    if series.empty:
        return series
    min_val = series.min()
    max_val = series.max()
    if pd.isna(min_val) or pd.isna(max_val) or min_val == max_val:
        return pd.Series(0.0, index=series.index)
    return (series - min_val) / (max_val - min_val)

# ---------------------------------------------------------------------------
# Song‑level trend score
# ---------------------------------------------------------------------------
def song_trend_score(
    df: pd.DataFrame,
    recent_days: int = 30,
) -> pd.DataFrame:
    """Calculate per‑track trend scores.

    Parameters
    ----------
    df: DataFrame containing chart observations. Required columns are
        ``track_id`` (any hashable ID), ``date`` (datetime‑like), ``position`` (int).
        Optional column ``streams`` may be present.
    recent_days: Number of most recent days to consider.

    Returns
    -------
    DataFrame with one row per distinct ``track_id`` and the following columns:
        - ``track_id``
        - ``observations``: number of rows used in the calculation
        - ``improvement``: normalised position improvement (0‑1) or NaN
        - ``stream_growth``: normalised stream growth (0‑1) or NaN
        - ``consistency``: proportion of days the track appeared in the window (0‑1)
        - ``trend_score``: weighted average of available components, NaN when no
          component is available.
        - ``unavailable_components``: list of component names that could not be
          calculated.
    """
    # Verify required columns
    required = {"track_id", "date", "position"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"DataFrame missing required columns: {missing}")

    # Prepare dataframe: proper types, drop rows missing essential data, sort chronologically
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["track_id", "date", "position"])
    df = df.sort_values(["track_id", "date"]).reset_index(drop=True)

    # Define recent window
    latest = df["date"].max()
    if pd.isna(latest):
        # No valid dates; return empty result
        return pd.DataFrame(columns=[
            "track_id", "observations", "improvement", "stream_growth",
            "consistency", "trend_score", "unavailable_components"
        ])
    window_start = latest - pd.Timedelta(days=recent_days)
    recent = df[df["date"] >= window_start]

    # Group by track_id within the recent window
    groups = recent.groupby("track_id")
    # First pass: compute raw improvement and raw stream growth per track (without normalisation)
    raw_improve_dict: Dict = {}
    raw_stream_dict: Dict = {}
    obs_dict: Dict = {}
    consistency_dict: Dict = {}
    for track_id, sub in groups:
        obs = len(sub)
        obs_dict[track_id] = obs
        # ---------- Improvement (raw) ----------
        if obs >= 2:
            earliest_pos = sub.iloc[0]["position"]
            latest_pos = sub.iloc[-1]["position"]
            raw_improve = float(earliest_pos - latest_pos)  # positive = moving up
        else:
            raw_improve = np.nan
        raw_improve_dict[track_id] = raw_improve
        # ---------- Stream growth (raw) ----------
        if "streams" in sub.columns and obs >= 2:
            earliest_str = sub.iloc[0]["streams"]
            latest_str = sub.iloc[-1]["streams"]
            if pd.isna(earliest_str) or pd.isna(latest_str):
                raw_stream = np.nan
            else:
                raw_stream = float(latest_str - earliest_str)
        else:
            raw_stream = np.nan
        raw_stream_dict[track_id] = raw_stream
        # ---------- Consistency ----------
        distinct_days = sub["date"].dt.normalize().nunique()
        consistency = min(distinct_days / recent_days, 1.0)
        consistency_dict[track_id] = consistency

    # Normalise improvement and stream growth across tracks where values are available
    improve_series = pd.Series({k: v for k, v in raw_improve_dict.items() if not pd.isna(v)})
    stream_series = pd.Series({k: v for k, v in raw_stream_dict.items() if not pd.isna(v)})
    # Normalise improvement and stream growth; if only a single track has a value, keep the raw magnitude
    if improve_series.size == 1:
        improve_norm = improve_series
    else:
        improve_norm = _min_max_norm(improve_series)
    if stream_series.size == 1:
        stream_norm = stream_series
    else:
        stream_norm = _min_max_norm(stream_series)
    # If only a single value is present, min‑max would collapse to zero. In that case we retain the raw magnitude
    # so that a solitary track can still exhibit a positive improvement/stream growth.
    single_improve = improve_series.size == 1
    single_stream = stream_series.size == 1
    records: List[Dict] = []
    for track_id in obs_dict.keys():
        obs = obs_dict[track_id]
        improvement = improve_norm.get(track_id, np.nan)
        stream_growth = stream_norm.get(track_id, np.nan)
        consistency = consistency_dict[track_id]
        # Determine which components are available (i.e., not NaN)
        available = {
            "improvement": improvement,
            "stream_growth": stream_growth,
            "consistency": consistency,
        }
        available_components = {k for k, v in available.items() if not pd.isna(v)}
        # Default weights (must sum to 1)
        default_weights = {"improvement": 0.4, "stream_growth": 0.3, "consistency": 0.3}
        if available_components:
            total_weight = sum(default_weights[c] for c in available_components)
            weights = {c: default_weights[c] / total_weight for c in available_components}
            score = sum(weights[c] * available[c] for c in available_components)
        else:
            score = np.nan
        records.append({
            "track_id": track_id,
            "observations": obs,
            "improvement": improvement,
            "stream_growth": stream_growth,
            "consistency": consistency,
            "trend_score": score,
            "unavailable_components": [c for c in ["improvement", "stream_growth", "consistency"] if pd.isna(available[c])],
        })
    result = pd.DataFrame.from_records(records)
    return result

# ---------------------------------------------------------------------------
# Artist‑level trend score (aggregated over their songs)
# ---------------------------------------------------------------------------
def artist_trend_score(
    df: pd.DataFrame,
    recent_days: int = 30,
) -> pd.DataFrame:
    """Aggregate track‑level scores to the artist level.

    Returns a DataFrame with ``artist_name`` and ``artist_trend_score``.
    Tracks without a valid ``trend_score`` are ignored in the mean.
    """
    if "artist_name" not in df.columns:
        raise ValueError('DataFrame must contain "artist_name" column')
    track_scores = song_trend_score(df, recent_days=recent_days)
    # Merge back to get artist names for each track_id
    track_artist = df[["track_id", "artist_name"]].drop_duplicates()
    merged = track_scores.merge(track_artist, on="track_id", how="left")
    # Compute mean of available scores per artist
    agg = merged.dropna(subset=["trend_score"]).groupby("artist_name")["trend_score"].mean().reset_index()
    agg = agg.rename(columns={"trend_score": "artist_trend_score"})
    return agg

# ---------------------------------------------------------------------------
# Helper to produce leaderboards – exclude tracks with NaN scores
# ---------------------------------------------------------------------------
def top_emerging_songs(
    df: pd.DataFrame,
    n: int = 10,
    recent_days: int = 30,
) -> pd.DataFrame:
    """Return top *n* songs by trend score.
    Ties are broken deterministically by ``track_id``.
    """
    scored = song_trend_score(df, recent_days)
    scored = scored.dropna(subset=["trend_score"])
    return scored.sort_values(["trend_score", "track_id"], ascending=[False, True]).head(n)


def top_emerging_artists(
    df: pd.DataFrame,
    n: int = 10,
    recent_days: int = 30,
) -> pd.DataFrame:
    """Return top *n* artists by aggregated trend score."""
    agg = artist_trend_score(df, recent_days)
    agg = agg.dropna(subset=["artist_trend_score"])
    return agg.sort_values(["artist_trend_score", "artist_name"], ascending=[False, True]).head(n)
