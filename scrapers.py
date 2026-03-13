"""
scrapers.py
-----------
Scrapes foreign currency buying/selling rates from Sri Lankan banks and CBSL.
Each scraper returns a list of dicts:
  { 'bank': str, 'currency': str, 'buy': float, 'sell': float, 'date': str }
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
import re
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

TODAY = datetime.now().strftime("%Y-%m-%d")

CURRENCY_NAMES = {
    "USD": "US Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
    "JPY": "Japanese Yen",
    "AUD": "Australian Dollar",
    "CAD": "Canadian Dollar",
    "SGD": "Singapore Dollar",
    "CHF": "Swiss Franc",
    "CNY": "Chinese Yuan",
    "INR": "Indian Rupee",
    "SAR": "Saudi Riyal",
    "AED": "UAE Dirham",
    "QAR": "Qatari Riyal",
    "KWD": "Kuwaiti Dinar",
    "MYR": "Malaysian Ringgit",
    "HKD": "Hong Kong Dollar",
    "SEK": "Swedish Krona",
    "NOK": "Norwegian Krone",
    "DKK": "Danish Krone",
    "NZD": "New Zealand Dollar",
}

def _safe_float(text):
    """Safely convert scraped text to float."""
    if not text:
        return None
    cleaned = re.sub(r"[^\d.]", "", str(text).strip())
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


# ─────────────────────────────────────────────
#  CBSL – Daily Buy & Sell TT Rates
# ─────────────────────────────────────────────
def scrape_cbsl():
    """Scrape CBSL daily TT buy/sell rates for major currencies."""
    url = "https://www.cbsl.gov.lk/cbsl_custom/exrates/exrates.php"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # The CBSL page has a table with Currency | Buying | Selling columns
        table = soup.find("table")
        if not table:
            # Try alternate URL
            url2 = "https://www.cbsl.gov.lk/en/rates-and-indicators/exchange-rates/daily-buy-and-sell-exchange-rates"
            resp = requests.get(url2, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            table = soup.find("table")

        if not table:
            log.warning("CBSL: No table found on page.")
            return records

        rows = table.find_all("tr")
        for row in rows:
            cols = row.find_all(["td", "th"])
            if len(cols) < 3:
                continue
            texts = [c.get_text(strip=True) for c in cols]
            # Look for known currency codes in the first two columns
            currency = None
            for t in texts[:2]:
                code = t.upper().strip()
                if code in CURRENCY_NAMES:
                    currency = code
                    break
                # Try extracting 3-letter code from text like "US Dollar (USD)"
                match = re.search(r"\b([A-Z]{3})\b", t)
                if match and match.group(1) in CURRENCY_NAMES:
                    currency = match.group(1)
                    break

            if not currency:
                continue

            # Try to get buy / sell from remaining columns
            numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
            if len(numbers) >= 2:
                records.append({
                    "bank": "CBSL",
                    "currency": currency,
                    "buy": numbers[0],
                    "sell": numbers[1],
                    "date": TODAY,
                })

        log.info(f"CBSL: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"CBSL scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Commercial Bank of Ceylon
# ─────────────────────────────────────────────
def scrape_commercial_bank():
    """Scrape Commercial Bank of Ceylon exchange rates."""
    url = "https://www.combank.lk/rates-tariff#exchange-rates"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "Commercial Bank",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"Commercial Bank: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"Commercial Bank scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Hatton National Bank (HNB)
# ─────────────────────────────────────────────
def scrape_hnb():
    """Scrape HNB exchange rates."""
    url = "https://www.hnb.net/exchange-rates"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "HNB",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"HNB: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"HNB scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Sampath Bank
# ─────────────────────────────────────────────
def scrape_sampath():
    """Scrape Sampath Bank exchange rates."""
    url = "https://www.sampath.lk/en/exchange-rates"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "Sampath Bank",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"Sampath Bank: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"Sampath Bank scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Seylan Bank
# ─────────────────────────────────────────────
def scrape_seylan():
    """Scrape Seylan Bank exchange rates."""
    url = "https://www.seylan.lk/exchange-rates"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "Seylan Bank",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"Seylan Bank: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"Seylan Bank scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  People's Bank
# ─────────────────────────────────────────────
def scrape_peoples_bank():
    """Scrape People's Bank exchange rates."""
    url = "https://www.peoplesbank.lk/exchange-rates/"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "People's Bank",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"People's Bank: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"People's Bank scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Bank of Ceylon (BOC)
# ─────────────────────────────────────────────
def scrape_boc():
    """Scrape Bank of Ceylon exchange rates."""
    url = "https://www.boc.lk/rates-tariff/exchange-rates"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "Bank of Ceylon",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"Bank of Ceylon: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"Bank of Ceylon scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  DFCC Bank
# ─────────────────────────────────────────────
def scrape_dfcc():
    """Scrape DFCC Bank exchange rates."""
    url = "https://www.dfcc.lk/rates-and-tariff/exchange-rates/"
    records = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows:
                cols = row.find_all(["td", "th"])
                if len(cols) < 3:
                    continue
                texts = [c.get_text(strip=True) for c in cols]
                currency = None
                for t in texts[:2]:
                    match = re.search(r"\b([A-Z]{3})\b", t.upper())
                    if match and match.group(1) in CURRENCY_NAMES:
                        currency = match.group(1)
                        break
                if not currency:
                    continue
                numbers = [_safe_float(t) for t in texts if _safe_float(t) is not None]
                if len(numbers) >= 2:
                    records.append({
                        "bank": "DFCC Bank",
                        "currency": currency,
                        "buy": numbers[0],
                        "sell": numbers[1],
                        "date": TODAY,
                    })

        log.info(f"DFCC Bank: scraped {len(records)} records.")
    except Exception as e:
        log.error(f"DFCC Bank scraper failed: {e}")
    return records


# ─────────────────────────────────────────────
#  Run all scrapers
# ─────────────────────────────────────────────
def run_all_scrapers():
    """Run all bank scrapers and return combined DataFrame."""
    import pandas as pd

    scrapers = [
        scrape_cbsl,
        scrape_commercial_bank,
        scrape_hnb,
        scrape_sampath,
        scrape_seylan,
        scrape_peoples_bank,
        scrape_boc,
        scrape_dfcc,
    ]

    all_records = []
    for scraper in scrapers:
        records = scraper()
        all_records.extend(records)

    if not all_records:
        log.warning("No records scraped from any bank. Using demo data.")
        return _demo_data()

    df = pd.DataFrame(all_records)
    df = df.dropna(subset=["buy", "sell"])
    # Sanity check: LKR rates should be > 10 (all major currencies cost > 10 LKR)
    df = df[(df["buy"] > 10) & (df["sell"] > 10)]
    log.info(f"Total valid records: {len(df)}")
    return df


def _demo_data():
    """
    Fallback demo data based on approximate LKR rates as of March 2026.
    Used when scraping fails (e.g., no internet, page layout changes).
    """
    import pandas as pd

    data = []
    base = {
        "USD": (299.50, 309.50),
        "EUR": (325.00, 336.00),
        "GBP": (379.00, 392.00),
        "JPY": (1.98,  2.08),
        "AUD": (190.00, 198.00),
        "CAD": (218.00, 226.00),
        "SGD": (222.00, 230.00),
        "CHF": (332.00, 343.00),
        "CNY": (41.00,  43.00),
        "SAR": (79.80,  82.50),
        "AED": (81.50,  84.00),
    }
    # Adjustments are percentage offsets (+/-) applied to the midpoint.
    # Using % keeps JPY (tiny values) and KWD (large values) both valid.
    banks = [
        ("CBSL",            0.00),
        ("Commercial Bank", 0.15),
        ("HNB",            -0.10),
        ("Sampath Bank",    0.08),
        ("Seylan Bank",    -0.05),
        ("People's Bank",   0.12),
        ("Bank of Ceylon", -0.08),
        ("DFCC Bank",       0.06),
    ]

    for bank, pct_adj in banks:
        for currency, (buy, sell) in base.items():
            mid = (buy + sell) / 2
            half_spread = (sell - buy) / 2
            adj = mid * pct_adj / 100
            data.append({
                "bank": bank,
                "currency": currency,
                "buy":  round(mid - half_spread + adj, 2),
                "sell": round(mid + half_spread + adj, 2),
                "date": TODAY,
            })

    return pd.DataFrame(data)
