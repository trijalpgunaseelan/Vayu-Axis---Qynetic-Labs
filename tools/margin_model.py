# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Build the Vayu Axis BOM and margin model workbook (docs/business/).

Every number entered here is an input in blue on the Inputs, BOM or NRE sheet,
with its basis in the next column. All results are Excel formulas.
Run: python3 tools/margin_model.py <out.xlsx>
"""
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

F = "Arial"
BLUE = Font(name=F, size=10, color="0000FF")
BLACK = Font(name=F, size=10)
GREEN = Font(name=F, size=10, color="008000")
BOLD = Font(name=F, size=10, bold=True)
EYEBROW = Font(name=F, size=8, bold=True, color="666666")
TITLE = Font(name=F, size=14, bold=True)
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="D9D9D9")
THIN = Border(bottom=Side(style="thin", color="999999"))
RS = '"Rs "#,##0;("Rs "#,##0);-'
PCT = '0.0%;(0.0%);-'
FOOT = "Qynetic Labs Private Limited · qyneticlabs.com · Confidential"

wb = Workbook()


def header(ws, eyebrow, title, note):
    ws["A1"] = eyebrow; ws["A1"].font = EYEBROW
    ws["A2"] = title; ws["A2"].font = TITLE
    ws["A3"] = note; ws["A3"].font = Font(name=F, size=9, italic=True)


def row_head(ws, r, labels):
    for c, t in enumerate(labels, 1):
        cell = ws.cell(r, c, t)
        cell.font = BOLD; cell.fill = HEAD; cell.border = THIN
        cell.alignment = Alignment(wrap_text=True, vertical="top")


# ---------------------------------------------------------------- Inputs
ws = wb.active; ws.title = "Inputs"
header(ws, "VAYU AXIS · BUSINESS CASE · 2026-12-15",
       "Margin model inputs",
       "Blue = input you can change. Yellow = key assumption. Every figure marked estimate must be replaced by a quote.")
row_head(ws, 5, ["Input", "Value", "Unit", "Status", "Basis or how to verify"])
inputs = [
    ("rate", "Exchange rate", 96.5, "Rs per USD", "Estimate", "Planning rate used for the test-board BOM (O37). Replace with the rate on the PO date"),
    ("gst", "GST on the selling price", 0.18, "fraction", "Given", "Stated in the brief. Input GST on parts is recovered as input tax credit, so all costs here exclude GST"),
    ("gm", "Target gross margin", 0.40, "fraction", "Given", "Stated in the brief: at least 40%"),
    ("p1", "Proposed list price, incl. GST", 109999, "Rs", "Given", "Recommended price in the brief"),
    ("p0", "Price shown today, incl. GST", 64999, "Rs", "Given", "Current website price in the brief"),
    ("disc", "Channel discount to a system integrator", 0.0, "fraction of ex-GST price", "Estimate", "0 = direct sale. Integrators commonly expect 10 to 20% (estimate; confirm in the first integrator agreement). See the sensitivity rows on the Margin sheet"),
    ("warr", "Warranty provision", 0.02, "fraction of net revenue", "Estimate", "For a 3-year warranty. No field data yet. Revise after the first 12 months of returns"),
    ("y100", "Yield and scrap allowance at 100 units", 0.03, "fraction of build cost", "Estimate", "First production lot. Replace with the EMS first-pass yield"),
    ("y1k", "Yield and scrap allowance at 1,000 units", 0.02, "fraction of build cost", "Estimate", "Replace with the EMS first-pass yield"),
    ("land", "Landing cost on modules bought in USD", 0.08, "fraction", "Estimate", "Freight, insurance, clearing and basic customs duty. Duty depends on the HS code: confirm with a customs broker"),
    ("som8_100", "SoM FET3588J-C 8 GB / 64 GB, at 100", 260, "USD", "Estimate", "No public price. Forlinx quotes on request (docs/00-som-comparison.md). Ask Forlinx for 100 / 1,000 prices (open item)"),
    ("som8_1k", "SoM FET3588J-C 8 GB / 64 GB, at 1,000", 220, "USD", "Estimate", "As above"),
    ("som16_100", "SoM FET3588J-C 16 GB / 128 GB, at 100", 350, "USD", "Estimate", "Order code FET3588J-C+2216GSE128GI (D10). As above"),
    ("som16_1k", "SoM FET3588J-C 16 GB / 128 GB, at 1,000", 300, "USD", "Estimate", "As above"),
    ("r0", "Recommended price Axis 8, incl. GST", 119999, "Rs", "Proposal", "Lowest round price that meets 40% at 1,000 units on these estimates (doc sec. 5)"),
    ("r1", "Recommended price Axis 8 AI, incl. GST", 149999, "Rs", "Proposal", "As above"),
    ("r2", "Recommended price Axis 16 AI, incl. GST", 169999, "Rs", "Proposal", "As above"),
    ("r3", "Comparison price Axis 16 AI-2, incl. GST", 199999, "Rs", "Comparison", "Not recommended for sale (thermal envelope, D7)"),
]
NAME = {}
for i, (key, label, val, unit, status, basis) in enumerate(inputs):
    r = 6 + i
    ws.cell(r, 1, label).font = BLACK
    c = ws.cell(r, 2, val); c.font = BLUE
    if key in ("p1", "gm", "disc", "som8_1k", "rate"):
        c.fill = YELLOW
    c.number_format = {"rate": '0.0', "p1": RS, "p0": RS, "r0": RS, "r1": RS, "r2": RS, "r3": RS}.get(key, PCT if isinstance(val, float) and val < 1 else '#,##0')
    ws.cell(r, 3, unit).font = BLACK
    ws.cell(r, 4, status).font = BLACK
    ws.cell(r, 5, basis).font = BLACK
    NAME[key] = f"Inputs!$B${r}"
ws.column_dimensions["A"].width = 44; ws.column_dimensions["B"].width = 13
ws.column_dimensions["C"].width = 22; ws.column_dimensions["D"].width = 10
ws.column_dimensions["E"].width = 90
ws.cell(6 + len(inputs) + 2, 1, FOOT).font = EYEBROW

# ---------------------------------------------------------------- BOM
b = wb.create_sheet("BOM")
header(b, "VAYU AXIS · COST BOM · 2026-12-15",
       "Cost BOM by block, per unit, excluding GST",
       "Block-level estimates for the business case, not the Stage 4 BOM. Qty columns pick the lines for each SKU.")
SKUS = ["Axis 8", "Axis 8 AI", "Axis 16 AI", "Axis 16 AI-2"]
SKU_NOTE = ["8 GB, NPU only (6 TOPS)", "8 GB + 1 Hailo-8 (32 TOPS)",
            "16 GB + 1 Hailo-8 (32 TOPS)", "16 GB + 2 Hailo-8 (58 TOPS)"]
row_head(b, 5, ["Block", "Rated range", "Unit cost at 100 (Rs)", "Unit cost at 1,000 (Rs)",
                "Imported share", "Status", "Basis or how to verify"] + SKUS)
for j, n in enumerate(SKU_NOTE):
    b.cell(4, 8 + j, n).font = Font(name=F, size=8, italic=True)

usd = lambda k: f"={NAME[k]}*{NAME['rate']}*(1+{NAME['land']})"
lines = [
    # block, temp, c100, c1k, imported share, status, basis, qty per SKU
    ("SoM FET3588J-C 8 GB / 64 GB", "−40 to +85 °C", usd("som8_100"), usd("som8_1k"), 1, "Estimate",
     "USD input on Inputs sheet x rate x landing cost", (1, 1, 0, 0)),
    ("SoM FET3588J-C 16 GB / 128 GB", "−40 to +85 °C", usd("som16_100"), usd("som16_1k"), 1, "Estimate",
     "As above", (0, 0, 1, 1)),
    ("Hailo-8 M.2 ET module (2280 M-key, HM218B1C2FAE)", "−40 to +85 °C (in a test fixture)", 15747, 13500, 1, "100: listed; 1,000: estimate",
     "Mouser India lists Hailo-8 M.2 modules at Rs 15,747.42 at qty 1 (15 December 2026); confirm the ET part, GST basis and a 1,000 price with Hailo's distributor", (0, 1, 1, 2)),
    ("NVMe SSD 2242, 128 GB, industrial temperature", "−40 to +85 °C", 6000, 5000, 1, "Estimate", "Get quotes for industrial wide-temperature SSDs", (1, 1, 1, 1)),
    ("Carrier PCB 120 x 90 mm, 8 layers, ENIG", "n/a", 2500, 1200, 0, "Estimate", "Assumes an Indian fabricator; get quotes. Imported share is 1 if fabricated abroad", (1, 1, 1, 1)),
    ("Isolated I/O: 8 x RS485, 4 x CAN FD, 8 DI, 8 DO (isolators, isolated DC/DC, TVS)", "≥ +105 °C (D14)", 10000, 8000, 1, "Estimate", "Roll up from Stage 4 BOM with distributor prices", (1, 1, 1, 1)),
    ("Power front end (LM74800-Q1, LM5177, TPS48110-Q1, hold-up bank, magnetics)", "≥ +105 °C (D14)", 3000, 2400, 1, "Estimate", "Test-board BOM (docs/02b sec. 11) once priced (O37)", (1, 1, 1, 1)),
    ("CAN FD controllers 4 x MCP2518FD + 40 MHz oscillators", "≥ +105 °C", 1600, 1300, 1, "Estimate", "Distributor prices", (1, 1, 1, 1)),
    ("Ethernet 2 x DP83867ERGZR + magnetics", "≥ +105 °C", 2400, 1900, 1, "Estimate", "Distributor prices", (1, 1, 1, 1)),
    ("Security and housekeeping (TPM, SE050, STM32G071, RTC, sensors)", "≥ +105 °C", 1500, 1200, 1, "Estimate", "Distributor prices", (1, 1, 1, 1)),
    ("Connectors (pluggable terminals, RJ45, USB, HDMI, M.2 sockets)", "−40 °C rated", 5500, 4200, 0.9, "Estimate", "Distributor prices; some terminal blocks may be sourced in India", (1, 1, 1, 1)),
    ("Passives and small parts", "−55 to +125 °C", 1800, 1400, 1, "Estimate", "Stage 4 BOM", (1, 1, 1, 1)),
    ("Enclosure: aluminium extrusion heatsink, end plates, DIN clip, thermal pads", "n/a", 6500, 3500, 0, "Estimate", "Indian extrusion and CNC assumed. Die cost is in NRE", (1, 1, 1, 1)),
    ("Extra heatsinking for a second Hailo-8", "n/a", 1500, 900, 0, "Estimate", "Only for Axis 16 AI-2; thermal feasibility not shown (see doc sec. 2)", (0, 0, 0, 1)),
    ("SMT and THT assembly, AOI, X-ray, functional test", "n/a", 3500, 1800, 0, "Estimate", "EMS quote in India", (1, 1, 1, 1)),
    ("Conformal coating (IPC-CC-830 material), masking", "n/a", 800, 400, 0.5, "Estimate", "EMS quote; material is usually imported", (1, 1, 1, 1)),
    ("Screening: thermal cycling and powered burn-in per unit", "n/a", 1500, 800, 0, "Estimate", "Chamber time per unit; see doc sec. 4", (1, 1, 1, 1)),
    ("Packaging, label, manual", "n/a", 400, 250, 0, "Estimate", "Local quote", (1, 1, 1, 1)),
]
first = 6
for i, ln in enumerate(lines):
    r = first + i
    block, temp, c100, c1k, imp, status, basis, qty = ln
    b.cell(r, 1, block).font = BLACK
    b.cell(r, 2, temp).font = BLACK
    for col, v in ((3, c100), (4, c1k)):
        cell = b.cell(r, col, v)
        cell.font = GREEN if isinstance(v, str) else BLUE
        cell.number_format = RS
    c = b.cell(r, 5, imp); c.font = BLUE; c.number_format = '0%'
    b.cell(r, 6, status).font = BLACK
    b.cell(r, 7, basis).font = BLACK
    for j, q in enumerate(qty):
        cell = b.cell(r, 8 + j, q); cell.font = BLUE
last = first + len(lines) - 1
tr = last + 2
b.cell(tr, 1, "Build cost per SKU at 100 (Rs)").font = BOLD
b.cell(tr + 1, 1, "Build cost per SKU at 1,000 (Rs)").font = BOLD
b.cell(tr + 2, 1, "Imported content per SKU at 100 (Rs)").font = BOLD
b.cell(tr + 3, 1, "Imported content per SKU at 1,000 (Rs)").font = BOLD
for j in range(4):
    q = get_column_letter(8 + j)
    rq = f"${q}${first}:${q}${last}"
    b.cell(tr, 8 + j, f"=SUMPRODUCT($C${first}:$C${last},{rq})")
    b.cell(tr + 1, 8 + j, f"=SUMPRODUCT($D${first}:$D${last},{rq})")
    b.cell(tr + 2, 8 + j, f"=SUMPRODUCT($C${first}:$C${last},$E${first}:$E${last},{rq})")
    b.cell(tr + 3, 8 + j, f"=SUMPRODUCT($D${first}:$D${last},$E${first}:$E${last},{rq})")
    for k in range(4):
        b.cell(tr + k, 8 + j).number_format = RS; b.cell(tr + k, 8 + j).font = BOLD
for col, w in zip("ABCDEFGHIJK", (62, 26, 14, 14, 10, 16, 80, 13, 13, 13, 13)):
    b.column_dimensions[col].width = w
b.cell(tr + 5, 1, FOOT).font = EYEBROW
BUILD = {100: tr, 1000: tr + 1}
IMPORT = {100: tr + 2, 1000: tr + 3}

# ---------------------------------------------------------------- NRE
n = wb.create_sheet("NRE")
header(n, "VAYU AXIS · NRE AND CERTIFICATION · 2026-12-15",
       "One-time costs, excluding GST",
       "All figures are estimates for budgeting. Replace each with a written lab or vendor quote. Range in column D.")
row_head(n, 5, ["Item", "Applies to", "Budget (Rs)", "Range (Rs)", "Basis or how to verify"])
nre = [
    ("EMC pre-compliance scans (2 rounds, EVT and DVT)", "All", 150000, "1.0 to 2.5 lakh", "Day-rate at an Indian lab; ITI and IIT Kanpur publish per-test tariffs (see doc sec. 3)"),
    ("EMC: IEC 61000-6-2 immunity and IEC 61000-6-4 emissions, NABL lab", "All", 500000, "3 to 7 lakh", "Quote from STQC ERTL, SAMEER or TÜV Rheinland India"),
    ("Safety: IEC 62368-1 CB test report and certificate", "All", 800000, "5 to 12 lakh", "Quote from TÜV SÜD, TÜV Rheinland, UL or Intertek India"),
    ("Climatic: IEC 60068-2-1, -2, -14, -30 (cold, dry heat, change of temperature, damp heat)", "All", 400000, "2.5 to 6 lakh", "Quote; the in-house chamber can cover development runs"),
    ("Mechanical: IEC 60068-2-6, -64, -27 (sine, random vibration, shock)", "All", 200000, "1.5 to 3 lakh", "Quote"),
    ("BIS CRS registration (if the product falls in scope; see doc sec. 3)", "All", 300000, "0 to 4 lakh", "Ask BIS or a BIS-recognised lab whether a DC-input industrial controller is an ADP machine under the CRS"),
    ("Rail: EN 50155 with EN 50121-3-2 and IEC 61373", "Rail SKU", 1500000, "10 to 25 lakh", "Quote; few Indian labs list EN 50155 in their NABL scope"),
    ("IP rating: IEC 60529 (sealed enclosure variant)", "Sealed SKU", 150000, "1 to 2 lakh", "Quote"),
    ("Retest allowance (30% of test items above)", "All", "=0.3*SUM(C6:C13)", "", "One failed EMC or safety round is common on a first design"),
    ("Enclosure extrusion die, CNC fixtures, DIN clip tool", "All", 500000, "3 to 8 lakh", "Local quotes"),
    ("Production test jig and burn-in rack", "All", 300000, "2 to 5 lakh", "In-house build"),
    ("GeM vendor assessment (OEM)", "All", 11200, "", "Rs 11,200 + GST in GeM vendor validation policy (2023). Agency and fee may have changed (2024 policy names RITES): verify"),
]
for i, (item, ap, bud, rng, basis) in enumerate(nre):
    r = 6 + i
    n.cell(r, 1, item).font = BLACK; n.cell(r, 2, ap).font = BLACK
    c = n.cell(r, 3, bud); c.font = BLACK if isinstance(bud, str) else BLUE; c.number_format = RS
    n.cell(r, 4, rng).font = BLACK; n.cell(r, 5, basis).font = BLACK
nl = 6 + len(nre) - 1
n.cell(nl + 2, 1, "Total NRE, all items").font = BOLD
n.cell(nl + 2, 3, f"=SUM(C6:C{nl})").number_format = RS
n.cell(nl + 3, 1, "NRE without rail and sealed-enclosure items").font = BOLD
n.cell(nl + 3, 3, f"=C{nl+2}-C12-C13-0.3*(C12+C13)").number_format = RS
for r in (nl + 2, nl + 3):
    n.cell(r, 3).font = BOLD
for col, w in zip("ABCDE", (70, 12, 14, 16, 90)):
    n.column_dimensions[col].width = w
n.cell(nl + 5, 1, FOOT).font = EYEBROW
NRE_ALL = f"NRE!$C${nl+2}"; NRE_BASE = f"NRE!$C${nl+3}"

# ---------------------------------------------------------------- Margin
m = wb.create_sheet("Margin")
header(m, "VAYU AXIS · MARGIN MODEL · 2026-12-15",
       "Gross margin at 100 and 1,000 units",
       "Gross margin = (net revenue − cost of goods) / net revenue. Net revenue excludes GST and the channel discount. NRE is shown separately.")
cols = ["SKU", "Volume", "Build cost (Rs)", "Yield allowance (Rs)", "Cost before warranty (Rs)",
        "Price incl. GST (Rs)", "Price excl. GST (Rs)", "Net revenue (Rs)", "Warranty (Rs)",
        "Cost of goods (Rs)", "Gross margin (Rs)", "Gross margin", "Meets target",
        "Lowest price for target, incl. GST (Rs)", "Gross margin at Rs 64,999", "Local content at Rs 1,09,999",
        "PPP-MII class at Rs 1,09,999", "Units to recover NRE (excl. rail and IP)"]
row_head(m, 5, cols)
r = 6
for vol in (100, 1000):
    for j, sku in enumerate(SKUS):
        q = get_column_letter(8 + j)
        y = NAME["y100"] if vol == 100 else NAME["y1k"]
        m.cell(r, 1, sku); m.cell(r, 2, vol).number_format = '#,##0'
        m.cell(r, 3, f"=BOM!{q}{BUILD[vol]}").font = GREEN
        m.cell(r, 4, f"=C{r}*{y}")
        m.cell(r, 5, f"=C{r}+D{r}")
        m.cell(r, 6, f"={NAME['p1']}").font = GREEN
        m.cell(r, 7, f"=F{r}/(1+{NAME['gst']})")
        m.cell(r, 8, f"=G{r}*(1-{NAME['disc']})")
        m.cell(r, 9, f"=H{r}*{NAME['warr']}")
        m.cell(r, 10, f"=E{r}+I{r}")
        m.cell(r, 11, f"=H{r}-J{r}")
        m.cell(r, 12, f"=IF(H{r}=0,0,K{r}/H{r})")
        m.cell(r, 13, f'=IF(L{r}>={NAME["gm"]},"Yes","No")')
        m.cell(r, 14, f"=E{r}/(1-{NAME['gm']}-{NAME['warr']})/(1-{NAME['disc']})*(1+{NAME['gst']})")
        net0 = f"({NAME['p0']}/(1+{NAME['gst']})*(1-{NAME['disc']}))"
        m.cell(r, 15, f"=({net0}*(1-{NAME['warr']})-E{r})/{net0}")
        m.cell(r, 16, f"=IF(G{r}=0,0,1-(BOM!{q}{IMPORT[vol]}*(1+{y}))/G{r})")
        m.cell(r, 17, f'=IF(P{r}>=0.5,"Class-I",IF(P{r}>0.2,"Class-II","Non-local"))')
        m.cell(r, 18, f'=IF(K{r}<=0,"Not recovered",{NRE_BASE}/K{r})')
        for c in (3, 4, 5, 6, 7, 8, 9, 10, 11, 14):
            m.cell(r, c).number_format = RS
        for c in (12, 15, 16):
            m.cell(r, c).number_format = PCT
        m.cell(r, 18).number_format = '#,##0'
        for c in range(1, 19):
            if m.cell(r, c).font != GREEN:
                m.cell(r, c).font = BLACK
        r += 1
r += 1
m.cell(r, 1, "Sensitivity: gross margin at Rs 1,09,999 and 1,000 units if integrators take a discount").font = BOLD
r += 1
row_head(m, r, ["Channel discount"] + SKUS)
r += 1
for d in (0.10, 0.15, 0.20):
    c = m.cell(r, 1, d); c.font = BLUE; c.number_format = '0%'
    for j in range(4):
        src = 10 + j  # 1,000-unit rows
        nr = f"({NAME['p1']}/(1+{NAME['gst']})*(1-$A{r}))"
        cell = m.cell(r, 2 + j, f"=({nr}*(1-{NAME['warr']})-E{src})/{nr}")
        cell.number_format = PCT; cell.font = BLACK
    r += 1
r += 1
m.cell(r, 1, "At the recommended prices (Inputs sheet)").font = BOLD
r += 1
row_head(m, r, ["SKU", "Price incl. GST (Rs)", "Gross margin at 100", "Gross margin at 1,000",
                "Local content at 100", "Local content at 1,000", "PPP-MII class at 1,000"])
r += 1
for j, sku in enumerate(SKUS):
    q = get_column_letter(8 + j)
    m.cell(r, 1, sku).font = BLACK
    c = m.cell(r, 2, f"={NAME['r' + str(j)]}"); c.font = GREEN; c.number_format = RS
    for col, src, vol in ((3, 6 + j, 100), (4, 10 + j, 1000)):
        nr = f"(B{r}/(1+{NAME['gst']})*(1-{NAME['disc']}))"
        cell = m.cell(r, col, f"=({nr}*(1-{NAME['warr']})-E{src})/{nr}")
        cell.number_format = PCT; cell.font = BLACK
    for col, src, vol in ((5, 6 + j, 100), (6, 10 + j, 1000)):
        y = NAME["y100"] if vol == 100 else NAME["y1k"]
        cell = m.cell(r, col, f"=1-(BOM!{q}{IMPORT[vol]}*(1+{y}))/(B{r}/(1+{NAME['gst']}))")
        cell.number_format = PCT; cell.font = BLACK
    m.cell(r, 7, f'=IF(F{r}>=0.5,"Class-I",IF(F{r}>0.2,"Class-II","Non-local"))').font = BLACK
    r += 1
r += 1
notes = [
    "Notes",
    "1. Local content uses the PPP-MII definition: 1 − (imported content, including duties) / (price excluding GST). Imported share per BOM line is an input on the BOM sheet. MeitY may notify a product-specific method; verify before bidding.",
    "2. Class-I needs at least 50% local content; Class-II more than 20% (PPP-MII Order, as revised).",
    "3. Axis 16 AI-2 (58 TOPS) is costed for comparison only: the second Hailo-8 exceeds the 25 W sustained thermal envelope (D7).",
    "4. NRE recovery uses gross margin per unit at the row's volume and excludes the rail and sealed-enclosure tests.",
]
for t in notes:
    m.cell(r, 1, t).font = BOLD if t == "Notes" else BLACK
    r += 1
m.cell(r + 1, 1, FOOT).font = EYEBROW
for i, w in enumerate((14, 8, 13, 12, 13, 13, 13, 13, 11, 13, 13, 10, 9, 16, 12, 12, 12, 14), 1):
    m.column_dimensions[get_column_letter(i)].width = w
m.row_dimensions[5].height = 54
for wsx in wb.worksheets:
    wsx.freeze_panes = "A6"

wb.move_sheet("Margin", offset=-3)
wb.save(sys.argv[1])
print(f"ok       margin    wrote {sys.argv[1]}")
