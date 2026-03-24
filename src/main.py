import streamlit as st

st.set_page_config(
    page_title="Streamlit Intro",
    page_icon="⚡",
    layout="centered",
)

st.title("⚡ Streamlit Intro")
st.caption("A progressive tour from hello-world to a live crypto trading advisor.")

st.markdown(
    """
    **👈 Pick a demo from the sidebar** to get started.

    Each page builds on the last — work through them in order or jump to whatever interests you.
    """
)

st.divider()

pages = [
    ("🧱", "Basics", "Text elements, widgets, layout columns, and charts."),
    ("📝", "Text Analyzer", "Count words, find top terms, visualize frequencies."),
    ("📊", "CSV Explorer", "Upload any CSV and inspect it with histograms and stats."),
    ("🚀", "Live Crypto Dashboard", "Real-time prices, caching, tabs, and session state."),
    ("🤖", "LLM Trade Advisor", "Bybit klines + OpenAI GPT → BUY / SELL / HOLD."),
]

for icon, title, desc in pages:
    with st.container(border=True):
        st.markdown(f"**{icon} {title}**")
        st.caption(desc)

st.divider()
st.markdown(
    "Built with [Streamlit](https://streamlit.io) · "
    "[Source on GitHub](https://github.com/your-username/streamlit-intro)"
)
