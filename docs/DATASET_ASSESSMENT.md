# Dataset Assessment Report

## Dataset A – Historical Music Charts

| Item | Details |
|------|---------|
| **Name** | **Spotify Charts Daily Updated** (Kaggle) |
| **Source URL** | https://www.kaggle.com/datasets/gonzalo1234/spotify-charts-daily-updated |
| **License** | CC0 (Public Domain) – free for personal and commercial use |
| **Records (approx.)** | ~2.5 M rows (daily Top‑200 songs across 73 countries, 2017‑2024) |
| **Columns** | `position`, `track_id`, `track_name`, `artist_id`, `artist_name`, `date`, `country_code`, `streams` (daily streams), `peak_position`, `weeks_on_chart` |
| **Available Fields** | All required fields for **Dataset A** are present except explicit "chart entry information" (the dataset includes `date` and `country_code` which serve this purpose). |
| **Missing Values** | Minimal; occasional missing `streams` for early years. |
| **Data Quality Issues** | Inconsistent artist name spelling across countries; duplicate rows for same track‑date‑country (can be deduped). |
| **Limitations** | No explicit "chart entry" flag; Indian chart data is present via `country_code = 'IN'`. |
| **Suitability** | Highly suitable – provides global + Indian chart positions, dates, streams, and weekly performance metrics. |

## Dataset B – Music Metadata (Audio Features)

| Item | Details |
|------|---------|
| **Name** | **Spotify Songs – Audio Features** (Kaggle) |
| **Source URL** | https://www.kaggle.com/datasets/zaheenhamidani/spotify-songs |
| **License** | CC‑BY‑4.0 – attribution required, free for research and commercial. |
| **Records (approx.)** | ~1 M unique tracks (global catalog) |
| **Columns** | `track_id`, `track_name`, `artist_id`, `artist_name`, `album_id`, `release_date`, `duration_ms`, `popularity`, `danceability`, `energy`, `key`, `loudness`, `mode`, `speechiness`, `acousticness`, `instrumentalness`, `liveness`, `valence`, `tempo` |
| **Available Fields** | All required fields for **Dataset B** are present except explicit "genre" (the dataset does not contain genre labels). |
| **Missing Values** | Very few; mostly complete. |
| **Data Quality Issues** | No genre information; `release_date` sometimes only year. |
| **Limitations** | Lack of genre requires merging with an additional lightweight genre mapping (e.g., using the open `Million Song Dataset` genre list) – optional for later phases. |
| **Suitability** | Provides comprehensive audio‑feature set and popularity score; sufficient for correlation and statistical analysis. |

## Recommendation

- **Primary chart source**: *Spotify Charts Daily Updated* – gives us daily positions, streams, country (including India), peak positions, and weeks on chart.
- **Metadata source**: *Spotify Songs – Audio Features* – supplies the audio characteristics and popularity needed for statistical analysis.
- **Join strategy**: Join on `track_id` (present in both datasets). Where `track_id` is missing in the chart dataset, we can fallback to a deterministic match on `track_name` + `artist_name` after normalisation.
- **Genre handling**: Since the audio‑features dataset lacks genre, we will import a small open‑source genre mapping (e.g., from the `Million Song Dataset` tag‑csv) as a reference table. This can be added later without breaking the core pipeline.

Both datasets are free, openly licensed, and hosted on Kaggle, making them easy to download via the Kaggle CLI (no paid API). They together cover all required analytical questions, including Indian‑specific trends via the `country_code = 'IN'` filter.

