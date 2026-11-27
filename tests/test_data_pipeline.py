"""tests/test_data_pipeline.py
Basic unit tests for data loading, cleaning, validation, and statistical analysis.
These tests use the provided dummy CSV in data/raw/dummy_charts.csv so they run without real Kaggle data.
"""
import pathlib
import pandas as pd
import numpy as np

from src.data_loader import load_csv, inspect_schema
from src.data_cleaner import clean_dataset
from src.statistical_analysis import correlation_analysis, position_streams_regression, binary_category_t_test

DATA_DIR = pathlib.Path(r'c:\Users\Shubhang\Documents\Muisc trend analyzer\Song-Trend-Analyzer\data\raw')
DUMMY_CSV = DATA_DIR / 'dummy_charts.csv'

def test_load_csv_and_schema():
    df = load_csv(DUMMY_CSV)
    assert not df.empty
    schema = inspect_schema(df)
    # Expect known columns from dummy file
    for col in ["track_id", "track_name", "artist_name", "position", "date", "country_code", "streams", "peak_position", "weeks_on_chart"]:
        assert col in schema['columns']

def test_clean_dataset_returns_summary():
    df = load_csv(DUMMY_CSV)
    cleaned, summary = clean_dataset(df)
    # Should be a DataFrame and dict
    assert isinstance(cleaned, pd.DataFrame)
    assert isinstance(summary, dict)
    # Duplicates removed count should be 0 for dummy data
    assert summary.get('duplicates_removed') == 0

def test_correlation_analysis_basic():
    # Create simple synthetic data with known correlation
    df = pd.DataFrame({
        'feature1': [1, 2, 3, 4, 5],
        'feature2': [5, 4, 3, 2, 1],
        'popularity': [10, 20, 30, 40, 50]
    })
    corr_series, fig = correlation_analysis(df, ['feature1', 'feature2'], target_col='popularity')
    # feature1 should have positive correlation ~1, feature2 negative ~-1
    assert np.isclose(corr_series['feature1'], 1.0, atol=1e-6)
    assert np.isclose(corr_series['feature2'], -1.0, atol=1e-6)
    assert fig is not None

def test_position_streams_regression():
    df = pd.DataFrame({
        'position': [1, 2, 3, 4, 5],
        'streams': [500, 400, 300, 200, 100]
    })
    model, fig = position_streams_regression(df)
    # Coefficient should be negative (higher position number -> lower streams)
    assert model.params['position'] < 0
    assert fig is not None

def test_binary_category_t_test():
    df = pd.DataFrame({
        'category': ['A'] * 5 + ['B'] * 5,
        'streams': [100, 110, 120, 130, 140, 200, 210, 220, 230, 240]
    })
    result = binary_category_t_test(df, 'category')
    assert 'p_value' in result
    assert 'cohens_d' in result
    assert result['group_labels'] == ['A', 'B'] or result['group_labels'] == ['B', 'A']
