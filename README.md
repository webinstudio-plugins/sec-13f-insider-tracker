# SEC 13F & Form 4 Insider Tracker (`sec_tracker.py`)

[![CI](https://github.com/webinstudio-plugins/sec-13f-insider-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/webinstudio-plugins/sec-13f-insider-tracker/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-stdlib--only-10b981)](./sec_tracker.py)
[![RapidAPI Hub](https://img.shields.io/badge/RapidAPI-SEC_EDGAR_API-0055da)](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/sec-edgar-insider-trading-13f-gaap-financials)
[![Polar Pro Key](https://img.shields.io/badge/All--Access_Pro_Key-%2419%2Fmo-6366f1)](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K)

A **zero-dependency, stdlib-only Python CLI** for tracking real-time **SEC EDGAR Form 4 executive insider trades**, **Form 13F-HR hedge fund holdings & QoQ diffs** (30 built-in legendary managers + any 10-digit CIK), **multi-year XBRL GAAP financials**, and **cross-market GAAP revenue/earnings screens** — with optional Discord/Slack webhook alerts.

**Works in 2 seconds with ZERO `pip install` and ZERO API key** (defaults seamlessly to live `/v1/preview/sec/*` endpoints).

---

## 2-Second Quickstart (Zero Signup)

```bash
git clone https://github.com/webinstudio-plugins/sec-13f-insider-tracker.git
cd sec-13f-insider-tracker

# 1. Live TSLA Form 4 insider buys/sales & cluster signal
python sec_tracker.py insiders TSLA

# 2. Berkshire Hathaway 13F-HR holdings & QoQ diff summary
python sec_tracker.py 13f berkshire

# 3. NVIDIA multi-year XBRL GAAP financials
python sec_tracker.py financials NVDA

# 4. Cross-market SEC XBRL screener (4,400+ companies)
python sec_tracker.py screener Revenues CY2025

# 5. Multi-ticker Form 4 watcher (+ optional Discord/Slack webhook)
python sec_tracker.py watch --tickers TSLA,NVDA,AAPL
python sec_tracker.py watch --tickers TSLA,NVDA,AAPL --webhook https://discord.com/api/webhooks/...
```

Add `--json` to any command to pipe structured JSON directly into `jq`, `pandas`, or trading pipelines:

```bash
python sec_tracker.py --json insiders NVDA | jq '.data.summary'
```

---

## Live Sample Output

```text
=== SEC Form 4 Insider Trades: TSLA (Tesla, Inc.) | CIK 0001318605 ===
Signal: NET_SELLING | Buys: $0.00 (0 open-mkt) | Sales: $2.00M (2 open-mkt) | Net Flow: -$2.00M | Filings Parsed: 6
+------------+----------------+-------------------------+----------------------+--------+---------+-----------+--------+
| Date       | Insider        | Role                    | Code                 | Shares | Price   | Value USD | 10b5-1 |
+------------+----------------+-------------------------+----------------------+--------+---------+-----------+--------+
| 2026-12-07 | Taneja Vaibhav | Chief Financial Officer | S (Open Market Sale) | 2,898  | $364.72 | $1.06M    | No     |
+------------+----------------+-------------------------+----------------------+--------+---------+-----------+--------+

=== SEC Form 13F-HR: BERKSHIRE HATHAWAY INC (berkshire) | CIK 0001067983 ===
Principal: Warren Buffett / Greg Abel | Report: 2026-09-30 (vs 2026-06-30) | AUM: $304.20B | Positions: 30
QoQ Diffs -> New: 1 | Added: 4 | Trimmed: 6 | Unchanged: 19 | Sold Out: 0
```

---

## Unlock Full Uncapped Data (Seamless Key Auto-Switch)

Free zero-signup `--preview` mode returns top 3 records per query. Set **either** environment variable below and `sec_tracker.py` automatically switches from `/v1/preview/sec/*` to full uncapped `/v1/sec/*` endpoints (up to 50 Form 4 transactions, full 13F portfolios, full QoQ sold-out diffs, and uncapped screener ranks):

| Mode | Environment Variable | What You Unlock | Link |
| :--- | :--- | :--- | :--- |
| **Zero-Signup Preview (Default)** | *(none)* | Live top-3 Form 4, 13F, GAAP & Screener samples | Built-in |
| **Polar All-Access Pro Key** | `WEBIN_API_KEY=WEBIN_API_...` | **$19/mo unlimited** across SEC EDGAR API **+ all 46 x402 Gateway APIs** (KRX, Polymarket Arb, Guardrail) | [Get Pro Key on Polar.sh](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI Hub** | `RAPIDAPI_KEY=...` | `$0` Basic / `$29` Pro / `$79` Ultra / `$199` Mega credit-card plans | [Subscribe on RapidAPI](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/sec-edgar-insider-trading-13f-gaap-financials) |
| **Autonomous Agents (`x402` / MCP)** | `POST /mcp` or `PAYMENT-SIGNATURE` | `$0.005–$0.02` Base Mainnet USDC per call | [API Origin & Docs](https://webinstudio-sec-edgar-api.thenthenthen.workers.dev/) |

```bash
# Example with Polar $19/mo All-Access Key:
export WEBIN_API_KEY="WEBIN_API_..."
python sec_tracker.py 13f berkshire --limit 50

# Example with RapidAPI Hub Key:
export RAPIDAPI_KEY="your-rapidapi-key"
python sec_tracker.py insiders NVDA --limit 25
```

---

## Development & Tests

```bash
python -m unittest discover -s tests -v
```

Maintained by **Webin Studio** (`support@webinstudio.co.kr`) — [Product Portal](https://webinstudio-plugins.github.io/webin-studio-products/).
