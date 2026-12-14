#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Generate the Vayu Axis power-only test board schematic (KiCad 9), TB-1.

The circuit is the Stage 2 power front end (tools/kicad/power_circuit.py, unchanged), with:
- symbols and footprints from the Stage 3 library (hardware/kicad/lib), so the test board also proves them;
- M4 ring-lug pads for the two inputs and the 12V_SOM output (no connector drawing needed);
- TPS62132 3V3_SYS buck for the pull-ups (SLVSAG7F Figure 9-1, Table 9-1);
- a loop-injection resistor at the top of each feedback divider, with test points either side;
- test pads on every node the bring-up plan measures (docs/02b-power-test-board.md).

Writes hardware/kicad/vayu-axis-power-tb/ and docs/evidence/power-tb/tb-netlist.txt, then checks:
every footprint resolves to a file, and every symbol pin has a pad of the same number and the reverse
(pads without a pin only where listed in NOPIN). Run inside the kicad/kicad:9.0.9 container.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schlib import Sheet, parse, unq, collect_pins, lib_symbol, KICAD_FP_DIR  # noqa: E402
from power_circuit import build, GLOBALS, R0603, C0603, C1210, C0805          # noqa: E402
import fpgen                                                                    # noqa: E402
import schlib                                                                   # noqa: E402
import uuid                                                                     # noqa: E402

# Deterministic UUIDs, so the board (tools/kicad/gen_power_tb_pcb.py) keeps its symbol links when the sheet is regenerated
_n = [0]


def _uid():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"qyneticlabs.com/vayu-axis/power-tb/{_n[0]}"))


schlib.uid = _uid

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "hardware" / "kicad" / "vayu-axis-power-tb"
LIB = ROOT / "hardware" / "kicad" / "lib"
EVD = ROOT / "docs" / "evidence" / "power-tb"
DATE = "2026-12-14"

# ------------------------------------------------------------ Stage 3 symbols, loaded from the shared library file
_tree = parse((LIB / "vayu-axis.kicad_sym").read_text())[0]
_SYMS = {unq(n[1]): n for n in _tree if isinstance(n, list) and n[0] == "symbol"}


def vsym(name):
    return ("VayuAxis:" + name, _SYMS[name])


SYM = {"LM74800": vsym("LM74800-Q1"), "LM5177": vsym("LM5177"), "LM5156": vsym("LM5156"),
       "TPS48110": vsym("TPS48110-Q1"), "TPS3700": vsym("TPS3700"), "NMOS": vsym("NMOS_SON8")}

# ------------------------------------------------------------ footprints (Stage 3 library unless noted)
V = "VayuAxis:"
FP = {"LM74800": V + "TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm",
      "LM5177": V + "TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm",
      "LM5156": V + "TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm",
      "TPS48110": V + "TI_DGX0019A_VSSOP-19_P0.5mm",
      "TPS3700": V + "TI_DDC0006A_SOT-23-6_THIN",
      "CSD19532Q5B": V + "TI_Q5B_SON-8_5x6mm_P1.27mm",
      "BSC070N10LS5": V + "Infineon_PG-TDSON-8_SuperSO8_P1.27mm",
      "XAL1010": V + "Coilcraft_XAL1010", "MSD1278": V + "Coilcraft_MSD1278",
      "TVS": V + "ST_SMC_DO-214AB", "SMA": V + "ST_SMA_DO-214AC", "SMB": V + "ST_SMB_DO-214AA",
      "R50": V + "Vishay_WSL2512_Kelvin", "R75": V + "Vishay_WSL2010",
      # Vishay 150 RMI 16 x 31: lead 0.8 mm, F 7.5 mm (doc 28323 dimensions table); KiCad stock D16 P7.50 drill 1.2 mm
      "CBANK": "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm",
      # KEMET A780MS107M1JLAV030: D10 x L12.7 mm SMD can (LCSC C3275652 listing, D17); KiCad stock 10 x 12.6 land
      # until the KEMET land pattern is read from the datasheet (O33)
      "CHYB": "Capacitor_SMD:CP_Elec_10x12.6",
      # Panasonic EEH-ZA1E101XP: D6.3 x L7.7 mm SMD can (LCSC C264047 listing, D17); KiCad stock land [CONFIRM O36]
      "COUT": "Capacitor_SMD:CP_Elec_6.3x7.7",
      "FUSE": "VayuAxisTB:Eaton_CP6125L"}
MPN = {"R50": "Vishay WSL25124L000FEA", "R75": "Vishay WSL2010R0500FEA",
       "CBANK": "Vishay MAL215058102E3 (150 RMI 1000 uF 63 V 16 x 31)",
       "CHYB": "KEMET A780MS107M1JLAV030",
       "COUT": "Panasonic EEH-ZA1E101XP",
       "FUSE": "Eaton CP6125L20A", "FUSE_V": "20 A 72 V DC"}
EXTRA = {"FUSE": {"Rating": "20 A, 72 V DC, 500 A DC interrupting (Eaton CP6125L spec Rev C) [CONFIRM public datasheet]"},
         "L1": {}, "L2": {}}

# pads that exist on a footprint with no symbol pin, by design
NOPIN = {"LM74800-Q1": {"13"}}   # RTN thermal pad: leave floating (SNOSD95C Table 6-1); Stage 3 ep_nopin


# ------------------------------------------------------------ test-board-only footprint: Eaton CP6125L fuse
def fuse_footprint():
    """Eaton CP6125L series land pattern, Engineering Product Specification Rev C, section 8.1 (page 10 of 13):
    pad A 4.0 mm (along the short side) x B 3.76 mm, gap C 2.6 mm -> 6.36 mm centre to centre.
    Body 6.2 x 2.6 mm (section 5, Mechanical Specification). [CONFIRM against the public Eaton datasheet, O32]"""
    pads = fpgen.two(6.36, 3.76, 4.0)
    return fpgen.footprint("Eaton_CP6125L", pads, (6.2, 2.6),
                           "Eaton CP6125L 20 A fuse. Land: CP6125L spec Rev C sec. 8.1, A 4.0 x B 3.76, C 2.6. "
                           "Needs 100 um copper for 20-40 A ratings.", "fuse Eaton CP6125", pin1_mark=False)


# ------------------------------------------------------------ sheet
s = Sheet("Vayu Axis power test board", GLOBALS | {"FB_TOP_BB", "FB_TOP_CH"})
TPFP = "TestPoint:TestPoint_Pad_D2.0mm"
LUG = "MountingHole:MountingHole_4.3mm_M4_Pad"


def lug(ref, x, y, net, what):
    s.add(ref, "Mechanical:MountingHole_Pad", x, y, {"1": net}, what, LUG, "", extra={"Note": "M4 ring-lug terminal, no part"}, in_bom=False)


def lug_inputs(s_, k, n, y0, vt):
    lug(f"J{2*n-1}", 10, y0, vt, f"VIN {k}+ 9-36 V")
    lug(f"J{2*n}", 10, y0 + 15, "GND", f"VIN {k}- (GND)")


build(s, SYM, lug_inputs, FP, MPN, fb_top_bb="FB_TOP_BB", fb_top_ch="FB_TOP_CH", extra=EXTRA)

# output terminals
lug("J5", 440, 245, "12V_SOM", "12V_SOM out (load)")
lug("J6", 440, 260, "GND", "GND out (load)")

# loop-injection resistors (Bode-analyser injection across them; TP either side)
s.add("R100", "Device:R", 163, 330, {"1": "12V_SOM", "2": "FB_TOP_BB"}, "20", R0603, "20 Ohm 1% 0603 [CONFIRM]")
s.add("R101", "Device:R", 135, 470, {"1": "BANK", "2": "FB_TOP_CH"}, "20", R0603, "20 Ohm 1% 0603 [CONFIRM]")

# 3V3_SYS buck: TPS62132 (the 3.3 V fixed version, SLVSAG7F sec. 5 page 3), SLVSAG7F Figure 9-1 and Table 9-1 (page 13); FB to AGND on the fixed version (Table 6-1, page 3)
s.add("U7", vsym("TPS62132"), 120, 535, {"11": "12V_SOM", "12": "12V_SOM", "10": "12V_SOM", "13": "12V_SOM",
                                        "7": "GND", "8": "GND", "9": "SS_3V3", "6": "GND", "15": "GND", "16": "GND", "17": "GND",
                                        "1": "SW_3V3", "2": "SW_3V3", "3": "SW_3V3", "14": "3V3_SYS", "5": "GND", "4": "PG_3V3"},
      "TPS62132", V + "TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm", "TI TPS62132RGTR")
s.add("C100", "Device:C", 70, 515, {"1": "12V_SOM", "2": "GND"}, "10u 25V X7R", C1210, "10 uF 25 V X7R 1210 [CONFIRM]")
s.add("C101", "Device:C", 82, 515, {"1": "12V_SOM", "2": "GND"}, "100n 25V", C0603, "100 nF 25 V X7R 0603 [CONFIRM]")
s.add("C102", "Device:C", 82, 555, {"1": "SS_3V3", "2": "GND"}, "3n3 25V", C0603, "3.3 nF 25 V X7R 0603 [CONFIRM]")
s.add("L3", "Device:L", 170, 520, {"1": "SW_3V3", "2": "3V3_SYS"}, "2u2 XFL4020-222ME", V + "Coilcraft_XFL4020", "Coilcraft XFL4020-222MEC")
s.add("C103", "Device:C", 190, 535, {"1": "3V3_SYS", "2": "GND"}, "22u 10V X7R", C0805, "22 uF 10 V X7R 0805 [CONFIRM]")
s.add("R102", "Device:R", 190, 505, {"1": "3V3_SYS", "2": "PG_3V3"}, "100k", R0603)
s.add("#FLG08", "power:PWR_FLAG", 210, 520, {"1": "3V3_SYS"})

# test pads
TPS = [("VIN_A_F", "after fuse A"), ("VIN_B_F", "after fuse B"), ("VIN_OR", ""), ("VIN_SNS", ""), ("HG_A", ""), ("DG_A", ""),
       ("12V_SOM", "injection side"), ("FB_TOP_BB", "injection, LM5177"), ("SW1", ""), ("SW2", ""), ("COMP_BB", ""),
       ("SS_BB", ""), ("PG_12V", ""), ("BANK", "injection side"), ("FB_TOP_CH", "injection, LM5156"), ("GATE_CH", ""),
       ("BANK_OK", ""), ("PF_SNS", ""), ("PWR_FAIL_L", ""), ("DUMP_EN", ""), ("G_DMP", ""), ("3V3_SYS", ""), ("PG_3V3", ""),
       ("GND", "probe ground"), ("GND", "probe ground"), ("GND", "probe ground"), ("GND", "probe ground")]
for i, (net, what) in enumerate(TPS):
    s.add(f"TP{i+1}", "Connector:TestPoint", 470 + 15 * (i % 6), 30 + 20 * (i // 6), {"1": net}, net + (f" ({what})" if what else ""), TPFP, in_bom=False)

for i in range(4):
    s.add(f"H{i+1}", "Mechanical:MountingHole", 470 + 15 * i, 150, {}, "M3", "MountingHole:MountingHole_3.2mm_M3", in_bom=False)

s.text("Vayu Axis power test board, TB-1. Generated by tools/kicad/gen_power_tb.py: edit the script, not this sheet.\n"
       "Circuit: Stage 2 power front end (tools/kicad/power_circuit.py), Stage 3 symbols and footprints. Spec: docs/02b-power-test-board.md.\n"
       "Fuse land needs 100 um copper (Eaton CP6125L spec 8.1). [CONFIRM] in MPN: see docs/06-open-items.md.", 230, 555)


# ------------------------------------------------------------ checks and output
def fp_file(fp):
    lib, name = fp.split(":")
    if lib == "VayuAxis":
        return LIB / "vayu-axis.pretty" / f"{name}.kicad_mod"
    if lib == "VayuAxisTB":
        return OUT / "vayu-axis-tb.pretty" / f"{name}.kicad_mod"
    return KICAD_FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod"


def pads_of(path):
    return {m for m in re.findall(r'\(pad "([^"]*)"', path.read_text()) if m}


def sym_pins(libid):
    if libid.startswith("VayuAxis:"):
        node = _SYMS[libid.split(":")[1]]
        return {p["num"] for p in collect_pins(node) if p["unit"] in (0, 1)}
    return {p["num"] for p in lib_symbol(libid)[1] if p["unit"] in (0, 1)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    EVD.mkdir(parents=True, exist_ok=True)
    (OUT / "vayu-axis-tb.pretty").mkdir(exist_ok=True)
    (OUT / "vayu-axis-tb.pretty" / "Eaton_CP6125L.kicad_mod").write_text(fuse_footprint())

    sys_syms = ["Device", "power", "Connector", "Mechanical"]
    tbl = "(sym_lib_table\n  (version 7)\n"
    tbl += "".join(f'  (lib (name "{n}") (type "KiCad") (uri "${{KICAD9_SYMBOL_DIR}}/{n}.kicad_sym") (options "") (descr ""))\n' for n in sys_syms)
    tbl += '  (lib (name "VayuAxis") (type "KiCad") (uri "${KIPRJMOD}/../lib/vayu-axis.kicad_sym") (options "") (descr "Vayu Axis Stage 3 symbols"))\n)\n'
    (OUT / "sym-lib-table").write_text(tbl)
    sys_fps = ["Resistor_SMD", "Capacitor_SMD", "Capacitor_THT", "MountingHole", "TestPoint"]
    ft = "(fp_lib_table\n  (version 7)\n"
    ft += "".join(f'  (lib (name "{n}") (type "KiCad") (uri "${{KICAD9_FOOTPRINT_DIR}}/{n}.pretty") (options "") (descr ""))\n' for n in sys_fps)
    ft += '  (lib (name "VayuAxis") (type "KiCad") (uri "${KIPRJMOD}/../lib/vayu-axis.pretty") (options "") (descr "Vayu Axis Stage 3 footprints"))\n'
    ft += '  (lib (name "VayuAxisTB") (type "KiCad") (uri "${KIPRJMOD}/vayu-axis-tb.pretty") (options "") (descr "Test-board-only footprints"))\n)\n'
    (OUT / "fp-lib-table").write_text(ft)

    sch = OUT / "vayu-axis-power-tb.kicad_sch"
    sch.write_text(s.render("TB-A0", DATE, ("Vayu Axis power test board", "Qynetic Labs Private Limited · qyneticlabs.com", "Confidential")))
    pro = {"meta": {"filename": "vayu-axis-power-tb.kicad_pro", "version": 1}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[s.uuid, "Root"]], "erc": {"rule_severities": {}}}
    (OUT / "vayu-axis-power-tb.kicad_pro").write_text(json.dumps(pro, indent=2))

    fails = 0
    parts = [p for p in s.parts if not p["ref"].startswith("#")]
    nofp = [p["ref"] for p in parts if not p["fp"]]
    missing = [(p["ref"], p["fp"]) for p in parts if p["fp"] and not fp_file(p["fp"]).exists()]
    if nofp or missing:
        fails += 1
        print(f"failed   tbgen     parts without a resolvable footprint: {nofp} {missing}")
    else:
        print(f"passed   tbgen     {len(parts)} parts, every footprint resolves to a file")
    mism = []
    for p in parts:
        if not p["fp"] or not fp_file(p["fp"]).exists():
            continue
        pins, pads = sym_pins(p["libid"]), pads_of(fp_file(p["fp"]))
        extra_pads = pads - pins - NOPIN.get(p["libid"].split(":")[1], set())
        if pins - pads or extra_pads:
            mism.append(f'{p["ref"]} pins without pad {sorted(pins - pads)} pads without pin {sorted(extra_pads)}')
    if mism:
        fails += 1
        print("failed   tbgen     pin/pad mismatch: " + "; ".join(mism))
    else:
        print("passed   tbgen     every symbol pin has a pad of the same number and the reverse (NOPIN: LM74800 pad 13)")

    nets = s.netlist()
    lines = [f"{n}: {' '.join(sorted(p))}" for n, p in sorted(nets.items())]
    (EVD / "tb-netlist.txt").write_text("\n".join(lines) + "\n")
    single = [n for n, p in nets.items() if len(p) < 2 and n not in GLOBALS]
    print(f"passed   tbgen     {len(s.parts)} symbols, {len(nets)} nets written to {sch.relative_to(ROOT)}")
    if single:
        fails += 1
        print(f"failed   tbgen     local nets with one pin: {', '.join(sorted(single))}")
    else:
        print("passed   tbgen     every local net has two or more pins")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
