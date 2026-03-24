import altair as alt
import pandas as pd
import streamlit as st

st.title("📊 CSV Explorer")
st.write("Upload a CSV file to preview, summarize, and visualize it interactively.")

uploaded = st.file_uploader("Choose a CSV file", type=["csv"])

if uploaded:
    df = pd.read_csv(uploaded)

    st.subheader("Preview")
    rows = st.slider("Rows to display", 5, min(100, len(df)), 10)
    st.dataframe(df.head(rows), use_container_width=True)

    st.subheader("Summary statistics")
    summary = df.describe(include="all").T.astype(str)
    st.dataframe(summary, use_container_width=True)

    numeric_cols = df.select_dtypes("number").columns.tolist()
    if numeric_cols:
        st.subheader("Histogram")
        col = st.selectbox("Numeric column", numeric_cols)
        bins = st.slider("Bins", 5, 100, 30)
        chart = (
            alt.Chart(df)
            .mark_bar(color="#6C63FF")
            .encode(
                alt.X(f"{col}:Q", bin=alt.Bin(maxbins=bins), title=col),
                alt.Y("count()", title="Count"),
                tooltip=["count()"],
            )
        )
        st.altair_chart(chart, use_container_width=True)
    else:
        st.info("No numeric columns found for histogram.")
else:
    st.info("Upload a CSV file to get started.")
