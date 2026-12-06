-- =====================================================================
-- Step 3: SQL analytical queries (run in a SQL Worksheet after the notebook)
-- =====================================================================
USE WAREHOUSE COMPUTE_WH;
USE DATABASE SPOTIFY_DB;
USE SCHEMA SPOTIFY_DB.ANALYTICS;

-- Q1: Genre leaderboard: rank genres by average popularity (min 500 tracks)
SELECT TRACK_GENRE,
       COUNT(*)                               AS TRACKS,
       ROUND(AVG(POPULARITY), 1)              AS AVG_POP,
       ROUND(AVG(IFF(EXPLICIT, 1, 0)) * 100, 1) AS PCT_EXPLICIT,
       RANK() OVER (ORDER BY AVG(POPULARITY) DESC) AS POP_RANK
FROM SILVER_TRACKS
GROUP BY TRACK_GENRE
HAVING COUNT(*) >= 500
ORDER BY POP_RANK
LIMIT 15;

-- Q2: The most popular track in each genre (window function + QUALIFY)
SELECT TRACK_GENRE, TRACK_NAME, PRIMARY_ARTIST, POPULARITY
FROM SILVER_TRACKS
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRACK_GENRE ORDER BY POPULARITY DESC, TRACK_NAME) = 1
ORDER BY POPULARITY DESC
LIMIT 20;

-- Q3: Do mood and explicit content affect popularity?
SELECT MOOD, EXPLICIT,
       COUNT(*)                     AS TRACKS,
       ROUND(AVG(POPULARITY), 1)    AS AVG_POP,
       ROUND(AVG(IS_HIT) * 100, 1)  AS PCT_HITS
FROM SILVER_TRACKS
GROUP BY MOOD, EXPLICIT
ORDER BY AVG_POP DESC;

-- Q4: Which audio features move with popularity? (Pearson correlation)
SELECT ROUND(CORR(POPULARITY, DANCEABILITY), 3)     AS DANCEABILITY,
       ROUND(CORR(POPULARITY, ENERGY), 3)           AS ENERGY,
       ROUND(CORR(POPULARITY, VALENCE), 3)          AS VALENCE,
       ROUND(CORR(POPULARITY, LOUDNESS), 3)         AS LOUDNESS,
       ROUND(CORR(POPULARITY, ACOUSTICNESS), 3)     AS ACOUSTICNESS,
       ROUND(CORR(POPULARITY, INSTRUMENTALNESS), 3) AS INSTRUMENTALNESS,
       ROUND(CORR(POPULARITY, DURATION_MIN), 3)     AS DURATION_MIN
FROM SILVER_TRACKS;

-- Q5: Top artists with at least 10 unique tracks
SELECT PRIMARY_ARTIST, TRACKS, AVG_POPULARITY, MAX_POPULARITY
FROM GOLD_ARTIST_SUMMARY
WHERE TRACKS >= 10
ORDER BY AVG_POPULARITY DESC
LIMIT 15;

-- Q6: Popularity by song length bucket
SELECT CASE WHEN DURATION_MIN < 2 THEN '< 2 min'
            WHEN DURATION_MIN < 3 THEN '2-3 min'
            WHEN DURATION_MIN < 4 THEN '3-4 min'
            WHEN DURATION_MIN < 5 THEN '4-5 min'
            ELSE '5+ min' END        AS LENGTH_BUCKET,
       COUNT(*)                      AS TRACKS,
       ROUND(AVG(POPULARITY), 1)     AS AVG_POP
FROM SILVER_TRACKS
GROUP BY LENGTH_BUCKET
ORDER BY MIN(DURATION_MIN);
