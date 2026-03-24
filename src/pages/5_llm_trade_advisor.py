import hashlib
import hmac
import json
import os
import time
from decimal import ROUND_DOWN, Decimal, InvalidOperation
from typing import Any

import altair as alt
import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

st.title("🤖 LLM Trade Advisor — BTC/USDT Spot")
st.write(
    "BTCUSDT Spot chart, LLM trade hint, market BUY/SELL, and wallet overview.\n\n"
    "⚠️ *Educational demo — **not** investment advice.*"
)

SYMBOL = "BTCUSDT"
ACCOUNT_TYPE = os.getenv("BYBIT_ACCOUNT_TYPE", "UNIFIED")
BYBIT_BASE = os.getenv("BYBIT_BASE_URL", "https://api.bybit.com")

EP_KLINE = f"{BYBIT_BASE}/v5/market/kline"
EP_TICKERS = f"{BYBIT_BASE}/v5/market/tickers"
EP_INSTR = f"{BYBIT_BASE}/v5/market/instruments-info"
EP_ORDER = f"{BYBIT_BASE}/v5/order/create"
EP_WALLET_BAL = f"{BYBIT_BASE}/v5/account/wallet-balance"

_DEFAULT_FILTERS: dict[str, Any] = {
    "base_step": Decimal("0.00000001"),
    "base_decimals": 8,
    "quote_step": Decimal("0.01"),
    "quote_decimals": 2,
    "min_order_qty": Decimal("0"),
    "min_order_amt": Decimal("5"),
}


# ── HTTP helpers ──────────────────────────────────────────────────────────────


def _http_get(url: str, params: dict[str, Any], timeout: int = 10) -> dict[str, Any]:
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def _http_post(url: str, data: str, headers: dict[str, str], timeout: int = 10) -> dict[str, Any]:
    r = requests.post(url, data=data, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


# ── Bybit auth ────────────────────────────────────────────────────────────────


def _sign_headers_post(
    api_key: str, api_secret: str, payload_str: str, recv_window: str = "5000"
) -> dict[str, str]:
    ts = str(int(time.time() * 1000))
    prehash = ts + api_key + recv_window + payload_str
    sign = hmac.new(api_secret.encode(), prehash.encode(), hashlib.sha256).hexdigest()
    return {
        "X-BAPI-API-KEY": api_key,
        "X-BAPI-TIMESTAMP": ts,
        "X-BAPI-RECV-WINDOW": recv_window,
        "X-BAPI-SIGN": sign,
        "Content-Type": "application/json",
    }


def _signed_get(url: str, params: dict[str, Any], recv_window: str = "5000") -> dict[str, Any]:
    api_key = os.getenv("BYBIT_API_KEY")
    api_secret = os.getenv("BYBIT_API_SECRET")
    if not api_key or not api_secret:
        return {"retCode": -1, "retMsg": "BYBIT_API_KEY/SECRET not set"}

    pr = requests.PreparedRequest()
    pr.prepare_url(url, params)
    query_str = pr.url.split("?", 1)[1] if pr.url and "?" in pr.url else ""  # type: ignore[union-attr]

    ts = str(int(time.time() * 1000))
    prehash = ts + api_key + recv_window + query_str
    sign = hmac.new(api_secret.encode(), prehash.encode(), hashlib.sha256).hexdigest()
    headers = {
        "X-BAPI-API-KEY": api_key,
        "X-BAPI-TIMESTAMP": ts,
        "X-BAPI-RECV-WINDOW": recv_window,
        "X-BAPI-SIGN": sign,
    }
    r = requests.get(pr.url, headers=headers, timeout=10)
    r.raise_for_status()
    return r.json()


# ── Decimal helpers ───────────────────────────────────────────────────────────


def _parse_precision_value(s: str) -> tuple[Decimal, int]:
    """Parse Bybit precision strings: '0.000001' or '6' → (step, decimals)."""
    if not s:
        return Decimal("0.00000001"), 8
    try:
        if "." in s or s.startswith("0"):
            step = Decimal(s)
            decimals = max(0, -step.as_tuple().exponent)
        else:
            decimals = int(s)
            step = Decimal(1).scaleb(-decimals)
        return step, decimals
    except (InvalidOperation, ValueError):
        return Decimal("0.00000001"), 8


def _round_to_step_down(value: Decimal, step: Decimal) -> Decimal:
    if step <= 0:
        return value
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


def _fmt_to_step(value: Decimal, step: Decimal) -> str:
    decimals = max(0, -step.as_tuple().exponent)
    return f"{value:.{decimals}f}"


# ── Bybit data fetchers ───────────────────────────────────────────────────────


@st.cache_data(ttl=60 * 5, show_spinner=False)
def fetch_klines(symbol: str, interval: str, limit: int = 200) -> pd.DataFrame:
    params = {"category": "spot", "symbol": symbol, "interval": interval, "limit": limit}
    payload = _http_get(EP_KLINE, params)
    if payload.get("retCode") != 0:
        raise RuntimeError(payload.get("retMsg", "Bybit kline error"))
    cols = ["timestamp", "open", "high", "low", "close", "volume", "turnover"]
    df = pd.DataFrame(payload["result"]["list"], columns=cols)
    df = df.astype({c: "float" for c in cols[1:]})
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df.sort_values("timestamp")


@st.cache_data(ttl=30, show_spinner=False)
def fetch_ticker_last(symbol: str) -> Decimal:
    params = {"category": "spot", "symbol": symbol}
    payload = _http_get(EP_TICKERS, params)
    if payload.get("retCode") != 0 or "result" not in payload:
        raise RuntimeError(payload.get("retMsg", "Bybit tickers error"))
    lst = payload["result"].get("list", [])
    if not lst:
        raise RuntimeError("Empty tickers list")
    return Decimal(str(lst[0]["lastPrice"]))


@st.cache_data(ttl=60 * 60, show_spinner=False)
def get_spot_filters(symbol: str) -> dict[str, Any]:
    params = {"category": "spot", "symbol": symbol}
    data = _http_get(EP_INSTR, params)
    if data.get("retCode") != 0 or not data.get("result", {}).get("list"):
        raise RuntimeError(data.get("retMsg", "instruments-info unavailable"))
    lot = data["result"]["list"][0].get("lotSizeFilter", {}) or {}
    base_step, base_decimals = _parse_precision_value(str(lot.get("basePrecision", "0.000001")))
    quote_step, quote_decimals = _parse_precision_value(str(lot.get("quotePrecision", "0.01")))
    return {
        "base_step": base_step,
        "base_decimals": base_decimals,
        "quote_step": quote_step,
        "quote_decimals": quote_decimals,
        "min_order_qty": Decimal(str(lot.get("minOrderQty") or "0")),
        "min_order_amt": Decimal(str(lot.get("minOrderAmt") or "0")),
    }


def get_wallet_balances_all() -> list[dict[str, Any]]:
    data = _signed_get(EP_WALLET_BAL, {"accountType": ACCOUNT_TYPE})
    if data.get("retCode") != 0:
        return []
    coins = []
    for acc in data.get("result", {}).get("list", []):
        for c in acc.get("coin", []):
            wallet = Decimal(str(c.get("walletBalance") or "0"))
            equity = Decimal(str(c.get("equity") or "0"))
            usd = Decimal(str(c.get("usdValue") or "0"))
            if wallet > 0 or equity > 0:
                coins.append(
                    {
                        "coin": c.get("coin"),
                        "walletBalance": wallet,
                        "equity": equity,
                        "usdValue": usd,
                    }
                )
    return sorted(coins, key=lambda x: x["usdValue"], reverse=True)


# ── LLM advice ────────────────────────────────────────────────────────────────


def ask_openai_for_trade(symbol: str, df: pd.DataFrame) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "Set OPENAI_API_KEY to enable LLM advice."
    try:
        recent = df.tail(100)[["timestamp", "open", "high", "low", "close", "volume"]].copy()
        recent["timestamp"] = recent["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
        candles = recent.to_dict(orient="records")

        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a concise crypto trading assistant. "
                        "Respond with BUY, SELL, or HOLD and a brief justification (<15 words)."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Recent OHLCV candles for {symbol} (most recent last):\n"
                        f"```json\n{json.dumps(candles, default=str)}\n```\n"
                        "What is your recommendation?"
                    ),
                },
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"OpenAI error: {e}"


# ── Trading ───────────────────────────────────────────────────────────────────


def place_spot_market_buy_usdt(
    usdt_amount: Decimal, quote_step: Decimal
) -> tuple[bool, str, dict[str, Any]]:
    api_key = os.getenv("BYBIT_API_KEY")
    api_secret = os.getenv("BYBIT_API_SECRET")
    if not api_key or not api_secret:
        return False, "BYBIT_API_KEY/SECRET not set.", {}

    qty_str = _fmt_to_step(_round_to_step_down(usdt_amount, quote_step), quote_step)
    payload = {
        "category": "spot",
        "symbol": SYMBOL,
        "side": "Buy",
        "orderType": "Market",
        "timeInForce": "IOC",
        "qty": qty_str,
    }
    payload_str = json.dumps(payload, separators=(",", ":"))
    headers = _sign_headers_post(api_key, api_secret, payload_str)
    try:
        data = _http_post(EP_ORDER, payload_str, headers)
        if data.get("retCode") == 0:
            return True, f"✅ Order accepted. ID: {data['result']['orderId']}", data
        err = {"payload": payload, "bybit": data}
        return False, f"❌ Bybit {data.get('retCode')}: {data.get('retMsg')}", err
    except Exception as e:
        return False, f"Request error: {e}", {"payload": payload}


def place_spot_market_sell_btc(
    btc_qty: Decimal, base_step: Decimal
) -> tuple[bool, str, dict[str, Any]]:
    api_key = os.getenv("BYBIT_API_KEY")
    api_secret = os.getenv("BYBIT_API_SECRET")
    if not api_key or not api_secret:
        return False, "BYBIT_API_KEY/SECRET not set.", {}

    qty_str = _fmt_to_step(_round_to_step_down(btc_qty, base_step), base_step)
    payload = {
        "category": "spot",
        "symbol": SYMBOL,
        "side": "Sell",
        "orderType": "Market",
        "timeInForce": "IOC",
        "qty": qty_str,
    }
    payload_str = json.dumps(payload, separators=(",", ":"))
    headers = _sign_headers_post(api_key, api_secret, payload_str)
    try:
        data = _http_post(EP_ORDER, payload_str, headers)
        if data.get("retCode") == 0:
            return True, f"✅ Order accepted. ID: {data['result']['orderId']}", data
        err = {"payload": payload, "bybit": data}
        return False, f"❌ Bybit {data.get('retCode')}: {data.get('retMsg')}", err
    except Exception as e:
        return False, f"Request error: {e}", {"payload": payload}


# ── UI ────────────────────────────────────────────────────────────────────────

INTERVAL_MAP = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1d": "D"}

col_a, col_b = st.columns(2)
with col_a:
    interval_label = st.selectbox("Interval", list(INTERVAL_MAP.keys()), index=3)
with col_b:
    limit = st.slider("Periods", 50, 1000, 200, step=50)

btn_fetch = st.button("📈 Fetch / Refresh Klines", use_container_width=True)
btn_refresh = st.button("🔄 Refresh balances & price", use_container_width=True)

if btn_fetch:
    with st.spinner("Fetching candles and asking LLM…"):
        df_prices = fetch_klines(SYMBOL, INTERVAL_MAP[interval_label], limit)
        st.session_state["df_prices"] = df_prices
        st.session_state["suggestion"] = ask_openai_for_trade(SYMBOL, df_prices)
        try:
            st.session_state["spot_filters"] = get_spot_filters(SYMBOL)
        except Exception as e:
            st.session_state["spot_filters"] = _DEFAULT_FILTERS
            st.warning(f"Symbol filters unavailable ({e}). Using safe defaults.")

if btn_refresh:
    try:
        st.session_state["balances"] = get_wallet_balances_all()
    except Exception as e:
        st.error(f"Balance fetch failed: {e}")
    try:
        st.session_state["latest_price"] = fetch_ticker_last(SYMBOL)
    except Exception as e:
        st.error(f"Price fetch failed: {e}")

# populate defaults on first load
if "latest_price" not in st.session_state:
    try:
        st.session_state["latest_price"] = fetch_ticker_last(SYMBOL)
    except Exception:
        st.session_state["latest_price"] = Decimal("0")
if "balances" not in st.session_state:
    st.session_state["balances"] = []

# ── Main content ──────────────────────────────────────────────────────────────

if "df_prices" in st.session_state:
    df_prices = st.session_state["df_prices"]
    suggestion: str = st.session_state.get("suggestion", "—")
    latest_price = Decimal(str(st.session_state.get("latest_price", Decimal("0"))))
    filters: dict[str, Any] = st.session_state.get("spot_filters", _DEFAULT_FILTERS)

    base_step: Decimal = filters["base_step"]
    quote_step: Decimal = filters["quote_step"]
    min_order_qty: Decimal = filters["min_order_qty"]
    min_order_amt: Decimal = max(filters["min_order_amt"], Decimal("5"))

    st.subheader("BTCUSDT — price chart")
    chart = (
        alt.Chart(df_prices)
        .mark_line(color="#6C63FF")
        .encode(
            x=alt.X("timestamp:T", title="Time"),
            y=alt.Y("close:Q", title="Close (USDT)"),
            tooltip=[
                alt.Tooltip("timestamp:T", title="Time"),
                alt.Tooltip("close:Q", title="USDT", format=",.2f"),
            ],
        )
        .properties(height=400)
    )
    st.altair_chart(chart, use_container_width=True)
    st.metric("Last price (USDT)", f"{float(latest_price):,.2f}")

    # LLM suggestion
    st.subheader("LLM suggestion")
    lower = suggestion.lower()
    if lower.startswith("buy"):
        st.success(suggestion)
    elif lower.startswith("sell"):
        st.error(suggestion)
    else:
        st.info(suggestion)

    # Wallet
    st.subheader("💰 Wallet")
    balances: list[dict[str, Any]] = st.session_state.get("balances", [])
    if balances:
        df_bal = pd.DataFrame(
            [
                {
                    "Coin": b["coin"],
                    "Wallet": float(b["walletBalance"]),
                    "Equity": float(b["equity"]),
                    "USD Value": float(b["usdValue"]),
                }
                for b in balances
            ]
        )
        st.dataframe(df_bal, use_container_width=True, height=260)
        st.caption(f"Total (USD): {df_bal['USD Value'].sum():,.2f}")
        wallet_map = {b["coin"]: b for b in balances}
        btc_bal: Decimal = wallet_map.get("BTC", {"walletBalance": Decimal("0")})["walletBalance"]
        usdt_bal: Decimal = wallet_map.get("USDT", {"walletBalance": Decimal("0")})["walletBalance"]
    else:
        st.info("Click **🔄 Refresh balances & price** to load your wallet.")
        btc_bal = usdt_bal = Decimal("0")

    _ = usdt_bal  # available for future use

    # Trading
    st.subheader("🛒 Trade")
    buy_col, sell_col = st.columns(2)

    with buy_col:
        default_buy = max(Decimal("10"), min_order_amt)
        buy_usdt = st.number_input(
            "BUY amount (USDT)",
            min_value=float(min_order_amt),
            value=float(default_buy),
            step=float(filters["quote_step"]),
            format="%.2f",
            key="buy_usdt_amt",
        )
        if st.button("✅ BUY BTC (Market)", use_container_width=True, key="btn_buy"):
            usdt_amt = _round_to_step_down(Decimal(str(buy_usdt)), quote_step)
            if usdt_amt < min_order_amt:
                st.error(f"Below minimum: {usdt_amt} < {min_order_amt} USDT")
            else:
                ok, msg, resp = place_spot_market_buy_usdt(usdt_amt, quote_step)
                st.write(msg)
                if not ok:
                    st.json(resp)

    with sell_col:
        default_sell = float(btc_bal) if btc_bal > 0 else 0.001
        sell_btc = st.number_input(
            "SELL quantity (BTC)",
            min_value=float(filters["base_step"]),
            value=default_sell,
            step=float(filters["base_step"]),
            format="%.8f",
            key="sell_btc_qty",
        )
        if st.button("❌ SELL BTC (Market)", use_container_width=True, key="btn_sell"):
            btc_qty = _round_to_step_down(Decimal(str(sell_btc)), base_step)
            if btc_qty <= 0:
                st.error("Quantity must be > 0.")
            elif min_order_qty > 0 and btc_qty < min_order_qty:
                st.error(f"Below minimum qty: {btc_qty} < {min_order_qty} BTC")
            else:
                notional = btc_qty * latest_price if latest_price > 0 else Decimal("0")
                if notional < min_order_amt:
                    min_amt_f = float(min_order_amt)
                    st.error(f"Below minimum notional: {float(notional):.4f} < {min_amt_f} USDT")
                else:
                    ok, msg, resp = place_spot_market_sell_btc(btc_qty, base_step)
                    st.write(msg)
                    if not ok:
                        st.json(resp)

    with st.expander("Raw OHLCV data"):
        st.dataframe(df_prices.tail(200), use_container_width=True)

else:
    st.info("Click **📈 Fetch / Refresh Klines** to load data.")

st.caption(
    "Data: Bybit V5 API · LLM: OpenAI GPT-4o-mini · "
    "Klines cached 5 min · Price cached 30 s · **Not financial advice.**"
)
