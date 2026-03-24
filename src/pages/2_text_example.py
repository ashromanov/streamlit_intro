from collections import Counter

import altair as alt
import pandas as pd
import streamlit as st

st.title("📝 Interactive Text Analyzer")
st.write("Paste any text and click **Analyze** to see statistics and word frequencies.")

text_input = st.text_area("Enter your text here 👇", height=250)
analyze = st.button("Analyze", type="primary")

if analyze and text_input.strip():
    words = text_input.lower().split()
    word_counts = Counter(words)

    st.subheader("Stats")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Characters", len(text_input))
    c2.metric("Words", len(words))
    c3.metric("Unique words", len(word_counts))
    c4.metric("Lines", len(text_input.splitlines()))

    most_common = pd.DataFrame(word_counts.most_common(20), columns=["word", "count"])

    with st.expander("Top 20 words", expanded=True):
        st.dataframe(most_common, use_container_width=True)

    st.subheader("Frequency chart")
    chart = (
        alt.Chart(most_common)
        .mark_bar()
        .encode(
            x=alt.X("word:N", sort="-y", title="Word"),
            y=alt.Y("count:Q", title="Count"),
            tooltip=["word", "count"],
            color=alt.value("#6C63FF"),
        )
    )
    st.altair_chart(chart, use_container_width=True)

elif analyze:
    st.warning("Please enter some text first.")
else:
    st.info("Awaiting text input — click **Analyze** when ready.")
