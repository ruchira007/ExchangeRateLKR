# 🇱🇰 Sri Lanka Forex Scraper & Visualizer

Scrapes **foreign currency buying & selling rates** from 8 Sri Lankan banks,
summarizes them in the terminal, and generates beautiful charts.

## 📦 Banks Covered

| Bank | Source |
|---|---|
| CBSL (Central Bank) | cbsl.gov.lk |
| Commercial Bank of Ceylon | combank.lk |
| Hatton National Bank (HNB) | hnb.net |
| Sampath Bank | sampath.lk |
| Seylan Bank | seylan.lk |
| People's Bank | peoplesbank.lk |
| Bank of Ceylon (BOC) | boc.lk |
| DFCC Bank | dfcc.lk |

## 💱 Currencies Tracked

USD, EUR, GBP, JPY, AUD, CAD, SGD, CHF, CNY, SAR, AED, and more.

## 🚀 Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run with live scraping
python main.py

# 3. Run with demo data (no internet needed)
python main.py --demo

# 4. Include historical fluctuation chart
python main.py --history

# 5. Specify currencies for historical chart
python main.py --history --currencies USD EUR GBP AUD
```

## 📊 Output Charts

All charts are saved in the `output/` folder:

| File | Description |
|---|---|
| `dashboard.png` | All-in-one dark-mode dashboard (top 5 currencies) |
| `buy_sell_comparison.png` | Grouped bar chart: buy vs sell per bank per currency |
| `spread_analysis.png` | Bid-ask spread comparison across banks |
| `heatmap_buy.png` | Buy rate heatmap (green = best rate) |
| `heatmap_sell.png` | Sell rate heatmap |
| `historical_fluctuation.png` | Rate trend over time (builds with each daily run) |
| `rates_today.csv` | Raw scraped data as CSV |
| `historical_rates.csv` | Cumulative historical data |

## 📈 Building Historical Data

The historical fluctuation chart becomes more useful over time.
To build it up, run the script daily (e.g. via a cron job):

```bash
# Run every weekday at 10am (after CBSL publishes rates)
0 10 * * 1-5 cd /path/to/lk-forex-scraper && python main.py --history
```

## ⚠️ Notes

- Exchange rates are scraped from public bank websites and are for **indicative purposes only**.
- CBSL TT rates are the official daily averages, published around **9:30 AM on business days**.
- If a bank changes its website layout, its scraper may need updating.
- Use `--demo` flag to test the visualization without internet access.

## 📁 Project Structure

```
lk-forex-scraper/
├── main.py           # Entry point
├── scrapers.py       # All bank scrapers + demo data
├── visualizer.py     # All chart generation functions
├── requirements.txt  # Python dependencies
├── README.md         # This file
└── output/           # Generated charts and CSVs (auto-created)
    ├── dashboard.png
    ├── buy_sell_comparison.png
    ├── spread_analysis.png
    ├── heatmap_buy.png
    ├── heatmap_sell.png
    ├── rates_today.csv
    └── historical_rates.csv
```
