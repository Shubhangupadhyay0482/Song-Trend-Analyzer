"""src/statistical_analysis.py
Utility module providing reusable statistical analysis functions for the Song Trend Analyzer project.
All functions are pure (no side‑effects) and operate on a cleaned pandas DataFrame produced by ``src.data_cleaner``.
The module purpose is to be imported from notebooks or scripts; it does **not** perform any I/O itself.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any
# Attempt to import scipy.stats; fallback to statsmodels if unavailable
try:
    import scipy.stats as stats
except ImportError:
    from statsmodels.stats.weightstats import ttest_ind as stats_ttest_ind
    # Define a minimal namespace with required functions
    class _StatsFallback:
        @staticmethod
        def pearsonr(x, y):
            # Compute Pearson correlation using numpy
            r = np.corrcoef(x, y)[0, 1]
            # Approximate p-value using scipy formula is complex; return nan
            return r, np.nan
        @staticmethod
        def ttest_ind(a, b, equal_var=False):
            # Use statsmodels ttest_ind
            tstat, pval, _ = stats_ttest_ind(a, b, usevar='pooled' if equal_var else 'unequal')
            return tstat, pval
    stats = _StatsFallback
import statsmodels.api as sm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------------------------------------------------------------------
# Helper: safe plot creation – returns the matplotlib Figure object.
# ---------------------------------------------------------------------------
def _make_figure() -> plt.Figure:
    fig = plt.figure(figsize=(10, 6))
    return fig

# ---------------------------------------------------------------------------
# 1. Correlation matrix between audio features and a target metric (e.g. popularity or streams)
# ---------------------------------------------------------------------------
def correlation_analysis(
    df: pd.DataFrame,
    feature_cols: List[str],
    target_col: str = "popularity",
) -> Tuple[pd.DataFrame, plt.Figure]:
    """Calculate Pearson correlation coefficients between *feature_cols* and *target_col*.

    Parameters
    ----------
    df: DataFrame – cleaned dataset containing the columns.
    feature_cols: list of column names that hold numeric audio features.
    target_col: column name of the metric to correlate against (default ``popularity``).

    Returns
    -------
    tuple (corr_series, figure)
        *corr_series* – pandas Series indexed by feature name, values are Pearson r.
        *figure* – Matplotlib Figure containing a bar plot of the correlations.

    Notes
    -----
    - Rows with NaN in either the feature or the target are dropped pair‑wise.
    - If a column is missing, it is ignored and a warning is printed.
    """
    available_features = [c for c in feature_cols if c in df.columns]
    if not available_features:
        raise ValueError("None of the requested feature columns exist in the DataFrame.")
    if target_col not in df.columns:
        raise ValueError(f"Target column '{target_col}' not found in the DataFrame.")

    corr_values: Dict[str, float] = {}
    for col in available_features:
        sub = df[[col, target_col]].dropna()
        if sub.empty:
            corr = np.nan
        else:
            corr, _ = stats.pearsonr(sub[col], sub[target_col])
        corr_values[col] = corr

    corr_series = pd.Series(corr_values).sort_values(ascending=False)

    # Plot
    fig = _make_figure()
    ax = fig.add_subplot(111)
    sns.barplot(x=corr_series.values, y=corr_series.index, orient="h", ax=ax)
    ax.set_xlabel("Pearson r")
    ax.set_title(f"Correlation with {target_col}")
    fig.tight_layout()
    return corr_series, fig

# ---------------------------------------------------------------------------
# 2. Relationship between chart position and streams – simple linear regression
# ---------------------------------------------------------------------------
def position_streams_regression(
    df: pd.DataFrame,
    position_col: str = "position",
    streams_col: str = "streams",
) -> Tuple[sm.regression.linear_model.RegressionResultsWrapper, plt.Figure]:
    """Fit an OLS regression of *streams* on *position* (lower rank = better).

    Returns the fitted statsmodels result object and a scatter‑with‑fit‑line figure.
    """
    if position_col not in df.columns or streams_col not in df.columns:
        raise ValueError("Required columns missing for regression.")
    data = df[[position_col, streams_col]].dropna()
    if data.empty:
        raise ValueError("No data available after dropping missing values.")
    X = sm.add_constant(data[position_col])
    y = data[streams_col]
    model = sm.OLS(y, X).fit()

    # Plot
    fig = _make_figure()
    ax = fig.add_subplot(111)
    sns.scatterplot(x=position_col, y=streams_col, data=data, ax=ax)
    # regression line
    xs = np.linspace(data[position_col].min(), data[position_col].max(), 100)
    ys = model.params["const"] + model.params[position_col] * xs
    ax.plot(xs, ys, color="red", label="OLS fit")
    ax.set_xlabel("Chart position (1 = best)")
    ax.set_ylabel("Streams")
    ax.set_title("Streams vs. Chart Position")
    ax.legend()
    fig.tight_layout()
    return model, fig

# ---------------------------------------------------------------------------
# 3. Artist‑level performance summary
# ---------------------------------------------------------------------------
def artist_performance_summary(
    df: pd.DataFrame,
    artist_col: str = "artist_name",
    position_col: str = "position",
    streams_col: str = "streams",
) -> pd.DataFrame:
    """Aggregate average position and total streams per artist.

    Returns a DataFrame with columns ``artist_name``, ``avg_position``, ``total_streams``,
    ``song_count`` sorted by ``total_streams`` descending.
    """
    cols = {artist_col, position_col, streams_col}
    missing = cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    agg = (
        df.groupby(artist_col)
        .agg(
            avg_position=(position_col, "mean"),
            total_streams=(streams_col, "sum"),
            song_count=(position_col, "count"),
        )
        .reset_index()
    )
    agg = agg.sort_values("total_streams", ascending=False)
    return agg

# ---------------------------------------------------------------------------
# 4. Song longevity – number of distinct chart weeks per track
# ---------------------------------------------------------------------------
def song_longevity(df: pd.DataFrame, track_id_col: str = "track_id", date_col: str = "date") -> pd.DataFrame:
    """Compute how many distinct chart dates each track appears on.

    Returns a DataFrame with ``track_id`` and ``weeks_on_chart`` (int).
    """
    if track_id_col not in df.columns or date_col not in df.columns:
        raise ValueError("Required columns missing for longevity calculation.")
    weeks = (
        df.dropna(subset=[track_id_col, date_col])
        .groupby(track_id_col)[date_col]
        .nunique()
        .reset_index()
        .rename(columns={date_col: "weeks_on_chart"})
    )
    return weeks

# ---------------------------------------------------------------------------
# 5. Time‑series trend of a numeric metric (e.g. average streams per day)
# ---------------------------------------------------------------------------
def time_series_trend(
    df: pd.DataFrame,
    date_col: str = "date",
    metric_col: str = "streams",
    freq: str = "W",
) -> Tuple[pd.DataFrame, plt.Figure]:
    """Resample the metric by *freq* (default weekly) and fit a linear trend.

    Returns a DataFrame with the resampled metric and a figure showing the series and trend line.
    """
    if date_col not in df.columns or metric_col not in df.columns:
        raise ValueError("Required columns missing for time‑series analysis.")
    ts = (
        df[[date_col, metric_col]]
        .dropna()
        .set_index(date_col)
        .sort_index()
        .resample(freq)
        .mean()
        .dropna()
    )
    if ts.empty:
        raise ValueError("Resampled series is empty – not enough data.")
    # Linear trend using OLS on numeric index
    ts = ts.reset_index()
    ts["ordinal"] = pd.to_numeric(ts[date_col].astype("int64"))
    X = sm.add_constant(ts["ordinal"])
    model = sm.OLS(ts[metric_col], X).fit()

    fig = _make_figure()
    ax = fig.add_subplot(111)
    ax.plot(ts[date_col], ts[metric_col], marker="o", label="Average per period")
    # trend line
    xs = ts["ordinal"]
    ys = model.params["const"] + model.params["ordinal"] * xs
    ax.plot(ts[date_col], ys, color="red", label="Linear trend")
    ax.set_xlabel("Date")
    ax.set_ylabel(metric_col)
    ax.set_title(f"Time‑series of {metric_col}")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    return ts, fig

# ---------------------------------------------------------------------------
# 6. Simple hypothesis test – does a binary categorical variable affect a numeric target?
# ---------------------------------------------------------------------------
def binary_category_t_test(
    df: pd.DataFrame,
    category_col: str,
    target_col: str = "streams",
) -> Dict[str, Any]:
    """Perform an independent two‑sample t‑test between two groups defined by *category_col*.

    The function expects *category_col* to contain exactly two distinct, non‑null values.
    Returns a dictionary with the test statistic, p‑value, confidence interval and effect size (Cohen's d).
    """
    if category_col not in df.columns or target_col not in df.columns:
        raise ValueError("Required columns missing for t‑test.")
    clean = df[[category_col, target_col]].dropna()
    groups = clean[category_col].unique()
    if len(groups) != 2:
        raise ValueError("Category column must have exactly two distinct values for a binary t‑test.")
    grp1 = clean[clean[category_col] == groups[0]][target_col]
    grp2 = clean[clean[category_col] == groups[1]][target_col]
    t_stat, p_val = stats.ttest_ind(grp1, grp2, equal_var=False)
    # Cohen's d
    diff = grp1.mean() - grp2.mean()
    pooled_sd = np.sqrt(((grp1.std() ** 2) + (grp2.std() ** 2)) / 2)
    cohens_d = diff / pooled_sd if pooled_sd != 0 else np.nan
    # 95% CI for difference of means (approximate)
    se = np.sqrt(grp1.var() / len(grp1) + grp2.var() / len(grp2))
    ci_low = diff - 1.96 * se
    ci_high = diff + 1.96 * se
    return {
        "group_labels": groups.tolist(),
        "t_statistic": t_stat,
        "p_value": p_val,
        "cohens_d": cohens_d,
        "mean_difference": diff,
        "confidence_interval": (ci_low, ci_high),
    }

# ---------------------------------------------------------------------------
# 7. Effect size for correlation (Pearson r to r^2)
# ---------------------------------------------------------------------------
def correlation_effect_size(r: float) -> float:
    """Convert Pearson correlation coefficient to coefficient of determination (r²)."""
    if pd.isna(r):
        return np.nan
    return r ** 2

"""End of statistical_analysis module."""
