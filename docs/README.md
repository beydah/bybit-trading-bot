<div align="center">

<img src="./assets/banner.svg" alt="bybit-trading-bot v0.5 — Bybit V5 Futures Scanner, CCXT Router & 19-Tool MCP" width="100%" />

<br />

[![CI](https://img.shields.io/github/actions/workflow/status/beydah/bybit-trading-bot/ci.yml?branch=main&label=CI&style=flat-square)](https://github.com/beydah/bybit-trading-bot/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/beydah/bybit-trading-bot?style=flat-square)](https://github.com/beydah/bybit-trading-bot/releases)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3b82f6?style=flat-square)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-23%20v1%20routes%20%2B%20SSE-10b981?style=flat-square)](#core-capabilities)
[![MCP: 19 Tools](https://img.shields.io/badge/MCP-19%20tools-8b5cf6?style=flat-square)](#core-capabilities)
[![CCXT: 100+ Exchanges](https://img.shields.io/badge/CCXT-100%2B%20exchanges-06b6d4?style=flat-square)](#core-capabilities)
[![License: MIT](https://img.shields.io/badge/license-MIT-22c55e?style=flat-square)](../LICENSE)

<p>
  <strong>Keyless-capable Bybit V5 Linear Perpetual Futures scanner, causal non-repainting backtester &amp; paper-first multi-exchange execution console.</strong><br />
  ZigZag-Fibonacci <code>v1</code>/<code>v2</code>/<code>v3</code> + 4H ADX regime + Walk-Forward Optimizer, <strong>Bybit V5 Demo Trading</strong> (<code>BYBIT_DEMO=true</code>), <strong>CCXT</strong> router (8 featured + 100+ exchanges) with triple live-trading gate &amp; consecutive-error kill switch, <strong>19-tool MCP</strong> server, <strong>16 Prometheus metrics</strong>, <strong>Gemini 3.8 Flash</strong> evaluator, and <strong>Next.js 16</strong> console.
</p>

<p>
  <a href="#set-up-with-an-ai-agent">AI Agent Prompt</a> &nbsp;·&nbsp;
  <a href="#product-showcase">Showcase</a> &nbsp;·&nbsp;
  <a href="#system-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;·&nbsp;
  <a href="#documentation">Docs</a> &nbsp;·&nbsp;
  <a href="#risk-disclaimer">Disclaimer</a>
</p>

</div>

---

## Set up with an AI Agent

Paste this prompt into **Claude Code**, **Codex**, **Cursor**, **Antigravity**, **Copilot**, **Windsurf**, or **OpenCode** to install, verify, and start the bot safely in keyless paper/demo mode:

```text
Inspect https://github.com/beydah/bybit-trading-bot and set it up safely in paper mode:
1. Create a Python 3.11+ virtualenv, install dependencies (`pip install -e ".[dev]"`), and copy `.env.example` to `.env` keeping `EXECUTION_MODE=paper` and `LIVE_TRADING_CONFIRMED=false`.
2. Run `ruff check .`, `bandit -r src scripts -ll -q`, `pip-audit -r requirements.txt`, and `PYTHONPATH=src pytest -v tests` to verify 100% clean checks.
3. Run a deterministic synthetic v3 walk-forward check via `PYTHONPATH=src python -m bybit_scanner --mode walk-forward --symbol BTCUSDT --use-synthetic --json` before starting the API (`--mode api`) or 19-tool MCP server (`--mode mcp`).
```

---

## Product showcase

![Bybit Trading Bot demo: market chart, strategy checklist, and simulation controls](../assets/showcase/scanner-showcase.gif)

The animation uses synthetic market data.

<table>
  <tr>
    <td width="50%">
      <img src="../assets/showcase/01-live-scanner-signals.png" alt="Live Scanner Signals" width="100%">
      <br><strong>Live Scanner &amp; Signals</strong> — Multi-symbol USDT perpetual scan stream, Gemini 3.8 Flash confluence, and one-click order ticket routing.
    </td>
    <td width="50%">
      <img src="../assets/showcase/02-zigzag-fibonacci-inspector.png" alt="ZigZag Fibonacci Inspector" width="100%">
      <br><strong>ZigZag &amp; Fibonacci Inspector</strong> — Confirmed <code>HH-HL-HH</code> / <code>LL-LH-LL</code> pivot inspector with <code>1.272</code> invalidation geometry.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="../assets/showcase/03-non-repainting-backtest.png" alt="Non-Repainting Backtester" width="100%">
      <br><strong>Non-Repainting v3 Backtest &amp; WFO</strong> — Causal prefix evaluation (<code>t &ge; b_idx + zigzag_period</code>), 4H ADX regime gate, delayed entry, Chandelier trailing, and 4-fold WFO.
    </td>
    <td width="50%">
      <img src="../assets/showcase/04-streams-telemetry-settings.png" alt="Streams Telemetry and Settings" width="100%">
      <br><strong>Streams, SSE &amp; Telemetry</strong> — REST WS warm-up status, <code>confirm=true</code> heartbeats, 16 Prometheus metrics, OTel spans, and runtime tuning.
    </td>
  </tr>
  <tr>
    <td colspan="2">
      <img src="../assets/showcase/05-multi-exchange-execution.png" alt="Multi-Exchange CCXT Execution Router" width="100%">
      <br><strong>Multi-Exchange CCXT Execution &amp; RiskGuard</strong> — 8 featured venues (Bybit, Binance, OKX, Bitget, Gate.io, KuCoin, MEXC, Hyperliquid) plus 100+ dynamic CCXT IDs, paper dry-run bracket ledger, consecutive-error kill switch, and triple-gated live execution safety lock.
    </td>
  </tr>
</table>

---

## System Architecture

```mermaid
flowchart LR
    BYBIT_REST["Bybit V5 REST\n(Mainnet / Testnet / Demo)\nJittered Backoff + Fail-Fast"]
    BYBIT_WS["Bybit V5 Public & Private WS\nconfirm=true + Order/Exec Fills"]

    subgraph CORE["src/bybit_scanner/ (Python 3.11+)"]
        WS["Stream Managers\nREST Warm-Up + Heartbeat + Dedup"]
        SCAN["ScannerService\nWS-Triggered + ThreadPool REST Fallback"]
        STRAT["Strategy Engine (v1 / v2 / v3)\nAlternating ZigZag + 1h MTF + 4h ADX(14) + Chandelier"]
        BT["Causal Backtester & Walk-Forward\nt >= b_idx + zigzag_period + v3 Fine-Tune Grid"]
        RISK["RiskGuard & Kill Switch\nTriple Live Gate + ATR Sizing + Error Breaker"]
        EXEC["CCXT Execution Router\n8 Featured + 100+ CCXT + PaperLedger + orderLinkId"]
        BUS["EventBus & SSE\nReal-time signal/fill/order push"]
        DB[("SQLite WAL\nCWE-312 Sanitized Logs & Ledger")]
        AI["Gemini 3.8 Flash\nInteractions API + Quantitative Fallback"]
        OBS["Telemetry\n16 Prometheus Metrics + OTel Spans"]
    end

    API["FastAPI Control Plane\n23 /api/v1/* + SSE, /health/*, /metrics, /mcp"]
    MCP["MCP Server (19 Tools)\nstdio & Streamable HTTP"]
    WEB["Next.js 16 Zinc UI (5 Views)\n/api/v1/[...slug] Proxy + EventSource SSE"]
    CCXT["100+ CCXT Exchanges\n(Swap Futures, Spot & Bybit Demo)"]
    TG["Telegram Notifier\nLazy Polling & Commands"]

    BYBIT_REST --> WS
    BYBIT_REST --> SCAN
    BYBIT_WS <--> WS
    WS -->|confirm=true| SCAN
    SCAN --> STRAT --> DB
    SCAN -->|optional auto_execute| RISK
    BT --> STRAT
    RISK --> EXEC --> DB
    EXEC -->|live/demo gated| CCXT
    SCAN --> BUS
    EXEC --> BUS
    SCAN --> TG
    API --> SCAN
    API --> BT
    API --> AI
    API --> WS
    API --> EXEC
    API --> BUS
    API --> OBS
    API <--> DB
    MCP --> SCAN
    MCP --> BT
    MCP --> AI
    MCP --> EXEC
    WEB <--> API
```

---

## Core Capabilities

### 1. Bybit V5 Event-Driven WS + Demo Trading & Resilient REST Client
- **Keyless Public & Demo V5 Client** (`src/bybit_scanner/market/bybit_client.py`): Supports Mainnet, Testnet (`BYBIT_TESTNET=true`), and **Bybit Demo Trading** (`BYBIT_DEMO=true` → `api-demo.bybit.com` / `wss://stream-demo.bybit.com/v5/private`).
- **Smart Retry & Rate-Limit Backoff**: Retries transient `retCode` `10002`/`10006`/`10018` and network failures with jittered exponential backoff (honoring `X-Bapi-Limit-Reset-Timestamp` when present) while failing fast on deterministic client rejections (`10001`, `10003`, `10004`, `110007`).
- **Confirmed-Candle WS Triggering & Private Fills** (`stream_manager.py`, `private_ws.py`, `scanner_service.py`): Pre-loads up to `250` closed REST bars via `warmup_kline_buffers()`, triggers scans strictly on `confirm=true`, and streams authenticated private `order`/`execution` fills with 30s state reconciliation.

### 2. Algorithm v3 Strategy, Causal MTF / 4H Regime & Walk-Forward Optimizer
- **Strategy `v1` / `v2` / `v3`** (`src/bybit_scanner/strategy/zigzag_fib.py`, `regime.py`, `v3_profiles.py`):
  - **`v1` (Legacy)**: Symmetric pivots (`detect_zigzag_v1`), ordered Fibonacci chain (`0.382 -> 0.5 -> 0.618 -> 0.786 -> 1.0`), and `1.272` stop-loss.
  - **`v2`**: Strictly alternating confirmed pivots (`detect_alternating_zigzag`), setup freshness (`max_setup_age_bars=40`), post-`B` pullback into `0.382-0.786`, momentum + `EMA50` alignment, `ATR14`-padded `1.272` stop-loss, and `risk_reward >= 1.5`.
  - **`v3` (Default)**: Layers causal **4H macro trend + Wilder `ADX(14)` gate**, local `ATR%` volatility bounds, **descending buy-delay / ascending sell-delay** confirmation trigger, per-symbol dynamic `v3` profiles, and **`+1.5R` breakeven + `3.2 * ATR14` Chandelier trailing stop**.
- **Causal Backtester & Walk-Forward Suite** (`backtester.py`, `walk_forward.py`): Sliding-window `O(N * W)` backtester enforcing `t >= b_idx + zigzag_period` and conservative stop-loss-before-take-profit intrabar ordering, plus 2D sensitivity matrix and rolling non-overlapping IS → OOS folds.

### 3. CCXT Multi-Exchange Execution Router, RiskGuard & Kill Switch
- **8 Featured Profiles + 100+ CCXT Exchanges** (`execution/profiles.py`, `ccxt_router.py`): Native profiles for `bybit` (with `orderLinkId` idempotency + `enable_demo_trading`), `binance`, `okx`, `bitget`, `gate`, `kucoin`, `mexc`, and `hyperliquid` (USDC), plus 100+ dynamic CCXT venues.
- **Paper-First Ledger & Idempotency** (`execution/paper_ledger.py`): Defaults to `EXECUTION_MODE=paper` with SQLite `execution_orders` / `execution_positions` and `client_order_id` replay deduplication.
- **Triple Live Gate, ATR Sizing & Kill Switch** (`execution/risk_guard.py`): Live routing requires `EXECUTION_MODE=live`, `LIVE_TRADING_CONFIRMED=true`, and venue credentials; enforces fixed-fractional & ATR volatility position sizing (`compute_atr_position_sizing`), daily realized loss cutoff (`MAX_DAILY_LOSS_USD`), and an automatic **consecutive-error kill switch** (`MAX_CONSECUTIVE_ERRORS=5`) that halts new risk while keeping `reduce_only` exits open.
- **CWE-312 Log Hygiene** (`core/logging_utils.py`): Automatically redacts API keys, secrets, Bearer headers, `X-BAPI-SIGN`, and Telegram tokens before persisting logs to SQLite or writing Python log records.

### 4. FastAPI `/api/v1` + SSE, 19-Tool MCP Server, Gemini 3.8 Flash & Next.js 16 UI
- **FastAPI Control Plane**: `/health/live`, `/health/ready`, `/metrics` (**16** `scanner_*` Prometheus metrics), `/mcp` (Streamable HTTP), and `/api/v1/*` + SSE protected by constant-time `API_SECRET_KEY` validation.
- **19-Tool MCP Server** (`interfaces/mcp/server.py`): Independent of `interfaces.api` (zero circular imports), exposing 19 tools for scanning, backtesting, walk-forward analysis, reconciliation, private WS control, v3 symbol profiles, and execution.
- **Gemini 3.8 Flash Evaluator** (`integrations/gemini_evaluator.py`): Structured JSON confluence evaluation with deterministic quantitative fallback when `GEMINI_API_KEY` is unset.
- **Next.js 16 `shadcn/ui` Zinc Console** (`web/`): 5 interactive views (`Scanner`, `Inspector`, `Backtest`, `Telemetry`, `Execution`) with live SSE and offline snapshot fallback.

---

## Quickstart

### Keyless Public V5 & Paper/Demo Setup (Python `.venv`)
```bash
git clone https://github.com/beydah/bybit-trading-bot.git
cd bybit-trading-bot
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# Optional: set BYBIT_DEMO=true in .env to use Bybit Demo Trading (api-demo.bybit.com)
```

Run an immediate deterministic synthetic `v3` walk-forward optimization:
```bash
PYTHONPATH=src python -m bybit_scanner --mode walk-forward --symbol BTCUSDT --use-synthetic --json
```

### Start FastAPI Control Plane (`:8000`) & 19-Tool MCP Server (`stdio`)
```bash
PYTHONPATH=src python -m bybit_scanner --mode api --host 0.0.0.0 --port 8000
# Or stdio MCP server for IDE/agent clients:
PYTHONPATH=src python -m bybit_scanner --mode mcp
```

### Start Next.js 16 Control Plane (`:3219`) or Docker Stack
```bash
npm --prefix web install
npm --prefix web run dev

# Or Docker + Prometheus (:9090) + Grafana (:3001):
docker compose --profile observability up -d --build
```

---

## Documentation

| Document | Scope |
| :------- | :---- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | `src/bybit_scanner/` layout, `v1`/`v2`/`v3` + 4H ADX regime, causal backtester & WFO, CCXT router, RiskGuard kill switch, 16-metric telemetry, 19-tool MCP, and Next.js proxy flow. |
| [DEPLOYMENT.md](DEPLOYMENT.md) | `.venv` CLI modes, `.env` reference (incl. `BYBIT_DEMO` & `MAX_CONSECUTIVE_ERRORS`), Docker/Dokploy, Prometheus/Grafana stack, and CI/CD. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Local dev setup, `ruff`, `bandit`, `pip-audit`, zero-warning `pytest`, `npm --prefix web run build`, and PR conventions. |
| [SECURITY.md](SECURITY.md) | Supply-chain pin (`ccxt<4.5.65` / `orjson` CVE mitigation), CWE-312 log redaction, triple live gate, consecutive-error kill switch, SQL allowlists, `API_SECRET_KEY`, and disclosure policy. |
| [LICENSE](../LICENSE) | MIT License terms. |

---

## Risk Disclaimer

> **For educational and research purposes only — not financial advice.**
> Automated cryptocurrency and perpetual futures trading carries substantial risk of capital loss due to leverage, slippage, liquidity gaps, and exchange/API downtime. Backtested and paper/demo results never guarantee future live performance. Always validate in `EXECUTION_MODE=paper` and `BYBIT_DEMO=true` before risking real capital. You are solely responsible for your API keys, risk limits, and trading decisions.
