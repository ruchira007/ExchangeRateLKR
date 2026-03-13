"""
main.py
-------
Sri Lanka Forex Scraper & Visualizer
-------------------------------------
Scrapes foreign currency buying/selling rates from 8 Sri Lankan banks,
summarizes the data in the console, and generates 5 charts:
  1. buy_sell_comparison.png  – grouped bar chart per currency
  2. spread_analysis.png      – bid-ask spread per bank
  3. heatmap_buy.png          – heatmap of buy rates
  4. heatmap_sell.png         – heatmap of sell rates
  5. dashboard.png            – all-in-one dark-mode dashboard
  6. historical_fluctuation.png (optional – builds over multiple runs)

Usage:
    python main.py              # scrape live + generate charts
    python main.py --demo       # use built-in demo data (no internet needed)
    python main.py --history    # also plot historical fluctuation
"""

import sys
import argparse
import pandas as pd
from scrapers import run_all_scrapers, _demo_data
from html_reporter import build_html
from visualizer import (
    print_summary,
    plot_buy_sell_comparison,
    plot_spread_analysis,
    plot_rate_heatmap,
    plot_dashboard,
    save_to_history,
    plot_historical_fluctuation,
)


def main():
    parser = argparse.ArgumentParser(description="LK Forex Scraper & Visualizer")
    parser.add_argument("--demo",    action="store_true", help="Use demo data instead of live scraping")
    parser.add_argument("--history", action="store_true", help="Plot historical fluctuation chart")
    parser.add_argument(
        "--currencies", nargs="+", default=["USD", "EUR", "GBP"],
        help="Currencies for historical chart (default: USD EUR GBP)"
    )
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("  🇱🇰  LK FOREX SCRAPER  —  Sri Lanka Exchange Rates")
    print("=" * 60)

    # ── Step 1: Get data ──────────────────────────────────────
    if args.demo:
        print("\n📊 Using built-in demo data...")
        df = _demo_data()
    else:
        print("\n🌐 Scraping exchange rates from Sri Lankan banks...")
        df = run_all_scrapers()

    if df.empty:
        print("❌ No data available. Run with --demo to use sample data.")
        sys.exit(1)

    print(f"\n✅ Data ready: {len(df)} records from {df['bank'].nunique()} sources "
          f"covering {df['currency'].nunique()} currencies.\n")

    # ── Step 2: Console summary ───────────────────────────────
    print_summary(df)

    # ── Step 3: Save to CSV ───────────────────────────────────
    import os
    os.makedirs("output", exist_ok=True)
    csv_path = "output/rates_today.csv"
    df.to_csv(csv_path, index=False)
    print(f"✔  Raw data saved to: {csv_path}")

    # ── Step 4: Generate charts ───────────────────────────────
    print("\n📈 Generating charts...")
    plot_buy_sell_comparison(df)
    plot_spread_analysis(df)
    plot_rate_heatmap(df, rate_type="buy")
    plot_rate_heatmap(df, rate_type="sell")
    plot_dashboard(df)

    # ── Step 5: HTML Report ───────────────────────────────────
    build_html(df, output_path="output/results.html")

    # ── Step 6: Historical (optional) ────────────────────────
    save_to_history(df)
    if args.history:
        print("\n📉 Generating historical fluctuation chart...")
        plot_historical_fluctuation(currencies=args.currencies)
    else:
        print("\n💡 Tip: Run with --history flag to plot currency fluctuation over time.")
        print("   (Run the script daily to build up historical data.)")

    print("\n✅ All done! Charts saved in the 'output/' folder.\n")


if __name__ == "__main__":
    main()
