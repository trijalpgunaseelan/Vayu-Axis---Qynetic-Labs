#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Bill of materials for the Vayu Axis power test board (TB-4), with the temperature gate.

Input: docs/evidence/power-tb/tb-kicad-netlist.net (KiCad's export of the TB schematic) and
tools/data/parts_register.csv (Stage 3 register: MPN, maker, temperature range and basis, datasheet, alternate).
Lines are grouped by value, footprint and MPN field. Lugs, test pads and mounting holes are bare copper, not parts.
Rules for parts the register does not hold:
  chip resistors   Vishay D/CRCW e3, 1 %, 100 ppm/K: order code CRCW<size><value>FKEA, the form of the example
                   CRCW0603562RFKEA in the datasheet's part-number section; -55 to +155 C (datasheet page 1)
  MLCCs            dielectric code sets the range: X7R and C0G are both -55 to +125 C by their EIA class codes.
                   Order codes are picked against the JLC parts library at order time [CONFIRM]
Prices: LCSC price breaks in USD, read from the product pages listed in tools/data/power_tb_prices.csv on the date
given there, at the break reached by (quantity per board x number of boards), converted at RS_PER_USD. Shipping, duty
and GST are not included. Lines with no captured page say [CONFIRM].
Gate: every line must state a minimum temperature of -40 C or lower. A line with no confirmed range fails.
Output: hardware/kicad/vayu-axis-power-tb/bom/vayu-axis-power-tb-bom.csv. Exit 1 if the gate fails.
"""
import csv
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NET = ROOT / "docs/evidence/power-tb/tb-kicad-netlist.net"
REG = ROOT / "tools/data/parts_register.csv"
OUT = ROOT / "hardware/kicad/vayu-axis-power-tb/bom/vayu-axis-power-tb-bom.csv"
PRICES = ROOT / "tools/data/power_tb_prices.csv"
# Planning rate only: the latest dated public figure found was about 96.5 Rs per USD (July 2026) [CONFIRM at order]
RS_PER_USD = 96.5
CRCW = "hardware/datasheets/vishay/CRCW-e3.pdf"

# Small-signal capacitors drawn without a voltage or dielectric (Stage 2 sheet). Decision D18: X7R 50 V 0603 for
# nodes at or below 7.5 V; C0G where the sheet says C0G.
CAP_SPEC = {
    "100n 100V X7R": ("X7R", "100 V"), "1u 100V": ("X7R", "100 V"), "100n 25V": ("X7R", "25 V"),
    "2u2 100V X7R": ("X7R", "100 V"), "10u 10V X7R": ("X7R", "10 V"), "18n": ("X7R", "50 V"), "47n": ("X7R", "50 V"),
    "1n8": ("X7R", "50 V"), "180p C0G": ("C0G", "50 V"), "22u 25V X7R": ("X7R", "25 V"), "1n": ("X7R", "50 V"),
    "1u 25V": ("X7R", "25 V"), "2u2 10V": ("X7R", "10 V"), "220n": ("X7R", "50 V"), "22n": ("X7R", "50 V"),
    "220p C0G": ("C0G", "50 V"), "100p C0G": ("C0G", "50 V"), "10u 50V X7R": ("X7R", "50 V"),
    "220n 25V": ("X7R", "25 V"), "22n 100V": ("X7R", "100 V"), "100n 100V": ("X7R", "100 V"),
    "10u 25V X7R": ("X7R", "25 V"), "100n 25V X7R": ("X7R", "25 V"), "3n3 25V": ("X7R", "25 V"),
    "22u 10V X7R": ("X7R", "10 V"),
}

# Parts on the test board that the Stage 3 register does not cover (or covers only as a placeholder).
EXTRA = {
    "Eaton CP6125L20A": dict(
        mpn="CP6125L20A", maker="Eaton", desc="Fuse 20 A 72 V DC, 500 A DC interrupting, 6125 SMD", tmin="-55",
        tmax="125", basis="Eaton CP6125L engineering specification Rev C (confidential, not committed): -55 to +125 C "
        "with correction factor; public datasheet O32", sheet="[CONFIRM O32]", alt="CP6125L15A for bench only "
        "(50 A breaking, not for the product)", status="[CONFIRM] O32"),
    "Vishay MAL215058102E3 (150 RMI 1000 uF 63 V 16 x 31)": dict(
        mpn="MAL215058102E3", maker="Vishay BCcomponents", desc="Al electrolytic 1000 uF 63 V 16 x 31 mm, hold-up bank",
        tmin="-55", tmax="105", basis="category temperature, doc 28323 page 1; Table 2 page 4",
        sheet="hardware/datasheets/vishay/150RMI.pdf", alt="MAL215068102E3 (same part, bulk form CB)", status="ok"),
    "KEMET A780MS107M1JLAV030": dict(
        mpn="A780MS107M1JLAV030", maker="KEMET", desc="Polymer hybrid 100 uF 63 V, D10 x L12.7 mm SMD, input bulk (D17)",
        tmin="-55", tmax="125", basis="LCSC C3275652 product page (2026-12-14); KEMET datasheet not reachable here (O33)",
        sheet="[CONFIRM O33]", alt="A780MS107M1JLAS030 (same value; suffix meaning [CONFIRM] O33)",
        status="[CONFIRM] O33 datasheet and land pattern"),
    "Panasonic EEH-ZA1E101XP": dict(
        mpn="EEH-ZA1E101XP", maker="Panasonic", desc="Polymer hybrid 100 uF 25 V, D6.3 x L7.7 mm SMD, 30 mOhm, 12V_SOM bulk (D17)",
        tmin="-55", tmax="105", basis="LCSC C264047 product page (2026-12-14); Panasonic datasheet not reachable here (O36)",
        sheet="[CONFIRM O36]", alt="KEMET A780 25 V 100 uF [CONFIRM order code]", status="[CONFIRM] O36 datasheet and land pattern"),
}

RESISTOR_FP = {"R_0603_1608Metric": "0603", "R_1206_3216Metric": "1206"}
CAP_FP = {"C_0603_1608Metric": "0603", "C_0805_2012Metric": "0805", "C_1210_3225Metric": "1210"}


def crcw_value(v):
    """KiCad value ('4.7k', '20', '1M', '10.0k') to the 4-character CRCW resistance code ('4K70', '20R0', '1M00')."""
    m = re.fullmatch(r"([0-9.]+)([kM]?)", v)
    assert m, v
    num, mult = float(m.group(1)), {"": "R", "k": "K", "M": "M"}[m.group(2)]
    whole = f"{num:g}"
    if "." in whole:
        a, b = whole.split(".")
    else:
        a, b = whole, ""
    code = a + mult + b
    code = (code + "000")[:4] if len(a) < 3 else code[:4]
    assert len(code) == 4, (v, code)
    return code


def read_netlist():
    t = NET.read_text()
    groups = OrderedDict()
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)(.*?)\(libsource', t, re.S):
        ref, val, fp, rest = m.groups()
        if ref.startswith(("TP", "H")) or "MountingHole" in fp:
            continue
        mpn = re.search(r'\(field \(name "MPN"\) "([^"]*)"', rest)
        key = (val, fp.split(":")[1], mpn.group(1) if mpn else "")
        groups.setdefault(key, []).append(ref)
    return groups


def refsort(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return m.group(1), int(m.group(2))


def load_prices():
    out = {}
    for r in csv.DictReader(open(PRICES)):
        out[r["mpn"]] = (r["lcsc"], [tuple(map(float, b.split(":"))) for b in r["usd_breaks"].split(";")])
    return out


def unit_rs(breaks, qty):
    """Rs per piece at the highest LCSC break not above qty (the lowest break if qty is below it)."""
    usable = [p for q, p in breaks if q <= qty] or [breaks[0][1]]
    return round(usable[-1] * RS_PER_USD, 2)


def main():
    prices = load_prices()
    reg = {}
    for r in csv.DictReader(open(REG)):
        reg[r["mpn"]] = r
    rows, fails = [], []
    for (val, fp, mpnf), refs in sorted(read_netlist().items(), key=lambda kv: refsort(min(kv[1], key=refsort))):
        refs = sorted(refs, key=refsort)
        row = dict(refs=" ".join(refs), qty=len(refs), value=val, footprint=fp)
        bare = re.sub(r"^(TI|ST|Coilcraft|Vishay|Infineon) ", "", mpnf)
        if mpnf in EXTRA:
            e = EXTRA[mpnf]
            row.update(mpn=e["mpn"], manufacturer=e["maker"], description=e["desc"], temp_min_C=e["tmin"],
                       temp_max_C=e["tmax"], temp_basis=e["basis"], datasheet=e["sheet"], alternate=e["alt"],
                       status=e["status"])
        elif bare in reg:
            r = reg[bare]
            row.update(mpn=bare, manufacturer=r["manufacturer"], description=r["function"], temp_min_C=r["temp_min_C"],
                       temp_max_C=r["temp_max_C"], temp_basis=r["temp_basis"], datasheet=r["datasheet"],
                       alternate=r["alternate"], status="ok" if "[CONFIRM]" not in r["alternate"] else "ok; alternate [CONFIRM]")
        elif refs[0].startswith("R") and fp in RESISTOR_FP:
            size = RESISTOR_FP[fp]
            row.update(mpn=f"CRCW{size}{crcw_value(val)}FKEA", manufacturer="Vishay Dale",
                       description=f"Thick-film chip resistor {val} 1 % 100 ppm/K {size}", temp_min_C="-55",
                       temp_max_C="155", temp_basis="operating temperature range, D/CRCW e3 doc 20035 page 1",
                       datasheet=CRCW, alternate=f"Yageo AC{size} 1 % automotive [CONFIRM order code]", status="ok")
        elif refs[0].startswith("C") and fp in CAP_FP and val in CAP_SPEC:
            diel, volt = CAP_SPEC[val]
            size = CAP_FP[fp]
            capv = val.split()[0]
            row.update(mpn=f"[CONFIRM order code] MLCC {capv}F {volt} {diel} {size} AEC-Q200", manufacturer="Murata GCM or TDK CGA",
                       description=f"MLCC {capv}F {volt} {diel} {size}", temp_min_C="-55", temp_max_C="125",
                       temp_basis=f"{diel} temperature characteristic code: -55 to +125 C", datasheet="",
                       alternate="any AEC-Q200 part of the same value, voltage, dielectric and size", status="[CONFIRM] O22")
        else:
            row.update(mpn=mpnf or "[CONFIRM]", manufacturer="", description="", temp_min_C="", temp_max_C="",
                       temp_basis="not in register", datasheet="", alternate="", status="[CONFIRM]")
        pk = row["mpn"].replace("EEHZA", "EEH-ZA")
        if pk in prices:
            lc, br = prices[pk]
            row.update(price_100_Rs=unit_rs(br, row["qty"] * 100), price_1k_Rs=unit_rs(br, row["qty"] * 1000),
                       price_source=f"LCSC {lc}, captured 2026-12-14, Rs {RS_PER_USD}/USD [CONFIRM rate]")
        else:
            row.update(price_100_Rs="[CONFIRM]", price_1k_Rs="[CONFIRM]", price_source="JLC/LCSC quote at order (O37)")
        try:
            cold_ok = float(row["temp_min_C"]) <= -40
        except ValueError:
            cold_ok = False
        row["temp_gate"] = "pass" if cold_ok else "FAIL: no -40 C rating on record"
        if not cold_ok:
            fails.append(row["refs"])
        rows.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cols = ["line", "refs", "qty", "value", "footprint", "mpn", "manufacturer", "description", "temp_min_C", "temp_max_C",
            "temp_basis", "temp_gate", "datasheet", "alternate", "price_100_Rs", "price_1k_Rs", "price_source", "status"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            w.writerow(dict(r, line=i))
    parts = sum(r["qty"] for r in rows)
    conf = [r["refs"] for r in rows if r["status"].startswith("[CONFIRM]")]
    print(f"info     tbbom     {len(rows)} lines, {parts} parts, written to {OUT.relative_to(ROOT)}")
    print(f"{'passed' if not fails else 'failed':<8} tbbom     temperature gate: {len(rows) - len(fails)} of {len(rows)} lines rated to -40 C or below"
          + (f"; no rating on record: {', '.join(fails)}" if fails else ""))
    print(f"warning  tbbom     {len(conf)} lines carry [CONFIRM] (order code, datasheet or part choice): {'; '.join(conf)}")
    priced = [r for r in rows if r["price_100_Rs"] != "[CONFIRM]"]
    for col in ("price_100_Rs", "price_1k_Rs"):
        tot = sum(r[col] * r["qty"] for r in priced)
        print(f"info     tbbom     priced lines, {col.split('_')[1]} boards: Rs {tot:,.0f} per board ({len(priced)} of {len(rows)} lines, "
              f"{sum(r['qty'] for r in priced)} of {parts} parts)")
    print(f"warning  tbbom     {len(rows) - len(priced)} lines unpriced ([CONFIRM], O37): passives, fuses, inductors, sense resistors, TVS, bank, BSC070N10LS5")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
