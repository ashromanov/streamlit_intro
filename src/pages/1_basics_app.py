import time

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.title("🧱 Streamlit Basics")
st.write(
    "Core building blocks: **text**, **widgets**, **layout**, and **charts**. "
    "Every interaction re-runs this script from top to bottom."
)

# ── Text ──────────────────────────────────────────────────────────────────────
st.header("Text elements")
st.subheader("st.write renders almost anything")
st.code("st.write('Hello, *Streamlit*!')")
st.write("Hello, *Streamlit*!")

# ── Widgets ───────────────────────────────────────────────────────────────────
st.header("Widgets")
if st.button("Press me"):
    st.success("Button clicked! Streamlit re-runs the whole script on every interaction.")

number = st.slider("Pick a number", 0, 100, 42)
st.write(f"You selected **{number}**, its square is **{number**2}**.")

# ── Layout ────────────────────────────────────────────────────────────────────
st.header("Layout: columns")
col1, col2 = st.columns(2)
with col1:
    st.metric("Current number", number, delta=number - 42)
with col2:
    placeholder = st.empty()
    for i in range(101):
        placeholder.progress(i)
        time.sleep(0.005)

# ── Charts ────────────────────────────────────────────────────────────────────
st.header("Charts")
chart_data = pd.DataFrame(np.random.randn(20, 3), columns=["a", "b", "c"])

st.write("Native line chart:")
st.line_chart(chart_data)

st.write("Same data as an Altair area chart:")
area = (
    alt.Chart(chart_data.reset_index())
    .transform_fold(["a", "b", "c"], as_=["Series", "Value"])
    .mark_area(opacity=0.3)
    .encode(
        x="index:Q",
        y="Value:Q",
        color="Series:N",
    )
)
st.altair_chart(area, use_container_width=True)

st.caption("🎉 You've just walked through the core Streamlit primitives.")
