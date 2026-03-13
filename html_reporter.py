"""
html_reporter.py
----------------
Generates a polished results.html page from scraped exchange rate data.
"""

import pandas as pd
from datetime import datetime
import json
import os

FOCUS_CURRENCIES = ["USD", "EUR", "GBP", "AUD", "JPY", "SGD", "CAD", "AED", "SAR", "CHF", "CNY"]

CURRENCY_FLAGS = {
    "USD": "🇺🇸", "EUR": "🇪🇺", "GBP": "🇬🇧", "JPY": "🇯🇵",
    "AUD": "🇦🇺", "CAD": "🇨🇦", "SGD": "🇸🇬", "CHF": "🇨🇭",
    "CNY": "🇨🇳", "INR": "🇮🇳", "SAR": "🇸🇦", "AED": "🇦🇪",
    "QAR": "🇶🇦", "KWD": "🇰🇼", "MYR": "🇲🇾", "HKD": "🇭🇰",
}

CURRENCY_NAMES = {
    "USD": "US Dollar",    "EUR": "Euro",          "GBP": "British Pound",
    "JPY": "Japanese Yen", "AUD": "Australian Dollar", "CAD": "Canadian Dollar",
    "SGD": "Singapore Dollar", "CHF": "Swiss Franc", "CNY": "Chinese Yuan",
    "SAR": "Saudi Riyal",  "AED": "UAE Dirham",
}

BANK_COLORS = {
    "CBSL":             "#1565C0",
    "Commercial Bank":  "#2E7D32",
    "HNB":              "#6A1B9A",
    "Sampath Bank":     "#E65100",
    "Seylan Bank":      "#AD1457",
    "People's Bank":    "#00695C",
    "Bank of Ceylon":   "#4527A0",
    "DFCC Bank":        "#558B2F",
}


def build_html(df: pd.DataFrame, output_path: str = "output/results.html"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    currencies = [c for c in FOCUS_CURRENCIES if c in df["currency"].unique()]
    banks = sorted(df["bank"].unique().tolist())
    now = datetime.now()

    # ── Build data for JS charts ──────────────────────────────
    chart_data = {}
    for cur in currencies:
        sub = df[df["currency"] == cur].drop_duplicates("bank").sort_values("buy", ascending=False)
        chart_data[cur] = {
            "banks": sub["bank"].tolist(),
            "buys":  [round(v, 2) for v in sub["buy"].tolist()],
            "sells": [round(v, 2) for v in sub["sell"].tolist()],
            "spreads": [round(s - b, 2) for b, s in zip(sub["buy"].tolist(), sub["sell"].tolist())],
        }

    # ── Build summary table rows ──────────────────────────────
    table_rows_html = ""
    for cur in currencies:
        sub = df[df["currency"] == cur].drop_duplicates("bank").sort_values("buy", ascending=False)
        best_buy_val  = sub["buy"].max()
        best_sell_val = sub["sell"].min()
        avg_buy  = sub["buy"].mean()
        avg_sell = sub["sell"].mean()

        for _, row in sub.iterrows():
            is_best_buy  = row["buy"]  == best_buy_val
            is_best_sell = row["sell"] == best_sell_val
            spread = row["sell"] - row["buy"]
            color  = BANK_COLORS.get(row["bank"], "#555")
            flag   = CURRENCY_FLAGS.get(cur, "")

            buy_cls  = " best-buy"  if is_best_buy  else ""
            sell_cls = " best-sell" if is_best_sell else ""

            table_rows_html += f"""
            <tr data-currency="{cur}" data-bank="{row['bank']}">
              <td><span class="cur-badge" style="background:{color}20;color:{color};border-color:{color}40">{flag} {cur}</span></td>
              <td class="bank-name"><span class="dot" style="background:{color}"></span>{row['bank']}</td>
              <td class="rate{buy_cls}">{row['buy']:.2f}</td>
              <td class="rate{sell_cls}">{row['sell']:.2f}</td>
              <td class="spread">{spread:.2f}</td>
              <td>{row['date']}</td>
            </tr>"""

    # ── Currency card sections ────────────────────────────────
    cards_html = ""
    for cur in currencies:
        sub = df[df["currency"] == cur].drop_duplicates("bank").sort_values("buy", ascending=False)
        best_buy_bank  = sub.loc[sub["buy"].idxmax(),  "bank"]
        best_sell_bank = sub.loc[sub["sell"].idxmin(), "bank"]
        best_buy_val   = sub["buy"].max()
        best_sell_val  = sub["sell"].min()
        avg_spread     = (sub["sell"] - sub["buy"]).mean()
        flag = CURRENCY_FLAGS.get(cur, "")
        name = CURRENCY_NAMES.get(cur, cur)

        cards_html += f"""
        <div class="cur-card" data-cur="{cur}">
          <div class="cur-card-header">
            <span class="cur-flag">{flag}</span>
            <div>
              <div class="cur-code">{cur}</div>
              <div class="cur-name">{name}</div>
            </div>
          </div>
          <div class="cur-stats">
            <div class="stat">
              <div class="stat-label">Best Buy</div>
              <div class="stat-val buy-val">{best_buy_val:.2f}</div>
              <div class="stat-bank">{best_buy_bank}</div>
            </div>
            <div class="stat">
              <div class="stat-label">Best Sell</div>
              <div class="stat-val sell-val">{best_sell_val:.2f}</div>
              <div class="stat-bank">{best_sell_bank}</div>
            </div>
            <div class="stat">
              <div class="stat-label">Avg Spread</div>
              <div class="stat-val spread-val">{avg_spread:.2f}</div>
              <div class="stat-bank">LKR</div>
            </div>
          </div>
          <div class="mini-chart-wrap">
            <canvas id="mini-{cur}" height="60"></canvas>
          </div>
        </div>"""

    mini_charts_js = ""
    for cur in currencies:
        d = chart_data[cur]
        banks_js   = json.dumps(d["banks"])
        buys_js    = json.dumps(d["buys"])
        sells_js   = json.dumps(d["sells"])
        mini_charts_js += f"""
        createMiniChart('mini-{cur}', {banks_js}, {buys_js}, {sells_js});"""

    main_chart_options = json.dumps([
        {"code": c, "name": CURRENCY_NAMES.get(c, c), "flag": CURRENCY_FLAGS.get(c, "")}
        for c in currencies
    ])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LK Forex — Exchange Rates</title>
  <link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet" />
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
  <style>
    :root {{
      --bg:       #0B0F1A;
      --surface:  #111827;
      --surface2: #1A2235;
      --border:   #1E2D45;
      --text:     #E8EDF5;
      --muted:    #6B7FA3;
      --accent:   #3B82F6;
      --buy:      #22C55E;
      --sell:     #F97316;
      --spread:   #A78BFA;
      --gold:     #F59E0B;
    }}

    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    body {{
      font-family: 'DM Sans', sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      overflow-x: hidden;
    }}

    /* ── Hero ── */
    .hero {{
      position: relative;
      padding: 60px 40px 40px;
      border-bottom: 1px solid var(--border);
      overflow: hidden;
    }}
    .hero::before {{
      content: '';
      position: absolute; inset: 0;
      background: radial-gradient(ellipse 80% 60% at 60% -10%, #1D3A6E44, transparent),
                  radial-gradient(ellipse 50% 40% at 100% 50%, #0E3A5E33, transparent);
      pointer-events: none;
    }}
    .hero-inner {{ position: relative; max-width: 1400px; margin: 0 auto; }}
    .hero-eyebrow {{
      font-family: 'DM Mono', monospace;
      font-size: 11px; letter-spacing: 3px; text-transform: uppercase;
      color: var(--accent); margin-bottom: 14px;
    }}
    .hero-title {{
      font-family: 'Syne', sans-serif;
      font-size: clamp(32px, 5vw, 58px);
      font-weight: 800; line-height: 1.05;
      color: var(--text);
    }}
    .hero-title span {{ color: var(--accent); }}
    .hero-meta {{
      margin-top: 16px;
      font-size: 13px; color: var(--muted);
      font-family: 'DM Mono', monospace;
    }}
    .hero-meta strong {{ color: var(--text); }}
    .hero-badges {{
      display: flex; flex-wrap: wrap; gap: 8px;
      margin-top: 20px;
    }}
    .badge {{
      padding: 5px 12px; border-radius: 20px;
      font-size: 11px; font-weight: 500;
      background: var(--surface2); border: 1px solid var(--border);
      color: var(--muted);
    }}
    .badge.live {{ border-color: #22C55E55; color: #22C55E; background: #22C55E11; }}

    /* ── Layout ── */
    .container {{ max-width: 1400px; margin: 0 auto; padding: 0 40px 80px; }}

    .section-title {{
      font-family: 'Syne', sans-serif;
      font-size: 11px; font-weight: 700;
      letter-spacing: 3px; text-transform: uppercase;
      color: var(--muted); margin: 48px 0 20px;
      display: flex; align-items: center; gap: 12px;
    }}
    .section-title::after {{
      content: ''; flex: 1; height: 1px; background: var(--border);
    }}

    /* ── Currency Cards ── */
    .cards-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      gap: 16px;
    }}
    .cur-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px;
      transition: transform .2s, border-color .2s, box-shadow .2s;
      cursor: pointer;
    }}
    .cur-card:hover {{
      transform: translateY(-3px);
      border-color: var(--accent);
      box-shadow: 0 8px 32px #3B82F620;
    }}
    .cur-card-header {{
      display: flex; align-items: center; gap: 12px; margin-bottom: 16px;
    }}
    .cur-flag {{ font-size: 28px; line-height: 1; }}
    .cur-code {{
      font-family: 'Syne', sans-serif;
      font-size: 20px; font-weight: 800;
    }}
    .cur-name {{ font-size: 11px; color: var(--muted); margin-top: 1px; }}
    .cur-stats {{
      display: grid; grid-template-columns: 1fr 1fr 1fr;
      gap: 8px; margin-bottom: 14px;
    }}
    .stat {{ text-align: center; }}
    .stat-label {{
      font-size: 9px; letter-spacing: 1.5px; text-transform: uppercase;
      color: var(--muted); margin-bottom: 4px;
    }}
    .stat-val {{
      font-family: 'DM Mono', monospace;
      font-size: 15px; font-weight: 500;
    }}
    .buy-val  {{ color: var(--buy); }}
    .sell-val {{ color: var(--sell); }}
    .spread-val {{ color: var(--spread); }}
    .stat-bank {{ font-size: 9px; color: var(--muted); margin-top: 2px; }}
    .mini-chart-wrap {{ height: 60px; }}

    /* ── Main Chart ── */
    .chart-section {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 28px;
    }}
    .chart-tabs {{
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 24px;
    }}
    .tab {{
      padding: 7px 16px; border-radius: 8px;
      font-size: 12px; font-weight: 500;
      background: var(--surface2); border: 1px solid var(--border);
      color: var(--muted); cursor: pointer;
      transition: all .15s;
    }}
    .tab:hover {{ border-color: var(--accent); color: var(--text); }}
    .tab.active {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    #mainChart {{ max-height: 400px; }}

    /* ── Table ── */
    .table-wrap {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
    }}
    .table-toolbar {{
      display: flex; align-items: center; gap: 12px;
      padding: 16px 20px;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
    }}
    .search-box {{
      flex: 1; min-width: 200px;
      padding: 8px 14px;
      background: var(--surface2);
      border: 1px solid var(--border);
      border-radius: 8px;
      color: var(--text);
      font-size: 13px;
      outline: none;
    }}
    .search-box:focus {{ border-color: var(--accent); }}
    .filter-btn {{
      padding: 7px 14px; border-radius: 8px;
      font-size: 12px; font-weight: 500;
      background: var(--surface2); border: 1px solid var(--border);
      color: var(--muted); cursor: pointer; transition: all .15s;
    }}
    .filter-btn:hover, .filter-btn.active {{
      border-color: var(--accent); color: var(--accent);
      background: #3B82F610;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    thead tr {{ background: var(--surface2); }}
    th {{
      padding: 12px 16px; text-align: left;
      font-size: 10px; letter-spacing: 1.5px; text-transform: uppercase;
      color: var(--muted); font-weight: 600; white-space: nowrap;
    }}
    td {{ padding: 11px 16px; border-bottom: 1px solid var(--border); }}
    tr:last-child td {{ border-bottom: none; }}
    tr:hover td {{ background: #ffffff05; }}

    .cur-badge {{
      display: inline-block; padding: 3px 9px; border-radius: 6px;
      font-size: 11px; font-weight: 600; border: 1px solid;
      font-family: 'DM Mono', monospace;
    }}
    .bank-name {{
      display: flex; align-items: center; gap: 8px;
      font-weight: 500;
    }}
    .dot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
    .rate {{
      font-family: 'DM Mono', monospace;
      font-size: 13px; font-weight: 500; color: var(--text);
    }}
    .rate.best-buy  {{ color: var(--buy); font-weight: 700; }}
    .rate.best-sell {{ color: var(--sell); font-weight: 700; }}
    .spread {{
      font-family: 'DM Mono', monospace;
      color: var(--spread); font-size: 12px;
    }}

    /* ── Footer ── */
    footer {{
      text-align: center; padding: 32px 40px;
      border-top: 1px solid var(--border);
      font-size: 12px; color: var(--muted);
    }}
    footer a {{ color: var(--accent); text-decoration: none; }}

    /* ── Animations ── */
    @keyframes fadeUp {{
      from {{ opacity: 0; transform: translateY(16px); }}
      to   {{ opacity: 1; transform: translateY(0); }}
    }}
    .cur-card {{ animation: fadeUp .4s ease both; }}
    {' '.join([f'.cur-card:nth-child({i+1}) {{ animation-delay: {i*0.05:.2f}s; }}' for i in range(20)])}

    @media (max-width: 768px) {{
      .hero, .container {{ padding-left: 20px; padding-right: 20px; }}
      .cards-grid {{ grid-template-columns: 1fr 1fr; }}
    }}
    @media (max-width: 480px) {{
      .cards-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>

<!-- ── Hero ── -->
<div class="hero">
  <div class="hero-inner">
    <div class="hero-eyebrow">Sri Lanka · Foreign Exchange</div>
    <h1 class="hero-title">LK <span>Forex</span><br>Exchange Rates</h1>
    <p class="hero-meta">
      Last updated: <strong>{now.strftime('%A, %d %B %Y at %H:%M')}</strong>
      &nbsp;·&nbsp; Rates in LKR per 1 unit of foreign currency
    </p>
    <div class="hero-badges">
      <span class="badge live">● Live Data</span>
      {''.join([f'<span class="badge">{b}</span>' for b in banks])}
    </div>
  </div>
</div>

<div class="container">

  <!-- ── Currency Cards ── -->
  <div class="section-title">Currency Overview</div>
  <div class="cards-grid">{cards_html}</div>

  <!-- ── Main Chart ── -->
  <div class="section-title">Buy / Sell Comparison</div>
  <div class="chart-section">
    <div class="chart-tabs" id="chartTabs">
      {''.join([f'<button class="tab{" active" if i==0 else ""}" onclick="switchChart(this, \'{c}\')">{CURRENCY_FLAGS.get(c,"")} {c}</button>' for i, c in enumerate(currencies)])}
    </div>
    <canvas id="mainChart"></canvas>
  </div>

  <!-- ── Data Table ── -->
  <div class="section-title">All Rates</div>
  <div class="table-wrap">
    <div class="table-toolbar">
      <input class="search-box" type="text" id="tableSearch" placeholder="Search currency or bank..." oninput="filterTable()" />
      <button class="filter-btn active" onclick="filterBy(this, 'all')">All</button>
      {''.join([f'<button class="filter-btn" onclick="filterBy(this, \'{c}\')">{CURRENCY_FLAGS.get(c,"")} {c}</button>' for c in currencies])}
    </div>
    <div style="overflow-x:auto">
      <table id="ratesTable">
        <thead>
          <tr>
            <th>Currency</th>
            <th>Bank</th>
            <th>Buy Rate ▼</th>
            <th>Sell Rate</th>
            <th>Spread</th>
            <th>Date</th>
          </tr>
        </thead>
        <tbody>{table_rows_html}</tbody>
      </table>
    </div>
  </div>

</div>

<footer>
  Data sourced from public websites of Sri Lankan commercial banks for indicative purposes only.
  Rates are subject to change. &nbsp;·&nbsp; Generated by <a href="#">LK Forex Scraper</a>
</footer>

<script>
  // ── Chart.js defaults ──
  Chart.defaults.color = '#6B7FA3';
  Chart.defaults.borderColor = '#1E2D45';
  Chart.defaults.font.family = "'DM Mono', monospace";

  const chartData = {json.dumps(chart_data)};
  let mainChart = null;

  const bankColors = {json.dumps(BANK_COLORS)};
  const defaultColor = '#3B82F6';

  function getBarColors(banks, type) {{
    return banks.map(b => bankColors[b] || defaultColor);
  }}

  function buildMainChart(cur) {{
    const d = chartData[cur];
    const ctx = document.getElementById('mainChart').getContext('2d');
    if (mainChart) mainChart.destroy();

    mainChart = new Chart(ctx, {{
      type: 'bar',
      data: {{
        labels: d.banks,
        datasets: [
          {{
            label: 'Buy Rate',
            data: d.buys,
            backgroundColor: '#22C55E33',
            borderColor: '#22C55E',
            borderWidth: 2,
            borderRadius: 6,
          }},
          {{
            label: 'Sell Rate',
            data: d.sells,
            backgroundColor: '#F9731633',
            borderColor: '#F97316',
            borderWidth: 2,
            borderRadius: 6,
          }},
        ]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: true,
        plugins: {{
          legend: {{ position: 'top', labels: {{ padding: 20, usePointStyle: true }} }},
          tooltip: {{
            callbacks: {{
              label: ctx => ` ${{ctx.dataset.label}}: LKR ${{ctx.raw.toFixed(2)}}`,
              afterLabel: (ctx) => {{
                const i = ctx.dataIndex;
                const spread = d.sells[i] - d.buys[i];
                return ctx.datasetIndex === 1 ? ` Spread: ${{spread.toFixed(2)}}` : '';
              }}
            }}
          }}
        }},
        scales: {{
          x: {{ grid: {{ color: '#1E2D4555' }} }},
          y: {{
            grid: {{ color: '#1E2D4555' }},
            ticks: {{ callback: v => 'LKR ' + v.toFixed(0) }}
          }}
        }}
      }}
    }});
  }}

  function switchChart(btn, cur) {{
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    buildMainChart(cur);
  }}

  function createMiniChart(id, banks, buys, sells) {{
    const ctx = document.getElementById(id);
    if (!ctx) return;
    new Chart(ctx, {{
      type: 'bar',
      data: {{
        labels: banks,
        datasets: [
          {{ data: buys,  backgroundColor: '#22C55E55', borderColor: '#22C55E', borderWidth: 1.5, borderRadius: 3 }},
          {{ data: sells, backgroundColor: '#F9731655', borderColor: '#F97316', borderWidth: 1.5, borderRadius: 3 }},
        ]
      }},
      options: {{
        responsive: true, maintainAspectRatio: false,
        plugins: {{ legend: {{ display: false }}, tooltip: {{ enabled: false }} }},
        scales: {{
          x: {{ display: false }},
          y: {{ display: false }}
        }},
        animation: false
      }}
    }});
  }}

  // ── Table filtering ──
  let activeFilter = 'all';

  function filterTable() {{
    const q = document.getElementById('tableSearch').value.toLowerCase();
    document.querySelectorAll('#ratesTable tbody tr').forEach(row => {{
      const cur  = row.dataset.currency;
      const text = row.innerText.toLowerCase();
      const matchFilter = activeFilter === 'all' || cur === activeFilter;
      const matchSearch = !q || text.includes(q);
      row.style.display = matchFilter && matchSearch ? '' : 'none';
    }});
  }}

  function filterBy(btn, cur) {{
    activeFilter = cur;
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filterTable();
  }}

  // ── Click card → switch chart ──
  document.querySelectorAll('.cur-card').forEach(card => {{
    card.addEventListener('click', () => {{
      const cur = card.dataset.cur;
      const tab = [...document.querySelectorAll('.tab')].find(t => t.textContent.includes(cur));
      if (tab) switchChart(tab, cur);
      document.querySelector('.chart-section').scrollIntoView({{ behavior: 'smooth', block: 'center' }});
    }});
  }});

  // ── Init ──
  const firstCur = Object.keys(chartData)[0];
  if (firstCur) buildMainChart(firstCur);
  {mini_charts_js}
</script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✔  HTML report saved: {output_path}")
    return output_path
