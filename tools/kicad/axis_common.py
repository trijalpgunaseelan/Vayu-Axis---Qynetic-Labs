# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Shared helpers for the Vayu Axis main-board schematic (Stage 4).

Every sheet builder receives a Ctx: it places parts through ctx.s (a schlib.Sheet) and draws reference
designators from per-sheet ranges (sheet k uses k*100+1 .. k*100+99 for each prefix), so the twelve sheets
never collide. Footprints come from the Stage 3 library (VayuAxis:) or the KiCad 9 stock library; parts that
Stage 3 has not built yet carry an empty footprint and a Stage3 field naming what is missing.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schlib import parse, unq  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "hardware" / "kicad" / "lib"
V = "VayuAxis:"

_tree = parse((LIB / "vayu-axis.kicad_sym").read_text())[0]
_SYMS = {unq(n[1]): n for n in _tree if isinstance(n, list) and n[0] == "symbol"}


def vsym(name):
    return ("VayuAxis:" + name, _SYMS[name])


# passives (KiCad stock IPC-7351 chip footprints; values and voltage ratings in the Value field)
R0402, R0603, R1206 = "Resistor_SMD:R_0402_1005Metric", "Resistor_SMD:R_0603_1608Metric", "Resistor_SMD:R_1206_3216Metric"
C0402, C0603, C0805, C1206, C1210 = ("Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric",
                                     "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric",
                                     "Capacitor_SMD:C_1210_3225Metric")
FB0603 = "Inductor_SMD:L_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"

# MPN text for generic passives: resistors Vishay CRCW e3 (D18), MLCCs X7R or C0G (D18); value fixed in the Value field
MPN_R = "Vishay CRCW e3 1% (D18)"
MPN_C = "X7R/C0G MLCC, rated -55 to +125 C (D18) [CONFIRM part number in BOM]"

# Parts Stage 3 has not built: listed in docs/04-schematic.md sec. 5 and docs/06-open-items.md (O57)
STAGE3_TODO = {}


class Ctx:
    def __init__(self, sheet, k):
        self.s, self.k, self.n = sheet, k, {}

    def ref(self, p):
        self.n[p] = self.n.get(p, 0) + 1
        if self.n[p] > 99:
            raise ValueError(f"sheet {self.k}: more than 99 parts with prefix {p}")
        return f"{p}{self.k * 100 + self.n[p]}"

    # generic parts -------------------------------------------------------------
    def R(self, a, b, v, x, y, fp=R0402, dnp=False):
        r = self.ref("R")
        self.s.add(r, "Device:R", x, y, {"1": a, "2": b}, v, fp, MPN_R, dnp=dnp)
        return r

    def C(self, a, b, v, x, y, fp=C0402, dnp=False):
        r = self.ref("C")
        self.s.add(r, "Device:C", x, y, {"1": a, "2": b}, v, fp, MPN_C, dnp=dnp)
        return r

    def FB(self, a, b, v, x, y):
        r = self.ref("FB")
        self.s.add(r, "Device:FerriteBead_Small", x, y, {"1": a, "2": b}, v, FB0603,
                   "Murata BLM18 series, -55 to +125 C [CONFIRM part number]")
        return r

    def LED(self, k, a, v, x, y):
        r = self.ref("D")
        self.s.add(r, "Device:LED", x, y, {"1": k, "2": a}, v, LED0603, "0603 LED, -40 to +100 C or wider [CONFIRM part number]")
        return r

    def TP(self, net, x, y, what=""):
        r = self.ref("TP")
        self.s.add(r, "Connector:TestPoint", x, y, {"1": net}, what or net, TP, in_bom=False)
        return r

    def todo(self, ref, mpn, need):
        STAGE3_TODO[ref] = (mpn, need)

    def decouple(self, net, vals, x, y, gnd="GND", fp=None, dx=8):
        for i, v in enumerate(vals):
            f = fp or (C0805 if v.startswith(("10u", "22u", "4u7")) else C0402)
            self.C(net, gnd, v, x + i * dx, y, f)
