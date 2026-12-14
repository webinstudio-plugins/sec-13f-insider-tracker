import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

import sec_tracker


class FakeHttpResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode("utf-8")
        self.status = status

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestSecTracker(unittest.TestCase):
    def test_auth_routing_modes(self):
        with patch.dict(os.environ, {}, clear=True):
            c_prev = sec_tracker.SecEdgarClient()
            self.assertEqual(c_prev.auth_mode, "preview")
            url, headers = c_prev.build_request("insider-trades", {"ticker": "TSLA"})
            self.assertIn("/v1/preview/sec/insider-trades?ticker=TSLA", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

        c_webin = sec_tracker.SecEdgarClient(api_key="WEBIN_API_TEST_123")
        self.assertEqual(c_webin.auth_mode, "webin_api_key")
        url, headers = c_webin.build_request("13f-holdings", {"manager": "berkshire"})
        self.assertIn("/v1/sec/13f-holdings?manager=berkshire", url)
        self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_TEST_123")

        c_rapid = sec_tracker.SecEdgarClient(rapidapi_key="RAPID_TEST_KEY")
        self.assertEqual(c_rapid.auth_mode, "rapidapi")
        url, headers = c_rapid.build_request("financials", {"ticker": "NVDA"})
        self.assertTrue(url.startswith(f"https://{sec_tracker.DEFAULT_RAPIDAPI_HOST}/v1/sec/financials"))
        self.assertEqual(headers["X-RapidAPI-Key"], "RAPID_TEST_KEY")
        self.assertEqual(headers["X-RapidAPI-Host"], sec_tracker.DEFAULT_RAPIDAPI_HOST)

        c_forced = sec_tracker.SecEdgarClient(api_key="WEBIN_API_TEST_123", force_preview=True)
        self.assertEqual(c_forced.auth_mode, "preview")

    def test_formatters(self):
        self.assertEqual(sec_tracker.fmt_usd(75_900_000_000), "$75.90B")
        self.assertEqual(sec_tracker.fmt_usd(-1_995_201.17, signed=True), "-$2.00M")
        self.assertEqual(sec_tracker.fmt_pct(65.47, signed=True), "+65.47%")

    def test_cli_insiders_13f_financials_screener_watch(self):
        sample_insiders = {
            "preview": True,
            "data": {
                "ok": True,
                "ticker": "TSLA",
                "cik": "0001318605",
                "companyName": "Tesla, Inc.",
                "filingsParsed": 6,
                "previewTruncated": True,
                "summary": {
                    "totalBuysUsd": 0,
                    "totalSalesUsd": 1995201.17,
                    "netInsiderFlowUsd": -1995201.17,
                    "openMarketBuyCount": 0,
                    "openMarketSaleCount": 2,
                    "clusterSignal": "NET_SELLING",
                },
                "transactions": [
                    {
                        "transactionDate": "2026-12-07",
                        "insiderName": "Taneja Vaibhav",
                        "officerTitle": "Chief Financial Officer",
                        "transactionCode": "S",
                        "transactionCodeLabel": "Open Market Sale",
                        "shares": 2897.5,
                        "pricePerShare": 364.722,
                        "totalValueUsd": 1056782,
                        "is10b51Plan": False,
                    }
                ],
            },
        }
        sample_13f = {
            "preview": True,
            "data": {
                "ok": True,
                "managerSlug": "berkshire",
                "managerName": "BERKSHIRE HATHAWAY INC",
                "notablePrincipal": "Warren Buffett / Greg Abel",
                "cik": "0001067983",
                "reportDate": "2026-09-30",
                "priorReportDate": "2026-06-30",
                "totalPortfolioValueUsd": 304196581325,
                "totalUniquePositions": 30,
                "diffSummary": {"newBuysCount": 1, "addedCount": 4, "trimmedCount": 6, "unchangedCount": 19, "soldOutCount": 0},
                "holdings": [
                    {
                        "issuer": "APPLE INC",
                        "cusip": "037833100",
                        "weightPct": 24.95,
                        "valueUsd": 75901188420,
                        "shares": 227917808,
                        "diffStatus": "UNCHANGED",
                        "shareChangePct": 0,
                    }
                ],
            },
        }
        sample_fin = {
            "preview": True,
            "data": {
                "ok": True,
                "ticker": "NVDA",
                "companyName": "NVIDIA CORP",
                "period": "annual",
                "latest": {
                    "periodEnd": "2026-01-25",
                    "form": "10-K",
                    "revenueUsd": 215938000000,
                    "netIncomeUsd": 120067000000,
                    "operatingMarginPct": 60.38,
                    "netMarginPct": 55.6,
                    "revenueYoYGrowthPct": 65.47,
                    "epsDiluted": 4.9,
                },
                "statements": [
                    {
                        "periodEnd": "2026-01-25",
                        "form": "10-K",
                        "revenueUsd": 215938000000,
                        "operatingIncomeUsd": 130387000000,
                        "netIncomeUsd": 120067000000,
                        "epsDiluted": 4.9,
                        "netMarginPct": 55.6,
                        "operatingCashFlowUsd": 102718000000,
                    }
                ],
            },
        }
        sample_scr = {
            "preview": True,
            "data": {
                "ok": True,
                "metric": "Revenues",
                "resolvedPeriod": "CY2025",
                "totalCompaniesReported": 4412,
                "gaapTagsQueried": ["Revenues"],
                "results": [
                    {
                        "rank": 1,
                        "entityName": "AMAZON.COM, INC.",
                        "cik": "0001018724",
                        "valueUsd": 716924000000,
                        "periodEnd": "2025-12-31",
                        "gaapTag": "Revenues",
                    }
                ],
            },
        }

        def fake_urlopen(req, timeout=25):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "hooks.example.com" in url:
                return FakeHttpResponse({"ok": True}, status=204)
            if "insider-trades" in url:
                return FakeHttpResponse(sample_insiders)
            if "13f-holdings" in url:
                return FakeHttpResponse(sample_13f)
            if "financials" in url:
                return FakeHttpResponse(sample_fin)
            if "screener" in url:
                return FakeHttpResponse(sample_scr)
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            for argv, needle in [
                (["--preview", "insiders", "TSLA"], "NET_SELLING"),
                (["--preview", "13f", "berkshire"], "APPLE INC"),
                (["--preview", "financials", "NVDA"], "$215.94B"),
                (["--preview", "screener", "Revenues", "CY2025"], "AMAZON.COM"),
                (["--preview", "watch", "--tickers", "TSLA,NVDA", "--webhook", "https://hooks.example.com/test"], "HTTP 204"),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sec_tracker.main(argv)
                self.assertEqual(rc, 0)
                self.assertIn(needle, buf.getvalue())


if __name__ == "__main__":
    unittest.main()
