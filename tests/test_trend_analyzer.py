"""tests/test_trend_analyzer.py
Unit tests for src.trend_analyzer module covering edge cases.
"""

import pandas as pd
import numpy as np

from src.trend_analyzer import song_trend_score, artist_trend_score, top_emerging_songs, top_emerging_artists


def test_basic_improvement_and_stream_growth():
    data = {
        "track_id": ["t1", "t1"],
        "artist_name": ["A", "A"],
        "date": ["2023-01-01", "2023-01-10"],
        "position": [50, 10],  # improvement up the chart
        "streams": [1000, 5000],
    }
    df = pd.DataFrame(data)
    result = song_trend_score(df, recent_days=30)
    # One row per track
    assert result.shape[0] == 1
    row = result.iloc[0]
    # improvement should be >0, stream_growth >0, consistency = 2/30 approx
    assert row["improvement"] > 0
    assert row["stream_growth"] > 0
    assert np.isclose(row["consistency"], 2 / 30)
    # trend_score should be weighted sum (all components available)
    expected = 0.4 * row["improvement"] + 0.3 * row["stream_growth"] + 0.3 * row["consistency"]
    assert np.isclose(row["trend_score"], expected)


def test_missing_streams_column_renorm_weights():
    data = {
        "track_id": ["t2", "t2"],
        "artist_name": ["B", "B"],
        "date": ["2023-02-01", "2023-02-05"],
        "position": [20, 5],
        # no streams column
    }
    df = pd.DataFrame(data)
    result = song_trend_score(df, recent_days=30)
    row = result.iloc[0]
    # stream_growth should be NaN
    assert pd.isna(row["stream_growth"])
    # weights should be renormalized: improvement 0.4, consistency 0.3 -> total 0.7, normalized
    total = 0.4 + 0.3
    imp_w = 0.4 / total
    con_w = 0.3 / total
    expected = imp_w * row["improvement"] + con_w * row["consistency"]
    assert np.isclose(row["trend_score"], expected)


def test_single_observation_only_consistency():
    data = {
        "track_id": ["t3"],
        "artist_name": ["C"],
        "date": ["2023-03-15"],
        "position": [30],
        "streams": [2000],
    }
    df = pd.DataFrame(data)
    result = song_trend_score(df, recent_days=30)
    row = result.iloc[0]
    # improvement and stream_growth NaN, consistency = 1/30
    assert pd.isna(row["improvement"])
    assert pd.isna(row["stream_growth"])
    assert np.isclose(row["consistency"], 1 / 30)
    # Only consistency component should be used, weight becomes 1.0
    assert np.isclose(row["trend_score"], row["consistency"])


def test_artist_aggregation_ignores_nan_scores():
    data = {
        "track_id": ["t4", "t5", "t5"],
        "artist_name": ["D", "D", "D"],
        "date": ["2023-04-01", "2023-04-01", "2023-04-10"],
        "position": [40, 70, 30],
        "streams": [1000, 500, 2500],
    }
    df = pd.DataFrame(data)
    artist_scores = artist_trend_score(df, recent_days=30)
    # Should return one row for artist D
    assert artist_scores.shape[0] == 1
    score = artist_scores.iloc[0]["artist_trend_score"]
    assert not pd.isna(score)


def test_no_valid_dates_returns_empty():
    data = {
        "track_id": ["t6"],
        "artist_name": ["E"],
        "date": [None],
        "position": [10],
    }
    df = pd.DataFrame(data)
    result = song_trend_score(df, recent_days=30)
    expected_cols = ["track_id", "observations", "improvement", "stream_growth", "consistency", "trend_score", "unavailable_components"]
    assert list(result.columns) == expected_cols
    assert result.empty
