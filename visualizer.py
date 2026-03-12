"""
visualizer.py
-------------
Creates charts for:
1. Buy/Sell rate comparison across banks (grouped bar chart)
2. Bid-Ask spread comparison (bar chart)
3. Historical currency fluctuation (line chart) – optional, needs historical CSV
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.gridspec as gridspec
import numpy as np
from datetime import datetime

OUTPUT_DIR = "output"
HISTORY_CSV = os.path.join(OUTPUT_DIR, "historical_rates.csv")

# Color palette
PALETTE = [
    "#2196F3", "#4CAF50", "#FF5722", "#9C27B0",
    "#FF9800", "#00BCD4", "#E91E63", "#607D8B",
]

FOCUS_CURRENCIES = ["USD", "EUR", "GBP", "AUD", "JPY", "SGD", "CAD", "AED", "SAR"]


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


# ─────────────────────────────────────────────
#  1. Summary Table (console)
# ─────────────────────────────────────────────
def print_summary(df: pd.DataFrame):
    """Print a formatted summary table to the console."""
    print("\n" + "=" * 80)
    print("  SRI LANKA FOREIGN EXCHANGE RATES SUMMARY")
    print(f"  As of: {datetime.now().strftime('%d %B %Y, %H:%M')}")
    print("=" * 80)

    currencies = [c for c in FOCUS_CURRENCIES if c in df["currency"].unique()]

    for currency in currencies:
        sub = df[df["currency"] == currency][["bank", "buy", "sell"]].copy()
        sub["spread"] = sub["sell"] - sub["buy"]
        sub = sub.sort_values("buy", ascending=False)
        print(f"\n  {currency} / LKR")
        print(f"  {'Bank':<22} {'Buy':>10} {'Sell':>10} {'Spread':>10}")
        print(f"  {'-'*22} {'-'*10} {'-'*10} {'-'*10}")
        for _, row in sub.iterrows():
            print(f"  {row['bank']:<22} {row['buy']:>10.2f} {row['sell']:>10.2f} {row['spread']:>10.2f}")

        best_buy  = sub.loc[sub["buy"].idxmax(),  ["bank", "buy"]]
        best_sell = sub.loc[sub["sell"].idxmin(), ["bank", "sell"]]
        print(f"\n  ★ Best buying  rate: {best_buy['bank']:<20} → {best_buy['buy']:.2f}")
        print(f"  ★ Best selling rate: {best_sell['bank']:<20} → {best_sell['sell']:.2f}")

    print("\n" + "=" * 80 + "\n")


# ─────────────────────────────────────────────
#  2. Buy/Sell comparison chart (per currency)
# ─────────────────────────────────────────────
def plot_buy_sell_comparison(df: pd.DataFrame):
    """Grouped bar chart: buy vs sell rate per bank for each currency."""
    ensure_output_dir()

    currencies = [c for c in FOCUS_CURRENCIES if c in df["currency"].unique()]
    n = len(currencies)
    if n == 0:
        print("No data to plot.")
        return

    cols = 3
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(20, rows * 5))
    fig.suptitle(
        "Foreign Currency Buy / Sell Rates at Sri Lankan Banks\n"
        f"(LKR per 1 unit of foreign currency) — {datetime.now().strftime('%d %B %Y')}",
        fontsize=15, fontweight="bold", y=1.01
    )

    axes = np.array(axes).flatten()

    for idx, currency in enumerate(currencies):
        ax = axes[idx]
        sub = df[df["currency"] == currency].copy()
        sub = sub.drop_duplicates(subset="bank").sort_values("buy", ascending=False)

        banks = sub["bank"].tolist()
        buys  = sub["buy"].tolist()
        sells = sub["sell"].tolist()

        x = np.arange(len(banks))
        width = 0.38

        bars_buy  = ax.bar(x - width/2, buys,  width, label="Buy Rate",  color="#2196F3", alpha=0.85)
        bars_sell = ax.bar(x + width/2, sells, width, label="Sell Rate", color="#FF5722", alpha=0.85)

        # Value labels on bars
        for bar in bars_buy:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 0.3, f"{h:.1f}",
                    ha="center", va="bottom", fontsize=7, color="#0D47A1")
        for bar in bars_sell:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 0.3, f"{h:.1f}",
                    ha="center", va="bottom", fontsize=7, color="#BF360C")

        ax.set_title(f"{currency} / LKR", fontsize=13, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(banks, rotation=35, ha="right", fontsize=8)
        ax.set_ylabel("LKR Rate", fontsize=9)
        ax.legend(fontsize=8)
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f"))

        # Highlight best buy (highest) and best sell (lowest)
        if buys:
            best_buy_idx  = int(np.argmax(buys))
            best_sell_idx = int(np.argmin(sells))
            bars_buy[best_buy_idx].set_edgecolor("gold")
            bars_buy[best_buy_idx].set_linewidth(2.5)
            bars_sell[best_sell_idx].set_edgecolor("gold")
            bars_sell[best_sell_idx].set_linewidth(2.5)

        ax.set_facecolor("#FAFAFA")
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    # Hide unused axes
    for ax in axes[n:]:
        ax.set_visible(False)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "buy_sell_comparison.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"✔  Chart saved: {path}")


# ─────────────────────────────────────────────
#  3. Bid-Ask Spread comparison
# ─────────────────────────────────────────────
def plot_spread_analysis(df: pd.DataFrame):
    """Bar chart showing bid-ask spread per bank per currency."""
    ensure_output_dir()

    currencies = [c for c in FOCUS_CURRENCIES if c in df["currency"].unique()]
    df2 = df[df["currency"].isin(currencies)].copy()
    df2["spread"] = df2["sell"] - df2["buy"]

    pivot = df2.pivot_table(index="currency", columns="bank", values="spread", aggfunc="mean")

    fig, ax = plt.subplots(figsize=(16, 7))
    pivot.plot(kind="bar", ax=ax, colormap="tab10", alpha=0.85, width=0.75)

    ax.set_title(
        "Bid-Ask Spread per Currency by Bank\n"
        f"(Sell Rate − Buy Rate, in LKR) — {datetime.now().strftime('%d %B %Y')}",
        fontsize=14, fontweight="bold"
    )
    ax.set_xlabel("Currency", fontsize=11)
    ax.set_ylabel("Spread (LKR)", fontsize=11)
    ax.set_xticklabels(pivot.index, rotation=0, fontsize=11)
    ax.legend(title="Bank", bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_facecolor("#FAFAFA")

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "spread_analysis.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"✔  Chart saved: {path}")


# ─────────────────────────────────────────────
#  4. Heatmap: rates across banks & currencies
# ─────────────────────────────────────────────
def plot_rate_heatmap(df: pd.DataFrame, rate_type="buy"):
    """Heatmap showing buy or sell rates across banks and currencies."""
    ensure_output_dir()

    currencies = [c for c in FOCUS_CURRENCIES if c in df["currency"].unique()]
    df2 = df[df["currency"].isin(currencies)].copy()

    pivot = df2.pivot_table(index="bank", columns="currency", values=rate_type, aggfunc="mean")

    # Normalize each column (currency) for better color contrast
    norm_pivot = pivot.apply(lambda col: (col - col.min()) / (col.max() - col.min() + 1e-9))

    fig, ax = plt.subplots(figsize=(14, 6))
    im = ax.imshow(norm_pivot.values, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)

    ax.set_xticks(range(len(norm_pivot.columns)))
    ax.set_xticklabels(norm_pivot.columns, fontsize=10, fontweight="bold")
    ax.set_yticks(range(len(norm_pivot.index)))
    ax.set_yticklabels(norm_pivot.index, fontsize=9)

    # Annotate cells with actual values
    for i in range(len(norm_pivot.index)):
        for j in range(len(norm_pivot.columns)):
            val = pivot.values[i, j]
            if not np.isnan(val):
                ax.text(j, i, f"{val:.1f}", ha="center", va="center",
                        fontsize=8, color="black")

    ax.set_title(
        f"Exchange Rate Heatmap ({rate_type.upper()} Rates) — Sri Lankan Banks\n"
        f"Green = Best {rate_type} rate, Red = Worst | {datetime.now().strftime('%d %B %Y')}",
        fontsize=13, fontweight="bold"
    )
    plt.colorbar(im, ax=ax, label="Relative Rate (normalized per currency)")
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, f"heatmap_{rate_type}.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"✔  Chart saved: {path}")


# ─────────────────────────────────────────────
#  5. Historical Fluctuation (optional)
# ─────────────────────────────────────────────
def save_to_history(df: pd.DataFrame):
    """Append today's data to historical CSV."""
    ensure_output_dir()
    if os.path.exists(HISTORY_CSV):
        hist = pd.read_csv(HISTORY_CSV)
        # Avoid duplicates for today
        hist = hist[hist["date"] != df["date"].iloc[0]]
        combined = pd.concat([hist, df], ignore_index=True)
    else:
        combined = df.copy()
    combined.to_csv(HISTORY_CSV, index=False)
    print(f"✔  Historical data saved to: {HISTORY_CSV}")


def plot_historical_fluctuation(currencies=None):
    """Line chart showing rate fluctuation over time (requires historical CSV)."""
    ensure_output_dir()

    if not os.path.exists(HISTORY_CSV):
        print("⚠  No historical data found. Run the script daily to build history.")
        return

    hist = pd.read_csv(HISTORY_CSV)
    hist["date"] = pd.to_datetime(hist["date"])

    if currencies is None:
        currencies = ["USD", "EUR", "GBP"]

    currencies = [c for c in currencies if c in hist["currency"].unique()]
    if not currencies:
        print("⚠  No matching currencies in historical data.")
        return

    # Focus on CBSL rates for clean trend line; fallback to average
    source = "CBSL" if "CBSL" in hist["bank"].unique() else hist["bank"].iloc[0]

    fig, axes = plt.subplots(len(currencies), 1, figsize=(14, 4 * len(currencies)), sharex=True)
    if len(currencies) == 1:
        axes = [axes]

    fig.suptitle(
        "Currency Fluctuation Over Time (LKR)\n"
        f"Source: {source}",
        fontsize=14, fontweight="bold"
    )

    for ax, currency in zip(axes, currencies):
        sub = hist[(hist["currency"] == currency) & (hist["bank"] == source)].sort_values("date")
        if sub.empty:
            sub = hist[hist["currency"] == currency].groupby("date")[["buy", "sell"]].mean().reset_index()

        ax.plot(sub["date"], sub["buy"],  label="Buy Rate",  color="#2196F3", linewidth=2, marker="o", markersize=4)
        ax.plot(sub["date"], sub["sell"], label="Sell Rate", color="#FF5722", linewidth=2, marker="s", markersize=4)
        ax.fill_between(sub["date"], sub["buy"], sub["sell"], alpha=0.1, color="#9C27B0", label="Spread")

        ax.set_title(f"{currency} / LKR", fontsize=12, fontweight="bold")
        ax.set_ylabel("LKR Rate", fontsize=10)
        ax.legend(fontsize=9)
        ax.grid(linestyle="--", alpha=0.4)
        ax.set_facecolor("#FAFAFA")
        ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%d %b '%y"))
        fig.autofmt_xdate()

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "historical_fluctuation.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"✔  Chart saved: {path}")


# ─────────────────────────────────────────────
#  6. Dashboard (all-in-one summary image)
# ─────────────────────────────────────────────
def plot_dashboard(df: pd.DataFrame):
    """Single-page summary dashboard combining key charts."""
    ensure_output_dir()

    top_currencies = [c for c in ["USD", "EUR", "GBP", "AUD", "SGD"] if c in df["currency"].unique()]
    if not top_currencies:
        top_currencies = df["currency"].unique()[:5].tolist()

    fig = plt.figure(figsize=(22, 16))
    fig.patch.set_facecolor("#1E1E2E")

    title = fig.suptitle(
        "🇱🇰  Sri Lanka Forex Dashboard  —  Buy & Sell Exchange Rates (LKR)\n"
        f"  {datetime.now().strftime('%A, %d %B %Y  |  %H:%M')}",
        fontsize=16, fontweight="bold", color="white", y=0.98
    )

    gs = gridspec.GridSpec(2, 3, hspace=0.55, wspace=0.4)

    for idx, currency in enumerate(top_currencies[:6]):
        row, col = divmod(idx, 3)
        ax = fig.add_subplot(gs[row, col])
        ax.set_facecolor("#2A2A3E")

        sub = df[df["currency"] == currency].drop_duplicates("bank").sort_values("buy", ascending=False)
        banks = sub["bank"].tolist()
        buys  = sub["buy"].tolist()
        sells = sub["sell"].tolist()
        x = np.arange(len(banks))
        w = 0.38

        b1 = ax.bar(x - w/2, buys,  w, label="Buy",  color="#42A5F5", alpha=0.9)
        b2 = ax.bar(x + w/2, sells, w, label="Sell", color="#EF5350", alpha=0.9)

        for bar in list(b1) + list(b2):
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 0.2, f"{h:.0f}",
                    ha="center", va="bottom", fontsize=6.5, color="white")

        ax.set_title(f"{currency} / LKR", fontsize=12, fontweight="bold", color="white", pad=6)
        ax.set_xticks(x)
        ax.set_xticklabels(banks, rotation=35, ha="right", fontsize=7, color="#CCCCCC")
        ax.tick_params(axis="y", colors="#CCCCCC")
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f"))
        ax.legend(fontsize=8, facecolor="#2A2A3E", labelcolor="white", framealpha=0.7)
        ax.grid(axis="y", linestyle="--", alpha=0.2, color="white")
        for spine in ax.spines.values():
            spine.set_edgecolor("#555555")

    path = os.path.join(OUTPUT_DIR, "dashboard.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"✔  Dashboard saved: {path}")
