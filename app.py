
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# -------------------- PAGE CONFIG --------------------
st.set_page_config(
    page_title="Song Trend Analyzer",
    page_icon="🎵",
    layout="wide"
)

st.title("🎵 Song Trend Analyzer")
st.caption("Music Streaming Trends Analysis | Academic project using synthetic data")


# -------------------- LOAD DATA --------------------
DATA_PATH = Path(__file__).parent / "data" / "processed" / "synthetic"


@st.cache_data
def load_data():
    artists = pd.read_csv(DATA_PATH / "artists.csv")
    tracks = pd.read_csv(DATA_PATH / "tracks.csv")
    countries = pd.read_csv(DATA_PATH / "countries.csv")
    charts = pd.read_csv(DATA_PATH / "daily_charts.csv")
    audio = pd.read_csv(DATA_PATH / "audio_features.csv")

    charts["chart_date"] = pd.to_datetime(
        charts["chart_date"], errors="coerce"
    )

    data = charts.merge(tracks, on="track_id", how="left")

    data = data.merge(
        artists[["artist_id", "artist_name", "primary_genre"]],
        on="artist_id",
        how="left"
    )

    data = data.merge(
        countries[["country_code", "country_name", "region"]],
        on="country_code",
        how="left"
    )

    data = data.merge(audio, on="track_id", how="left")

    data["streams"] = pd.to_numeric(data["streams"], errors="coerce")
    data["chart_position"] = pd.to_numeric(
        data["chart_position"], errors="coerce"
    )

    return data, artists, tracks, countries, audio


try:
    df, artists, tracks, countries, audio = load_data()
except Exception as error:
    st.error(f"Could not load project datasets: {error}")
    st.info(
        "Check that all five CSV files are inside "
        "data/processed/synthetic/"
    )
    st.stop()


# -------------------- SIDEBAR FILTERS --------------------
st.sidebar.header("Dashboard Filters")

genres = sorted(df["genre"].dropna().astype(str).unique())
selected_genres = st.sidebar.multiselect(
    "Select Genre",
    genres,
    default=genres
)

country_options = (
    df[["country_code", "country_name"]]
    .dropna(subset=["country_code"])
    .drop_duplicates()
    .sort_values("country_name")
)

country_labels = {
    row["country_code"]: (
        f'{row["country_name"]} ({row["country_code"]})'
        if pd.notna(row["country_name"])
        else str(row["country_code"])
    )
    for _, row in country_options.iterrows()
}

selected_countries = st.sidebar.multiselect(
    "Select Country",
    options=list(country_labels.keys()),
    default=list(country_labels.keys()),
    format_func=lambda code: country_labels[code]
)

min_date = df["chart_date"].min()
max_date = df["chart_date"].max()

if pd.notna(min_date) and pd.notna(max_date):
    date_range = st.sidebar.date_input(
        "Chart Date Range",
        value=(min_date.date(), max_date.date()),
        min_value=min_date.date(),
        max_value=max_date.date()
    )
else:
    date_range = None


# -------------------- APPLY FILTERS --------------------
filtered = df.copy()

if selected_genres:
    filtered = filtered[filtered["genre"].isin(selected_genres)]
else:
    filtered = filtered.iloc[0:0]

if selected_countries:
    filtered = filtered[
        filtered["country_code"].isin(selected_countries)
    ]
else:
    filtered = filtered.iloc[0:0]

if date_range and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[
        filtered["chart_date"].between(
            pd.Timestamp(start_date),
            pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        )
    ]


# -------------------- KPI SECTION --------------------
st.subheader("📊 Key Performance Indicators")

total_streams = filtered["streams"].sum()
total_tracks = filtered["track_id"].nunique()
total_artists = filtered["artist_id"].nunique()
total_countries = filtered["country_code"].nunique()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Streams", f"{total_streams:,.0f}")
col2.metric("Tracks", f"{total_tracks:,}")
col3.metric("Artists", f"{total_artists:,}")
col4.metric("Countries", f"{total_countries:,}")

st.divider()


if filtered.empty:
    st.warning("No data found for the selected filters. Please change your filters.")
    st.stop()


# -------------------- TOP TRACKS --------------------
st.subheader("🏆 Top 10 Songs by Total Streams")

top_tracks = (
    filtered.groupby("track_name", as_index=False)["streams"]
    .sum()
    .sort_values("streams", ascending=False)
    .head(10)
)

fig_top = px.bar(
    top_tracks.sort_values("streams"),
    x="streams",
    y="track_name",
    orientation="h",
    title="Top 10 Most Streamed Songs",
    labels={"streams": "Total Streams", "track_name": "Song"}
)
st.plotly_chart(fig_top, use_container_width=True)


# -------------------- GENRE ANALYSIS --------------------
left, right = st.columns(2)

with left:
    st.subheader("🎸 Streams by Genre")

    genre_data = (
        filtered.groupby("genre", as_index=False)["streams"]
        .sum()
        .sort_values("streams", ascending=False)
    )

    fig_genre = px.pie(
        genre_data,
        names="genre",
        values="streams",
        title="Genre-wise Streaming Share",
        hole=0.35
    )
    st.plotly_chart(fig_genre, use_container_width=True)

with right:
    st.subheader("🌍 Country-wise Streams")

    country_data = (
        filtered.groupby("country_name", as_index=False)["streams"]
        .sum()
        .sort_values("streams", ascending=False)
    )

    fig_country = px.bar(
        country_data,
        x="country_name",
        y="streams",
        title="Total Streams by Country",
        labels={
            "country_name": "Country",
            "streams": "Total Streams"
        }
    )
    st.plotly_chart(fig_country, use_container_width=True)


# -------------------- MONTHLY TREND --------------------
st.subheader("📈 Monthly Streaming Trends")

monthly_data = filtered.dropna(subset=["chart_date"]).copy()
monthly_data["month"] = monthly_data["chart_date"].dt.to_period("M").astype(str)

monthly_data = (
    monthly_data.groupby("month", as_index=False)["streams"]
    .sum()
    .sort_values("month")
)

fig_monthly = px.line(
    monthly_data,
    x="month",
    y="streams",
    markers=True,
    title="Monthly Total Streams",
    labels={"month": "Month", "streams": "Total Streams"}
)
st.plotly_chart(fig_monthly, use_container_width=True)


# -------------------- AUDIO FEATURE ANALYSIS --------------------
st.subheader("🎧 Audio Feature Analysis")

feature_columns = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo"
]

available_features = [
    column for column in feature_columns
    if column in filtered.columns
    and filtered[column].notna().any()
]

if available_features:
    feature_choice = st.selectbox(
        "Choose an audio feature",
        available_features
    )

    feature_data = (
        filtered.groupby("track_name", as_index=False)
        .agg(
            feature_value=(feature_choice, "mean"),
            total_streams=("streams", "sum")
        )
        .dropna()
    )

    fig_feature = px.scatter(
        feature_data,
        x="feature_value",
        y="total_streams",
        hover_name="track_name",
        title=f"{feature_choice.title()} vs Total Streams",
        labels={
            "feature_value": feature_choice.title(),
            "total_streams": "Total Streams"
        }
    )
    st.plotly_chart(fig_feature, use_container_width=True)
else:
    st.info("Audio feature values are not available for this selection.")


# -------------------- TOP TRACKS TABLE --------------------
st.subheader("📋 Top Songs Data")

table_data = (
    filtered.groupby(
        ["track_name", "artist_name", "genre"],
        as_index=False
    )
    .agg(
        total_streams=("streams", "sum"),
        average_chart_position=("chart_position", "mean")
    )
    .sort_values("total_streams", ascending=False)
    .head(20)
)

table_data["average_chart_position"] = (
    table_data["average_chart_position"].round(1)
)

st.dataframe(table_data, use_container_width=True, hide_index=True)

csv_data = table_data.to_csv(index=False).encode("utf-8")

st.download_button(
    "⬇️ Download Top Songs CSV",
    data=csv_data,
    file_name="top_songs_analysis.csv",
    mime="text/csv"
)


# -------------------- FOOTER --------------------
st.divider()
st.caption(
    "Note: This academic project uses synthetic/simulated music data. "
    "The results are for data analytics demonstration and do not represent "
    "actual Spotify or other streaming-platform statistics."
)
