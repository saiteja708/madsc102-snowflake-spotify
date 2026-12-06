# Streamlit in Snowflake dashboard (Workspaces / Container Runtime)
# Snowsight -> Create -> Streamlit App -> paste this file -> Run
import streamlit as st
import altair as alt

st.set_page_config(page_title="Spotify Tracks Analytics", layout="wide")

conn = st.connection("snowflake")
session = conn.session()


@st.cache_data(show_spinner="Loading tracks…")
def load_tracks():
    return session.sql("""
        SELECT TRACK_ID, TRACK_NAME, PRIMARY_ARTIST, TRACK_GENRE, POPULARITY, POPULARITY_TIER,
               EXPLICIT, MOOD, MODE_LABEL, DANCEABILITY, ENERGY, VALENCE, TEMPO, DURATION_MIN
        FROM SPOTIFY_DB.ANALYTICS.SILVER_TRACKS
    """).to_pandas()


df = load_tracks()

st.title("🎧 Spotify Tracks Analytics")
st.caption("Kaggle Spotify Tracks dataset · cleaned with Snowpark · SPOTIFY_DB.ANALYTICS.SILVER_TRACKS")

# ---------------- Filters ----------------
with st.sidebar:
    st.header("Filters")
    genre_rank = df.groupby("TRACK_GENRE")["POPULARITY"].mean().sort_values(ascending=False)
    genres = st.multiselect("Genres", genre_rank.index.tolist(), default=genre_rank.index[:10].tolist())
    pop_min, pop_max = st.slider("Popularity range", 0, 100, (0, 100))
    explicit = st.radio("Explicit content", ["All", "Explicit only", "Clean only"])
    moods = st.multiselect("Mood", sorted(df["MOOD"].unique()), default=sorted(df["MOOD"].unique()))

f = df[df["TRACK_GENRE"].isin(genres or genre_rank.index.tolist())
       & df["POPULARITY"].between(pop_min, pop_max)
       & df["MOOD"].isin(moods)]
if explicit == "Explicit only":
    f = f[f["EXPLICIT"]]
elif explicit == "Clean only":
    f = f[~f["EXPLICIT"]]

if f.empty:
    st.warning("No tracks match these filters.")
    st.stop()

# ---------------- KPIs ----------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Tracks", f"{f['TRACK_ID'].nunique():,}")
k2.metric("Artists", f"{f['PRIMARY_ARTIST'].nunique():,}")
k3.metric("Avg popularity", f"{f['POPULARITY'].mean():.1f}")
k4.metric("% explicit", f"{f['EXPLICIT'].mean() * 100:.1f}%")

# ---------------- Charts ----------------
c1, c2 = st.columns(2)

with c1:
    st.subheader("Average popularity by genre")
    g = f.groupby("TRACK_GENRE", as_index=False).agg(AVG_POP=("POPULARITY", "mean"), TRACKS=("TRACK_ID", "count"))
    st.altair_chart(alt.Chart(g).mark_bar().encode(
        x=alt.X("AVG_POP:Q", title="Average popularity"),
        y=alt.Y("TRACK_GENRE:N", sort="-x", title=None),
        tooltip=["TRACK_GENRE", alt.Tooltip("AVG_POP:Q", format=".1f"), "TRACKS"]))

with c2:
    st.subheader("Energy vs danceability by mood")
    sample = f.sample(min(len(f), 3000), random_state=1)
    st.altair_chart(alt.Chart(sample).mark_circle(size=25, opacity=0.5).encode(
        x=alt.X("DANCEABILITY:Q", title="Danceability"),
        y=alt.Y("ENERGY:Q", title="Energy"),
        color=alt.Color("MOOD:N", title="Mood"),
        tooltip=["TRACK_NAME", "PRIMARY_ARTIST", "TRACK_GENRE", "POPULARITY"]).interactive())

c3, c4 = st.columns(2)

with c3:
    st.subheader("Popularity tier mix per mood")
    m = f.groupby(["MOOD", "POPULARITY_TIER"], as_index=False).size()
    st.altair_chart(alt.Chart(m).mark_bar().encode(
        x=alt.X("MOOD:N", title=None),
        y=alt.Y("size:Q", stack="normalize", title="Share of tracks"),
        color=alt.Color("POPULARITY_TIER:N", title="Tier"),
        tooltip=["MOOD", "POPULARITY_TIER", "size"]))

with c4:
    st.subheader("Song length distribution")
    st.altair_chart(alt.Chart(f[f["DURATION_MIN"] <= 10]).mark_bar().encode(
        x=alt.X("DURATION_MIN:Q", bin=alt.Bin(step=0.25), title="Duration (minutes)"),
        y=alt.Y("count():Q", title="Tracks")))

st.subheader("Top 20 tracks in current selection")
st.dataframe(
    f.drop_duplicates("TRACK_ID").nlargest(20, "POPULARITY")[
        ["TRACK_NAME", "PRIMARY_ARTIST", "TRACK_GENRE", "POPULARITY", "MOOD", "EXPLICIT", "DURATION_MIN"]],
    hide_index=True)
