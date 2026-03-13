"""
generate_test_report.py
-----------------------
Runs the full test suite, captures all results, and writes a polished
Excel report (test_results.xlsx) with:
  - Sheet 1 "Summary"    : KPI tiles, pie chart, run metadata
  - Sheet 2 "Test Detail": Per-test status, class, execution time
  - Sheet 3 "By Class"   : Pass/fail breakdown per test class

Usage:
    python generate_test_report.py
"""

import unittest
import time
import sys
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.chart import PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))


# ── Colour palette ────────────────────────────────────────────
C_DARK_BG   = "0B0F1A"
C_HEADER    = "1565C0"
C_PASS      = "1B5E20"
C_PASS_LITE = "C8E6C9"
C_FAIL      = "B71C1C"
C_FAIL_LITE = "FFCDD2"
C_SKIP      = "E65100"
C_SKIP_LITE = "FFE0B2"
C_ERR       = "4A148C"
C_ERR_LITE  = "E1BEE7"
C_WHITE     = "FFFFFF"
C_TITLE     = "1A237E"
C_SUBHDR    = "283593"
C_ALTROW    = "F5F7FF"
C_BORDER    = "CFD8DC"
C_GOLD      = "F57F17"

def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

def border():
    s = Side(style="thin", color=C_BORDER)
    return Border(left=s, right=s, top=s, bottom=s)

def thick_border():
    t = Side(style="medium", color="90A4AE")
    return Border(left=t, right=t, top=t, bottom=t)


# ── Custom test result collector ─────────────────────────────
class TimedTestResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.test_records = []   # list of dicts
        self._start_times = {}

    def startTest(self, test):
        super().startTest(test)
        self._start_times[test] = time.perf_counter()

    def _record(self, test, status, message=""):
        elapsed = time.perf_counter() - self._start_times.get(test, time.perf_counter())
        class_name = test.__class__.__name__
        method     = test._testMethodName
        doc        = (test._testMethodDoc or "").strip().split("\n")[0]
        self.test_records.append({
            "class":    class_name,
            "method":   method,
            "doc":      doc,
            "status":   status,
            "time_ms":  round(elapsed * 1000, 2),
            "message":  message,
        })

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        msg = self._exc_info_to_string(err, test).split("AssertionError:")[-1].strip()[:200]
        self._record(test, "FAIL", msg)

    def addError(self, test, err):
        super().addError(test, err)
        msg = self._exc_info_to_string(err, test).strip()[:200]
        self._record(test, "ERROR", msg)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "SKIP", reason)


# ── Run the test suite ────────────────────────────────────────
def run_tests():
    import tests as test_module
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = None
    suite  = loader.loadTestsFromModule(test_module)

    result = TimedTestResult()
    t0 = time.perf_counter()
    suite.run(result)
    total_time = round(time.perf_counter() - t0, 3)

    return result, total_time


# ── Helpers ───────────────────────────────────────────────────
def _cell(ws, row, col, value=None, bold=False, italic=False, font_size=11,
          font_color=C_DARK_BG, bg=None, align_h="left", align_v="center",
          wrap=False, num_fmt=None, bdr=False):
    c = ws.cell(row=row, column=col, value=value)
    c.font = Font(name="Arial", bold=bold, italic=italic, size=font_size, color=font_color)
    c.alignment = Alignment(horizontal=align_h, vertical=align_v, wrap_text=wrap)
    if bg:
        c.fill = fill(bg)
    if num_fmt:
        c.number_format = num_fmt
    if bdr:
        c.border = border()
    return c


def _merge(ws, r1, c1, r2, c2):
    ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)


def _set_col_width(ws, col, width):
    ws.column_dimensions[get_column_letter(col)].width = width


# ════════════════════════════════════════════════════════════
#  Sheet 1 — Summary
# ════════════════════════════════════════════════════════════
def build_summary_sheet(ws, result, total_time, run_at):
    records = result.test_records
    n_total  = len(records)
    n_pass   = sum(1 for r in records if r["status"] == "PASS")
    n_fail   = sum(1 for r in records if r["status"] == "FAIL")
    n_error  = sum(1 for r in records if r["status"] == "ERROR")
    n_skip   = sum(1 for r in records if r["status"] == "SKIP")
    pass_pct = round(n_pass / n_total * 100, 1) if n_total else 0

    ws.sheet_view.showGridLines = False
    for col, w in [(1,3),(2,22),(3,18),(4,18),(5,18),(6,18),(7,18),(8,5)]:
        _set_col_width(ws, col, w)
    for r in range(1, 55):
        ws.row_dimensions[r].height = 18

    # ── Title banner ──
    ws.row_dimensions[2].height = 50
    _merge(ws, 2, 2, 2, 7)
    c = _cell(ws, 2, 2, "🇱🇰  LK Forex Scraper — Test Results", bold=True,
              font_size=22, font_color=C_WHITE, bg=C_TITLE, align_h="center")
    _merge(ws, 3, 2, 3, 7)
    _cell(ws, 3, 2, f"Run at: {run_at}    |    Total execution time: {total_time}s",
          italic=True, font_size=10, font_color="90A4AE", bg=C_SUBHDR, align_h="center")

    # ── KPI tiles  (row 5-9) ──
    ws.row_dimensions[5].height = 10
    ws.row_dimensions[6].height = 14
    ws.row_dimensions[9].height = 14

    tiles = [
        (2,  "TOTAL",   n_total,  "1565C0", "BBDEFB"),
        (3,  "PASSED",  n_pass,   C_PASS,   C_PASS_LITE),
        (4,  "FAILED",  n_fail,   C_FAIL,   C_FAIL_LITE),
        (5,  "ERRORS",  n_error,  "4A148C", "E1BEE7"),
        (6,  "SKIPPED", n_skip,   C_SKIP,   C_SKIP_LITE),
        (7,  "PASS %",  f"{pass_pct}%", C_GOLD, "FFF8E1"),
    ]

    for col, label, value, dark, lite in tiles:
        _cell(ws, 7, col, label, bold=True, font_size=9, font_color=dark,
              bg=lite, align_h="center", bdr=True)
        ws.row_dimensions[7].height = 20
        _cell(ws, 8, col, value, bold=True, font_size=20, font_color=dark,
              bg=lite, align_h="center", bdr=True)
        ws.row_dimensions[8].height = 36

    # ── Pie chart data (hidden rows 12-16) ──
    ws.row_dimensions[12].height = 0
    for i, (label, val) in enumerate([
        ("Passed", n_pass), ("Failed", n_fail),
        ("Errors", n_error), ("Skipped", n_skip)
    ], start=1):
        ws.cell(row=11 + i, column=9, value=label)
        ws.cell(row=11 + i, column=10, value=val)

    # ── Pie chart ──
    pie = PieChart()
    pie.title   = "Test Result Distribution"
    pie.style   = 10
    pie.width   = 14
    pie.height  = 12

    labels = Reference(ws, min_col=9, min_row=12, max_row=15)
    data   = Reference(ws, min_col=10, min_row=11, max_row=15)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent  = True
    pie.dataLabels.showCatName  = True
    pie.dataLabels.showSerName  = False
    pie.dataLabels.showVal      = True

    # Slice colours: green, red, purple, orange
    slice_colors = ["1B5E20", "B71C1C", "4A148C", "E65100"]
    for i, hex_c in enumerate(slice_colors):
        pt = DataPoint(idx=i)
        pt.graphicalProperties.solidFill = hex_c
        pie.series[0].dPt.append(pt)

    ws.add_chart(pie, "B11")

    # ── By-class summary table ──
    from collections import defaultdict
    class_stats = defaultdict(lambda: {"PASS":0,"FAIL":0,"ERROR":0,"SKIP":0,"time":0})
    for r in records:
        class_stats[r["class"]][r["status"]] += 1
        class_stats[r["class"]]["time"] += r["time_ms"]

    hdr_row = 30
    ws.row_dimensions[hdr_row].height = 22
    _merge(ws, hdr_row-1, 2, hdr_row-1, 7)
    _cell(ws, hdr_row-1, 2, "RESULTS BY TEST CLASS", bold=True, font_size=10,
          font_color=C_WHITE, bg=C_SUBHDR)

    for col, hdr in zip([2,3,4,5,6,7], ["Test Class","Pass","Fail","Error","Skip","Time (ms)"]):
        _cell(ws, hdr_row, col, hdr, bold=True, font_size=9,
              font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)

    for i, (cls, s) in enumerate(sorted(class_stats.items()), start=1):
        row = hdr_row + i
        bg  = C_ALTROW if i % 2 == 0 else C_WHITE
        ws.row_dimensions[row].height = 18
        _cell(ws, row, 2, cls,         font_size=9, bg=bg, bdr=True)
        _cell(ws, row, 3, s["PASS"],   font_size=9, bg=C_PASS_LITE if s["PASS"]  else bg, align_h="center", bdr=True, font_color=C_PASS  if s["PASS"]  else C_DARK_BG)
        _cell(ws, row, 4, s["FAIL"],   font_size=9, bg=C_FAIL_LITE if s["FAIL"]  else bg, align_h="center", bdr=True, font_color=C_FAIL  if s["FAIL"]  else C_DARK_BG)
        _cell(ws, row, 5, s["ERROR"],  font_size=9, bg=C_ERR_LITE  if s["ERROR"] else bg, align_h="center", bdr=True, font_color=C_ERR   if s["ERROR"] else C_DARK_BG)
        _cell(ws, row, 6, s["SKIP"],   font_size=9, bg=C_SKIP_LITE if s["SKIP"]  else bg, align_h="center", bdr=True, font_color=C_SKIP  if s["SKIP"]  else C_DARK_BG)
        _cell(ws, row, 7, round(s["time"],1), font_size=9, bg=bg, align_h="right", bdr=True, num_fmt="#,##0.0")

    # Totals row
    tr = hdr_row + len(class_stats) + 1
    ws.row_dimensions[tr].height = 20
    _cell(ws, tr, 2, "TOTAL", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, bdr=True)
    _cell(ws, tr, 3, f"=SUM(C{hdr_row+1}:C{tr-1})", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    _cell(ws, tr, 4, f"=SUM(D{hdr_row+1}:D{tr-1})", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    _cell(ws, tr, 5, f"=SUM(E{hdr_row+1}:E{tr-1})", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    _cell(ws, tr, 6, f"=SUM(F{hdr_row+1}:F{tr-1})", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    _cell(ws, tr, 7, f"=SUM(G{hdr_row+1}:G{tr-1})", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, align_h="right",  bdr=True, num_fmt="#,##0.0")


# ════════════════════════════════════════════════════════════
#  Sheet 2 — Test Detail
# ════════════════════════════════════════════════════════════
def build_detail_sheet(ws, result):
    ws.sheet_view.showGridLines = False
    col_widths = [3, 28, 42, 36, 10, 12, 50, 3]
    for i, w in enumerate(col_widths, 1):
        _set_col_width(ws, i, w)

    # Title
    _merge(ws, 1, 2, 1, 7)
    _cell(ws, 1, 2, "DETAILED TEST LOG", bold=True, font_size=14,
          font_color=C_WHITE, bg=C_TITLE, align_h="center")
    ws.row_dimensions[1].height = 30

    # Header
    headers = ["Test Class", "Test Method", "Description", "Status", "Time (ms)", "Message / Failure Reason"]
    for col, hdr in enumerate(headers, 2):
        _cell(ws, 2, col, hdr, bold=True, font_size=9,
              font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    ws.row_dimensions[2].height = 22

    STATUS_STYLE = {
        "PASS":  (C_PASS,  C_PASS_LITE),
        "FAIL":  (C_FAIL,  C_FAIL_LITE),
        "ERROR": (C_ERR,   C_ERR_LITE),
        "SKIP":  (C_SKIP,  C_SKIP_LITE),
    }

    for i, rec in enumerate(result.test_records, start=1):
        row  = i + 2
        alt  = i % 2 == 0
        bg   = C_ALTROW if alt else C_WHITE
        st   = rec["status"]
        fg, sbg = STATUS_STYLE.get(st, (C_DARK_BG, bg))

        ws.row_dimensions[row].height = 16
        _cell(ws, row, 2, rec["class"],  font_size=9, bg=bg,  bdr=True)
        _cell(ws, row, 3, rec["method"], font_size=9, bg=bg,  bdr=True)
        _cell(ws, row, 4, rec["doc"],    font_size=9, bg=bg,  bdr=True, wrap=True)
        _cell(ws, row, 5, st,   bold=True, font_size=9, font_color=fg, bg=sbg, align_h="center", bdr=True)
        _cell(ws, row, 6, rec["time_ms"], font_size=9, bg=bg, align_h="right", bdr=True, num_fmt="#,##0.00")
        _cell(ws, row, 7, rec["message"] or "—", font_size=8, font_color="546E7A", bg=bg, bdr=True, wrap=True)

    # Freeze header
    ws.freeze_panes = "B3"

    # Auto-filter
    ws.auto_filter.ref = f"B2:G{len(result.test_records)+2}"

    # Summary row
    last = len(result.test_records) + 3
    ws.row_dimensions[last].height = 20
    _cell(ws, last, 2, f"Total: {len(result.test_records)} tests", bold=True, font_size=9,
          font_color=C_WHITE, bg=C_SUBHDR, bdr=True)
    _cell(ws, last, 6,
          f'=SUMIF(E3:E{last-1},"PASS",F3:F{last-1})',
          bold=True, font_size=9, font_color=C_WHITE, bg=C_SUBHDR,
          align_h="right", bdr=True, num_fmt="#,##0.00")
    _merge(ws, last, 3, last, 5)
    _cell(ws, last, 3,
          f'=COUNTIF(E3:E{last-1},"PASS")&" passed / "&COUNTIF(E3:E{last-1},"FAIL")&" failed"',
          bold=True, font_size=9, font_color=C_WHITE, bg=C_SUBHDR,
          align_h="center", bdr=True)


# ════════════════════════════════════════════════════════════
#  Sheet 3 — By Class
# ════════════════════════════════════════════════════════════
def build_class_sheet(ws, result):
    from collections import defaultdict
    ws.sheet_view.showGridLines = False

    for col, w in [(1,3),(2,30),(3,10),(4,10),(5,10),(6,10),(7,14),(8,14),(9,5)]:
        _set_col_width(ws, col, w)

    _merge(ws, 1, 2, 1, 8)
    _cell(ws, 1, 2, "RESULTS BY TEST CLASS", bold=True, font_size=14,
          font_color=C_WHITE, bg=C_TITLE, align_h="center")
    ws.row_dimensions[1].height = 30

    headers = ["Test Class", "Total", "Pass", "Fail", "Error", "Skip", "Time (ms)", "Pass Rate"]
    for col, hdr in enumerate(headers, 2):
        _cell(ws, 2, col, hdr, bold=True, font_size=9,
              font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True)
    ws.row_dimensions[2].height = 22

    class_stats = defaultdict(lambda: {"PASS":0,"FAIL":0,"ERROR":0,"SKIP":0,"time":0})
    for r in result.test_records:
        class_stats[r["class"]][r["status"]] += 1
        class_stats[r["class"]]["time"] += r["time_ms"]

    for i, (cls, s) in enumerate(sorted(class_stats.items()), start=1):
        row  = i + 2
        alt  = i % 2 == 0
        bg   = C_ALTROW if alt else C_WHITE
        total = s["PASS"] + s["FAIL"] + s["ERROR"] + s["SKIP"]
        pct_formula = f"=IF(C{row}>0,D{row}/C{row},0)"

        ws.row_dimensions[row].height = 18
        _cell(ws, row, 2, cls,         font_size=9, bg=bg, bdr=True, bold=True)
        _cell(ws, row, 3, total,        font_size=9, bg=bg, align_h="center", bdr=True)
        _cell(ws, row, 4, s["PASS"],   font_size=9, bg=C_PASS_LITE if s["PASS"]  else bg,
              font_color=C_PASS if s["PASS"] else C_DARK_BG, align_h="center", bdr=True)
        _cell(ws, row, 5, s["FAIL"],   font_size=9, bg=C_FAIL_LITE if s["FAIL"]  else bg,
              font_color=C_FAIL if s["FAIL"] else C_DARK_BG, align_h="center", bdr=True)
        _cell(ws, row, 6, s["ERROR"],  font_size=9, bg=C_ERR_LITE  if s["ERROR"] else bg,
              font_color=C_ERR  if s["ERROR"] else C_DARK_BG, align_h="center", bdr=True)
        _cell(ws, row, 7, s["SKIP"],   font_size=9, bg=C_SKIP_LITE if s["SKIP"]  else bg,
              font_color=C_SKIP if s["SKIP"] else C_DARK_BG, align_h="center", bdr=True)
        _cell(ws, row, 8, round(s["time"],1), font_size=9, bg=bg, align_h="right",
              bdr=True, num_fmt="#,##0.0")
        _cell(ws, row, 9, pct_formula, font_size=9,
              bg=C_PASS_LITE if s["FAIL"]==0 else C_FAIL_LITE,
              font_color=C_PASS if s["FAIL"]==0 else C_FAIL,
              align_h="center", bdr=True, num_fmt="0.0%", bold=True)

    # Totals
    tr = len(class_stats) + 3
    ws.row_dimensions[tr].height = 22
    _cell(ws, tr, 2, "TOTAL", bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER, bdr=True)
    for col_i, col_letter in enumerate("CDEFGH", start=3):
        _cell(ws, tr, col_i, f"=SUM({col_letter}3:{col_letter}{tr-1})",
              bold=True, font_size=9, font_color=C_WHITE, bg=C_HEADER,
              align_h="center" if col_i < 8 else "right", bdr=True,
              num_fmt="#,##0.0" if col_i == 8 else None)
    _cell(ws, tr, 9, f"=IF(C{tr}>0,D{tr}/C{tr},0)", bold=True, font_size=9,
          font_color=C_WHITE, bg=C_HEADER, align_h="center", bdr=True, num_fmt="0.0%")

    ws.freeze_panes = "B3"


# ════════════════════════════════════════════════════════════
#  Main
# ════════════════════════════════════════════════════════════
def generate_report(output_path="output/test_results.xlsx"):
    print("🧪 Running test suite...")
    result, total_time = run_tests()

    records  = result.test_records
    n_pass   = sum(1 for r in records if r["status"] == "PASS")
    n_fail   = sum(1 for r in records if r["status"] == "FAIL")
    n_error  = sum(1 for r in records if r["status"] == "ERROR")
    n_skip   = sum(1 for r in records if r["status"] == "SKIP")

    print(f"   Tests run: {len(records)}  |  Pass: {n_pass}  |  Fail: {n_fail}  |  Error: {n_error}  |  Skip: {n_skip}")
    print(f"   Execution time: {total_time}s")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Summary"
    ws_detail  = wb.create_sheet("Test Detail")
    ws_class   = wb.create_sheet("By Class")

    run_at = datetime.now().strftime("%A, %d %B %Y at %H:%M:%S")

    print("📊 Building Excel report...")
    build_summary_sheet(ws_summary, result, total_time, run_at)
    build_detail_sheet(ws_detail, result)
    build_class_sheet(ws_class, result)

    # Tab colours
    ws_summary.sheet_properties.tabColor = "1565C0"
    ws_detail.sheet_properties.tabColor  = "1B5E20" if n_fail == 0 else "B71C1C"
    ws_class.sheet_properties.tabColor   = "F57F17"

    wb.save(output_path)
    print(f"✅ Report saved: {output_path}")
    return output_path


if __name__ == "__main__":
    path = generate_report()
