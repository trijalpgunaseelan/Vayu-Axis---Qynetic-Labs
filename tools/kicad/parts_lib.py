# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Axis Stage 3 parts library: one entry per part number.

For each part:
  pins    symbol pins (number, name, electrical type), transcribed from the datasheet pin table named in `pin_src`
  fp      footprint builder output (fpgen pads), from the land pattern named in `land_src`
  temp    (min degC, max degC, basis, quoted text that must appear in the datasheet)
  ep_nopin  pad numbers that exist on the footprint but deliberately have no symbol pin (datasheet says leave floating)
Pins of one function repeated on several numbers (SW, OUT): the first is typed power_out, the rest passive,
so that tying them together does not read in ERC as several drivers on one net (found by the TB-1 ERC, 2026-12-14).
Datasheets are in hardware/datasheets/. Page numbers are found by tools/stage3_lib.py and printed in the report.
"""
from fpgen import dual, ep, two, rotate, Pad

I, O, B, P, PW, PO, OC, NCx, TS = "input", "output", "bidirectional", "passive", "power_in", "power_out", "open_collector", "no_connect", "tri_state"
DS = "hardware/datasheets/"


def quad(counts, pitch, span_x, span_y, pl, pw, start="left-top"):
    """Perimeter pads, counter-clockwise viewed from the top.
    counts = (left, bottom, right, top). start='left-top': pin 1 at the top of the left column.
    start='bottom-left': pin 1 at the left end of the bottom row (TI RVC style)."""
    nl, nb, nr, nt = counts
    sides = []
    sides.append([(-span_x / 2, (i - (nl - 1) / 2) * pitch, pl, pw) for i in range(nl)])            # left, top->bottom
    sides.append([((i - (nb - 1) / 2) * pitch, span_y / 2, pw, pl) for i in range(nb)])             # bottom, left->right
    sides.append([(span_x / 2, ((nr - 1) / 2 - i) * pitch, pl, pw) for i in range(nr)])             # right, bottom->top
    sides.append([(((nt - 1) / 2 - i) * pitch, -span_y / 2, pw, pl) for i in range(nt)])            # top, right->left
    order = sides if start == "left-top" else sides[1:] + sides[:1]
    pads, n = [], 1
    for side in order:
        for x, y, w, h in side:
            pads.append(Pad(n, x, y, w, h))
            n += 1
    return pads


PARTS = []


def part(**kw):
    kw.setdefault("ep_nopin", [])
    kw.setdefault("alt", "")
    kw.setdefault("status", "built")
    kw.setdefault("col", None)
    PARTS.append(kw)
    return kw


# =============================================================== Stage 2 power front end
part(mpn="LM74800QDRRRQ1", sym="LM74800-Q1", mfr="TI", func="Ideal-diode controller, back-to-back FETs (x2)", ref="U",
     ds=DS + "ti/LM7480-Q1.pdf", pin_src="SNOSD95 Table 6-1", from_stage2="LM74800",
     fp_name="TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm",
     pads=dual(12, 0.5, 2.78, 0.62, 0.25) + ep("13", 1.3, 2.5), body=(3.0, 3.0),
     land_src="DRR0012E EXAMPLE BOARD LAYOUT (LM7480-Q1 datasheet)", ep_nopin=["13"],
     temp=(-40, 125, "TA (op temp, orderable LM74800QDRRRQ1)", "LM74800QDRRRQ1"), alt="LM74810QDRRRQ1 (same package, [CONFIRM] pin-compatible)")

part(mpn="CSD19532Q5B", sym="NMOS_SON8", mfr="TI", func="100 V N-FET, OR-ing and dump switch (x6)", ref="Q",
     ds=DS + "ti/CSD19532Q5B.pdf", pin_src="SLPS414B pin diagram", from_stage2="NMOS_SON8",
     fp_name="TI_Q5B_SON-8_5x6mm_P1.27mm",
     pads=None, pads_fn="son8_q5b", body=None,
     land_src="CSD19532Q5B datasheet 7.2 Recommended PCB Pattern",
     temp=(-55, 150, "TJ", "–55 to 150"), alt="Infineon BSC070N10LS5 (same SON-8 pinout, lower IDM; not for the OR-ing path)")

part(mpn="SMC50J48CA", sym="Device:D_TVS", mfr="ST", func="Input surge TVS, bidirectional (x2)", ref="D",
     ds=DS + "st/SMC50J.pdf", pin_src="bidirectional, no polarity",
     fp_name="ST_SMC_DO-214AB", pads=two(6.65, 1.54, 3.14), body=None,
     land_src="SMC50J datasheet Figure 14 Footprint recommendation (1.54 / 5.11 / 1.54, 3.14)",
     temp=(-55, 175, "TJ", "Operating junction temperature range"), alt="SMC50J51CA")

part(mpn="LM5177DCPR", sym="LM5177", mfr="TI", func="Four-switch buck-boost controller to 12V_SOM", ref="U",
     ds=DS + "ti/LM5177.pdf", pin_src="SNVSBU4 Table 4-1", from_stage2="LM5177",
     fp_name="TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm",
     pads=dual(38, 0.5, 5.8, 1.5, 0.3) + ep("39", 2.9, 4.7), body=None,
     land_src="DCP0038A EXAMPLE BOARD LAYOUT (LM5177 datasheet), solder-mask-defined pad 2.9 x 4.7",
     temp=(-40, 125, "TA (op temp, orderable LM5177DCPR)", "LM5177DCPR"), alt="LM5177-Q1")

part(mpn="BSC070N10LS5", sym="NMOS_SON8", mfr="Infineon", func="100 V N-FET, buck-boost bridge and SEPIC switch (x5)", ref="Q",
     ds=DS + "infineon/BSC070N10LS5.pdf", pin_src="Rev 2.2 pin assignment (S 1-3, G 4, D 5-8)", from_stage2="NMOS_SON8",
     fp_name="Infineon_PG-TDSON-8_SuperSO8_P1.27mm", pads=None, pads_fn="tdson8", body=None,
     land_src="BSC070N10LS5 Rev 2.2 Figure 2 Outline Footprint (TDSON-8 boardpads)",
     temp=(-55, 150, "Tj, Tstg", "Operating and storage temperature"), alt="BSC070N10NS5")

part(mpn="XAL1010-103MED", sym="Device:L", mfr="Coilcraft", func="Buck-boost inductor 10 uH", ref="L",
     ds=DS + "coilcraft/XAL1010.pdf", pin_src="2-terminal", fp_name="Coilcraft_XAL1010",
     pads=two(6.65, 2.38, 9.0), body=(10.0, 11.3),
     land_src="XAL1010 Recommended Land Pattern (2.38 x 9.0, 6.65 c-c), body 10.0 x 11.3",
     temp=(-40, 125, "ambient", "Ambient temperature –40°C to +125°C"), alt="XAL1010-822MED [CONFIRM ratings]")

part(mpn="LM5156DSSR", sym="LM5156", mfr="TI", func="SEPIC hold-up bank charger", ref="U",
     ds=DS + "ti/LM5156.pdf", pin_src="SNVSBI6 Table 7-1", from_stage2="LM5156",
     fp_name="TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm",
     pads=dual(12, 0.5, 1.9, 0.5, 0.25) + ep("13", 1.0, 2.65), body=(2.0, 3.0),
     land_src="DSS0012B EXAMPLE BOARD LAYOUT (LM5156 datasheet)",
     temp=(-40, 125, "TA (op temp, orderable LM5156DSSR)", "LM5156DSSR"), alt="LM5156-Q1")

part(mpn="MSD1278-473MLD", sym="Device:L_Coupled", mfr="Coilcraft", func="SEPIC coupled inductor 47 uH", ref="L",
     ds=DS + "coilcraft/MSD1278.pdf", pin_src="MSD1278 schematic: L1 pins 1-3, L2 pins 2-4, dots 1 and 2",
     fp_name="Coilcraft_MSD1278", pads=None, pads_fn="msd1278", body=(12.3, 12.3),
     land_src="MSD1278 Recommended Land Pattern (2.0 x 4.0 pads, 5.5 overall, 4.5 row gap), rotated so pin 1 is top-left",
     temp=(-40, 85, "ambient", "Ambient temperature –40°C to +85°C"), alt="MSD1278-473MLB (packaging)")

part(mpn="STPS3H100U", sym="Device:D_Schottky", mfr="ST", func="SEPIC rectifier 100 V 3 A", ref="D",
     ds=DS + "st/STPS3H100.pdf", pin_src="pad 1 = cathode (band)", fp_name="ST_SMB_DO-214AA",
     pads=two(4.22, 1.62, 2.18), body=None,
     land_src="STPS3H100 Figure 12 SMB recommended footprint (1.62 / 2.60 / 1.62, 2.18)",
     temp=(-65, 175, "Tstg; Tj max 175 (ST gives no separate operating minimum)", "Storage temperature range"), alt="STPS3150U")

part(mpn="STPS1H100A", sym="Device:D_Schottky", mfr="ST", func="Power-fail sense diode-OR (x2)", ref="D",
     ds=DS + "st/STPS1H100.pdf", pin_src="pad 1 = cathode (band)", fp_name="ST_SMA_DO-214AC",
     pads=two(4.03, 1.4, 1.64), body=None,
     land_src="STPS1H100 Figure 16 SMA recommended footprint (1.4 / 2.63 / 1.4, 1.64)",
     temp=(-65, 175, "Tstg; Tj max 175 (ST gives no separate operating minimum)", "Storage temperature range"), alt="STPS1L60A [CONFIRM]")

part(mpn="TPS3700DDCR", sym="TPS3700", mfr="TI", func="Window comparator, power-fail detect", ref="U",
     ds=DS + "ti/TPS3700.pdf", pin_src="SBVS187 Pin Functions", from_stage2="TPS3700",
     fp_name="TI_DDC0006A_SOT-23-6_THIN", pads=dual(6, 0.95, 2.7, 1.1, 0.6), body=None,
     land_src="DDC0006A EXAMPLE BOARD LAYOUT, TI drawing MPDS124I (hardware/datasheets/ti/TI-DDC0006A-MPDS124I.pdf)",
     temp=(-40, 125, "TA (op temp, orderable TPS3700DDCR)", "TPS3700DDCR"), alt="TPS3701DDCR")

part(mpn="TPS48110AQDGXRQ1", sym="TPS48110-Q1", mfr="TI", func="Hold-up dump switch driver", ref="U",
     ds=DS + "ti/TPS4811-Q1.pdf", pin_src="SLUSEE5 Table 5-1", from_stage2="TPS48110",
     fp_name="TI_DGX0019A_VSSOP-19_P0.5mm", pads=dual(20, 0.5, 4.4, 1.45, 0.3, skip=(16,)), body=None,
     land_src="DGX0019A EXAMPLE BOARD LAYOUT (TPS4811-Q1 datasheet); position 16 has no pad",
     temp=(-40, 125, "TA (op temp, orderable TPS48110AQDGXRQ1)", "TPS48110AQDGXRQ1"), alt="TPS48111AQDGXRQ1 [CONFIRM]")

part(mpn="WSL25124L000FEA", sym="Device:R_Shunt", mfr="Vishay Dale", func="Buck-boost current sense 4 mOhm, Kelvin", ref="R",
     ds=DS + "vishay/WSL.pdf", pin_src="R_Shunt: 1/4 current, 2/3 sense", fp_name="Vishay_WSL2512_Kelvin",
     pads=None, pads_fn="wsl2512_kelvin", body=(6.35, 3.18),
     land_src="WSL datasheet solder pad dimensions, WSL2512 0.001-0.0049 Ohm: a 3.05, b 3.68, l 1.27; sense taps per 'typical sensing traces'",
     temp=(-65, 170, "operating", "-65 to +170"), alt="WSLP25124L000FEA [CONFIRM]")

part(mpn="WSL2010R0500FEA", sym="Device:R", mfr="Vishay Dale", func="SEPIC current sense 50 mOhm", ref="R",
     ds=DS + "vishay/WSL.pdf", pin_src="2-terminal", fp_name="Vishay_WSL2010",
     pads=two(4.70, 1.40, 3.05), body=(5.08, 2.54),
     land_src="WSL datasheet solder pad dimensions, WSL2010 0.007-0.5 Ohm: a 1.40, b 3.05, l 3.30",
     temp=(-65, 170, "operating", "-65 to +170"), alt="WSL2010R0500FEB")

part(mpn="0456020.ER", sym="Device:Fuse", mfr="Littelfuse", func="Input fuse 20 A, NANO2 456 very fast acting (x2)", ref="F",
     ds=DS + "littelfuse/456-series.pdf", pin_src="2-terminal", fp_name="Littelfuse_456_NANO2_20A",
     pads=two(9.35, 3.25, 3.43), body=(10.08, 3.05),
     land_src="456 Series data sheet (rev 04/27/16) Recommended Pad Layout, 20A/25A/30A: pads 3.25 x 3.43, gap 6.10, overall 12.60 "
              "(centre to centre 9.35); body 10.08 x 3.05",
     temp=(-55, 125, "operating, with proper derating", "with proper derating"), alt="0456025.ER (25 A) [CONFIRM I2t against D15]")

# =============================================================== logic rails
part(mpn="TPS56637RPAR", sym="TPS56637", mfr="TI", func="12 V to 5V and 3V3_M2 bucks, 6 A (x3)", ref="U",
     ds=DS + "ti/TPS56637.pdf", pin_src="SLVSEG1 Pin Functions", fp_name="TI_RPA0010A_VQFN-HR-10_3x3mm",
     pins=[("8", "VIN", PW), ("1", "EN", I), ("2", "FB", I), ("10", "MODE", I), ("3", "AGND", PW), ("9", "PGND", PW),
           None, ("6", "SW", PO), ("7", "BOOT", P), ("4", "PG", OC), ("5", "NC", NCx)], split=7,
     pads=None, copy_from="/home/user/vayu-ultra---qynetic-labs/hardware/kicad/vayu.pretty/TI_RPA0010A_VQFN-HR-10_3x3mm.kicad_mod",
     land_src="Vayu Ultra footprint built from TI drawing 4224047/A (RPA0010A); re-checked here against the same drawing", body=None,
     temp=(-40, 150, "TJ (op temp, orderable TPS56637RPAR)", "TPS56637RPAR"), alt="TPS566238 [CONFIRM]")

part(mpn="TPS62132RGTR", sym="TPS62132", mfr="TI", func="12 V to 3V3_SYS buck, 3 A fixed 3.3 V (SLVSAG7F sec. 5: TPS62132 is 3.3 V, TPS62133 is 5.0 V)", ref="U",
     ds=DS + "ti/TPS62133.pdf", pin_src="SLVSAG7F Table 6-1", fp_name="TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm",
     pins=[("11", "PVIN", PW), ("12", "PVIN", PW), ("10", "AVIN", PW), ("13", "EN", I), ("7", "FSW", I), ("8", "DEF", I),
           ("9", "SS/TR", P), ("6", "AGND", PW), ("15", "PGND", PW), ("16", "PGND", PW), ("17", "PAD", PW),
           ("1", "SW", PO), ("2", "SW", P), ("3", "SW", P), ("14", "VOS", I), ("5", "FB", I), ("4", "PG", OC)], split=11,
     pads=quad((4, 4, 4, 4), 0.5, 2.8, 2.8, 0.6, 0.24) + ep("17", 1.68, 1.68), body=(3.0, 3.0),
     land_src="RGT0016C EXAMPLE BOARD LAYOUT (TPS6213x datasheet SLVSAG7F)",
     temp=(-40, 125, "TA (op temp, orderable TPS62132RGTR)", "TPS62132RGTR"), alt="TPS62132RGTT (250-piece reel, same part)")

part(mpn="TLV75518PDBVR", sym="TLV755P", mfr="TI", func="3V3_SYS to 1V8_SYS LDO, 500 mA", ref="U",
     ds=DS + "ti/TLV755P.pdf", pin_src="SBVS320D Table 4-1 (DBV column)", col=2, fp_name="TI_DBV0005A_SOT-23-5",
     pins=[("1", "IN", PW), ("3", "EN", I), ("2", "GND", PW), None, ("5", "OUT", PO), ("4", "NC", NCx)], split=3,
     pads=dual(6, 0.95, 2.6, 1.1, 0.6, skip=(5,), rename={6: 5}), body=None,
     land_src="DBV0005A EXAMPLE BOARD LAYOUT (TLV755P datasheet)",
     temp=(-40, 125, "TA (op temp, orderable TLV75518PDBVR)", "TLV75518PDBVR"), alt="TLV75718PDBVR [CONFIRM]")

part(mpn="TLV76750DRVR", sym="TLV767", mfr="TI", func="Isolated-group 5 V post-regulator after the SN6505B rectifier (x4, D34)", ref="U",
     ds=DS + "ti/TLV767.pdf", pin_src="SLVSE84D Table 5-1 (DRV fixed column)", col=2, fp_name="TI_DRV0006A_WSON-6_2x2mm_P0.65mm",
     pins=[("6", "IN", PW), ("4", "EN", I), ("3", "GND", PW), ("5", "GND", P), None, ("1", "OUT", PO), ("2", "SNS", I),
           ("7", "PAD", P)], split=4,
     pads=dual(6, 0.65, 1.95, 0.45, 0.3) + ep(7, 1.1, 1.6), body=(2.0, 2.0),
     land_src="DRV0006A EXAMPLE BOARD LAYOUT (TLV767 data sheet, 4222173/D): 6X 0.45 x 0.3, pitch 0.65, rows 1.95, pad 7 1.1 x 1.6",
     temp=(-40, 125, "TA (op temp, orderable TLV76750DRVR)", "TLV76750DRVR"), alt="TLV76750DGNR (HVSSOP-8, different footprint)")

part(mpn="TMP117AIDRVR", sym="TMP117", mfr="TI", func="Board temperature sensor, I2C2 at 0x49 (ADD0 to V+), +/-0.1 C", ref="U",
     ds=DS + "ti/TMP117.pdf", pin_src="SNOSD82D Table 5-1 (WSON column)", col=1, fp_name="TI_DRV0006B_WSON-6_2x2mm_P0.65mm",
     pins=[("5", "V+", PW), ("4", "ADD0", I), ("2", "GND", PW), None, ("1", "SCL", I), ("6", "SDA", B), ("3", "ALERT", OC)],
     split=3, pads=dual(6, 0.65, 1.95, 0.45, 0.3), body=(2.0, 2.0),
     land_src="DRV0006B LAND PATTERN EXAMPLE (TMP117 data sheet): 6X 0.45 x 0.3, pitch 0.65, rows 1.95; thermal pad left "
              "unsoldered for accuracy (sec. 9: 'should be left unsoldered'), so no land",
     temp=(-55, 150, "TA (orderable TMP117AIDRVR)", "TMP117AIDRVR"), alt="none (TMP117MAIDRVR is 0 to 85 C: do not substitute)")

part(mpn="TPS25940AQRVCRQ1", sym="TPS25940-Q1", mfr="TI", func="eFuse per M.2 slot and USB VBUS (x6); D14 replaces TPS25940ARVCR (85 degC)", ref="U",
     ds=DS + "ti/TPS25940-Q1.pdf", pin_src="SLVSDJ0E Table 6-1", fp_name="TI_RVC0020A_WQFN-20_3x4mm_P0.5mm_EP1.6x2.6mm",
     pins=[("9", "IN", PW), ("10", "IN", PW), ("11", "IN", PW), ("12", "IN", PW), ("13", "IN", PW), ("14", "EN/UVLO", I),
           ("15", "OVP", I), ("1", "DEVSLP", I), ("17", "ILIM", P), ("18", "dVdT", P), ("16", "GND", PW), ("21", "PAD", PW),
           ("4", "OUT", PO), ("5", "OUT", P), ("6", "OUT", P), ("7", "OUT", P), ("8", "OUT", P), ("3", "PGTH", I),
           ("2", "PGOOD", OC), ("19", "IMON", P), ("20", "FLT", OC)], split=12,
     pads=quad((6, 4, 6, 4), 0.5, 2.8, 3.8, 0.6, 0.2) + ep("21", 1.6, 2.6), body=(3.0, 4.0),
     land_src="RVC0020A LAND PATTERN EXAMPLE, TI 4219150/B (TPS25940-Q1 datasheet): 20X 0.6 x 0.2, pitch 0.5, rows 2.8 and 3.8 c-c, EP 1.6 x 2.6; pin 1 top-left",
     temp=(-40, 125, "TA, AEC-Q100 grade 1 (orderable TPS25940AQRVCRQ1)", "TPS25940AQRVCRQ1"), alt="TPS25940LQRVCRQ1 (latch-off)")

# =============================================================== security and support
part(mpn="TPS3431SDRBR", sym="TPS3431", mfr="TI", func="External watchdog", ref="U",
     ds=DS + "ti/TPS3431.pdf", pin_src="Table 5-1", fp_name="TI_DRB0008A_VSON-8_3x3mm_P0.65mm_EP1.5x1.75mm",
     pins=[("1", "VDD", PW), ("3", "EN", I), ("6", "WDI", I), ("2", "CWD", P), ("5", "SET1", I), ("4", "GND", PW), ("9", "PAD", PW),
           ("7", "WDO", OC), ("8", "ENOUT", OC)], split=7,
     pads=dual(8, 0.65, 2.8, 0.6, 0.31) + ep("9", 1.5, 1.75), body=(3.0, 3.0),
     land_src="DRB0008A EXAMPLE BOARD LAYOUT (TPS3431 datasheet); thermal-pad side tabs omitted, core pad 1.5 x 1.75",
     temp=(-40, 125, "TA (op temp, orderable TPS3431SDRBR)", "TPS3431SDRBR"), alt="TPS3430 [CONFIRM]")

part(mpn="MCP7940N-E/SN", sym="MCP7940N", mfr="Microchip", func="RTC with VBAT backup (supercap charged by external R and diode); D14 replaces BQ32002 (85 degC)", ref="U",
     ds=DS + "microchip/MCP7940N.pdf", pin_src="DS20005010 Table 3-1 (SOIC column)", col=3, fp_name="Microchip_SN_SOIC-8_3.9x4.9mm_P1.27mm",
     pins=[("8", "Vcc", PW), ("3", "VBAT", PW), ("4", "Vss", PW), ("1", "X1", I), ("2", "X2", O),
           ("6", "SCL", I), ("5", "SDA", B), ("7", "MFP", OC)], split=5,
     pads=dual(8, 1.27, 5.40, 1.55, 0.6), body=None,
     land_src="Microchip drawing C04-2057-SN Rev F RECOMMENDED LAND PATTERN (MCP7940N datasheet): E 1.27, C 5.40, X1 0.60, Y1 1.55",
     temp=(-40, 125, "Extended (E) grade", "Extended (E): -40°C to +125°C"), alt="MCP79410-E/SN [CONFIRM] (adds EEPROM)")

part(mpn="LMKDB1104Z100REXR", sym="LMKDB1104", mfr="TI", func="PCIe 1:4 LP-HCSL clock buffer, 100 Ohm (SoM ports 0/1, AI and NVMe slots); D14 replaces LMK3H0102 (85 degC)", ref="U",
     ds=DS + "ti/LMKDB1104.pdf", pin_src="SNAS855I Table 5-6", fp_name="TI_REX0028A_VQFN-28_4x4mm_P0.4mm_EP2.6mm",
     pins=[("5", "VDDA", PW), ("10", "VDDCLK", PW), ("15", "VDDCLK", PW), ("18", "VDDCLK", PW), ("25", "VDDCLK", PW),
           ("6", "CLKIN_P", I), ("7", "CLKIN_N", I), ("9", "vPWRGD/PWRDN#", I), ("8", "vSBI_EN", I),
           ("1", "^vSADR1_tri", I), ("2", "^vSADR0_tri", I), ("3", "SMB_DATA", B), ("4", "SMB_CLK", I), ("27", "^SLEWRATE_SEL", I),
           ("29", "PAD", PW),
           ("12", "CLK0_P", O), ("13", "CLK0_N", O), ("16", "CLK1_P", O), ("17", "CLK1_N", O), ("19", "CLK2_P", O), ("20", "CLK2_N", O),
           ("23", "CLK3_P", O), ("24", "CLK3_N", O), ("11", "^OE0#/vSHFT_LD#", I), ("14", "^OE1#/vSBI_IN", I),
           ("21", "^OE2#/vSBI_CLK", I), ("22", "^OE3#/vSBI_OUT", B), ("28", "LOS#", OC), ("26", "NC", NCx)], split=15,
     pads=quad((7, 7, 7, 7), 0.4, 3.8, 3.8, 0.6, 0.2) + ep("29", 2.6, 2.6), body=(4.0, 4.0),
     land_src="REX0028A EXAMPLE BOARD LAYOUT, TI 4229744/A (LMKDB1104 datasheet p148): 28X 0.6 x 0.2, pitch 0.4, rows 3.8 c-c, EP 2.6 square",
     temp=(-40, 105, "TA (op temp, orderable LMKDB1104Z100REXR)", "LMKDB1104Z100REXR"), alt="LMKDB1104FS85REXR (85 Ohm, fail-safe outputs)")

# =============================================================== field I/O
part(mpn="MCP2518FDT-E/SL", sym="MCP2518FD", mfr="Microchip", func="SPI CAN FD controller (x4)", ref="U",
     ds=DS + "microchip/MCP2518FD.pdf", pin_src="DS20006027B Table 1-1 (SOIC column)", col=1,
     fp_name="Microchip_SL_SOIC-14_3.9x8.65mm_P1.27mm",
     pins=[("14", "VDD", PW), ("7", "VSS", PW), ("6", "OSC1", I), ("5", "OSC2", O), ("13", "nCS", I), ("10", "SCK", I),
           ("11", "SDI", I), ("12", "SDO", TS), None, ("1", "TXCAN", O), ("2", "RXCAN", I), ("4", "INT", OC),
           ("8", "INT1/GPIO1", B), ("9", "INT0/GPIO0/XSTBY", B), ("3", "CLKO/SOF", O)], split=9,
     pads=dual(14, 1.27, 5.40, 1.55, 0.6), body=None,
     land_src="Microchip drawing C04-2065-SL Rev D RECOMMENDED LAND PATTERN (DS20006027B p88): E 1.27, C 5.40, X 0.60, Y 1.55",
     temp=(-40, 125, "Extended (E) grade", "Extended (E): -40°C to +125°C"), alt="MCP2518FDT-H/SL [CONFIRM]")

part(mpn="ISO7721DWVR", sym="ISO7721", mfr="TI", func="CAN TXD/RXD digital isolator, 5 kVrms (x4)", ref="U",
     ds=DS + "ti/ISO7721.pdf", pin_src="Table 5-1 (DWV column, ISO7721)", col=4, fp_name="TI_DWV0008A_SOIC-8W_P1.27mm",
     pins=[("1", "VCC1", PW), ("7", "INA", I), ("2", "OUTA", O), ("4", "GND1", PW), None,
           ("8", "VCC2", PW), ("3", "INB", I), ("6", "OUTB", O), ("5", "GND2", PW)], split=5,
     pads=dual(8, 1.27, 10.9, 1.8, 0.6), body=None, land_src="DWV0008A EXAMPLE BOARD LAYOUT (ISO7721 datasheet), 9.1 mm creepage",
     temp=(-55, 125, "TA (op temp, orderable ISO7721DWVR)", "ISO7721DWVR"), alt="ISO7721BDWVR (basic)")

part(mpn="TCAN1462VDRQ1", sym="TCAN1462V", mfr="TI", func="CAN FD SIC transceiver, field side (x4)", ref="U",
     ds=DS + "ti/TCAN1462-Q1.pdf", pin_src="Table 5-1", fp_name="TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm",
     pins=[("3", "VCC", PW), ("5", "VIO", PW), ("1", "TXD", I), ("4", "RXD", O), ("8", "STB", I), ("2", "GND", PW),
           ("7", "CANH", B), ("6", "CANL", B)], split=6,
     pads=dual(8, 1.27, 5.4, 1.55, 0.6), body=None, land_src="D0008A EXAMPLE BOARD LAYOUT (TCAN1462-Q1 datasheet)",
     temp=(-40, 125, "TA (op temp, orderable TCAN1462VDRQ1)", "TCAN1462VDRQ1"), alt="TCAN1462VDRBRQ1 (VSON)")

part(mpn="ISO1430DWR", sym="ISO1430", mfr="TI", func="Isolated RS485, 12 Mbit/s half duplex (x8)", ref="U",
     ds=DS + "ti/ISO1430.pdf", pin_src="SLLSF22 Pin Functions: Half-Duplex Device", fp_name="TI_DW0016B_SOIC-16W_P1.27mm_HV",
     pins=[("1", "VCC1", PW), ("6", "D", I), ("5", "DE", I), ("4", "RE", I), ("3", "R", TS), ("2", "GND1", PW), ("8", "GND1", PW),
           ("7", "NC", NCx), ("16", "VCC2", PW), ("12", "A", B), ("13", "B", B), ("9", "GND2", PW), ("15", "GND2", PW),
           ("10", "NC", NCx), ("11", "NC", NCx), ("14", "NC", NCx)], split=8,
     pads=dual(16, 1.27, 9.75, 1.65, 0.6), body=None,
     land_src="DW0016B EXAMPLE BOARD LAYOUT, HV / isolation option (9.75 c-c, 8.1 mm creepage)",
     temp=(-40, 125, "TA (op temp, orderable ISO1430DWR)", "ISO1430DWR"), alt="ISO1430BDWR (basic)")

part(mpn="ISO7742DWR", sym="ISO7742", mfr="TI", func="RS232 group isolator, 2 forward / 2 reverse", ref="U",
     ds=DS + "ti/ISO7742.pdf", pin_src="Table 4-1 (ISO7742 column)", col=3, fp_name="TI_DW0016B_SOIC-16W_P1.27mm_HV",
     pins=[("1", "VCC1", PW), ("3", "INA", I), ("4", "INB", I), ("5", "OUTC", O), ("6", "OUTD", O), ("7", "EN1", I),
           ("2", "GND1", PW), ("8", "GND1", PW), ("16", "VCC2", PW), ("14", "OUTA", O), ("13", "OUTB", O), ("12", "INC", I),
           ("11", "IND", I), ("10", "EN2", I), ("9", "GND2", PW), ("15", "GND2", PW)], split=8,
     pads=dual(16, 1.27, 9.75, 1.65, 0.6), body=None, land_src="DW0016B EXAMPLE BOARD LAYOUT, HV / isolation option",
     temp=(-55, 125, "TA (op temp, orderable ISO7742DWR)", "ISO7742DWR"), alt="ISO7742FDWR (default low)")

part(mpn="TRS3232EQPWRQ1", sym="TRS3232E", mfr="TI", func="RS232 transceiver, field side; D14 replaces TRS3232EIPWR (85 degC)", ref="U",
     ds=DS + "ti/TRS3232E-Q1.pdf", pin_src="PW package top-view pinout (p1)", fp_name="TI_PW0016A_TSSOP-16_4.4x5mm_P0.65mm",
     pins=[("16", "VCC", PW), ("11", "DIN1", I), ("10", "DIN2", I), ("12", "ROUT1", O), ("9", "ROUT2", O), ("15", "GND", PW),
           ("1", "C1+", P), ("3", "C1-", P), ("4", "C2+", P), ("5", "C2-", P),
           ("14", "DOUT1", O), ("7", "DOUT2", O), ("13", "RIN1", I), ("8", "RIN2", I), ("2", "V+", PO), ("6", "V-", PO)], split=10,
     pads=dual(16, 0.65, 5.8, 1.5, 0.45), body=None,
     land_src="PW0016A EXAMPLE BOARD LAYOUT, TI 4220204/B (TRS3232E-Q1 datasheet): 16X 1.5 x 0.45, pitch 0.65, rows 5.8 c-c",
     temp=(-40, 125, "TA (op temp, orderable TRS3232EQPWRQ1)", "TRS3232EQPWRQ1"), alt="none in TI -Q1 family [CONFIRM]")

part(mpn="ISO1228DFBR", sym="ISO1228", mfr="TI", func="8-channel isolated 24 V digital input", ref="U",
     ds=DS + "ti/ISO1228.pdf", pin_src="SLLSFN5B Table 4-1", fp_name="TI_DFB0038A_SSOP-38_P0.5mm_HV",
     pins=[("37", "VCC1", PW), ("21", "GND1", PW), ("25", "GND1", PW), ("36", "GND1", PW), ("38", "COMM_SEL", I), ("27", "OUT_EN", I),
           ("23", "F1", I), ("24", "F0", I), ("26", "nFAULT", OC), ("35", "OUT1/SDO", TS), ("34", "OUT2/SDI", B), ("33", "OUT3/SCLK", B),
           ("32", "OUT4/nCS", B), ("31", "OUT5/nINT", O), ("30", "OUT6/nRST", B), ("29", "OUT7/BURST_EN", B), ("28", "OUT8/SYNC", O),
           ("20", "NC", NCx), ("22", "NC", NCx),
           ("16", "AVCC", PW), ("7", "AVSS", PW), ("17", "AVSS", PW),
           ("1", "IN1", B), ("2", "LED1", B), ("3", "IN2", B), ("4", "LED2", B), ("5", "IN3", B), ("6", "LED3", B),
           ("8", "IN4", B), ("9", "LED4", B), ("10", "IN5", B), ("11", "LED5", B), ("12", "IN6", B), ("13", "LED6", B),
           ("14", "IN7", B), ("15", "LED7", B), ("18", "IN8", B), ("19", "LED8", B)], split=19,
     pads=dual(38, 0.5, 5.5, 1.4, 0.25), body=None,
     land_src="DFB0038A EXAMPLE BOARD LAYOUT, HV / isolation option (5.5 c-c, 4.1 mm creepage)",
     temp=(-40, 125, "TA (op temp, orderable ISO1228DFBR)", "ISO1228DFBR"), alt="none in family [CONFIRM]")

part(mpn="TPS27S100APWPR", sym="TPS27S100A", mfr="TI", func="24 V high-side switch, digital output (x8)", ref="U",
     ds=DS + "ti/TPS27S100.pdf", pin_src="Pin Functions (TPS27S100A PWP column)", col=1,
     fp_name="TI_PWP0014K_HTSSOP-14_4.4x5mm_P0.65mm_EP2.6x2.59mm",
     pins=[("8", "IN", PW), ("9", "IN", PW), ("10", "IN", PW), ("3", "EN", I), ("12", "DIAG_EN", I), ("13", "ILIM", P),
           ("2", "GND", PW), None, ("5", "OUT", PO), ("6", "OUT", P), ("7", "OUT", P), ("14", "FLT", OC),
           ("1", "NC", NCx), ("4", "NC", NCx), ("11", "NC", NCx), ("15", "PAD", P)], split=8,
     pads=dual(14, 0.65, 5.8, 1.5, 0.45) + ep("15", 2.6, 2.59), body=None,
     land_src="PWP0014K EXAMPLE BOARD LAYOUT (TPS27S100 datasheet), solder-mask-defined pad 2.6 x 2.59",
     temp=(-40, 125, "TA (op temp, orderable TPS27S100APWPR)", "TPS27S100APWPR"), alt="TPS27S100BPWPR (IMON instead of FLT)")

part(mpn="ISO1640DWR", sym="ISO1640", mfr="TI", func="Isolated I2C to DO and AI groups (x2)", ref="U",
     ds=DS + "ti/ISO1640.pdf", pin_src="Table 5-1 (16-DW column)", col=2, fp_name="TI_DW0016B_SOIC-16W_P1.27mm_HV",
     pins=[("3", "VCC1", PW), ("5", "SDA1", B), ("6", "SCL1", B), ("1", "GND1", PW), ("7", "GND1", PW), ("2", "NC", NCx), ("4", "NC", NCx),
           ("8", "NC", NCx), ("14", "VCC2", PW), ("12", "SDA2", B), ("11", "SCL2", B), ("9", "GND2", PW), ("16", "GND2", PW),
           ("10", "NC", NCx), ("13", "NC", NCx), ("15", "NC", NCx)], split=8,
     pads=dual(16, 1.27, 9.75, 1.65, 0.6), body=None, land_src="DW0016B EXAMPLE BOARD LAYOUT, HV / isolation option",
     temp=(-40, 125, "TA (op temp, orderable ISO1640DWR)", "ISO1640DWR"), alt="ISO1640BDWR (basic)")

part(mpn="TCA9539QPWRQ1", sym="TCA9539", mfr="TI", func="16-bit I2C expander, DO group field side; D14 replaces TCA9535 (85 degC)", ref="U",
     ds=DS + "ti/TCA9539-Q1.pdf", pin_src="Table 5-1", fp_name="TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm",
     pins=[("24", "VCC", PW), ("22", "SCL", I), ("23", "SDA", B), ("1", "INT", OC), ("3", "RESET", I), ("21", "A0", I), ("2", "A1", I),
           ("12", "GND", PW), None,
           ("4", "P00", B), ("5", "P01", B), ("6", "P02", B), ("7", "P03", B), ("8", "P04", B), ("9", "P05", B), ("10", "P06", B), ("11", "P07", B),
           ("13", "P10", B), ("14", "P11", B), ("15", "P12", B), ("16", "P13", B), ("17", "P14", B), ("18", "P15", B), ("19", "P16", B), ("20", "P17", B)], split=9,
     pads=dual(24, 0.65, 5.8, 1.5, 0.45), body=None, land_src="PW0024A EXAMPLE BOARD LAYOUT (TCA9539-Q1 datasheet)",
     temp=(-40, 125, "TA, AEC-Q100 grade 1 (orderable TCA9539QPWRQ1)", "TCA9539QPWRQ1"), alt="TCAL9539 [CONFIRM grade]")

part(mpn="ADS1115IDGSR", sym="ADS1115", mfr="TI", func="16-bit ADC, analog input option", ref="U",
     ds=DS + "ti/ADS1115.pdf", pin_src="Table 4-1 (ADS1115 column)", col=3, fp_name="TI_DGS0010A_VSSOP-10_3x3mm_P0.5mm",
     pins=[("8", "VDD", PW), ("10", "SCL", I), ("9", "SDA", B), ("1", "ADDR", I), ("2", "ALERT/RDY", OC), ("3", "GND", PW),
           ("4", "AIN0", I), ("5", "AIN1", I), ("6", "AIN2", I), ("7", "AIN3", I)], split=6,
     pads=dual(10, 0.5, 4.4, 1.45, 0.3), body=None, land_src="DGS0010A EXAMPLE BOARD LAYOUT (ADS1115 datasheet)",
     temp=(-40, 125, "TA (op temp, orderable ADS1115IDGSR)", "ADS1115IDGSR"), alt="ADS1115IRUGR (X2QFN)")

part(mpn="UCC12050DVER", sym="UCC12050", mfr="TI", func="Isolated DC/DC 500 mW, low-power groups", ref="U",
     ds=DS + "ti/UCC12050.pdf", pin_src="Table 5-1", fp_name="TI_DVE0016A_SO-MOD-16_P1.27mm_HV",
     pins=[("3", "VINP", PW), ("1", "EN", I), ("4", "SYNC", I), ("5", "SYNC_OK", OC), ("2", "GNDP", PW), ("6", "NC", NCx), ("7", "NC", NCx),
           ("8", "NC", NCx), ("14", "VISO", PO), ("13", "SEL", I), ("9", "GNDS", PW), ("15", "GNDS", PW), ("16", "GNDS", PW),
           ("10", "NC", NCx), ("11", "NC", NCx), ("12", "NC", NCx)], split=8,
     pads=dual(16, 1.27, 9.75, 1.65, 0.6), body=None, land_src="DVE0016A EXAMPLE BOARD LAYOUT, HV / isolation option",
     temp=(-40, 125, "TA (op temp, orderable UCC12050DVER)", "UCC12050DVER"), alt="UCC12051DVER [CONFIRM]")

part(mpn="SN6505BDBVR", sym="SN6505B", mfr="TI", func="Push-pull transformer driver, CAN and RS485 groups (x4)", ref="U",
     ds=DS + "ti/SN6505B.pdf", pin_src="Pin Functions", fp_name="TI_DBV0006A_SOT-23-6",
     pins=[("2", "VCC", PW), ("5", "EN", I), ("6", "CLK", I), ("4", "GND", PW), ("1", "D1", O), ("3", "D2", O)], split=4,
     pads=dual(6, 0.95, 2.6, 1.1, 0.6), body=None, land_src="DBV0006A EXAMPLE BOARD LAYOUT (SN6505B datasheet)",
     temp=(-55, 125, "TA (op temp, orderable SN6505BDBVR)", "SN6505BDBVR"), alt="SN6505ADBVR")

part(mpn="ZA9368-AED", sym="ZA9368", mfr="Coilcraft", func="Isolation transformer for SN6505, 3500 Vrms (x4)", ref="T",
     ds=DS + "coilcraft/ZA9368.pdf", pin_src="ZA9368 schematic: PRI 1-2-3, SEC 4-5-6", fp_name="Coilcraft_ZA9368",
     pins=[("1", "PRI1", P), ("2", "PRICT", P), ("3", "PRI3", P), ("6", "SEC6", P), ("5", "SECCT", P), ("4", "SEC4", P)], split=3,
     pads=dual(6, 2.54, 15.25, 1.82, 1.22), body=(15.2, 8.5),
     land_src="ZA9368 Recommended Land Pattern (1.82 x 1.22, 2.54 pitch, 13.43 inner gap); dot = pin 1",
     temp=(-40, 125, "ambient", "Ambient temperature –40°C to +125°C"), alt="none [CONFIRM with Coilcraft]")

part(mpn="PCA9306IDCURQ1", sym="PCA9306", mfr="TI", func="HDMI DDC level shifter 3.3 V to 5 V; with TPS2553-Q1 and 3x TPD4E05U06 replaces TPD12S016 (85 degC, D14)", ref="U",
     ds=DS + "ti/PCA9306-Q1.pdf", pin_src="Table 6-1", fp_name="TI_DCU0008A_VSSOP-8_2.3x2mm_P0.5mm",
     pins=[("2", "VREF1", PW), ("3", "SCL1", B), ("4", "SDA1", B), ("1", "GND", PW),
           ("7", "VREF2", PW), ("6", "SCL2", B), ("5", "SDA2", B), ("8", "EN", I)], split=4,
     pads=dual(8, 0.5, 3.1, 0.85, 0.3), body=None,
     land_src="DCU0008A EXAMPLE BOARD LAYOUT, TI 4225266/A (PCA9306-Q1 datasheet p28): 8X 0.85 x 0.3, pitch 0.5, rows 3.1 c-c",
     temp=(-40, 105, "TA (op temp, orderable PCA9306IDCURQ1)", "PCA9306IDCURQ1"), alt="PCA9306TDCURQ1")

part(mpn="TPS2553QDBVRQ1", sym="TPS2553-Q1", mfr="TI", func="HDMI 5 V current-limited switch (and spare USB use)", ref="U",
     ds=DS + "ti/TPS2553-Q1.pdf", pin_src="Pin Functions", fp_name="TI_DBV0006A_SOT-23-6",
     pins=[("1", "IN", PW), ("3", "EN", I), ("5", "ILIM", P), ("2", "GND", PW), ("6", "OUT", PO), ("4", "FAULT", OC)], split=4,
     pads=dual(6, 0.95, 2.6, 1.1, 0.6), body=None, land_src="DBV0006A EXAMPLE BOARD LAYOUT (TPS2553-Q1 datasheet)",
     temp=(-40, 125, "TA, AEC-Q100 grade 1 (orderable TPS2553QDBVRQ1)", "TPS2553QDBVRQ1"), alt="TPS2552-Q1 [CONFIRM]")

part(mpn="TPD4E05U06DQAR", sym="TPD4E05U06", mfr="TI", func="4-channel ESD: USB 3 SuperSpeed pairs, HDMI TMDS (x2) and HDMI DDC/HPD/CEC (x1)", ref="D",
     ds=DS + "ti/TPD4E05U06.pdf", pin_src="Table 4-2 Pin Functions TPD4E05U06 DQA", fp_name="TI_DQA0010A_USON-10_1x2.5mm_P0.5mm",
     pins=[("1", "D1+", P), ("2", "D1-", P), ("4", "D2+", P), ("5", "D2-", P), ("3", "GND", PW), ("8", "GND", PW),
           ("6", "NC", NCx), ("7", "NC", NCx), ("9", "NC", NCx), ("10", "NC", NCx)], split=6,
     pads=None, pads_fn="dqa10", body=None, land_src="DQA0010A EXAMPLE BOARD LAYOUT; pins 3 and 8 are 0.4 mm wide",
     temp=(-40, 125, "operating", "industrial operating range of –40°C to +125°C"), alt="TPD4E1U06DCKR [CONFIRM]")

part(mpn="TPD2E2U06DRLR", sym="TPD2E2U06", mfr="TI", func="2-channel ESD, USB 2.0 and misc lines", ref="D",
     ds=DS + "ti/TPD2E2U06.pdf", pin_src="Pin Functions (DRL column)", col=1, fp_name="TI_DRL0005A_SOT-5X3",
     pins=[("3", "IO1", P), ("5", "IO2", P), ("4", "GND", PW), ("1", "NC", NCx), ("2", "NC", NCx)], split=3,
     pads=dual(6, 0.5, 1.48, 0.67, 0.3, skip=(5,), rename={6: 5}), body=None,
     land_src="DRL0005A EXAMPLE BOARD LAYOUT (TPD2E2U06 datasheet)",
     temp=(-40, 125, "TA (op temp, orderable TPD2E2U06DRLR)", "TPD2E2U06DRLR"), alt="TPD2E2U06DCKR (SC70)")

part(mpn="XAL7070-472MEC", sym="Device:L", mfr="Coilcraft", func="TPS56637 inductor 4.7 uH (x3) [value set in Stage 4]", ref="L",
     ds=DS + "coilcraft/XAL7070.pdf", pin_src="2-terminal", fp_name="Coilcraft_XAL7070",
     pads=two(4.82, 1.92, 6.50), body=(7.2, 7.5), land_src="XAL7070 Recommended Land Pattern (1.92 x 6.50, 4.82 c-c), body 7.2 x 7.5",
     temp=(-40, 125, "ambient", "Ambient temperature –40°C to +125°C"), alt="XAL7070-332MEC")

part(mpn="XFL4020-222MEC", sym="Device:L", mfr="Coilcraft", func="TPS62132 inductor 2.2 uH [value set in Stage 4]", ref="L",
     ds=DS + "coilcraft/XFL4020.pdf", pin_src="2-terminal", fp_name="Coilcraft_XFL4020",
     pads=two(2.37, 0.98, 3.4), body=(4.0, 4.0), land_src="XFL4020 Recommended Land Pattern (0.98 x 3.4, 2.37 c-c), body 4.0 x 4.0",
     temp=(-40, 125, "ambient", "Ambient temperature –40°C to +125°C"), alt="XFL4020-152MEC")


# =============================================================== main-board ICs added 14 December 2026 (task: complete the board)
part(mpn="SLB9672AU20FW1613XTMA1 [CONFIRM order code]", sym="SLB9672", mfr="Infineon", func="TPM 2.0 (SPI), -40 to +105 degC variant AU2.0", ref="U",
     ds=DS + "infineon/SLB9672.pdf", pin_src="SLB 9672 data sheet Rev 1.1 Tables 3-5 (p7-8), Figure 1 (p6)",
     fp_name="Infineon_PG-UQFN-32-1_5x5mm_P0.5mm_EP3.6x3.6mm",
     pins=[("1", "VDD", PW), ("14", "VDD", PW), ("22", "VDD", PW), ("8", "NCI/VDD", P),
           ("2", "GND", PW), ("9", "GND", PW), ("23", "GND", PW), ("32", "GND", PW), ("16", "NCI/GND", P), ("33", "PAD", PW),
           ("6", "NC", NCx), ("29", "NC", NCx), ("30", "NC", NCx),
           ("20", "CS#", I), ("19", "SCLK", I), ("21", "MOSI", I), ("24", "MISO", TS), ("18", "PIRQ#", OC), ("17", "RST#", I),
           ("3", "GPIO_00", B), ("4", "GPIO_01", B), ("7", "GPIO_02", B),
           ("5", "NCI", NCx), ("10", "NCI", NCx), ("11", "NCI", NCx), ("12", "NCI", NCx), ("13", "NCI", NCx), ("15", "NCI", NCx),
           ("25", "NCI", NCx), ("26", "NCI", NCx), ("27", "NCI", NCx), ("28", "NCI", NCx), ("31", "NCI", NCx)], split=13,
     pads=quad((8, 8, 8, 8), 0.5, 4.8, 4.8, 0.7, 0.25) + ep("33", 3.6, 3.6), body=None,
     land_src="SLB 9672 Figure 6 Recommended footprint (p16): pads 0.7 x 0.25, pitch 0.5, 4.1 between inner pad edges "
              "(so 4.8 c-c), exposed pad 3.6 x 3.6 to GND",
     temp=(-40, 105, "TA, device SLB 9672AU2.0 (Table 1)", "Enhanced temperature range -40°C - 105°C"), alt="SLB 9672XU2.0 is -40 to +85 degC: not allowed (D14)")

part(mpn="DP83867ERGZR", sym="DP83867E", mfr="TI", func="Gigabit Ethernet PHY, RGMII (x2); D22 replaces RTL8211FI (+85 degC)", ref="U",
     ds=DS + "ti/DP83867.pdf", pin_src="SNLS504G Table 5-1 Pin Functions, Figure 5-1 RGZ top view",
     fp_name="TI_RGZ0048B_VQFN-48_7x7mm_P0.5mm_EP4.1mm",
     pins=[("1", "TD_P_A", P), ("2", "TD_M_A", P), ("4", "TD_P_B", P), ("5", "TD_M_B", P),
           ("7", "TD_P_C", P), ("8", "TD_M_C", P), ("10", "TD_P_D", P), ("11", "TD_M_D", P),
           ("12", "RBIAS", P), ("15", "XI", I), ("14", "XO", O), ("18", "CLK_OUT", O),
           ("3", "VDDA2P5", PW), ("9", "VDDA2P5", PW), ("6", "VDD1P0", PW), ("24", "VDD1P0", PW), ("31", "VDD1P0", PW), ("42", "VDD1P0", PW),
           ("13", "VDDA1P8", P), ("48", "VDDA1P8", P), ("19", "VDDIO", PW), ("30", "VDDIO", PW), ("41", "VDDIO", PW), ("49", "PAD", PW),
           ("28", "TX_D0", I), ("27", "TX_D1", I), ("26", "TX_D2", I), ("25", "TX_D3", I), ("29", "GTX_CLK", I), ("37", "TX_CTRL", I),
           ("33", "RX_D0", O), ("34", "RX_D1", O), ("35", "RX_D2", O), ("36", "RX_D3", O), ("32", "RX_CLK", O), ("38", "RX_CTRL", O),
           ("16", "MDC", I), ("17", "MDIO", B), ("44", "INT/PWDN", B), ("43", "RESET_N", I), ("39", "GPIO_0", B), ("40", "GPIO_1", B),
           ("47", "LED_0", B), ("46", "LED_1", B), ("45", "LED_2", B),
           ("20", "JTAG_CLK", I), ("21", "JTAG_TDO", O), ("22", "JTAG_TMS", I), ("23", "JTAG_TDI", I)], split=24,
     pads=quad((12, 12, 12, 12), 0.5, 6.8, 6.8, 0.6, 0.24) + ep("49", 4.1, 4.1), body=(7.0, 7.0),
     land_src="RGZ0048B EXAMPLE BOARD LAYOUT 4218795/B (DP83867 datasheet p127): 48X 0.6 x 0.24, pitch 0.5, 6.8 c-c, EP 4.1",
     temp=(-40, 105, "TA, Extended grade DP83867ERGZ", "–40°C to +105°C"), alt="DP83867ISRGZ is -40 to +85 degC: not allowed (D14)")

part(mpn="DSC1124CL2-100.0000T [CONFIRM stock]", sym="DSC1124", mfr="Microchip", func="100 MHz HCSL MEMS oscillator, L grade -40 to +105 degC, +/-25 ppm, reference for LMKDB1104", ref="X",
     ds=DS + "microchip/DSC1104-24.pdf", pin_src="DS20005870B Table 2-1 Pin Function Table (p4)",
     fp_name="Microchip_H5A_VDFN-6_3.2x2.5mm_P1.05mm",
     pins=[("6", "VDD", PW), ("1", "EN", I), ("3", "GND", PW), ("2", "NC", NCx), ("4", "OUT", O), ("5", "~{OUT}", O)], split=3,
     pads=[Pad(1, -1.05, 0.8, 1.0, 0.85), Pad(2, 0, 0.8, 0.6, 0.85), Pad(3, 1.05, 0.8, 1.0, 0.85),
           Pad(4, 1.05, -0.8, 1.0, 0.85), Pad(5, 0, -0.8, 0.6, 0.85), Pad(6, -1.05, -0.8, 1.0, 0.85)], body=(3.2, 2.5),
     land_src="Microchip drawing C04-3007A, 6-lead VDFN 3.2 x 2.5 (H5A) recommended land pattern (p16): E 1.05, C 1.60, "
              "X1 1.00 (x4), X2 0.60 (x2), Y 0.85; pin 1 bottom-left as drawn",
     temp=(-40, 105, "TA, ordering option L", "+105 °C Ordering Option L"), alt="DSC1124CL1-100.0000T (+/-50 ppm)")

part(mpn="SE050C2HQ1/Z01SDZ", sym="SE050", mfr="NXP", func="Secure element, I2C target; grade 2 -40 to +105 degC", ref="U",
     ds=DS + "nxp/SE050.pdf", pin_src="SE050 data sheet Rev 3.8 Table 5 Pin description HX2QFN20 (p11-12), Figure 4",
     fp_name="", status="blocked", blocker="footprint: package drawing SOT1969-1 (HX2QFN20, 3 x 3 mm, 0.4 mm pitch) is not in the "
     "data sheet and nxp.com returns 404 here", owner="Trijal: download SOT1969-1 from nxp.com",
     pins=[("12", "VIN", PW), ("18", "VCC", PW), ("15", "VOUT", PO), ("19", "VSS", PW), ("11", "ENA", I),
           ("2", "NC", NCx), ("4", "NC", NCx), ("5", "NC", NCx), ("6", "NC", NCx), ("7", "NC", NCx), ("8", "NC", NCx), ("20", "NC", NCx),
           ("9", "I2C_SDA", B), ("10", "I2C_SCL", I), ("14", "RST_N", I), ("13", "CLK", I), ("3", "IO1", B), ("16", "IO2", B),
           ("1", "LB", P), ("17", "LA", P)], split=12,
     pads=None, body=None, land_src="",
     temp=(-40, 105, "Tamb, type grade 2", "Extended temperature range for industrial applications (-40 °C to 105 °C)"),
     alt="SE050E2HQ1/Z01Z3Z (same package and grade)")


part(mpn="STM32G071KBT3", sym="STM32G071KxT", mfr="ST", func="RS232 UART bridge (D23): I2C1 target to the SoM, USART1/2 to the RS232 transceiver", ref="U",
     ds=DS + "st/STM32G071.pdf", pin_src="DS12232 Rev 5 Figure 5 LQFP32 pinout, GP version (p38)", pin_pages=(38,),
     fp_name="ST_LQFP32_7x7mm_P0.8mm",
     pins=[("4", "VDD/VDDA", PW), ("5", "VSS/VSSA", PW), ("6", "PF2-NRST", I), ("25", "PA14-BOOT0", B), ("24", "PA13", B),
           ("2", "PC14-OSC32_IN", B), ("3", "PC15-OSC32_OUT", B),
           ("7", "PA0", B), ("8", "PA1", B), ("9", "PA2", B), ("10", "PA3", B), ("11", "PA4", B), ("12", "PA5", B), ("13", "PA6", B), ("14", "PA7", B), ("15", "PB0", B), ("16", "PB1", B), ("17", "PB2", B), ("18", "PA8", B), ("19", "PA9", B), ("20", "PC6", B), ("21", "PA10", B), ("22", "PA11 [PA9]", B), ("23", "PA12 [PA10]", B), ("26", "PA15", B), ("27", "PB3", B), ("28", "PB4", B), ("29", "PB5", B), ("30", "PB6", B), ("31", "PB7", B), ("32", "PB8", B), ("1", "PB9", B)], split=7,
     pads=quad((8, 8, 8, 8), 0.8, 8.6, 8.6, 1.2, 0.45), body=(7.0, 7.0),
     land_src="DS12232 Figure 40 LQFP32 footprint example (p120): pads 1.2 x 0.45, pitch 0.8, 7.4 inner / 9.8 outer (8.6 c-c)",
     temp=(-40, 125, "TA, temperature range code 3 (ordering information p139)", "3 = -40 to 125°C (130°C junction)"),
     alt="STM32G071K8T3 (64 KB flash, same pinout)")


# =============================================================== clocks and RTC backup, added 15 December 2026 (D24, D25)
part(mpn="CM7V-T1A 32.768kHz 7.0pF +/-20ppm TB QA [CONFIRM order code]", sym="Device:Crystal", mfr="Micro Crystal",
     func="32.768 kHz crystal (x2): MCP7940N RTC and STM32G071 LSE", ref="Y",
     ds=DS + "microcrystal/CM7V-T1A.pdf", pin_src="2-terminal, no polarity", fp_name="MicroCrystal_CM7V-T1A_3.2x1.5mm",
     pads=two(2.5, 1.0, 1.8), body=(3.2, 1.5),
     land_src="CM7V-T1A data sheet p1 Recommended Solder Pad: 1.0 / 1.5 / 1.0 x 1.8 (2.5 c-c), package 3.2 x 1.5",
     temp=(-40, 125, "TB extended operating range, ordering option TB", "TB Extended oper. temp. range -40 to +125°C"),
     alt="CM8V-T1A (2.0 x 1.2 mm), same electrical options")

part(mpn="EB2532YA18-25.000M TR", sym="Device:Crystal_GND24", mfr="Ecliptek (Abracon)",
     func="25 MHz crystal, 18 pF, AEC-Q200 (x2), DP83867 reference", ref="Y",
     ds=DS + "ecliptek/EB2532.pdf", pin_src="EB2532 p3 pin table: 1 crystal, 2 cover/GND, 3 crystal, 4 cover/GND (= KiCad Crystal_GND24)",
     fp_name="Ecliptek_EB2532_3.2x2.5mm",
     pads=[Pad(1, -0.85, -1.05, 1.3, 1.3), Pad(2, -0.85, 1.05, 1.3, 1.3), Pad(3, 0.85, 1.05, 1.3, 1.3), Pad(4, 0.85, -1.05, 1.3, 1.3)],
     body=(2.5, 3.2),
     land_src="EB2532 p3 Suggested Solder Pad Layout: 4 x 1.30 x 1.30, gaps 0.40 (x) and 0.80 (y); pin numbers from the bottom view, "
              "mirrored to top view (pin 1 top-left, counter-clockwise)",
     temp=(-40, 125, "frequency stability option Y", "±30ppm at 25°C, ±50ppm over -40°C to +125°C"),
     alt="EA2532HA18-25.000M TR (non-automotive EA2532, same pads)")

part(mpn="DSC1001DL5-040.0000", sym="DSC1001", mfr="Microchip", func="40 MHz CMOS MEMS oscillator (x4), one per MCP2518FD OSC1 (D25)", ref="X",
     ds=DS + "microchip/DSC1001-3-4.pdf", pin_src="DS20005529B Table 3-1 (p7)",
     fp_name="Microchip_CDFN2520-4LD_2.5x2.0mm",
     pins=[("4", "VDD", PW), ("1", "STANDBY#", I), ("2", "GND", PW), ("3", "OUT", O)], split=3,
     pads=[Pad(1, -0.775, -0.825, 0.85, 0.65), Pad(2, -0.775, 0.825, 0.85, 0.65), Pad(3, 0.775, 0.825, 0.85, 0.65),
           Pad(4, 0.775, -0.825, 0.85, 0.65)], body=(2.0, 2.5),
     land_src="Microchip drawing CDFN2520-4LD-PL-1 recommended land pattern (p17): 0.85 x 0.65, 0.70 gap, 1.65 row pitch; pin 1 top-left",
     temp=(-40, 105, "TA, ordering option L", "+105 °C Ordering Option L"), alt="DSC1001DL1-040.0000 (+/-50 ppm)")


# =============================================================== parts not built yet (no drawing or datasheet in hand)
def blocked(mpn, mfr, func, need, who, temp_note="[CONFIRM]"):
    part(mpn=mpn, sym="", mfr=mfr, func=func, ref="", ds="", pin_src="", fp_name="", pads=None, body=None, land_src="",
         status="blocked", blocker=need, owner=who, temp=None, temp_note=temp_note)


blocked("SoM B2B receptacle x4 (MPN unknown)", "Forlinx", "FET3588J-C board-to-board, 4 x 100 pin, 0.4 mm, 1.5 mm stack",
        "connector MPN, drawing and SoM DXF with connector positions and pin 1 (O4)", "SoM vendor (Forlinx), via Trijal")
blocked("63 V 100 uF polymer hybrid (Panasonic EEH-ZA class)", "Panasonic", "VIN_OR bulk (x3)", "datasheet (O21)", "Trijal: download or name part")
blocked("63 V 1000 uF electrolytic, -40 C rated", "TBD", "Hold-up bank (x5)", "part choice and datasheet (O21)", "Trijal: download or name part")
blocked("Two-level pluggable terminal headers 3.5 mm + 5.08 mm power", "Phoenix Contact", "Field I/O and DC input",
        "MPN and drawing (phoenixcontact.com returns 403)", "Trijal: download drawings")
blocked("Industrial RJ45 with magnetics (x2)", "Wurth / other", "GbE", "MPN and drawing (we-online.com returns 403)", "Trijal: download drawing")
blocked("USB-A 3.0 stacked, USB-C 2.0, HDMI A, microSD, nano-SIM", "Molex / Hirose / GCT", "Service and user ports",
        "drawings (molex.com, hirose.com return empty/403 to automated download)", "Trijal: download drawings")
blocked("M.2 Key-M (x2), Key-B, Key-E sockets", "TE", "AI, NVMe, modem, Wi-Fi", "drawings (te.com returns 403); Vayu Ultra has Key-M and Key-E footprints from TE C-2199230", "Trijal: download drawings")
blocked("BR1632A with PCB-pin tabs [CONFIRM tab variant code]", "Panasonic", "RTC backup primary cell, 3 V 120 mAh (D24, replaces supercap)",
        "tab-variant drawing (pin pitch and tab shape); the BR1632A data sheet covers the bare cell only. Cell rated -40 to +125 degC (energy.panasonic.com data sheet)",
        "Trijal: download tab drawing, or Qynetic to pick from Panasonic tab catalogue", temp_note="-40 to +125 (BR1632A data sheet)")
blocked("MLCC (Murata GCM/GRM X7R) and chip resistors (Vishay CRCW)", "Murata / Vishay", "Passives",
        "generic IPC-7351 chip footprints from the KiCad library; Murata DC-bias data (O22)", "Stage 4", temp_note="X7R -55 to 125; CRCW -55 to 155 (Vishay CRCW datasheet)")
