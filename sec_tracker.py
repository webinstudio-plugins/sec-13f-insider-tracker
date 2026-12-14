#!/usr/bin/env python3
"""SEC EDGAR Form 4 Insider Trading, 13F Hedge Fund & GAAP Financials CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode, or unlocks full uncapped
datasets automatically when WEBIN_API_KEY (Polar $19/mo All-Access) or
RAPIDAPI_KEY is configured.

Powered by Webin Studio SEC EDGAR Intelligence API:
  https://webinstudio-sec-edgar-api.thenthenthen.workers.dev
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DIRECT_BASE_URL = "https://webinstudio-sec-edgar-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "sec-edgar-insider-trading-13f-gaap-financials.p.rapidapi.com"
RAPIDAPI_HUB_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/"
    "sec-edgar-insider-trading-13f-gaap-financials"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
USER_AGENT = "webinstudio-sec-13f-insider-tracker/1.0.0 (+https://github.com/webinstudio-plugins/sec-13f-insider-tracker)"


def configure_stdout() -> None:
    """Ensure UTF-8 output does not fail on Windows legacy codepages."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def fmt_usd(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    sign = ""
    if val < 0:
        sign = "-"
        val = abs(val)
    elif signed and val > 0:
        sign = "+"
    if val >= 1_000_000_000_000:
        return f"{sign}${val / 1_000_000_000_000:.2f}T"
    if val >= 1_000_000_000:
        return f"{sign}${val / 1_000_000_000:.2f}B"
    if val >= 1_000_000:
        return f"{sign}${val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{sign}${val / 1_000:.1f}K"
    return f"{sign}${val:,.2f}"


def fmt_num(val: Optional[float]) -> str:
    if val is None:
        return "-"
    if abs(val) >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if abs(val) >= 1_000:
        return f"{val:,.0f}"
    return f"{val:g}"


def fmt_pct(val: Optional[float], signed: bool = False) -> str:
    if val is None:
        return "-"
    prefix = "+" if signed and val > 0 else ""
    return f"{prefix}{val:.2f}%"


def truncate(text: Any, max_len: int) -> str:
    s = "-" if text is None else str(text).strip()
    if not s:
        return "-"
    if len(s) <= max_len:
        return s
    return s[: max(1, max_len - 3)] + "..."


def render_table(headers: List[str], rows: List[List[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(cell))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    lines = [
        sep,
        "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |",
        sep,
    ]
    if not rows:
        lines.append("| " + "No records returned".ljust(len(sep) - 4) + " |")
    else:
        for row in rows:
            padded = [
                (row[i] if i < len(row) else "").ljust(widths[i])
                for i in range(len(headers))
            ]
            lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


class SecEdgarClient:
    """Zero-dependency HTTP client for Webin Studio SEC EDGAR API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 25,
    ) -> None:
        self.api_key = (api_key or os.environ.get("WEBIN_API_KEY") or "").strip()
        self.rapidapi_key = (rapidapi_key or os.environ.get("RAPIDAPI_KEY") or "").strip()
        self.rapidapi_host = (
            rapidapi_host or os.environ.get("RAPIDAPI_HOST") or DEFAULT_RAPIDAPI_HOST
        ).strip()
        self.base_url = base_url.rstrip("/")
        self.force_preview = force_preview
        self.timeout = timeout

    @property
    def auth_mode(self) -> str:
        if self.force_preview:
            return "preview"
        if self.api_key:
            return "webin_api_key"
        if self.rapidapi_key:
            return "rapidapi"
        return "preview"

    def build_request(self, endpoint: str, params: Dict[str, Any]) -> Tuple[str, Dict[str, str]]:
        clean_params = {k: str(v) for k, v in params.items() if v is not None and str(v) != ""}
        qs = urllib.parse.urlencode(clean_params)
        mode = self.auth_mode
        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }

        if mode == "preview":
            path = f"/v1/preview/sec/{endpoint.lstrip('/')}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/sec/{endpoint.lstrip('/')}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/sec/{endpoint.lstrip('/')}"
            url = f"https://{self.rapidapi_host}{path}"
            headers["X-RapidAPI-Key"] = self.rapidapi_key
            headers["X-RapidAPI-Host"] = self.rapidapi_host

        if qs:
            url = f"{url}?{qs}"
        return url, headers

    def get(self, endpoint: str, params: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url, headers = self.build_request(endpoint, params)
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error contacting {url}: {exc.reason}") from exc

        payload = raw.get("data") if isinstance(raw, dict) and isinstance(raw.get("data"), dict) else raw
        return payload, raw


def print_upgrade_footer(client: SecEdgarClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (top 3 rows per query). "
            "Unlock uncapped Form 4, full 13F portfolios & 50-row screens:"
        )
        print(f"  - Polar $19/mo All-Access Pro Key (WEBIN_API_KEY): {POLAR_PRO_URL}")
        print(f"  - RapidAPI Hub ($0/$29/$79/$199, RAPIDAPI_KEY):    {RAPIDAPI_HUB_URL}")


def format_insiders(payload: Dict[str, Any]) -> str:
    s = payload.get("summary") or {}
    lines = [
        f"=== SEC Form 4 Insider Trades: {payload.get('ticker', '-')} ({payload.get('companyName', '-')}) | CIK {payload.get('cik', '-')} ===",
        (
            f"Signal: {s.get('clusterSignal', '-')} | "
            f"Buys: {fmt_usd(s.get('totalBuysUsd'))} ({s.get('openMarketBuyCount', 0)} open-mkt) | "
            f"Sales: {fmt_usd(s.get('totalSalesUsd'))} ({s.get('openMarketSaleCount', 0)} open-mkt) | "
            f"Net Flow: {fmt_usd(s.get('netInsiderFlowUsd'), signed=True)} | "
            f"Filings Parsed: {payload.get('filingsParsed', 0)}"
        ),
    ]
    rows: List[List[str]] = []
    for tx in payload.get("transactions") or []:
        rows.append([
            str(tx.get("transactionDate") or tx.get("filingDate") or "-"),
            truncate(tx.get("insiderName"), 22),
            truncate(tx.get("officerTitle") or ("Director" if tx.get("isDirector") else "Insider"), 20),
            f"{tx.get('transactionCode', '-')} ({truncate(tx.get('transactionCodeLabel'), 16)})",
            fmt_num(tx.get("shares")),
            fmt_usd(tx.get("pricePerShare")),
            fmt_usd(tx.get("totalValueUsd")),
            "Yes" if tx.get("is10b51Plan") else "No",
        ])
    lines.append(
        render_table(
            ["Date", "Insider", "Role", "Code", "Shares", "Price", "Value USD", "10b5-1"],
            rows,
        )
    )
    return "\n".join(lines)


def format_13f(payload: Dict[str, Any]) -> str:
    diff = payload.get("diffSummary") or {}
    lines = [
        f"=== SEC Form 13F-HR: {payload.get('managerName', '-')} ({payload.get('managerSlug', '-')}) | CIK {payload.get('cik', '-')} ===",
        (
            f"Principal: {payload.get('notablePrincipal') or '-'} | "
            f"Report: {payload.get('reportDate', '-')} (vs {payload.get('priorReportDate', '-')}) | "
            f"AUM: {fmt_usd(payload.get('totalPortfolioValueUsd'))} | "
            f"Positions: {payload.get('totalUniquePositions', 0)}"
        ),
        (
            f"QoQ Diffs -> New: {diff.get('newBuysCount', 0)} | "
            f"Added: {diff.get('addedCount', 0)} | "
            f"Trimmed: {diff.get('trimmedCount', 0)} | "
            f"Unchanged: {diff.get('unchangedCount', 0)} | "
            f"Sold Out: {diff.get('soldOutCount', 0)}"
        ),
    ]
    rows: List[List[str]] = []
    for h in payload.get("holdings") or []:
        rows.append([
            truncate(h.get("issuer"), 26),
            str(h.get("cusip") or "-"),
            fmt_pct(h.get("weightPct")),
            fmt_usd(h.get("valueUsd")),
            fmt_num(h.get("shares")),
            str(h.get("diffStatus") or "-"),
            fmt_pct(h.get("shareChangePct"), signed=True),
        ])
    lines.append(
        render_table(
            ["Issuer", "CUSIP", "Weight", "Value USD", "Shares", "QoQ Status", "dShares%"],
            rows,
        )
    )
    return "\n".join(lines)


def format_financials(payload: Dict[str, Any]) -> str:
    latest = payload.get("latest") or {}
    lines = [
        f"=== SEC XBRL GAAP Financials: {payload.get('ticker', '-')} ({payload.get('companyName', '-')}) | {payload.get('period', 'annual').upper()} ===",
        (
            f"Latest ({latest.get('periodEnd', '-')}, {latest.get('form', '-')}): "
            f"Rev {fmt_usd(latest.get('revenueUsd'))} ({fmt_pct(latest.get('revenueYoYGrowthPct'), signed=True)} YoY) | "
            f"NetInc {fmt_usd(latest.get('netIncomeUsd'))} | "
            f"OpMargin {fmt_pct(latest.get('operatingMarginPct'))} | "
            f"NetMargin {fmt_pct(latest.get('netMarginPct'))} | "
            f"EPS ${latest.get('epsDiluted', '-')}"
        ),
    ]
    rows: List[List[str]] = []
    for st in payload.get("statements") or []:
        rows.append([
            str(st.get("periodEnd") or "-"),
            str(st.get("form") or "-"),
            fmt_usd(st.get("revenueUsd")),
            fmt_usd(st.get("operatingIncomeUsd")),
            fmt_usd(st.get("netIncomeUsd")),
            f"${st['epsDiluted']:.2f}" if isinstance(st.get("epsDiluted"), (int, float)) else "-",
            fmt_pct(st.get("netMarginPct")),
            fmt_usd(st.get("operatingCashFlowUsd")),
        ])
    lines.append(
        render_table(
            ["Period End", "Form", "Revenue", "Op Income", "Net Income", "EPS", "Net Mgn", "Op Cash Flow"],
            rows,
        )
    )
    return "\n".join(lines)


def format_screener(payload: Dict[str, Any]) -> str:
    lines = [
        f"=== SEC Cross-Market GAAP Screener: {payload.get('metric', '-')} ({payload.get('resolvedPeriod', '-')}) ===",
        (
            f"Total Companies Reported: {payload.get('totalCompaniesReported', 0):,} | "
            f"GAAP Tags: {', '.join(payload.get('gaapTagsQueried') or [])}"
        ),
    ]
    rows: List[List[str]] = []
    for item in payload.get("results") or []:
        rows.append([
            str(item.get("rank", "-")),
            truncate(item.get("entityName"), 30),
            str(item.get("cik") or "-"),
            fmt_usd(item.get("valueUsd")),
            str(item.get("periodEnd") or "-"),
            truncate(item.get("gaapTag"), 24),
        ])
    lines.append(
        render_table(["Rank", "Entity", "CIK", "Value USD", "Period End", "GAAP Tag"], rows)
    )
    return "\n".join(lines)


def format_filings(payload: Dict[str, Any]) -> str:
    lines = [
        f"=== SEC Recent Filings: {payload.get('ticker', '-')} ({payload.get('companyName', '-')}) | CIK {payload.get('cik', '-')} ===",
    ]
    rows: List[List[str]] = []
    for f in payload.get("filings") or []:
        rows.append([
            str(f.get("filingDate") or "-"),
            str(f.get("form") or "-"),
            str(f.get("reportDate") or "-"),
            str(f.get("accessionNumber") or "-"),
            truncate(f.get("primaryDocDescription") or f.get("primaryDocument"), 28),
        ])
    lines.append(render_table(["Filed", "Form", "Report Date", "Accession", "Document"], rows))
    return "\n".join(lines)


def build_webhook_payload(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build a dual Discord/Slack compatible JSON webhook payload."""
    lines = ["**SEC Form 4 Insider Watch Alert (Webin Studio)**"]
    for rec in records:
        s = rec.get("summary") or {}
        lines.append(
            f"- **{rec.get('ticker', '?')}** ({rec.get('companyName', '')}): "
            f"`{s.get('clusterSignal', 'N/A')}` | "
            f"Buys {fmt_usd(s.get('totalBuysUsd'))} | "
            f"Sales {fmt_usd(s.get('totalSalesUsd'))} | "
            f"Net {fmt_usd(s.get('netInsiderFlowUsd'), signed=True)}"
        )
    message = "\n".join(lines)
    return {"content": message, "text": message}


def send_webhook(webhook_url: str, records: List[Dict[str, Any]], timeout: int = 15) -> int:
    body = json.dumps(build_webhook_payload(records)).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status)


def cmd_watch(client: SecEdgarClient, args: argparse.Namespace) -> int:
    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]
    if not tickers:
        print("Error: --tickers must specify at least one ticker.", file=sys.stderr)
        return 2

    iterations = 0
    while True:
        iterations += 1
        records: List[Dict[str, Any]] = []
        rows: List[List[str]] = []
        for ticker in tickers:
            payload, _ = client.get("insider-trades", {"ticker": ticker, "limit": args.limit})
            records.append(payload)
            s = payload.get("summary") or {}
            txs = payload.get("transactions") or []
            latest_tx = txs[0] if txs else {}
            latest_str = (
                f"{latest_tx.get('transactionDate', '-')} {truncate(latest_tx.get('insiderName'), 16)} ({latest_tx.get('transactionCode', '-')})"
                if latest_tx
                else "-"
            )
            rows.append([
                str(payload.get("ticker") or ticker),
                truncate(payload.get("companyName"), 20),
                str(s.get("clusterSignal") or "-"),
                fmt_usd(s.get("totalBuysUsd")),
                fmt_usd(s.get("totalSalesUsd")),
                fmt_usd(s.get("netInsiderFlowUsd"), signed=True),
                latest_str,
            ])

        if args.json:
            print(json.dumps({"authMode": client.auth_mode, "watched": records}, indent=2))
        else:
            print(f"=== SEC Form 4 Multi-Ticker Watch ({', '.join(tickers)}) [mode={client.auth_mode}] ===")
            print(
                render_table(
                    ["Ticker", "Company", "Signal", "Buys", "Sales", "Net Flow", "Latest Form 4"],
                    rows,
                )
            )
            print_upgrade_footer(client, records[0] if records else {})

        if args.webhook:
            status = send_webhook(args.webhook, records, timeout=args.timeout)
            if not args.json:
                print(f"[Webhook] Delivered alert summary (HTTP {status}).")

        if args.interval <= 0 or (args.max_runs > 0 and iterations >= args.max_runs):
            break
        time.sleep(args.interval)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sec_tracker.py",
        description="Zero-dependency SEC EDGAR Form 4 Insider, 13F Hedge Fund & GAAP Financials CLI.",
    )
    parser.add_argument("--preview", action="store_true", help="Force free zero-signup /v1/preview/sec/* mode")
    parser.add_argument("--api-key", default=None, help="Webin Studio Pro API Key (or set WEBIN_API_KEY)")
    parser.add_argument("--rapidapi-key", default=None, help="RapidAPI Key (or set RAPIDAPI_KEY)")
    parser.add_argument("--rapidapi-host", default=None, help="Override RapidAPI host header")
    parser.add_argument("--base-url", default=DIRECT_BASE_URL, help="Override API origin URL")
    parser.add_argument("--timeout", type=int, default=25, help="HTTP timeout in seconds (default: 25)")
    parser.add_argument("--json", action="store_true", help="Print raw JSON output for pipelines/jq")

    sub = parser.add_subparsers(dest="command", required=True)

    p_ins = sub.add_parser("insiders", help="Parse real-time Form 4 insider buys/sales & cluster signals")
    p_ins.add_argument("ticker", help="US ticker, company name, or 10-digit CIK (e.g. TSLA, NVDA, AAPL)")
    p_ins.add_argument("--limit", type=int, default=15, help="Max transactions (default: 15)")

    p_13f = sub.add_parser("13f", help="Inspect hedge fund Form 13F-HR holdings & QoQ diffs")
    p_13f.add_argument("manager", help="Manager slug (berkshire, bridgewater, citadel, scion, pershing) or CIK")
    p_13f.add_argument("--limit", type=int, default=20, help="Max holdings (default: 20)")

    p_fin = sub.add_parser("financials", help="Fetch multi-year SEC XBRL GAAP financial statements")
    p_fin.add_argument("ticker", help="US ticker or CIK (e.g. NVDA, AAPL, MSFT)")
    p_fin.add_argument("--period", choices=["annual", "quarterly"], default="annual", help="Statement period")
    p_fin.add_argument("--limit", type=int, default=5, help="Number of periods (default: 5)")

    p_scr = sub.add_parser("screener", help="Rank US companies across SEC XBRL GAAP frames")
    p_scr.add_argument("metric", help="GAAP concept (e.g. Revenues, NetIncomeLoss, Assets, CashAndCashEquivalentsAtCarryingValue)")
    p_scr.add_argument("period", nargs="?", default="CY2025", help="XBRL frame period (default: CY2025)")
    p_scr.add_argument("--limit", type=int, default=15, help="Top N companies (default: 15)")

    p_fil = sub.add_parser("filings", help="List recent 10-K, 10-Q, 8-K & Form 4 SEC filings")
    p_fil.add_argument("ticker", help="US ticker or CIK")
    p_fil.add_argument("--forms", default="10-K,10-Q,8-K,4", help="Comma-separated form types")
    p_fil.add_argument("--limit", type=int, default=10, help="Max filings (default: 10)")

    p_watch = sub.add_parser("watch", help="Monitor multiple tickers for Form 4 activity (+ optional Discord/Slack webhook)")
    p_watch.add_argument("--tickers", required=True, help="Comma-separated US tickers (e.g. TSLA,NVDA,AAPL)")
    p_watch.add_argument("--limit", type=int, default=6, help="Transactions per ticker (default: 6)")
    p_watch.add_argument("--webhook", default=None, help="Optional Discord or Slack webhook URL")
    p_watch.add_argument("--interval", type=int, default=0, help="Polling interval in seconds (0 = run once)")
    p_watch.add_argument("--max-runs", type=int, default=0, help="Max poll iterations when --interval > 0 (0 = infinite)")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = SecEdgarClient(
        api_key=args.api_key,
        rapidapi_key=args.rapidapi_key,
        rapidapi_host=args.rapidapi_host,
        base_url=args.base_url,
        force_preview=args.preview,
        timeout=args.timeout,
    )

    try:
        if args.command == "watch":
            return cmd_watch(client, args)

        if args.command == "insiders":
            payload, raw = client.get("insider-trades", {"ticker": args.ticker, "limit": args.limit})
            formatter = format_insiders
        elif args.command == "13f":
            payload, raw = client.get("13f-holdings", {"manager": args.manager, "limit": args.limit})
            formatter = format_13f
        elif args.command == "financials":
            payload, raw = client.get("financials", {"ticker": args.ticker, "period": args.period, "limit": args.limit})
            formatter = format_financials
        elif args.command == "screener":
            payload, raw = client.get("screener", {"metric": args.metric, "period": args.period, "limit": args.limit})
            formatter = format_screener
        elif args.command == "filings":
            payload, raw = client.get("recent-filings", {"ticker": args.ticker, "forms": args.forms, "limit": args.limit})
            formatter = format_filings
        else:
            parser.error(f"Unknown command: {args.command}")
            return 2

        if args.json:
            print(json.dumps(raw, indent=2))
        else:
            print(formatter(payload))
            print_upgrade_footer(client, payload)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
