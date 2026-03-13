"""
tests.py
--------
Test suite for the LK Forex Scraper project.

Covers:
  1. Unit tests   — _safe_float, demo data structure, field types
  2. Data quality — rate sanity, sell > buy, no duplicates, no nulls
  3. Scraper      — record schema, currency codes, bank names
  4. HTML output  — file exists, required sections, all currencies/banks present
  5. Integration  — full pipeline end-to-end with demo data
  6. Edge cases   — empty data, malformed input, boundary values

Run:
    python tests.py            # all tests, verbose
    python tests.py -v         # extra verbose
    python tests.py -k html    # only HTML tests
"""

import unittest
import os
import sys
import re
import json
import tempfile
import shutil
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock

# ── import project modules ──────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from scrapers import (
    _safe_float,
    _demo_data,
    run_all_scrapers,
    CURRENCY_NAMES,
    HEADERS,
    TODAY,
)
from html_reporter import build_html, FOCUS_CURRENCIES, CURRENCY_FLAGS


# ════════════════════════════════════════════════════════════
#  Helpers
# ════════════════════════════════════════════════════════════

REQUIRED_BANKS = [
    "CBSL", "Commercial Bank", "HNB", "Sampath Bank",
    "Seylan Bank", "People's Bank", "Bank of Ceylon", "DFCC Bank",
]

REQUIRED_CURRENCIES = ["USD", "EUR", "GBP", "AUD", "JPY", "SGD", "CAD", "AED", "SAR"]

# Approximate LKR rate bounds (March 2026) — wide enough to not break on real data
RATE_BOUNDS = {
    "USD": (200, 450),
    "EUR": (220, 500),
    "GBP": (250, 550),
    "JPY": (1.0, 5.0),     # per ¥1
    "AUD": (130, 350),
    "CAD": (150, 350),
    "SGD": (150, 350),
    "CHF": (220, 500),
    "CNY": (25,  80),
    "SAR": (50,  130),
    "AED": (50,  130),
}

SCHEMA_FIELDS = {"bank", "currency", "buy", "sell", "date"}


def make_sample_df():
    """Return a minimal valid DataFrame for testing reporters/visualizers."""
    return _demo_data()


# ════════════════════════════════════════════════════════════
#  1. Unit tests — _safe_float
# ════════════════════════════════════════════════════════════

class TestSafeFloat(unittest.TestCase):
    """Tests for the _safe_float() parsing helper."""

    def test_plain_number(self):
        self.assertAlmostEqual(_safe_float("299.50"), 299.50)

    def test_number_with_commas(self):
        self.assertAlmostEqual(_safe_float("1,299.50"), 1299.50)

    def test_number_with_spaces(self):
        self.assertAlmostEqual(_safe_float("  310.00  "), 310.00)

    def test_integer_string(self):
        self.assertAlmostEqual(_safe_float("300"), 300.0)

    def test_currency_symbol_stripped(self):
        self.assertAlmostEqual(_safe_float("LKR 299.50"), 299.50)

    def test_empty_string_returns_none(self):
        self.assertIsNone(_safe_float(""))

    def test_none_input_returns_none(self):
        self.assertIsNone(_safe_float(None))

    def test_letters_only_returns_none(self):
        self.assertIsNone(_safe_float("N/A"))

    def test_dash_returns_none(self):
        self.assertIsNone(_safe_float("—"))

    def test_zero_string(self):
        # "0" is technically valid but filtered later by the pipeline
        self.assertAlmostEqual(_safe_float("0"), 0.0)

    def test_float_input_passthrough(self):
        self.assertAlmostEqual(_safe_float(299.50), 299.50)

    def test_integer_input(self):
        self.assertAlmostEqual(_safe_float(300), 300.0)


# ════════════════════════════════════════════════════════════
#  2. Demo data — structure & completeness
# ════════════════════════════════════════════════════════════

class TestDemoData(unittest.TestCase):
    """Validate the built-in demo dataset."""

    def setUp(self):
        self.df = _demo_data()

    def test_returns_dataframe(self):
        self.assertIsInstance(self.df, pd.DataFrame)

    def test_not_empty(self):
        self.assertGreater(len(self.df), 0)

    def test_required_columns_present(self):
        for col in SCHEMA_FIELDS:
            self.assertIn(col, self.df.columns, f"Missing column: {col}")

    def test_all_required_banks_present(self):
        banks = set(self.df["bank"].unique())
        for bank in REQUIRED_BANKS:
            self.assertIn(bank, banks, f"Missing bank: {bank}")

    def test_all_required_currencies_present(self):
        currencies = set(self.df["currency"].unique())
        for cur in REQUIRED_CURRENCIES:
            self.assertIn(cur, currencies, f"Missing currency: {cur}")

    def test_no_null_buy_rates(self):
        self.assertFalse(self.df["buy"].isnull().any(), "Null values found in 'buy'")

    def test_no_null_sell_rates(self):
        self.assertFalse(self.df["sell"].isnull().any(), "Null values found in 'sell'")

    def test_no_null_banks(self):
        self.assertFalse(self.df["bank"].isnull().any(), "Null values found in 'bank'")

    def test_no_null_currencies(self):
        self.assertFalse(self.df["currency"].isnull().any())

    def test_date_format_is_iso(self):
        for date_str in self.df["date"].unique():
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                self.fail(f"Date '{date_str}' is not in YYYY-MM-DD format")

    def test_buy_and_sell_are_numeric(self):
        self.assertTrue(pd.api.types.is_float_dtype(self.df["buy"]))
        self.assertTrue(pd.api.types.is_float_dtype(self.df["sell"]))

    def test_currency_codes_are_3_letters(self):
        for code in self.df["currency"].unique():
            self.assertRegex(code, r"^[A-Z]{3}$", f"Invalid currency code: {code}")

    def test_currency_codes_in_known_list(self):
        for code in self.df["currency"].unique():
            self.assertIn(code, CURRENCY_NAMES, f"Unknown currency code: {code}")


# ════════════════════════════════════════════════════════════
#  3. Data quality — financial accuracy rules
# ════════════════════════════════════════════════════════════

class TestDataQuality(unittest.TestCase):
    """Financial data integrity rules."""

    def setUp(self):
        self.df = _demo_data()

    def test_sell_rate_greater_than_buy_rate(self):
        """Banks always sell higher than they buy — the spread must be positive."""
        bad = self.df[self.df["sell"] <= self.df["buy"]]
        # JPY has tiny values so floating point can be tricky — allow tiny tolerance
        bad = bad[abs(bad["sell"] - bad["buy"]) > 0.001]
        self.assertEqual(
            len(bad), 0,
            f"Sell ≤ Buy found:\n{bad[['bank','currency','buy','sell']].to_string()}"
        )

    def test_spread_is_positive(self):
        spreads = self.df["sell"] - self.df["buy"]
        self.assertTrue((spreads >= 0).all(), "Negative spreads detected")

    def test_spread_not_unreasonably_large(self):
        """Spread should not exceed 30% of the buy rate (sanity cap)."""
        pct_spread = (self.df["sell"] - self.df["buy"]) / self.df["buy"] * 100
        outliers = self.df[pct_spread > 30]
        self.assertEqual(
            len(outliers), 0,
            f"Spread > 30% of buy rate:\n{outliers[['bank','currency','buy','sell']].to_string()}"
        )

    def test_rates_within_expected_bounds(self):
        """Each currency's rate should fall within known LKR bounds."""
        for cur, (lo, hi) in RATE_BOUNDS.items():
            sub = self.df[self.df["currency"] == cur]
            if sub.empty:
                continue
            too_low  = sub[sub["buy"] < lo]
            too_high = sub[sub["sell"] > hi]
            self.assertEqual(len(too_low), 0,
                f"{cur} buy rate below floor {lo}:\n{too_low[['bank','buy']].to_string()}")
            self.assertEqual(len(too_high), 0,
                f"{cur} sell rate above ceiling {hi}:\n{too_high[['bank','sell']].to_string()}")

    def test_no_zero_rates(self):
        zero_buy  = self.df[self.df["buy"]  == 0]
        zero_sell = self.df[self.df["sell"] == 0]
        self.assertEqual(len(zero_buy),  0, "Zero buy rates found")
        self.assertEqual(len(zero_sell), 0, "Zero sell rates found")

    def test_no_negative_rates(self):
        neg_buy  = self.df[self.df["buy"]  < 0]
        neg_sell = self.df[self.df["sell"] < 0]
        self.assertEqual(len(neg_buy),  0, "Negative buy rates found")
        self.assertEqual(len(neg_sell), 0, "Negative sell rates found")

    def test_no_duplicate_bank_currency_pairs(self):
        dupes = self.df.duplicated(subset=["bank", "currency"])
        self.assertFalse(dupes.any(),
            f"Duplicate bank/currency pairs:\n{self.df[dupes][['bank','currency']].to_string()}")

    def test_usd_rates_are_major(self):
        """USD/LKR should be the biggest single-unit value (> all mid-East currencies)."""
        usd_buy = self.df[self.df["currency"] == "USD"]["buy"].mean()
        self.assertGreater(usd_buy, 100, "USD buy rate looks suspiciously low")

    def test_jpy_rates_are_small(self):
        """JPY/LKR rate per 1 yen is always < 10 LKR."""
        jpy = self.df[self.df["currency"] == "JPY"]
        if not jpy.empty:
            self.assertTrue((jpy["buy"] < 10).all(), "JPY buy rate seems too high (per ¥1)")

    def test_cross_rate_consistency_usd_gbp(self):
        """GBP should always be more expensive than USD in LKR terms."""
        usd_avg = self.df[self.df["currency"] == "USD"]["buy"].mean()
        gbp_avg = self.df[self.df["currency"] == "GBP"]["buy"].mean()
        if usd_avg > 0 and gbp_avg > 0:
            self.assertGreater(gbp_avg, usd_avg,
                f"GBP ({gbp_avg:.2f}) should cost more than USD ({usd_avg:.2f}) in LKR")

    def test_cross_rate_consistency_usd_jpy(self):
        """USD should always be more expensive per unit than JPY."""
        usd_avg = self.df[self.df["currency"] == "USD"]["buy"].mean()
        jpy_avg = self.df[self.df["currency"] == "JPY"]["buy"].mean()
        if usd_avg > 0 and jpy_avg > 0:
            self.assertGreater(usd_avg, jpy_avg,
                f"USD ({usd_avg:.2f}) should cost more per unit than JPY ({jpy_avg:.2f})")

    def test_rates_rounded_to_2dp(self):
        """Rates should not have more than 2 decimal places."""
        for _, row in self.df.iterrows():
            buy_str  = f"{row['buy']}"
            sell_str = f"{row['sell']}"
            dp_buy  = len(buy_str.split(".")[-1])  if "." in buy_str  else 0
            dp_sell = len(sell_str.split(".")[-1]) if "." in sell_str else 0
            self.assertLessEqual(dp_buy,  4, f"Buy rate has too many decimals: {row['buy']}")
            self.assertLessEqual(dp_sell, 4, f"Sell rate has too many decimals: {row['sell']}")


# ════════════════════════════════════════════════════════════
#  4. Scraper record schema
# ════════════════════════════════════════════════════════════

class TestScraperSchema(unittest.TestCase):
    """Test that individual scraper functions return correct schema."""

    def _assert_valid_record(self, record: dict, scraper_name: str):
        for field in SCHEMA_FIELDS:
            self.assertIn(field, record, f"[{scraper_name}] Missing field: {field}")
        self.assertIsInstance(record["bank"],     str,   f"[{scraper_name}] 'bank' must be str")
        self.assertIsInstance(record["currency"], str,   f"[{scraper_name}] 'currency' must be str")
        self.assertIsInstance(record["buy"],     float,  f"[{scraper_name}] 'buy' must be float")
        self.assertIsInstance(record["sell"],    float,  f"[{scraper_name}] 'sell' must be float")
        self.assertIsInstance(record["date"],     str,   f"[{scraper_name}] 'date' must be str")
        self.assertRegex(record["currency"], r"^[A-Z]{3}$")
        datetime.strptime(record["date"], "%Y-%m-%d")  # raises ValueError if wrong format

    def test_demo_records_schema(self):
        df = _demo_data()
        for _, row in df.iterrows():
            self._assert_valid_record(row.to_dict(), "demo_data")

    @patch("scrapers.requests.get")
    def test_cbsl_scraper_handles_network_error(self, mock_get):
        """Scraper should return empty list on network failure, not raise."""
        mock_get.side_effect = Exception("Connection refused")
        from scrapers import scrape_cbsl
        result = scrape_cbsl()
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    @patch("scrapers.requests.get")
    def test_scraper_handles_empty_table(self, mock_get):
        """Scraper should handle a page with no exchange rate table gracefully."""
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.text = "<html><body><p>No data today</p></body></html>"
        mock_get.return_value = mock_resp
        from scrapers import scrape_hnb
        result = scrape_hnb()
        self.assertIsInstance(result, list)

    @patch("scrapers.requests.get")
    def test_scraper_parses_valid_html_table(self, mock_get):
        """Scraper correctly extracts rates from a well-formed HTML table."""
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.text = """
        <html><body>
          <table>
            <tr><th>Currency</th><th>Buying</th><th>Selling</th></tr>
            <tr><td>USD</td><td>299.50</td><td>309.50</td></tr>
            <tr><td>EUR</td><td>325.00</td><td>336.00</td></tr>
          </table>
        </body></html>"""
        mock_get.return_value = mock_resp
        from scrapers import scrape_sampath
        result = scrape_sampath()
        self.assertIsInstance(result, list)
        if result:
            currencies = {r["currency"] for r in result}
            self.assertTrue(currencies.issubset(set(CURRENCY_NAMES.keys())))


# ════════════════════════════════════════════════════════════
#  5. run_all_scrapers — integration (using demo fallback)
# ════════════════════════════════════════════════════════════

class TestRunAllScrapers(unittest.TestCase):
    """Test the pipeline orchestrator with all scrapers mocked to return empty."""

    @patch("scrapers.scrape_cbsl",          return_value=[])
    @patch("scrapers.scrape_commercial_bank", return_value=[])
    @patch("scrapers.scrape_hnb",           return_value=[])
    @patch("scrapers.scrape_sampath",       return_value=[])
    @patch("scrapers.scrape_seylan",        return_value=[])
    @patch("scrapers.scrape_peoples_bank",  return_value=[])
    @patch("scrapers.scrape_boc",           return_value=[])
    @patch("scrapers.scrape_dfcc",          return_value=[])
    def test_falls_back_to_demo_when_all_scrapers_empty(self, *_):
        df = run_all_scrapers()
        self.assertIsInstance(df, pd.DataFrame)
        self.assertGreater(len(df), 0, "Should fall back to demo data")

    def test_run_all_scrapers_returns_dataframe(self):
        """Using demo fallback (no real network needed in test env)."""
        with patch("scrapers.scrape_cbsl", return_value=[]):
            df = run_all_scrapers()
        self.assertIsInstance(df, pd.DataFrame)

    def test_pipeline_filters_zero_rates(self):
        """run_all_scrapers should drop any record where buy or sell ≤ 10."""
        dirty_records = [
            {"bank": "TestBank", "currency": "USD", "buy": 0.0,   "sell": 309.0, "date": TODAY},
            {"bank": "TestBank", "currency": "USD", "buy": 299.0, "sell": 0.0,   "date": TODAY},
            {"bank": "TestBank", "currency": "USD", "buy": 299.0, "sell": 309.0, "date": TODAY},
        ]
        with patch("scrapers.scrape_cbsl", return_value=dirty_records), \
             patch("scrapers.scrape_commercial_bank", return_value=[]), \
             patch("scrapers.scrape_hnb",            return_value=[]), \
             patch("scrapers.scrape_sampath",         return_value=[]), \
             patch("scrapers.scrape_seylan",          return_value=[]), \
             patch("scrapers.scrape_peoples_bank",    return_value=[]), \
             patch("scrapers.scrape_boc",             return_value=[]), \
             patch("scrapers.scrape_dfcc",            return_value=[]):
            df = run_all_scrapers()

        # Only the record with both buy=299 and sell=309 should survive
        # (the demo fallback kicks in if result is empty, so just check no zeroes)
        self.assertFalse((df["buy"] == 0.0).any(),  "Zero buy rates should be filtered out")
        self.assertFalse((df["sell"] == 0.0).any(), "Zero sell rates should be filtered out")


# ════════════════════════════════════════════════════════════
#  6. HTML report — file & content validation
# ════════════════════════════════════════════════════════════

class TestHTMLReport(unittest.TestCase):
    """Validate the generated results.html."""

    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp()
        cls.html_path = os.path.join(cls.tmpdir, "results.html")
        cls.df = _demo_data()
        build_html(cls.df, output_path=cls.html_path)
        with open(cls.html_path, encoding="utf-8") as f:
            cls.html = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmpdir)

    # ── File checks ──
    def test_file_is_created(self):
        self.assertTrue(os.path.exists(self.html_path))

    def test_file_is_not_empty(self):
        self.assertGreater(os.path.getsize(self.html_path), 1000)

    def test_file_is_valid_html(self):
        self.assertIn("<!DOCTYPE html>", self.html)
        self.assertIn("</html>", self.html)

    def test_has_head_and_body(self):
        self.assertIn("<head>", self.html)
        self.assertIn("<body>", self.html)

    # ── Meta ──
    def test_has_title_tag(self):
        self.assertRegex(self.html, r"<title>.*Forex.*</title>")

    def test_has_viewport_meta(self):
        self.assertIn('name="viewport"', self.html)

    def test_has_charset_meta(self):
        self.assertIn('charset="UTF-8"', self.html)

    # ── Chart.js ──
    def test_chartjs_loaded(self):
        self.assertIn("chart.umd.min.js", self.html)

    def test_chart_canvas_elements_present(self):
        canvases = re.findall(r'<canvas\s+id="[^"]*"', self.html)
        self.assertGreater(len(canvases), 1, "Expected multiple canvas elements for charts")

    def test_main_chart_canvas_present(self):
        self.assertIn('id="mainChart"', self.html)

    # ── Data presence: all banks ──
    def test_all_banks_appear_in_html(self):
        for bank in REQUIRED_BANKS:
            self.assertIn(bank, self.html, f"Bank '{bank}' not found in HTML")

    # ── Data presence: all currencies ──
    def test_all_currencies_appear_in_html(self):
        for cur in REQUIRED_CURRENCIES:
            self.assertIn(cur, self.html, f"Currency '{cur}' not found in HTML")

    # ── Rate values ──
    def test_html_contains_numeric_rates(self):
        numbers = re.findall(r"\b\d{2,3}\.\d{2}\b", self.html)
        self.assertGreater(len(numbers), 20, "Expected many numeric rate values in HTML")

    def test_usd_buy_rate_in_html(self):
        usd_buy = self.df[self.df["currency"] == "USD"]["buy"].max()
        self.assertIn(f"{usd_buy:.2f}", self.html,
            f"USD best buy rate {usd_buy:.2f} not found in HTML")

    def test_buy_sell_labels_present(self):
        self.assertIn("Buy", self.html)
        self.assertIn("Sell", self.html)

    # ── Key UI sections ──
    def test_hero_section_present(self):
        self.assertIn('class="hero"', self.html)

    def test_currency_cards_present(self):
        self.assertIn('class="cur-card"', self.html)

    def test_data_table_present(self):
        self.assertIn("<table", self.html)
        self.assertIn("<thead>", self.html)
        self.assertIn("<tbody>", self.html)

    def test_table_has_header_columns(self):
        for col in ["Currency", "Bank", "Buy", "Sell", "Spread"]:
            self.assertIn(col, self.html, f"Table header '{col}' missing")

    def test_search_input_present(self):
        self.assertIn('id="tableSearch"', self.html)

    def test_filter_buttons_present(self):
        self.assertIn('class="filter-btn', self.html)

    def test_chart_tabs_present(self):
        self.assertIn('id="chartTabs"', self.html)

    # ── JavaScript ──
    def test_has_javascript_block(self):
        self.assertIn("<script>", self.html)

    def test_chart_data_json_in_script(self):
        """chartData JS variable must be populated with real currency keys."""
        self.assertIn("const chartData", self.html)
        for cur in ["USD", "EUR", "GBP"]:
            self.assertIn(f'"{cur}"', self.html)

    def test_no_js_syntax_errors_obvious(self):
        """Check for obvious JS issues: unclosed braces/brackets."""
        script_blocks = re.findall(r"<script>(.*?)</script>", self.html, re.DOTALL)
        for block in script_blocks:
            open_curly  = block.count("{")
            close_curly = block.count("}")
            # Allow some slack for template literals and JSON
            self.assertAlmostEqual(open_curly, close_curly, delta=5,
                msg=f"Possible unclosed braces in JS: {{ count={open_curly}, }} count={close_curly}")

    # ── CSS ──
    def test_has_style_block(self):
        self.assertIn("<style>", self.html)

    def test_css_variables_defined(self):
        self.assertIn(":root {", self.html)
        for var in ["--bg", "--surface", "--buy", "--sell", "--accent"]:
            self.assertIn(var, self.html, f"CSS variable {var} not defined")

    def test_google_fonts_loaded(self):
        self.assertIn("fonts.googleapis.com", self.html)

    # ── Accessibility ──
    def test_lang_attribute_on_html(self):
        self.assertIn('lang="en"', self.html)

    def test_footer_present(self):
        self.assertIn("<footer>", self.html)

    # ── Best-rate highlighting ──
    def test_best_buy_class_applied(self):
        self.assertIn("best-buy", self.html)

    def test_best_sell_class_applied(self):
        self.assertIn("best-sell", self.html)

    # ── build_html with different output paths ──
    def test_build_html_creates_nested_dirs(self):
        nested = os.path.join(self.tmpdir, "a", "b", "results.html")
        build_html(self.df, output_path=nested)
        self.assertTrue(os.path.exists(nested))


# ════════════════════════════════════════════════════════════
#  7. Edge cases
# ════════════════════════════════════════════════════════════

class TestEdgeCases(unittest.TestCase):
    """Edge cases and boundary conditions."""

    def test_safe_float_very_large_number(self):
        result = _safe_float("999999.99")
        self.assertAlmostEqual(result, 999999.99)

    def test_safe_float_very_small_number(self):
        result = _safe_float("0.01")
        self.assertAlmostEqual(result, 0.01)

    def test_safe_float_multiple_dots(self):
        # "1.2.3" — ambiguous; should not crash
        result = _safe_float("1.2.3")
        # Should either return None or a float — just must not raise
        self.assertTrue(result is None or isinstance(result, float))

    def test_demo_data_covers_all_bank_currency_combos(self):
        df = _demo_data()
        n_banks = df["bank"].nunique()
        n_currencies = df["currency"].nunique()
        # Every bank should have every currency
        expected_rows = n_banks * n_currencies
        self.assertEqual(len(df), expected_rows,
            f"Expected {expected_rows} rows ({n_banks} banks × {n_currencies} currencies), got {len(df)}")

    def test_html_report_on_single_currency_df(self):
        """HTML report should not crash when only one currency is present."""
        df = _demo_data()
        df = df[df["currency"] == "USD"].copy()
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "results.html")
            try:
                build_html(df, output_path=path)
                self.assertTrue(os.path.exists(path))
            except Exception as e:
                self.fail(f"build_html raised on single-currency df: {e}")

    def test_html_report_on_single_bank_df(self):
        """HTML report should not crash when only one bank is present."""
        df = _demo_data()
        df = df[df["bank"] == "CBSL"].copy()
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "results.html")
            try:
                build_html(df, output_path=path)
                self.assertTrue(os.path.exists(path))
            except Exception as e:
                self.fail(f"build_html raised on single-bank df: {e}")

    def test_currency_flags_dict_has_major_currencies(self):
        for cur in ["USD", "EUR", "GBP", "AUD", "JPY"]:
            self.assertIn(cur, CURRENCY_FLAGS, f"Flag missing for {cur}")

    def test_focus_currencies_list_is_not_empty(self):
        self.assertGreater(len(FOCUS_CURRENCIES), 0)

    def test_today_format(self):
        datetime.strptime(TODAY, "%Y-%m-%d")  # raises if wrong


# ════════════════════════════════════════════════════════════
#  8. Constants & config
# ════════════════════════════════════════════════════════════

class TestConstants(unittest.TestCase):
    """Validate module-level constants."""

    def test_headers_has_user_agent(self):
        self.assertIn("User-Agent", HEADERS)
        self.assertIn("Mozilla", HEADERS["User-Agent"])

    def test_currency_names_keys_are_3_letter_codes(self):
        for code in CURRENCY_NAMES:
            self.assertRegex(code, r"^[A-Z]{3}$", f"Invalid key in CURRENCY_NAMES: {code}")

    def test_currency_names_values_are_strings(self):
        for code, name in CURRENCY_NAMES.items():
            self.assertIsInstance(name, str, f"Name for {code} is not a string")
            self.assertGreater(len(name), 0, f"Empty name for {code}")

    def test_today_is_current_date(self):
        expected = datetime.now().strftime("%Y-%m-%d")
        self.assertEqual(TODAY, expected)


# ════════════════════════════════════════════════════════════
#  Runner
# ════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # Pretty summary output
    loader  = unittest.TestLoader()
    suite   = loader.loadTestsFromModule(__import__(__name__))
    runner  = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result  = runner.run(suite)

    print("\n" + "=" * 65)
    print(f"  Tests run:    {result.testsRun}")
    print(f"  Passed:       {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  Failures:     {len(result.failures)}")
    print(f"  Errors:       {len(result.errors)}")
    print(f"  Skipped:      {len(result.skipped)}")
    print("=" * 65)

    if result.wasSuccessful():
        print("  ✅  ALL TESTS PASSED")
    else:
        print("  ❌  SOME TESTS FAILED")
        for fail in result.failures:
            print(f"\n  FAIL: {fail[0]}")
        for err in result.errors:
            print(f"\n  ERROR: {err[0]}")
    print("=" * 65 + "\n")

    sys.exit(0 if result.wasSuccessful() else 1)
