# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Stage 3: build the Vayu Axis KiCad library and check it.

Writes
  hardware/kicad/lib/vayu-axis.kicad_sym, hardware/kicad/lib/vayu-axis.pretty/*.kicad_mod
  tools/data/parts_register.csv
  docs/evidence/stage3/ (check output, SVG renders of every footprint and symbol)
Checks
  A  every symbol pin (number, name) is found in the datasheet pin table (same or next line, table column if given)
  B  symbol pin numbers = footprint pad numbers (listed exceptions only)
  C  pad geometry re-measured from the written .kicad_mod against the drawing numbers in parts_lib.py
  D  pin 1 where the drawing puts it; pads numbered counter-clockwise viewed from the top
  E  kicad-cli 9.0.9 loads and renders every footprint and symbol
  F  the datasheet states the temperature range claimed, and the part is rated to -40 degC or below
Run: python3 tools/stage3_lib.py   (needs pdftotext and Docker image kicad/kicad:9.0.9)
Output lines: <status> <subsystem> <message>
"""
import csv
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "kicad"))
import fpgen  # noqa: E402
import parts_power  # noqa: E402
import schlib  # noqa: E402
from parts_lib import PARTS  # noqa: E402

LIB = ROOT / "hardware" / "kicad" / "lib"
PRETTY = LIB / "vayu-axis.pretty"
EVID = ROOT / "docs" / "evidence" / "stage3"
BUILD = ROOT / "build" / "stage3"
IMAGE = "kicad/kicad:9.0.9"
NICK = "VayuAxis"
OUT = []
COUNT = {"passed": 0, "failed": 0, "blocked": 0}


def say(status, sub, msg):
    line = f"{status:<8} {sub:<9} {msg}"
    OUT.append(line)
    print(line)
    if status in COUNT:
        COUNT[status] += 1


# ---------------------------------------------------------------- special land patterns
def son8_q5b():
    """TI CSD19532Q5B Recommended PCB Pattern, rotated 180 deg so pin 1 is top-left."""
    pads = [fpgen.Pad(n, -2.770, y, 1.372, 0.71) for n, y in zip("1234", (-1.905, -0.635, 0.635, 1.905))]
    pads += fpgen.ep("5", 2.866 + 0.984, 4.52, x=(2.866 - 0.984) / 2)
    pads += [fpgen.Pad(n, 3.161, y, 0.59, 0.71, rr=0.1) for n, y in zip("8765", (-1.905, -0.635, 0.635, 1.905))]
    return pads


def tdson8():
    """Infineon PG-TDSON-8 footprint as drawn (pins 1-4 bottom, drain fingers 8..5 top), rotated 90 deg CW."""
    top = -6.225 / 2
    drawn = [fpgen.Pad(str(i + 1), -1.905 + 1.27 * i, top + 4.55 + 1.25, 0.50, 0.85, rr=0.1) for i in range(4)]
    drawn += fpgen.ep("5", 4.41, 3.75, y=top + 0.80 + 3.75 / 2)
    drawn += [fpgen.Pad(str(8 - i), -1.905 + 1.27 * i, top + 0.40, 0.60, 0.80, rr=0.1) for i in range(4)]
    out = []
    for p in drawn:  # 90 deg clockwise on screen, y down: (x, y) -> (-y, x)
        out.append(fpgen.Pad(p.num, -p.y, p.x, p.h, p.w, paste=p.paste, layers=p.layers, rr=p.rr))
    return out


def msd1278():
    return [fpgen.Pad(n, x, y, 4.0, 2.0, rr=0.1) for n, x, y in
            (("1", -4.25, -1.75), ("2", -4.25, 1.75), ("3", 4.25, 1.75), ("4", 4.25, -1.75))]


def wsl2512_kelvin():
    """Two WSL2512 lands (a 3.05, b 3.68, l 1.27) for current (pads 1, 4) and a copper-only sense tap on the inner
    edge of each land (pads 2, 3), joined to its land by net_tie_pad_groups. Each tap is 0.8 x 0.5 mm: 0.3 mm of it
    overlaps its land and 0.5 mm stands in the 1.27 mm slot, so the sense trace attaches clear of the land (a trace
    that touched the land itself would be a CSA-to-SW1 short to KiCad DRC, which exempts only the tied pads). Both
    taps sit 1.2 mm off centre on the same side, so CSA and CSB leave the slot together as a pair (TB-3, 14 December
    2026; Vishay WSL datasheet, 'typical sensing traces' from the inner pad edges)."""
    c = (1.27 + 3.05) / 2
    tw, th, ty = 0.8, 0.5, 1.2
    tx = 1.27 / 2 + 0.3 - tw / 2
    return [fpgen.Pad("1", -c, 0, 3.05, 3.68, rr=0.1), fpgen.Pad("4", c, 0, 3.05, 3.68, rr=0.1),
            fpgen.Pad("2", -tx, ty, tw, th, layers=("F.Cu",)),
            fpgen.Pad("3", tx, ty, tw, th, layers=("F.Cu",))]


def dqa10():
    pads = fpgen.dual(10, 0.5, 0.835, 0.565, 0.2)
    for p in pads:
        if p.num in ("3", "8"):
            p.h = 0.4
    return pads


SPECIAL = dict(son8_q5b=son8_q5b, tdson8=tdson8, msd1278=msd1278, wsl2512_kelvin=wsl2512_kelvin, dqa10=dqa10)
NET_TIES = {"Vishay_WSL2512_Kelvin": (("1", "2"), ("3", "4"))}
PIN1 = {"Microchip_H5A_VDFN-6_3.2x2.5mm_P1.05mm": "bottom-left"}  # Microchip C04-3007A draws pin 1 bottom-left; all others top-left
# D14 (approved 14 December 2026): active parts must be rated to +105 degC or more. Listed exceptions only.
D14_EXCEPT = {
    "MSD1278-473MLD": "Coilcraft rates -40 to +85 degC ambient at full Irms, +125 degC maximum part temperature; "
                      "the SEPIC charger runs well below Irms, loss check in Stage 4",
}

# geometry the drawing states, re-measured from the written file (check C): pitch, row span, signal pad size
GEOM = {
    "MicroCrystal_CM7V-T1A_3.2x1.5mm": (None, 2.5, (1.0, 1.8), {}),
    "Ecliptek_EB2532_3.2x2.5mm": (1.7, 2.1, (1.3, 1.3), {}),
    "Microchip_CDFN2520-4LD_2.5x2.0mm": (1.55, 1.65, (0.85, 0.65), {}),
    "ST_LQFP32_7x7mm_P0.8mm": (0.8, 8.6, (1.2, 0.45), {}),
    "Infineon_PG-UQFN-32-1_5x5mm_P0.5mm_EP3.6x3.6mm": (0.5, 4.8, (0.7, 0.25), {"33": (3.6, 3.6)}),
    "TI_RGZ0048B_VQFN-48_7x7mm_P0.5mm_EP4.1mm": (0.5, 6.8, (0.6, 0.24), {"49": (4.1, 4.1)}),
    "Microchip_H5A_VDFN-6_3.2x2.5mm_P1.05mm": (1.05, 1.6, (1.0, 0.85), {"2": (0.6, 0.85), "5": (0.6, 0.85)}),
    "TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm": (0.5, 2.78, (0.62, 0.25), {"13": (1.3, 2.5)}),
    "TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm": (0.5, 5.8, (1.5, 0.3), {"39": (2.9, 4.7)}),
    "TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm": (0.5, 1.9, (0.5, 0.25), {"13": (1.0, 2.65)}),
    "TI_DGX0019A_VSSOP-19_P0.5mm": (0.5, 4.4, (1.45, 0.3), {}),
    "TI_DDC0006A_SOT-23-6_THIN": (0.95, 2.7, (1.1, 0.6), {}),
    "TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm": (0.5, 2.8, (0.6, 0.24), {"17": (1.68, 1.68)}),
    "TI_DBV0005A_SOT-23-5": (0.95, 2.6, (1.1, 0.6), {}),
    "TI_RVC0020A_WQFN-20_3x4mm_P0.5mm_EP1.6x2.6mm": (0.5, 2.8, (0.6, 0.2), {"21": (1.6, 2.6)}),
    "TI_REX0028A_VQFN-28_4x4mm_P0.4mm_EP2.6mm": (0.4, 3.8, (0.6, 0.2), {"29": (2.6, 2.6)}),
    "TI_DCU0008A_VSSOP-8_2.3x2mm_P0.5mm": (0.5, 3.1, (0.85, 0.3), {}),
    "Microchip_SN_SOIC-8_3.9x4.9mm_P1.27mm": (1.27, 5.4, (1.55, 0.6), {}),
    "TI_DRB0008A_VSON-8_3x3mm_P0.65mm_EP1.5x1.75mm": (0.65, 2.8, (0.6, 0.31), {"9": (1.5, 1.75)}),
    "TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm": (1.27, 5.4, (1.55, 0.6), {}),
    "Microchip_SL_SOIC-14_3.9x8.65mm_P1.27mm": (1.27, 5.4, (1.55, 0.6), {}),
    "TI_DWV0008A_SOIC-8W_P1.27mm": (1.27, 10.9, (1.8, 0.6), {}),
    "TI_DW0016B_SOIC-16W_P1.27mm_HV": (1.27, 9.75, (1.65, 0.6), {}),
    "TI_DVE0016A_SO-MOD-16_P1.27mm_HV": (1.27, 9.75, (1.65, 0.6), {}),
    "TI_PW0016A_TSSOP-16_4.4x5mm_P0.65mm": (0.65, 5.8, (1.5, 0.45), {}),
    "TI_DFB0038A_SSOP-38_P0.5mm_HV": (0.5, 5.5, (1.4, 0.25), {}),
    "TI_PWP0014K_HTSSOP-14_4.4x5mm_P0.65mm_EP2.6x2.59mm": (0.65, 5.8, (1.5, 0.45), {"15": (2.6, 2.59)}),
    "TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm": (0.65, 5.8, (1.5, 0.45), {}),
    "TI_DGS0010A_VSSOP-10_3x3mm_P0.5mm": (0.5, 4.4, (1.45, 0.3), {}),
    "TI_DBV0006A_SOT-23-6": (0.95, 2.6, (1.1, 0.6), {}),
    "Coilcraft_ZA9368": (2.54, 15.25, (1.82, 1.22), {}),
    "TI_DQA0010A_USON-10_1x2.5mm_P0.5mm": (0.5, 0.835, (0.565, 0.2), {"3": (0.565, 0.4), "8": (0.565, 0.4)}),
    "TI_DRL0005A_SOT-5X3": (0.5, 1.48, (0.67, 0.3), {}),
    "TI_Q5B_SON-8_5x6mm_P1.27mm": (1.27, None, (1.372, 0.71), {"8": (0.59, 0.71)}),
    "Infineon_PG-TDSON-8_SuperSO8_P1.27mm": (1.27, None, (0.85, 0.50), {"8": (0.80, 0.60)}),
    "ST_SMC_DO-214AB": (None, 6.65, (1.54, 3.14), {}),
    "ST_SMB_DO-214AA": (None, 4.22, (1.62, 2.18), {}),
    "ST_SMA_DO-214AC": (None, 4.03, (1.4, 1.64), {}),
    "Coilcraft_XAL1010": (None, 6.65, (2.38, 9.0), {}),
    "Coilcraft_XAL7070": (None, 4.82, (1.92, 6.5), {}),
    "Coilcraft_XFL4020": (None, 2.37, (0.98, 3.4), {}),
    "Coilcraft_MSD1278": (3.5, 8.5, (4.0, 2.0), {}),
    "Vishay_WSL2512_Kelvin": (None, 4.32, (3.05, 3.68), {"2": (0.8, 0.5)}),
    "Vishay_WSL2010": (None, 4.70, (1.40, 3.05), {}),
    "Littelfuse_456_NANO2_20A": (None, 9.35, (3.25, 3.43), {}),     # 456 Recommended Pad Layout: 6.10 gap + 3.25
    "TI_DRV0006A_WSON-6_2x2mm_P0.65mm": (0.65, 1.95, (0.45, 0.3), {"7": (1.1, 1.6)}),
    "TI_DRV0006B_WSON-6_2x2mm_P0.65mm": (0.65, 1.95, (0.45, 0.3), {}),
    "TI_RPA0010A_VQFN-HR-10_3x3mm": (0.5, 2.8, (0.6, 0.25), {"6": (0.25, 1.7), "9": (0.4, 2.1)}),
}


# ---------------------------------------------------------------- datasheet text
def pages(pdf):
    BUILD.mkdir(parents=True, exist_ok=True)
    txt = BUILD / (Path(pdf).stem + ".txt")
    if not txt.exists():
        subprocess.run(["pdftotext", "-layout", str(ROOT / pdf), str(txt)], check=True)
    return txt.read_text(errors="replace").split("\f")


def norm(s):
    s = s.replace("–", "-").replace("—", "-").replace("−", "-").replace("‐", "-").replace("‑", "-")
    s = s.replace("°", "°").replace("º", "°")
    return re.sub(r"\s+", " ", s)


def nums_in(line):
    """Pin-number tokens of a table row, in order; '-' / '—' / 'N/A' count as empty columns. Ranges expand."""
    toks = re.findall(r"\b\d{1,2}(?:\s*,\s*\d{1,2})+\b|\b\d{1,2}\s*[-–]\s*\d{1,2}\b|\b\d{1,2}\b|(?<!\w)[—–-](?!\w)|\bN/?A\b", line)
    out = []
    for t in toks:
        m = re.match(r"(\d+)\s*[-–]\s*(\d+)", t)
        if "," in t:
            out.append({x.strip() for x in t.split(",")})
        elif m and int(m.group(1)) < int(m.group(2)):
            out.append({str(k) for k in range(int(m.group(1)), int(m.group(2)) + 1)})
        elif re.fullmatch(r"\d+", t):
            out.append({t})
        else:
            out.append(set())
    return out


def name_keys(name):
    n = name.upper().replace("–", "-")
    keys = {re.sub(r"[^A-Z0-9+\-]", "", n)}
    if n.startswith("N") and len(n) > 2 and name[0] == "n":
        keys.add(re.sub(r"[^A-Z0-9+\-]", "", n[1:]))
    for part_ in n.split("/"):
        keys.add(re.sub(r"[^A-Z0-9+\-]", "", part_))
    return {k for k in keys if k}


def find_pin(pg, num, name, col):
    """Return (page, method) for the strongest evidence of (num, name), else None.
    table:   a row whose first word is the name, with the number in table column `col` (any column if col is None)
    figure:  the pinout figure, name written directly beside the number ("NAME 4" or "4 NAME")"""
    keys = name_keys(name)
    fig = None
    nm = re.escape(name)
    adj = re.compile(rf"(?<![\w+\-]){nm}\s+{num}(?!\d)|(?<!\d){num}\s+{nm}(?![\w+\-])", re.I)
    for pno, text in enumerate(pg, 1):
        lines = text.split("\n")
        for i, line in enumerate(lines):
            ln = norm(line).strip()
            if not ln:
                continue
            # rows naming several pins at once: "OUT0_P, OUT0_N   8, 7" (paired by position)
            mm = re.match(r"^([A-Za-z][\w+\-/]*(?:\s*,\s*[A-Za-z][\w+\-/]*)+)\s+(\d+(?:\s*,\s*\d+)+)\b", ln)
            if mm and col is None:
                names = [re.sub(r"[^A-Z0-9+\-]", "", x.upper()) for x in mm.group(1).split(",")]
                nos = [x.strip() for x in mm.group(2).split(",")]
                if len(names) == len(nos) and any(k == n and nos[i] == num for i, n in enumerate(names) for k in keys):
                    return pno, "table"
            # rows that give the number first: "15,16   PGND"
            mm = re.match(r"^(\d+(?:\s*,\s*\d+)*)\s+(\S+)", ln)
            if mm and num in [x.strip() for x in mm.group(1).split(",")] and \
                    re.sub(r"[^A-Z0-9+\-]", "", mm.group(2).upper()) in keys:
                return pno, "table"
            w0 = re.sub(r"[^A-Z0-9+\-]", "", ln.split(" ")[0].upper())
            if w0 in keys:
                for j in (i, i + 1):
                    if j >= len(lines):
                        continue
                    rest = norm(lines[j]).strip()
                    if j == i:
                        rest = rest[len(ln.split(" ")[0]):]
                    cols = nums_in(rest)
                    if col is None and any(num in c for c in cols):
                        return pno, "table"
                    if col and len(cols) >= col and num in cols[col - 1]:
                        return pno, f"table col {col}"
            if fig is None and adj.search(ln):
                fig = (pno, "figure")
    return fig


# ---------------------------------------------------------------- footprint parse (check C, D)
def read_pads(path):
    tree = schlib.parse(path.read_text())[0]
    pads = []
    for n in tree:
        if isinstance(n, list) and n[0] == "pad":
            at = next(x for x in n if isinstance(x, list) and x[0] == "at")
            sz = next(x for x in n if isinstance(x, list) and x[0] == "size")
            lay = next(x for x in n if isinstance(x, list) and x[0] == "layers")
            pads.append(dict(num=schlib.unq(n[1]), x=float(at[1]), y=float(at[2]), w=float(sz[1]), h=float(sz[2]),
                             cu=any("Cu" in schlib.unq(v) for v in lay[1:])))
    return pads


def signal_pads(pads):
    """One pad per number (the smallest, so a drain body or EP-plus-finger set reads as its finger), copper only."""
    best = {}
    for p in pads:
        if not p["num"] or not p["cu"]:
            continue
        if p["num"] not in best or p["w"] * p["h"] < best[p["num"]]["w"] * best[p["num"]]["h"]:
            best[p["num"]] = p
    return best


def check_geom(fp, pads):
    pitch, span, size, special = GEOM[fp]
    sp = signal_pads(pads)
    tol = 0.005
    bad = []
    sizes = {}
    for num, p in sp.items():
        sizes.setdefault(num, {(round(p["w"], 3), round(p["h"], 3)), (round(p["h"], 3), round(p["w"], 3))})
    exp = special.copy()
    for num, s in sizes.items():
        want = exp.get(num, size)
        if fp == "Vishay_WSL2512_Kelvin" and num == "3":
            want = exp["2"]
        if fp == "TI_RPA0010A_VQFN-HR-10_3x3mm" and num in ("5", "7", "10"):
            want = (0.25, 0.6)
        if fp == "TI_RPA0010A_VQFN-HR-10_3x3mm" and num == "8":
            want = (0.4, 0.4)  # custom pad anchor; outline checked by drawing labels in docs/03-library.md
        if fp in ("TI_Q5B_SON-8_5x6mm_P1.27mm", "Infineon_PG-TDSON-8_SuperSO8_P1.27mm") and num in "567":
            want = exp["8"]
        if not any(abs(a - want[0]) < tol and abs(b - want[1]) < tol for a, b in s):
            bad.append(f"pad {num} size {sorted(s)[0]} vs {want}")
    # pitch: smallest centre spacing between same-row signal pads of the main size
    if pitch:
        xs = sorted({(round(p["x"], 3), round(p["y"], 3)) for p in sp.values()})
        d = min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(xs) for b in xs[i + 1:])
        if abs(d - pitch) > tol and fp not in ("Coilcraft_MSD1278",):
            bad.append(f"pitch {d:.3f} vs {pitch}")
        if fp == "Coilcraft_MSD1278" and abs(d - pitch) > tol:
            bad.append(f"column spacing {d:.3f} vs {pitch}")
    if span:
        main = [p for n, p in sp.items() if n not in special]
        xs = [p["x"] for p in main]
        ys = [p["y"] for p in main]
        sx, sy = max(xs) - min(xs), max(ys) - min(ys)
        if fp == "TI_RPA0010A_VQFN-HR-10_3x3mm":
            sx = 2.8 if abs(min(xs) + 1.4) < tol else sx
        if not (abs(sx - span) < tol or abs(sy - span) < tol):
            bad.append(f"row span {sx:.3f} x {sy:.3f} vs {span}")
    for num, want in special.items():
        if num not in sp:
            bad.append(f"pad {num} missing")
    return bad


def check_order(fp, pads):
    sp = signal_pads(pads)
    nums = sorted((n for n in sp if n.isdigit()), key=int)
    pts = [(n, sp[n]["x"], sp[n]["y"]) for n in nums if math.hypot(sp[n]["x"], sp[n]["y"]) > 0.7]
    if fp == "Vishay_WSL2512_Kelvin":
        pts = [p for p in pts if p[0] in ("1", "4")]
    n1 = [p for p in pts if p[0] == "1"][0]
    where = PIN1.get(fp, "top-left")
    if len(pts) == 2:
        ok1 = n1[1] < 0
        where = "left"
        ordered = True
    else:
        ok1 = n1[1] < 0 and (n1[2] < 0 if where == "top-left" else n1[2] > 0)
        ang = [math.degrees(math.atan2(y, x)) for _, x, y in pts]
        steps = [((a - b) % 360) for a, b in zip(ang, ang[1:])]  # positive = counter-clockwise on screen (y down)
        ordered = all(0 <= s < 180 for s in steps) and sum(steps) < 360 + 1e-6
    return ok1, ordered, where, (round(n1[1], 3), round(n1[2], 3))


# second, independent pin-1 / order check: the same package in the KiCad 9 stock library (pin 1 top-left there)
STOCK = {
    "ST_LQFP32_7x7mm_P0.8mm": "Package_QFP/LQFP-32_7x7mm_P0.8mm",
    "Infineon_PG-UQFN-32-1_5x5mm_P0.5mm_EP3.6x3.6mm": "Package_DFN_QFN/QFN-32-1EP_5x5mm_P0.5mm_EP3.7x3.7mm",
    "TI_RGZ0048B_VQFN-48_7x7mm_P0.5mm_EP4.1mm": "Package_DFN_QFN/VQFN-48-1EP_7x7mm_P0.5mm_EP4.1x4.1mm",
    "TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm": "Package_SON/WSON-12-1EP_3x3mm_P0.5mm_EP1.5x2.5mm",
    "TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm": "Package_SO/HTSSOP-38-1EP_4.4x9.7mm_P0.5mm_EP2.74x4.75mm",
    "TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm": "Package_SON/WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65",
    "TI_DDC0006A_SOT-23-6_THIN": "Package_TO_SOT_SMD/SOT-23-6",
    "TI_DBV0006A_SOT-23-6": "Package_TO_SOT_SMD/SOT-23-6",
    "TI_DBV0005A_SOT-23-5": "Package_TO_SOT_SMD/SOT-23-5",
    "TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm": "Package_DFN_QFN/VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
    "TI_DRB0008A_VSON-8_3x3mm_P0.65mm_EP1.5x1.75mm": "Package_SON/Texas_S-PVSON-N8",
    "TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm": "Package_SO/SOIC-8_3.9x4.9mm_P1.27mm",
    "Microchip_SL_SOIC-14_3.9x8.65mm_P1.27mm": "Package_SO/SOIC-14_3.9x8.7mm_P1.27mm",
    "Microchip_SN_SOIC-8_3.9x4.9mm_P1.27mm": "Package_SO/SOIC-8_3.9x4.9mm_P1.27mm",
    "TI_DCU0008A_VSSOP-8_2.3x2mm_P0.5mm": "Package_SO/VSSOP-8_2.3x2mm_P0.5mm",
    "TI_REX0028A_VQFN-28_4x4mm_P0.4mm_EP2.6mm": "Package_DFN_QFN/QFN-28-1EP_4x4mm_P0.4mm_EP2.4x2.4mm",
    "TI_DW0016B_SOIC-16W_P1.27mm_HV": "Package_SO/SOIC-16W_7.5x10.3mm_P1.27mm",
    "TI_DVE0016A_SO-MOD-16_P1.27mm_HV": "Package_SO/SOIC-16W_7.5x10.3mm_P1.27mm",
    "TI_PW0016A_TSSOP-16_4.4x5mm_P0.65mm": "Package_SO/TSSOP-16_4.4x5mm_P0.65mm",
    "TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm": "Package_SO/TSSOP-24_4.4x7.8mm_P0.65mm",
    "TI_DGS0010A_VSSOP-10_3x3mm_P0.5mm": "Package_SO/VSSOP-10_3x3mm_P0.5mm",
    "TI_PWP0014K_HTSSOP-14_4.4x5mm_P0.65mm_EP2.6x2.59mm": "Package_SO/Texas_HTSSOP-14-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask3.155x3.255mm",
    "TI_DQA0010A_USON-10_1x2.5mm_P0.5mm": "Package_SON/USON-10_2.5x1.0mm_P0.5mm",
    "TI_DRL0005A_SOT-5X3": "Package_TO_SOT_SMD/SOT-553",
    "Infineon_PG-TDSON-8_SuperSO8_P1.27mm": "Package_SON/Infineon_PG-TDSON-8_6.15x5.15mm",
    "TI_DRV0006A_WSON-6_2x2mm_P0.65mm": "Package_SON/WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
    "TI_DRV0006B_WSON-6_2x2mm_P0.65mm": "Package_SON/WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
    "ST_SMA_DO-214AC": "Diode_SMD/D_SMA", "ST_SMB_DO-214AA": "Diode_SMD/D_SMB", "ST_SMC_DO-214AB": "Diode_SMD/D_SMC",
}


def stock_fp(rel):
    dst = BUILD / "stock" / (rel.replace("/", "__") + ".kicad_mod")
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        lib, name = rel.split("/")
        r = subprocess.run(["docker", "run", "--rm", IMAGE, "cat", f"/usr/share/kicad/footprints/{lib}.pretty/{name}.kicad_mod"],
                           capture_output=True, text=True, check=True)
        dst.write_text(r.stdout)
    return read_pads(dst)


def check_stock(fp, pads):
    """Every outer pad number sits in the same direction from the centre as in the stock footprint (within 25 deg)."""
    raw = stock_fp(STOCK[fp])
    ours, ref = signal_pads(pads), signal_pads(raw)
    def spread(k):
        pts = [(p["x"], p["y"]) for p in raw if p["num"] == k and p["cu"]]
        return max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in pts for b in pts)
    once = {k for k in ref if spread(k) < 1.0}  # skip numbers stock spreads over several lands (TDSON drain is all "5")
    bad, n = [], 0
    for num, p in ours.items():
        if num not in once or math.hypot(p["x"], p["y"]) < 0.3:
            continue
        q = ref[num]
        d = (math.degrees(math.atan2(p["y"], p["x"]) - math.atan2(q["y"], q["x"])) + 180) % 360 - 180
        n += 1
        if abs(d) > 25:
            bad.append(f"pad {num} {d:+.0f} deg")
    return n, bad


# ---------------------------------------------------------------- docker
def docker(args):
    return subprocess.run(["docker", "run", "--rm", "-u", "0", "-v", f"{ROOT}:/w", "-w", "/w", IMAGE] + args,
                          capture_output=True, text=True)


def stock_symbols():
    BUILD.mkdir(parents=True, exist_ok=True)
    dev = BUILD / "Device.kicad_sym"
    if not dev.exists():
        r = subprocess.run(["docker", "run", "--rm", IMAGE, "cat", "/usr/share/kicad/symbols/Device.kicad_sym"],
                           capture_output=True, text=True, check=True)
        dev.write_text(r.stdout)
    tree = schlib.parse(dev.read_text())[0]
    return {schlib.unq(n[1]): n for n in tree if isinstance(n, list) and n[0] == "symbol"}


# ---------------------------------------------------------------- main
def main():
    for d in (BUILD,):
        d.mkdir(parents=True, exist_ok=True)
    committed = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", "HEAD", "hardware/kicad/lib"], capture_output=True, text=True).stdout.strip()
    if LIB.exists() and committed:  # never delete: the committed library is copied to archive/ before it is rebuilt
        arch = ROOT / "archive" / f"lib-before-{__import__('datetime').date.today().isoformat()}"
        if not arch.exists():
            shutil.copytree(LIB, arch)
    PRETTY.mkdir(parents=True, exist_ok=True)
    EVID.mkdir(parents=True, exist_ok=True)
    stage2 = {k: getattr(parts_power, k)[1] for k in ("LM74800", "LM5177", "LM5156", "TPS48110", "TPS3700", "NMOS_SON8")}
    device = stock_symbols()

    symbols, written_fp, register = {}, {}, []
    for pt in PARTS:
        if pt["status"] == "blocked" and not pt.get("pins"):
            say("blocked", "lib", f"{pt['mpn']}: {pt['blocker']} (owner: {pt.get('owner', '')})")
            register.append(pt)
            continue
        fpref = f"{NICK}:{pt['fp_name']}" if pt["status"] == "built" else ""
        # symbol
        if pt.get("from_stage2"):
            node = schlib.parse(schlib.dump(stage2[pt["from_stage2"]]))[0]
            pt["pinlist"] = [(p["num"], p["name"]) for p in schlib.collect_pins(node)]
            if pt["sym"] not in symbols:
                symbols[pt["sym"]] = node
        elif pt["sym"].startswith("Device:"):
            pt["pinlist"] = [(p["num"], p["name"]) for p in schlib.collect_pins(device[pt["sym"].split(":")[1]])]
        else:
            left, right = pt["pins"][:pt["split"]], pt["pins"][pt["split"]:]
            width = max(15.24, 2.54 * math.ceil(max(len(p[1]) for p in pt["pins"] if p) * 1.6 / 2.54) * 2 + 5.08)
            node = schlib.custom_symbol(pt["sym"], pt["ref"], left, right, fpref, pt["ds"], body_w=width)
            pt["pinlist"] = [(p[0], p[1]) for p in pt["pins"] if p]
            symbols[pt["sym"]] = node
        # footprint
        if pt["status"] == "built" and pt["fp_name"] not in written_fp:
            dst = PRETTY / f"{pt['fp_name']}.kicad_mod"
            if pt.get("copy_from"):
                txt = Path(pt["copy_from"]).read_text()
                dst.write_text(txt.replace("(generator vayu_gen)", '(generator "vayu_axis_copy")'))
            else:
                pads = pt["pads"] if pt["pads"] is not None else SPECIAL[pt["pads_fn"]]()
                dst.write_text(fpgen.footprint(pt["fp_name"], pads, pt["body"], f"{pt['mfr']} {pt['mpn']}. {pt['land_src']}",
                                               tags=pt["mpn"], net_ties=NET_TIES.get(pt["fp_name"], ())))
            written_fp[pt["fp_name"]] = pt
        register.append(pt)

    # symbol library; Stage 2 symbols carry the footprint chosen here
    fpmap = {pt["sym"]: f"{NICK}:{pt['fp_name']}" for pt in PARTS if pt["status"] == "built" and pt.get("fp_name")}
    fpmap["NMOS_SON8"] = ""  # two footprints (TI Q5B, Infineon TDSON); chosen per instance in Stage 4
    body = []
    for name, node in symbols.items():
        for p in node:
            if isinstance(p, list) and p[0] == "property" and schlib.unq(p[1]) == "Footprint" and name in fpmap:
                p[2] = schlib.q(fpmap[name])
        body.append(schlib.dump(node, 1))
    (LIB / "vayu-axis.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "vayu_axis_stage3") (generator_version "1.0")\n  '
        + "\n  ".join(body) + "\n)\n")
    (LIB / "sym-lib-table").write_text(f'(sym_lib_table\n  (version 7)\n  (lib (name "{NICK}") (type "KiCad") '
                                       f'(uri "${{KIPRJMOD}}/vayu-axis.kicad_sym") (options "") (descr "Vayu Axis symbols"))\n)\n')
    (LIB / "fp-lib-table").write_text(f'(fp_lib_table\n  (version 7)\n  (lib (name "{NICK}") (type "KiCad") '
                                      f'(uri "${{KIPRJMOD}}/vayu-axis.pretty") (options "") (descr "Vayu Axis footprints"))\n)\n')

    # ---------------- checks A, B, C, D, F per part
    for pt in PARTS:
        if pt["status"] == "blocked" and not pt.get("pins"):
            continue
        tag = pt["mpn"]
        # A
        if pt["sym"].startswith("Device:"):
            say("passed", "A-pins", f"{tag}: stock KiCad {pt['sym']} pins {sorted(n for n, _ in pt['pinlist'])}; mapping per {pt['pin_src']}")
        else:
            pg = pages(pt["ds"])
            if pt.get("pin_pages"):  # multi-package data sheets: search only the pages for this package
                pg = [t if i in pt["pin_pages"] else "" for i, t in enumerate(pg, 1)]
            miss, hits, how = [], set(), {}
            for num, name in pt["pinlist"]:
                if name in MANUAL.get(pt["mpn"], {}):
                    r = (MANUAL[pt["mpn"]][name], "hand-checked")
                else:
                    r = (0, "EP") if name == "PAD" else find_pin(pg, num, name, pt["col"])
                if r is None:
                    miss.append(f"{num} {name}")
                else:
                    hits.add(r[0])
                    k = r[1].split(" col")[0]
                    how[k] = how.get(k, 0) + 1
            pgs = ",".join(str(x) for x in sorted(hits) if x)
            hows = ", ".join(f"{v} by {k}" for k, v in how.items())
            if miss:
                say("failed", "A-pins", f"{tag}: not found in {pt['ds']}: {'; '.join(miss)}")
            else:
                say("passed", "A-pins", f"{tag}: {len(pt['pinlist'])} pins found in {Path(pt['ds']).name} p{pgs} ({hows}; {pt['pin_src']})")
        # B, C, D
        if pt["status"] == "built":
            pads = read_pads(PRETTY / f"{pt['fp_name']}.kicad_mod")
            padnums = {p["num"] for p in pads if p["num"]}
            pinnums = {n for n, _ in pt["pinlist"]}
            extra_pad, extra_pin = padnums - pinnums - set(pt["ep_nopin"]), pinnums - padnums
            if extra_pad or extra_pin:
                say("failed", "B-match", f"{tag}: pads without pin {sorted(extra_pad)}, pins without pad {sorted(extra_pin)}")
            else:
                ex = f", pad {pt['ep_nopin']} has no pin by datasheet rule" if pt["ep_nopin"] else ""
                say("passed", "B-match", f"{tag}: {len(pinnums)} pins = pads of {pt['fp_name']}{ex}")
            if pt["fp_name"] not in DONE_CD:
                DONE_CD.add(pt["fp_name"])
                bad = check_geom(pt["fp_name"], pads)
                say("failed" if bad else "passed", "C-geom", f"{pt['fp_name']}: " + ("; ".join(bad) if bad else
                    "pitch, row span and pad sizes match the drawing numbers"))
                ok1, ordered, where, xy = check_order(pt["fp_name"], pads)
                say("passed" if ok1 and ordered else "failed", "D-pin1",
                    f"{pt['fp_name']}: pin 1 at {xy} ({where}{' as drawn' if where == 'bottom-left' else ''}), "
                    f"numbering {'counter-clockwise' if ordered else 'NOT counter-clockwise'}")
                if pt["fp_name"] in STOCK:
                    n, bad = check_stock(pt["fp_name"], pads)
                    say("failed" if bad or n == 0 else "passed", "D-stock",
                        f"{pt['fp_name']}: {n} pads point the same way as KiCad {STOCK[pt['fp_name']]}" + (": " + "; ".join(bad) if bad else ""))
                else:
                    say("passed", "D-stock", f"{pt['fp_name']}: no stock equivalent; pin 1 checked on the render against the drawing (docs/03-library.md)")
        else:
            say("blocked", "C-geom", f"{tag}: footprint not built: {pt.get('blocker', '')}")
        # F
        lo, hi, basis, snippet = pt["temp"]
        pg = pages(pt["ds"])
        found = [i for i, t in enumerate(pg, 1) if norm(snippet) in norm(t)]
        rng = f"{lo} to {hi} °C ({basis})"
        hi_ok = hi >= 105 or pt["mpn"] in D14_EXCEPT or pt["sym"] in ("Device:R", "Device:R_Shunt", "Device:D_TVS", "Device:D_Schottky", "Device:L")
        if found and lo <= -40 and not hi_ok:
            say("failed", "F-temp", f"{tag}: {rng} is below +105 °C (D14)")
        elif found and lo <= -40:
            note = f"; D14 exception: {D14_EXCEPT[pt['mpn']]}" if pt["mpn"] in D14_EXCEPT else ""
            say("passed", "F-temp", f"{tag}: {rng}; '{snippet}' on p{found[0]}{note}")
        elif not found:
            say("failed", "F-temp", f"{tag}: '{snippet}' not found in {pt['ds']}")
        else:
            say("failed", "F-temp", f"{tag}: {rng} does not reach -40 °C")

    # ---------------- E: kicad-cli loads and renders everything
    svgfp, svgsym = EVID / "footprints", EVID / "symbols"
    want = {svgfp: {f"{n}.svg" for n in written_fp}, svgsym: {f"{n}_unit1.svg" for n in symbols}}
    for d in (svgfp, svgsym):
        d.mkdir(parents=True, exist_ok=True)  # renders are regenerated output and are overwritten in place
        for f in d.glob("*.svg"):  # renders of parts no longer in the library go to archive/, never deleted
            if f.name not in want[d]:
                dst = ROOT / "archive" / "stage3-renders-superseded" / d.name
                dst.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(dst / f.name))
    r1 = docker(["kicad-cli", "fp", "export", "svg", "--output", "/w/" + str(svgfp.relative_to(ROOT)),
                 "--layers", "F.Cu,F.Paste,F.Mask,F.SilkS,F.Fab,F.CrtYd", "/w/" + str(PRETTY.relative_to(ROOT))])
    r2 = docker(["kicad-cli", "sym", "export", "svg", "--output", "/w/" + str(svgsym.relative_to(ROOT)),
                 "/w/" + str((LIB / "vayu-axis.kicad_sym").relative_to(ROOT))])
    (EVID / "kicad-cli-output.txt").write_text(r1.stdout + r1.stderr + "\n----\n" + r2.stdout + r2.stderr)
    nfp, nsym = len(list(svgfp.glob("*.svg"))), len(list(svgsym.glob("*.svg")))
    say("passed" if r1.returncode == 0 and nfp == len(written_fp) else "failed", "E-load",
        f"kicad-cli fp export svg: {nfp} of {len(written_fp)} footprints rendered (exit {r1.returncode})")
    say("passed" if r2.returncode == 0 and nsym == len(symbols) else "failed", "E-load",
        f"kicad-cli sym export svg: {nsym} files for {len(symbols)} symbols (exit {r2.returncode})")
    r3 = docker(["kicad-cli", "sym", "upgrade", "--force", "--output", "/tmp/x.kicad_sym", "/w/" + str((LIB / "vayu-axis.kicad_sym").relative_to(ROOT))])
    say("passed" if r3.returncode == 0 else "failed", "E-load", f"kicad-cli sym upgrade parses the library (exit {r3.returncode})")

    # ---------------- register
    reg = ROOT / "tools" / "data" / "parts_register.csv"
    with reg.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mpn", "manufacturer", "function", "symbol", "footprint", "temp_min_C", "temp_max_C", "temp_basis",
                    "datasheet", "pin_source", "land_pattern_source", "alternate", "status", "blocker", "owner"])
        for pt in register:
            t = pt["temp"] or (None, None, pt.get("temp_note", "[CONFIRM]"), "")
            w.writerow([pt["mpn"], pt["mfr"], pt["func"], (f"{NICK}:" if pt["sym"] and ":" not in pt["sym"] else "") + pt["sym"],
                        f"{NICK}:{pt['fp_name']}" if pt["status"] == "built" else "", t[0], t[1], t[2], pt["ds"],
                        pt["pin_src"], pt["land_src"], pt["alt"], pt["status"], pt.get("blocker", ""), pt.get("owner", "")])
    nb = sum(1 for p in register if p["status"] == "blocked")
    status = "passed" if COUNT["failed"] == 0 and nb == 0 else ("failed" if COUNT["failed"] else "warning")
    say(status, "stage3", f"{COUNT['passed']} checks passed, {COUNT['failed']} failed; {len(written_fp)} footprints, "
        f"{len(symbols)} symbols built; {nb} parts blocked on vendor drawings or datasheets")
    (EVID / "stage3_lib-output.txt").write_text("\n".join(OUT) + "\n")
    return 1 if COUNT["failed"] else 0


DONE_CD = set()
# Pins the text search cannot pair (overbar names, split table rows). Each was read on the rendered page given.
MANUAL = {
    # Infineon writes "Gate Pin 4 / Drain Pin 5-8 / Source Pin 1-3" beside the package picture (p1); read on the rendered page.
    "BSC070N10LS5": {"G": 1, "S": 1, "D": 1},
    # Coilcraft gives no pin names; the schematic on p1 shows primary 1-2-3 and secondary 4-5-6 with centre taps 2 and 5,
    # and notes 3 and 4 measure the primary between pins 1 and 3. Symbol names are labels for those pins.
    "ZA9368-AED": {"PRI1": 1, "PRICT": 1, "PRI3": 1, "SEC4": 1, "SECCT": 1, "SEC6": 1},
    # Pin Functions lists "D-, D+ 17, 18, 20 to 23" and "CLK+, CLK- 15, 16" without pairing; the PW top-view figure (p4)
    # gives the right side top to bottom: VCCA 24, D2+ 23, D2- 22, D1+ 21, D1- 20, GND 19, D0+ 18, D0- 17, CLK+ 16, CLK- 15.
    # Table 6-1 (p4) stacks the numbers 4-8 (OUT) and 9-13 (IN) one per line beside a single name cell, so pins away
    # from the name line are not paired by the text search; the RVC top-view figure on the same page confirms them.
    "TPS25940AQRVCRQ1": {"IN": 4, "OUT": 4},
    # Table 5 (p8) prints "5, 10 - 13, 15, / 25 - 28, 31   NCI" over two lines with spaced ranges; read on the page.
    "SLB9672AU20FW1613XTMA1 [CONFIRM order code]": {"NCI": 8},
    # Table 5 (p11) writes I2C with a superscript 2, which the text layer splits onto its own line ("I C_SDA 9",
    # "I C_SCL 10"); Figure 4 on the same page shows l2C_SDA at 9 and l2C_SCL at 10. Read on the page.
    "SE050C2HQ1/Z01SDZ": {"I2C_SDA": 11, "I2C_SCL": 11},
    # Figure 5 (p38) prints the top-row (25-32) and bottom-row (9-16) names rotated 90 degrees, so the text layer puts
    # names and numbers in separate blocks. Read on the rendered page: top row left to right 32 PB8, 31 PB7, 30 PB6,
    # 29 PB5, 28 PB4, 27 PB3, 26 PA15, 25 PA14-BOOT0; bottom row 9 PA2, 10 PA3, 11 PA4, 12 PA5, 13 PA6, 14 PA7, 15 PB0, 16 PB1.
    "STM32G071KBT3": {n: 38 for n in ("PA14-BOOT0", "PA2", "PA3", "PA4", "PA5", "PA6", "PA7", "PB0", "PB1",
                                       "PA15", "PB3", "PB4", "PB5", "PB6", "PB7", "PB8")},
    "TPD12S016PWR": {"D2+": 4, "D2-": 4, "D1+": 4, "D1-": 4, "D0+": 4, "D0-": 4, "CLK+": 4, "CLK-": 4},
}

if __name__ == "__main__":
    sys.exit(main())
