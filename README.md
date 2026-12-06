# Spotify Tracks Analytics on Snowflake
**MADSC102 Unlocking the Power of Big Data · Final Exam** · *sai teja*

An end-to-end analytics project on **Snowflake**:
- Kaggle CSV ingestion into a stage and a raw table
- cleaning with **Snowpark Python**
- bronze / silver / gold tables
- SQL analysis and notebook exploration
- a **Streamlit** dashboard
- **Bonus:** a scheduled **Snowflake Task** and a **Snowpark ML** model

## Dataset
[Spotify Tracks Dataset (Kaggle)](https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset): ~114,000 rows across 114 genres. Each track has a popularity score (0–100) and audio features such as danceability, energy, valence and tempo.

**Data source option:** B (Kaggle CSV). Snowflake trial accounts don't allow outbound network calls, so the API option wasn't possible on this platform.

## Architecture
```
dataset.csv ──upload──▶ @SPOTIFY_STAGE ──COPY INTO──▶ RAW_TRACKS            (bronze: all STRING)
                                                         │  Snowpark: trim, try_cast, filter,
                                                         │  dedupe, derived columns
                                                         ▼
                                                   SILVER_TRACKS             (clean, typed)
                              ┌──────────────────────────┼──────────────────────────┐
                              ▼                          ▼                          ▼
                     GOLD_GENRE_SUMMARY         GOLD_ARTIST_SUMMARY        GOLD_HIT_PREDICTIONS (ML)
                              └────────────── Streamlit dashboard ───────────────────┘

REFRESH_SPOTIFY_TASK (daily, 07:00) ──▶ CALL REFRESH_SPOTIFY_PIPELINE()
      = COPY INTO (loads only new files) + rebuild silver & gold
```

## Files
| File | Purpose |
|---|---|
| `01_setup_and_ingest.sql` | Warehouse, database, file format, stages, raw table, `COPY INTO`, checks |
| `02-spotify-analysis.ipynb` | Snowflake notebook: Snowpark cleaning, gold tables, exploration, 4 SQL queries, ML model, stored procedure + Task |
| `03_analysis_queries.sql` | 6 SQL analytical queries (window functions, QUALIFY, CORR, CASE) |
| `streamlit_app.py` | Streamlit in Snowflake dashboard: 4 filters, 4 KPIs, 4 charts, top-tracks table |
| `screenshots/` | Load result, query results, dashboard, task history, ML scores |

## How to run
1. Run `01_setup_and_ingest.sql` up to `LIST`. Upload the unzipped `dataset.csv` to `SPOTIFY_STAGE`, then run the rest.
2. Upload `02-spotify-analysis.ipynb` to Workspaces, connect it (role ACCOUNTADMIN, warehouse COMPUTE_WH) and click **Run**.
3. Run `03_analysis_queries.sql` in a worksheet.
4. **Create → Streamlit App** (SPOTIFY_DB.ANALYTICS, COMPUTE_WH), paste in `streamlit_app.py` and click **Run**.

## Data cleaning rules (Snowpark)
- Trimmed text and lower-cased genres. Numeric columns are cast with `try_cast`, so bad values become NULL instead of failing the job.
- Dropped rows with a missing ID, name or artist, popularity outside 0–100, or zero duration or tempo.
- Removed duplicate (track, genre) rows. A song can legitimately sit in several genres.
- Derived columns: `DURATION_MIN`, `PRIMARY_ARTIST`, `ARTIST_COUNT`, `MODE_LABEL`, `MOOD` (from valence × energy), `POPULARITY_TIER`, `IS_HIT` (popularity ≥ 60).

## Bonus components
- **Automation:** the Python stored procedure `REFRESH_SPOTIFY_PIPELINE` loads new files and rebuilds silver and gold. A daily Snowflake Task (`REFRESH_SPOTIFY_TASK`) runs it.
- **Machine learning:** a Snowpark ML `RandomForestClassifier` predicts whether a track is a hit from its audio features. It uses one row per track, an 80/20 split and balanced class weights, because only 10.9% of tracks are hits.

## Key findings
- **Cleaning:** 114,000 raw rows → 113,392 clean rows (608 removed as invalid or duplicate).
- **Most popular genres:** pop-film (avg popularity 59.3), k-pop (57.0), chill (53.7) and sad (52.4), each with ~1,000 tracks.
- **Explicit tracks are more popular in every mood.** Sad / low-energy explicit tracks average 44.5 popularity vs 33.5 for clean ones, and 26.5% of them are hits vs 11.6%.
- **Mood matters less than explicitness:** the biggest clean group, Happy / Energetic (39,259 tracks), averages only 32.2.
- **Audio features barely predict popularity:** every correlation with popularity is weak (|r| < 0.1). The strongest positive is loudness (+0.048) and the strongest negative is instrumentalness (−0.095).
- **ML model:** hits are rare (10.9% of 89,583 unique tracks). The Random Forest reached recall 0.703 (it finds 70% of real hits), but precision is only 0.177, giving F1 0.283 and accuracy 0.619. Audio features alone can't reliably separate hits from non-hits; artist fame, marketing and playlists matter more.
