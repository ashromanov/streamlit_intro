# ⚡ Streamlit Intro

> A progressive, hands-on tour of Streamlit — from hello-world widgets to a live
> crypto trading advisor powered by an LLM.

![Python](https://img.shields.io/badge/python-3.13-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/streamlit-1.40+-red?logo=streamlit&logoColor=white)
![uv](https://img.shields.io/badge/package%20manager-uv-blueviolet)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Pages

| # | Page | What you'll learn |
|---|------|-------------------|
| 1 | 🧱 **Basics** | `st.write`, sliders, columns, `st.metric`, line charts, Altair |
| 2 | 📝 **Text Analyzer** | Text input, `Counter`, bar charts, `st.expander` |
| 3 | 📊 **CSV Explorer** | File upload, `pd.describe`, histograms, `st.dataframe` |
| 4 | 🚀 **Live Crypto Dashboard** | `@st.cache_data`, `st.session_state`, tabs, live REST API |
| 5 | 🤖 **LLM Trade Advisor** | Bybit V5 API, HMAC signing, OpenAI chat completions, market orders |

---

## Quick start

### Local (uv)

```bash
git clone https://github.com/your-username/streamlit-intro.git
cd streamlit-intro

uv sync
uv run streamlit run src/main.py
```

Open <http://localhost:8501>.

### Docker

```bash
docker build -t streamlit-intro .
docker run --rm -p 8501:8501 --env-file .env streamlit-intro
```

---

## Environment variables

Copy `.env.example` to `.env` and fill in the values for page 5:

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | For LLM advice | — | OpenAI API key |
| `BYBIT_API_KEY` | For trading | — | Bybit API key |
| `BYBIT_API_SECRET` | For trading | — | Bybit API secret |
| `BYBIT_ACCOUNT_TYPE` | No | `UNIFIED` | Bybit account type |
| `BYBIT_BASE_URL` | No | `https://api.bybit.com` | Bybit base URL |

Pages 1–4 require no keys. Page 5 gracefully degrades without them (chart-only mode).

---

## Stack

- **Framework:** [Streamlit](https://streamlit.io) 1.40+
- **Python:** 3.13 · **Package manager:** [uv](https://github.com/astral-sh/uv)
- **Charts:** [Altair](https://altair-viz.github.io/) 5
- **Data:** pandas 2, NumPy
- **APIs:** CoinGecko (page 4), Bybit V5 (page 5), OpenAI gpt-4o-mini (page 5)
- **Container:** Docker multi-stage, `python:3.13-slim-bookworm`, non-root user

---

## Project structure

```
streamlit-intro/
├── .streamlit/
│   └── config.toml          # Dark theme, #6C63FF accent
├── src/
│   ├── main.py              # Landing page
│   └── pages/
│       ├── 1_basics_app.py
│       ├── 2_text_example.py
│       ├── 3_table_example.py
│       ├── 4_advanced_demo.py
│       └── 5_llm_trade_advisor.py
├── .env.example
├── Dockerfile
└── pyproject.toml
```

---

> ⚠️ Page 5 places **real market orders** when Bybit credentials are present.
> Use testnet keys or small amounts. This is an educational demo — **not financial advice**.
