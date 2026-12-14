# Security Policy

## Secret Boundary, CWE-312 Log Redaction & Data Hygiene

- **Environment-Only Credentials**: Exchange API credentials (`BYBIT_MAIN_API_KEY`, `BYBIT_MAIN_SECRET_KEY`, `<EXCHANGE>_API_KEY`, `<EXCHANGE>_API_SECRET`, `<EXCHANGE>_PASSWORD`, `<EXCHANGE>_WALLET_ADDRESS`, `<EXCHANGE>_PRIVATE_KEY`), `TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, and `API_SECRET_KEY` are loaded exclusively from environment variables or `.env` (gitignored). Credentials are never written to SQLite, JSON config files, or source files.
- **CWE-312 Automatic Log Sanitization**: `src/bybit_scanner/core/logging_utils.py` enforces `sanitize_for_logs()`, `sanitize_mapping()`, and `RedactingLogFilter` across SQLite `add_log()` writes, `@error_handler` stack traces, and runtime error logs — automatically masking API keys (`sk-`, `AIza`, `ghp_`, `AKIA`), Telegram bot tokens, `Authorization: Bearer` headers, `X-API-Key`, `X-BAPI-SIGN`, and `secret`/`password` assignments with `[REDACTED]`.
- **Untracked Runtime Database**: `data/bot_data.db` and SQLite WAL/SHM sidecars (`data/*.db*`) are gitignored and verified untracked in `tests/test_security_audit.py`.
- **Keyless Public & Demo Scanning**: Public Bybit V5 linear market scanning (`get_instruments_info`, `get_tickers`, `get_kline`) operates without API keys; simulated order testing supports both `EXECUTION_MODE=paper` and Bybit Demo Trading (`BYBIT_DEMO=true`).

---

## Supply-Chain Vulnerability Mitigation

- **Automated Dependency Audits**: GitHub Actions CI runs `pip-audit -r requirements.txt`, `bandit -r src scripts -ll -q`, and `npm audit --audit-level=moderate` on every push and PR.
- **Upstream `orjson` CVE Guard (`ccxt<4.5.65`)**: `requirements.txt` and `pyproject.toml` pin `ccxt>=4.4.0,<4.5.65` because `ccxt>=4.5.65` introduced a hard CPython dependency on `orjson 3.13.0`, which carries unpatched advisories `PYSEC-2026-4403` through `PYSEC-2026-4406`. This upper bound will be lifted once upstream `orjson` ships a patched release.

---

## Execution Safety, RiskGuard & Kill Switch

- **Paper-First Default**: `EXECUTION_MODE` defaults to `paper`, persisting simulated fills in SQLite `execution_orders` / `execution_positions` with zero live exchange calls.
- **Triple Live-Trading Gate**: `RiskGuard.validate_live_gate()` blocks any live CCXT order unless **all three** conditions hold simultaneously:
  1. `EXECUTION_MODE=live`
  2. `LIVE_TRADING_CONFIRMED=true`
  3. Valid API credentials (or Hyperliquid wallet/private key) exist in environment variables for the target venue.
- **Pre-Trade Circuit Breakers & Kill Switch**:
  - `MAX_OPEN_POSITIONS`, `MAX_NOTIONAL_USD`, `MAX_RISK_PER_TRADE_PCT`, and ATR volatility sizing (`compute_atr_position_sizing`) enforce strict exposure bounds.
  - `MAX_DAILY_LOSS_USD` trips an automatic circuit breaker when daily realized PnL breaches `-abs(MAX_DAILY_LOSS_USD)`.
  - `MAX_CONSECUTIVE_ERRORS` (default `5`) trips an automatic **consecutive-error kill switch** on repeated exchange execution failures, blocking all new risk until explicitly reset via `reset_kill_switch()` while keeping `reduce_only=True` closing orders unblocked.
  - Bybit live orders attach both `clientOrderId` and native `orderLinkId` for idempotent retry safety; `SHORT` entries are blocked on `spot` markets; `swap` SL/TP brackets enforce `reduceOnly=True`.

---

## Database & SQL Injection Prevention

- **Allowlisted Key-Value Tables**: `src/bybit_scanner/core/database.py` restricts `kv_get`, `kv_set`, and `kv_get_all` via `ALLOWED_KV_TABLES = frozenset({"settings", "messages"})`. Any table name outside this allowlist raises `ValueError` before reaching SQLite.
- **Static Query Mapping & Parameterized SQL**: All queries use pre-defined statement templates and `?` placeholders.

---

## Control-Plane Authentication & Input Validation

- **Constant-Time Guard**: `src/bybit_scanner/core/auth.py` and `src/bybit_scanner/interfaces/api/routes.py` validate `X-API-Key`, `Authorization: Bearer <token>`, or SSE `?api_key=` against `API_SECRET_KEY` using `secrets.compare_digest` across `/api/v1/*`, `/metrics`, and `/mcp` (`MCPAuthMiddleware`).
- **Health Endpoints**: `/health/live` and `/health/ready` remain unauthenticated for container liveness/readiness probes and expose no secrets.
- **Explicit CORS Policy**: `CORS_ORIGINS` defaults to `http://localhost:3000,http://127.0.0.1:3000`.
- **Strict `422` Validators**: Symbols (`^[A-Z0-9]{2,20}$`), CCXT unified pairs, intervals, and parities are strictly validated before any market, execution, or database call.

---

## Container Hardening

- The root `Dockerfile` runs under dedicated unprivileged user `USER appuser` with ownership scoped to `/app` and minimal runtime OS packages (`curl` for `HEALTHCHECK`).

---

## Supported Versions & Vulnerability Reporting

| Branch / Release | Security Updates |
| :--------------- | :--------------- |
| `main` (`0.5.x`) | Supported |
| `< 0.5.0` | Unsupported |

To report a security vulnerability privately, please **do not open a public GitHub issue** with exploit details. Instead, use GitHub **Private Vulnerability Reporting** on `https://github.com/beydah/bybit-trading-bot/security/advisories/new` (or contact `@beydah`). We aim to acknowledge reports within **72 hours**.
