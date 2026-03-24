import altair as alt
import pandas as pd
import requests
import streamlit as st

st.title("🚀 Live Crypto Dashboard")
st.write("Advanced Streamlit patterns: live API calls, `@st.cache_data`, tabs, and session state.")

COINS = {
    "Bitcoin (BTC)": "bitcoin",
    "Ethereum (ETH)": "ethereum",
    "Dogecoin (DOGE)": "dogecoin",
}


@st.cache_data(ttl=300, show_spinner=False)
def get_market_chart(coin_id: str, days: int) -> pd.DataFrame:
    """Fetch historical price data from the CoinGecko public API (cached 5 min)."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    r = requests.get(url, params={"vs_currency": "usd", "days": days}, timeout=10)
    r.raise_for_status()
    prices = pd.DataFrame(r.json()["prices"], columns=["timestamp", "price"])
    prices["timestamp"] = pd.to_datetime(prices["timestamp"], unit="ms")
    return prices


with st.sidebar:
    st.header("⚙️ Settings")
    coin_name = st.selectbox("Cryptocurrency", list(COINS.keys()))
    days = st.select_slider("Days of history", options=[1, 7, 14, 30, 90, 180, 365], value=7)
    refresh = st.button("🔄 Refresh data")

coin_id = COINS[coin_name]

if "prices" not in st.session_state or refresh:
    with st.spinner("Fetching data…"):
        try:
            st.session_state["prices"] = get_market_chart(coin_id, days)
        except Exception as e:
            st.error(f"CoinGecko API error: {e}")
            st.stop()

prices_df: pd.DataFrame = st.session_state["prices"]
latest_price: float = prices_df["price"].iloc[-1]

st.metric(label=f"{coin_name} — latest price (USD)", value=f"${latest_price:,.2f}")

tab_chart, tab_data = st.tabs(["📈 Chart", "🧮 Raw data"])

with tab_chart:
    chart = (
        alt.Chart(prices_df)
        .mark_line(color="#6C63FF")
        .encode(
            x=alt.X("timestamp:T", title="Time"),
            y=alt.Y("price:Q", title="Price (USD)"),
            tooltip=[
                alt.Tooltip("timestamp:T", title="Time"),
                alt.Tooltip("price:Q", title="USD", format=",.2f"),
            ],
        )
        .properties(width="container")
    )
    st.altair_chart(chart, use_container_width=True)

with tab_data:
    st.dataframe(prices_df.tail(200), use_container_width=True)

st.caption("Data source: CoinGecko API — cached for 5 minutes.")
