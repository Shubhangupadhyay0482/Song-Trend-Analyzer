# Cleaning Log

=== Starting synthetic data cleaning pipeline ===
Backup of processed data created at C:\Users\Shubhang\Documents\Muisc trend analyzer\Song-Trend-Analyzer\data\processed\processed_backup_20261127223501
Artists cleaned: {'dataset': 'artists', 'rows_original': 121, 'rows_clean': 120, 'duplicates_removed': 1, 'missing_filled': {'monthly_listeners': 4, 'followers': 1}, 'text_standardised': {'artist_name': 5}}
Tracks cleaned: {'dataset': 'tracks', 'rows_original': 500, 'rows_clean': 500, 'duplicates_removed': 0, 'release_date_invalid': 4, 'text_standardised': {'track_name': 7}, 'numeric_conversion_errors': {'popularity_score': 0}}
Audio features cleaned: {'dataset': 'audio_features', 'rows_original': 500, 'rows_clean': 500, 'duplicates_removed': 0, 'numeric_conversion_errors': {'danceability': 0, 'energy': 0, 'loudness': 0, 'speechiness': 0, 'acousticness': 0, 'instrumentalness': 0, 'liveness': 0, 'valence': 0, 'tempo': 0, 'key': 0, 'mode': 0, 'time_signature': 0}, 'numeric_clipped': {'danceability': 0, 'energy': 0, 'loudness': 0, 'speechiness': 0, 'acousticness': 0, 'instrumentalness': 0, 'liveness': 0, 'valence': 0, 'tempo': 0}, 'missing_imputed': {'danceability': 9, 'energy': 4}}
Countries copied unchanged.
Daily charts raw rows: 146000
Removed 0 rows missing chart_date or country_code
Removed 5 rows with invalid country_code
Converted 3 negative streams to NaN
Streams imputed: 746, still missing: 0
No duplicate chart_entry_id found
Daily charts cleaned: {'dataset': 'daily_charts', 'rows_original': 146000, 'rows_clean': 145995, 'removed_missing': 0, 'invalid_country_fk_removed': 5, 'negative_streams_converted': 3, 'streams_imputed': 746, 'streams_unresolved': 0, 'duplicate_chart_id_removed': 0}