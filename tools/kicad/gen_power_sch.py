#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Generate the Vayu Axis Stage 2 power front-end schematic (KiCad 9).

Writes hardware/kicad/vayu-axis-power/vayu-axis-power.kicad_sch and .kicad_pro, plus
docs/evidence/stage2/power-netlist.txt. Values and their derivation: docs/02-power-front-end.md
and tools/stage2_stress.py. Run inside the kicad/kicad:9.0.9 container (needs /usr/share/kicad).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schlib import Sheet, dump, KICAD_FP_DIR       # noqa: E402
from parts_power import (LM74800, LM5177, LM5156, TPS48110, TPS3700, NMOS_SON8)  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "hardware" / "kicad" / "vayu-axis-power"
EVD = ROOT / "docs" / "evidence" / "stage2"

R0603, R1206, R2512 = "Resistor_SMD:R_0603_1608Metric", "Resistor_SMD:R_1206_3216Metric", "Resistor_SMD:R_2512_6332Metric"
C0603, C0805, C1210 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1210_3225Metric"
CHYB = "Capacitor_SMD:CP_Elec_10x10.5"
CBANK = "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm"

GLOBALS = {"12V_SOM", "3V3_SYS", "PWR_FAIL_L", "BANK_OK", "PG_12V", "VIN_OR"}
s = Sheet("Vayu Axis power front end", GLOBALS)

R = lambda ref, x, y, a, b, v, fp=R0603, mpn="": s.add(ref, "Device:R", x, y, {"1": a, "2": b}, v, fp, mpn)     # noqa: E731
C = lambda ref, x, y, a, b, v, fp=C0603, mpn="": s.add(ref, "Device:C", x, y, {"1": a, "2": b}, v, fp, mpn)     # noqa: E731
CP = lambda ref, x, y, a, b, v, fp=CHYB, mpn="": s.add(ref, "Device:C_Polarized", x, y, {"1": a, "2": b}, v, fp, mpn)  # noqa: E731
Q = lambda ref, x, y, g, sn, d, mpn: s.add(ref, NMOS_SON8, x, y, {"4": g, "1": sn, "2": sn, "3": sn, "5": d, "6": d, "7": d, "8": d}, mpn, "", mpn)  # noqa: E731

# ------------------------------------------------------------ inputs A and B (identical)
for i, (k, x0) in enumerate((("A", 0), ("B", 0))):
    y0 = 30 + i * 90
    n = 1 + i
    vt, vf, mid, hg, dg, vs, cap, ov = (f"VIN_{k}_T", f"VIN_{k}_F", f"MID_{k}", f"HG_{k}", f"DG_{k}", f"VS_{k}", f"CAP_{k}", f"OV_{k}")
    s.add(f"J{n}", "Connector_Generic:Conn_01x02", 20, y0, {"1": vt, "2": "GND"}, f"VIN {k} 9-36 V", "",
          "Phoenix Contact MSTBA 2,5/2-G-5,08 class [CONFIRM]", extra={"Package": "pluggable 2-pole 5.08 mm header (Stage 3)"})
    s.add(f"F{n}", "Device:Fuse", 45, y0, {"1": vt, "2": vf}, "20 A 125 V DC", "",
          "Littelfuse 0456020.ER [CONFIRM]", extra={"Package": "Littelfuse NANO2 456 (Stage 3)"})
    C(f"C{n}", 60, y0 + 15, vf, "GND", "100n 100V X7R", C0805, "100 nF 100 V X7R 0805 [CONFIRM]")
    s.add(f"D{n}", "Device:D_TVS", 75, y0 + 15, {"1": vf, "2": "GND"}, "SMC50J48CA", "Diode_SMD:D_SMC", "ST SMC50J48CA")
    Q(f"Q{2*n-1}", 95, y0, hg, mid, vf, "CSD19532Q5B")         # HGATE FET: drain to input, blocks positive surge
    Q(f"Q{2*n}", 130, y0, dg, mid, "VIN_OR", "CSD19532Q5B")    # DGATE FET: ideal diode, blocks reverse input
    s.add(f"U{n}", LM74800, 112, y0 + 40, {"10": vs, "11": cap, "6": vs, "3": vs, "4": vs, "5": ov, "7": "GND",
                                           "1": dg, "2": mid, "12": "VIN_OR", "8": hg, "9": mid}, "LM74800-Q1", "", "TI LM74800QDRRRQ1")
    R(f"R{10*n+1}", 150, y0 + 30, vf, vs, "1k")                 # VS feed, RC with C below (surge filter)
    C(f"C{10*n+1}", 160, y0 + 45, vs, "GND", "1u 100V", C0805)
    C(f"C{10*n+2}", 170, y0 + 45, cap, vs, "100n 25V")
    R(f"R{10*n+2}", 180, y0 + 30, vf, ov, "1M")                  # OV ladder from the raw input: OV pin sees < 3 V at the clamp
    R(f"R{10*n+3}", 190, y0 + 45, ov, "GND", "32.4k")
    s.add(f"D{4+n}", "Device:D_Schottky", 205, y0 + 15, {"1": "VIN_SNS", "2": vf}, "STPS1H100A", "Diode_SMD:D_SMA", "ST STPS1H100A")

# ------------------------------------------------------------ VIN_OR bulk
for j in range(3):
    CP(f"C{30+j}", 230 + 12 * j, 40, "VIN_OR", "GND", "100u 63V hybrid", CHYB, "63 V 100 uF polymer hybrid [CONFIRM]")
for j in range(4):
    C(f"C{33+j}", 230 + 12 * j, 65, "VIN_OR", "GND", "2u2 100V X7R", C1210, "2.2 uF 100 V X7R 1210 [CONFIRM]")
s.add("#FLG01", "power:PWR_FLAG", 290, 40, {"1": "VIN_OR"})
s.add("#FLG02", "power:PWR_FLAG", 290, 55, {"1": "GND"})

# ------------------------------------------------------------ LM5177 4-switch buck-boost to 12V_SOM
X, Y = 120, 250
s.add("U3", LM5177, X, Y, {
    "3": "VIN_F", "1": "12V_SOM", "4": "UVLO_BB", "12": "VCC_BB", "11": "VCC_BB", "10": "VCC_BB", "13": "CFG_BB",
    "15": "RT_BB", "14": "SLOPE_BB", "16": "SS_BB", "18": "COMP_BB", "19": "FB_BB", "20": "12V_SOM", "23": "GND",
    "22": "GND", "6": "VCC_BB", "7": "PG_12V", "31": "VCC_BB", "17": "GND", "30": "GND", "39": "GND",
    "35": "HB1", "34": "HO1", "36": "SW1", "32": "LO1", "37": "CSA_F", "38": "CSB_F", "26": "HB2", "27": "HO2",
    "25": "SW2", "29": "LO2", "8": "NC", "9": "NC", "2": "NC", "5": "NC", "21": "NC", "24": "NC", "28": "NC", "33": "NC"},
    "LM5177", "", "TI LM5177DCPR")
R("R40", 40, 215, "VIN_OR", "VIN_F", "10")
C("C40", 40, 235, "VIN_F", "GND", "1u 100V", C0805)
R("R41", 40, 255, "VIN_OR", "UVLO_BB", "348k")
R("R42", 40, 275, "UVLO_BB", "GND", "86.6k")
C("C41", 55, 300, "VCC_BB", "GND", "10u 10V X7R", C0805)
C("C42", 67, 300, "VCC_BB", "GND", "10u 10V X7R", C0805)
R("R43", 79, 300, "CFG_BB", "GND", "16.2k")        # CFG #12: DRSS on, hiccup on, PSM 15 %, current limiter off (Table 7-1)
R("R44", 91, 300, "RT_BB", "GND", "100k")          # 300 kHz, Equation 2
R("R45", 103, 300, "SLOPE_BB", "GND", "124k")      # Equation 11
C("C43", 115, 300, "SS_BB", "GND", "18n")          # start value: Table 8-3
R("R46", 127, 300, "COMP_BB", "COMP_RC", "1.91k")  # start value: Table 8-3, tuned on the bench
C("C44", 139, 300, "COMP_RC", "GND", "47n")
C("C45", 151, 300, "COMP_BB", "GND", "1n8")
R("R47", 163, 300, "12V_SOM", "FB_BB", "71.5k")    # Table 8-2: 12.02 V
R("R48", 175, 300, "FB_BB", "GND", "6.49k")
R("R49", 187, 300, "VCC_BB", "PG_12V", "100k")
C("C46", 200, 215, "HB1", "SW1", "100n 25V")
C("C47", 200, 235, "HB2", "SW2", "100n 25V")
Q("Q10", 230, 210, "HO1", "SW1", "VIN_OR", "BSC070N10LS5")     # buck high side
Q("Q11", 230, 245, "LO1", "GND", "SW1", "BSC070N10LS5")        # buck low side
s.add("R50", "Device:R_Shunt", 260, 225, {"1": "SW1", "2": "CSA", "3": "CSB", "4": "LX1"}, "4m 2512 Kelvin", R2512, "4 mOhm 2 W Kelvin 2512 [CONFIRM]")
R("R51", 275, 205, "CSA", "CSA_F", "10")
R("R52", 275, 220, "CSB", "CSB_F", "10")
C("C48", 290, 212, "CSA_F", "CSB_F", "180p C0G")
s.add("L1", "Device:L", 300, 240, {"1": "LX1", "2": "SW2"}, "10u XAL1010-103ME", "", "Coilcraft XAL1010-103MED",
      extra={"Package": "Coilcraft XAL1010 (Stage 3)"})
Q("Q12", 330, 210, "HO2", "SW2", "12V_SOM", "BSC070N10LS5")    # boost high side
Q("Q13", 330, 245, "LO2", "GND", "SW2", "BSC070N10LS5")        # boost low side
for j in range(4):
    C(f"C{50+j}", 360 + 12 * j, 215, "12V_SOM", "GND", "22u 25V X7R", C1210, "22 uF 25 V X7R 1210 [CONFIRM]")
for j in range(2):
    CP(f"C{54+j}", 360 + 12 * j, 245, "12V_SOM", "GND", "100u 25V polymer", CHYB, "25 V 100 uF polymer [CONFIRM]")
s.add("#FLG03", "power:PWR_FLAG", 420, 215, {"1": "12V_SOM"})

# ------------------------------------------------------------ power-fail monitor
s.add("U4", TPS3700, 330, 60, {"5": "12V_SOM", "3": "PF_SNS", "4": "PF_SNS", "2": "GND", "1": "PWR_FAIL_L", "6": "DUMP_EN"},
      "TPS3700", "", "TI TPS3700DDCR")
R("R60", 300, 40, "VIN_SNS", "PF_SNS", "200k")
R("R61", 300, 75, "PF_SNS", "GND", "10.0k")
C("C60", 312, 75, "PF_SNS", "GND", "1n")
C("C61", 345, 85, "12V_SOM", "GND", "100n 25V")
R("R62", 365, 40, "3V3_SYS", "PWR_FAIL_L", "10k")
R("R63", 377, 40, "3V3_SYS", "DUMP_EN", "10k")

# ------------------------------------------------------------ hold-up bank charger (SEPIC 12 V -> 46.3 V)
X2, Y2 = 120, 400
s.add("U6", LM5156, X2, Y2, {"1": "12V_SOM", "12": "PG_12V", "7": "GND", "8": "FB_CH", "9": "SS_CH", "10": "RT_CH",
                             "6": "COMP_CH", "4": "GND", "13": "GND", "2": "VCC_CH", "3": "GATE_CH", "5": "CS_CH_F", "11": "BANK_OK"},
      "LM5156", "", "TI LM5156DSSR")
C("C70", 60, 380, "12V_SOM", "GND", "1u 25V")
C("C71", 60, 400, "VCC_CH", "GND", "2u2 10V")
C("C72", 60, 420, "SS_CH", "GND", "220n")          # start value: LM5156 example BOM
R("R70", 75, 440, "RT_CH", "GND", "220k")          # 100 kHz (7.5 fsw1 test point)
R("R71", 90, 440, "COMP_CH", "COMP_CH_RC", "11.3k")
C("C73", 105, 440, "COMP_CH_RC", "GND", "22n")
C("C74", 120, 440, "COMP_CH", "GND", "220p C0G")
R("R72", 135, 440, "BANK", "FB_CH", "453k")        # VREF 1.0 V -> 46.3 V
R("R73", 150, 440, "FB_CH", "GND", "10.0k")
R("R74", 165, 440, "3V3_SYS", "BANK_OK", "100k")
s.add("L2", "Device:L_Coupled", 200, 380, {"1": "12V_SOM", "3": "SW_CH", "2": "GND", "4": "X_CH"}, "47u MSD1278-473ML",
      "", "Coilcraft MSD1278-473MLD", extra={"Package": "Coilcraft MSD1278 (Stage 3)"})
Q("Q20", 215, 415, "GATE_CH", "CS_CH", "SW_CH", "BSC070N10LS5")
R("R75", 240, 440, "CS_CH", "GND", "50m", R1206, "50 mOhm 0.5 W 1206 [CONFIRM]")
R("R76", 255, 425, "CS_CH", "CS_CH_F", "100")
C("C75", 255, 445, "CS_CH_F", "GND", "100p C0G")
C("C76", 240, 380, "SW_CH", "X_CH", "10u 50V X7R", C1210, "10 uF 50 V X7R 1210 [CONFIRM]")
s.add("D7", "Device:D_Schottky", 270, 380, {"1": "BANK", "2": "X_CH"}, "STPS3H100U", "Diode_SMD:D_SMB", "ST STPS3H100U")
for j in range(5):
    CP(f"C{80+j}", 295 + 15 * j, 400, "BANK", "GND", "1000u 63V", CBANK, "63 V 1000 uF electrolytic -40 C [CONFIRM]")
R("R80", 375, 400, "BANK", "GND", "100k", R1206)    # bleeder, 21 mW at 46 V
s.add("#FLG04", "power:PWR_FLAG", 390, 380, {"1": "BANK"})

# ------------------------------------------------------------ dump switch bank -> VIN_OR
s.add("U5", TPS48110, 330, 480, {"20": "BANK", "1": "EN_DMP", "2": "GND", "3": "DUMP_EN", "18": "BANK", "17": "BANK",
                                 "19": "BANK", "8": "GND", "9": "GND", "10": "GND", "6": "GND", "12": "BST_DMP",
                                 "15": "PU_DMP", "14": "G_DMP", "13": "SRC_DMP", "7": "GND", "4": "NC", "5": "NC", "11": "NC"},
      "TPS48110-Q1", "", "TI TPS48110AQDGXRQ1")
R("R90", 280, 470, "BANK", "EN_DMP", "1M")         # EN above 1 V when BANK > ~11 V
R("R91", 280, 490, "EN_DMP", "GND", "100k")
C("C90", 300, 520, "BST_DMP", "SRC_DMP", "220n 25V")  # > Qg(tot) of Q30 + Q31
R("R92", 370, 470, "PU_DMP", "G_DMP", "4.7k")      # turn-on slew with C91
R("R93", 370, 500, "G_DMP", "G_DV", "1k")
C("C91", 385, 515, "G_DV", "GND", "22n 100V", C0805)
Q("Q30", 410, 470, "G_DMP", "SRC_DMP", "BANK", "CSD19532Q5B")
Q("Q31", 440, 470, "G_DMP", "SRC_DMP", "VIN_OR", "CSD19532Q5B")
C("C92", 345, 520, "BANK", "GND", "100n 100V", C0805)
s.add("#FLG05", "power:PWR_FLAG", 290, 60, {"1": "VS_A"})
s.add("#FLG06", "power:PWR_FLAG", 290, 150, {"1": "VS_B"})
s.add("#FLG07", "power:PWR_FLAG", 25, 215, {"1": "VIN_F"})

s.text("Vayu Axis Rev A0 power front end, Stage 2. Generated by tools/kicad/gen_power_sch.py: edit the script, not this sheet.\n"
       "Values and stress: docs/02-power-front-end.md, tools/stage2_stress.py. Footprints for custom parts: Stage 3.\n"
       "[CONFIRM] in MPN: datasheet not yet in hardware/datasheets/ (docs/06-open-items.md).", 20, 560)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    EVD.mkdir(parents=True, exist_ok=True)
    # footprints: keep only those present in the KiCad 9 library; others move to a Package field for Stage 3
    missing = []
    for p in s.parts:
        fp = p["fp"]
        if fp and not (":" in fp and (KICAD_FP_DIR / (fp.split(":")[0] + ".pretty") / (fp.split(":")[1] + ".kicad_mod")).exists()):
            missing.append((p["ref"], fp))
    if missing:
        print("warning  schgen    footprints not in the KiCad 9 library (Stage 3 builds them): " +
              ", ".join(f"{r} {f}" for r, f in missing))
    custom = {k: v for k, v in s.lib.items() if k.startswith("VayuAxis:")}
    lib = "(kicad_symbol_lib (version 20241209) (generator \"vayu_axis_gen\")\n"
    for k, node in custom.items():
        n = [x for x in node]
        n[1] = '"' + k.split(":")[1] + '"'
        lib += "  " + dump(n, 1) + "\n"
    (OUT / "vayu-axis.kicad_sym").write_text(lib + ")\n")
    libs = ["Device", "power", "Connector_Generic"]
    tbl = "(sym_lib_table\n  (version 7)\n"
    tbl += "".join(f'  (lib (name "{l}") (type "KiCad") (uri "${{KICAD9_SYMBOL_DIR}}/{l}.kicad_sym") (options "") (descr ""))\n' for l in libs)
    tbl += '  (lib (name "VayuAxis") (type "KiCad") (uri "${KIPRJMOD}/vayu-axis.kicad_sym") (options "") (descr "Vayu Axis custom symbols"))\n)\n'
    (OUT / "sym-lib-table").write_text(tbl)
    sch = OUT / "vayu-axis-power.kicad_sch"
    sch.write_text(s.render("A0", "2026-12-13", ("Vayu Axis power front end", "Qynetic Labs Private Limited · qyneticlabs.com", "Confidential")))
    pro = {"meta": {"filename": "vayu-axis-power.kicad_pro", "version": 1}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[s.uuid, "Root"]], "erc": {"rule_severities": {}}}
    (OUT / "vayu-axis-power.kicad_pro").write_text(json.dumps(pro, indent=2))
    nets = s.netlist()
    lines = [f"{n}: {' '.join(sorted(p))}" for n, p in sorted(nets.items())]
    single = [n for n, p in nets.items() if len(p) < 2 and n not in GLOBALS]
    (EVD / "power-netlist.txt").write_text("\n".join(lines) + "\n")
    print(f"passed   schgen    {len(s.parts)} symbols, {len(nets)} nets written to {sch.relative_to(ROOT)}")
    if single:
        print(f"failed   schgen    local nets with one pin: {', '.join(sorted(single))}")
        sys.exit(1)
    print("passed   schgen    every local net has two or more pins")


if __name__ == "__main__":
    main()
