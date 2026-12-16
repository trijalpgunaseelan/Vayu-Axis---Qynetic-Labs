# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Sheets 1 (power input, Stage 2 circuit) and 2 (point-of-load rails, eFuses)."""
from schlib import Sheet  # noqa: F401
from axis_common import (Ctx, vsym, V, R0402, R0603, C0402, C0603, C0805, C1210, MPN_R)
from power_circuit import build

PWR_SYM = {"LM74800": vsym("LM74800-Q1"), "LM5177": vsym("LM5177"), "LM5156": vsym("LM5156"),
           "TPS48110": vsym("TPS48110-Q1"), "TPS3700": vsym("TPS3700"), "NMOS": vsym("NMOS_SON8")}
# Same footprints and MPNs as the power test board (tools/kicad/gen_power_tb.py), except the fuse: the main board
# uses the Littelfuse 456 NANO2 fuse (O20); its land pattern is a Stage 3 item.
PWR_FP = {"LM74800": V + "TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm",
          "LM5177": V + "TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm",
          "LM5156": V + "TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm",
          "TPS48110": V + "TI_DGX0019A_VSSOP-19_P0.5mm", "TPS3700": V + "TI_DDC0006A_SOT-23-6_THIN",
          "CSD19532Q5B": V + "TI_Q5B_SON-8_5x6mm_P1.27mm", "BSC070N10LS5": V + "Infineon_PG-TDSON-8_SuperSO8_P1.27mm",
          "XAL1010": V + "Coilcraft_XAL1010", "MSD1278": V + "Coilcraft_MSD1278",
          "TVS": V + "ST_SMC_DO-214AB", "SMA": V + "ST_SMA_DO-214AC", "SMB": V + "ST_SMB_DO-214AA",
          "R50": V + "Vishay_WSL2512_Kelvin", "R75": V + "Vishay_WSL2010",
          "CBANK": "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm", "CHYB": "Capacitor_SMD:CP_Elec_10x12.6",
          "COUT": "Capacitor_SMD:CP_Elec_6.3x7.7", "FUSE": ""}
PWR_MPN = {"R50": "Vishay WSL25124L000FEA", "R75": "Vishay WSL2010R0500FEA",
           "CBANK": "Vishay MAL215058102E3 (150 RMI 1000 uF 63 V 16 x 31)", "CHYB": "KEMET A780MS107M1JLAV030",
           "COUT": "Panasonic EEH-ZA1E101XP", "FUSE": "Littelfuse 0456020.ER", "FUSE_V": "20 A 125 V"}
PWR_EXTRA = {"FUSE": {"Rating": "20 A very fast acting, NANO2 456; operating -55 to +125 C with derating (Littelfuse 456 data sheet)",
                      "Stage3": "land pattern from the 456 data sheet 'Recommended Pad Layout' (LCSC C99552)"},
             "L1": {}, "L2": {}}
MSTB2 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal"


def sheet_power(s):
    c = Ctx(s, 1)

    def inputs(s_, k, n, y0, vt):
        s_.add(f"J{n}", "Connector_Generic:Conn_01x02", 20, y0, {"1": vt, "2": "GND"}, f"VIN {k} 9-36 V", MSTB2,
               "Phoenix Contact MSTBA 2,5/2-G-5,08 (1757242) [CONFIRM order code and -40 C rating]")
        c.todo(f"J{n}", "Phoenix MSTBA 2,5/2-G-5,08", "data sheet for temperature; KiCad stock footprint used")

    build(s, PWR_SYM, inputs, PWR_FP, PWR_MPN, extra=PWR_EXTRA)
    # Stage 2 circuit keeps its own coordinates (ERC-clean on the test board); parts added here are packed below it
    s.auto = {"x0": 20, "x": 20, "y": 600, "row": 0, "xmax": 1150}
    for n in (1, 2):
        c.todo(f"F{n}", "Littelfuse 0456020.ER", "footprint from data sheet pad layout")
    # functional earth: DIN clip / FE terminal, logic GND to FE through RC (architecture sec. 5)
    s.add("J3", "Connector_Generic:Conn_01x01", 20, 200, {"1": "FE"}, "FE bond to enclosure / DIN clip",
          "MountingHole:MountingHole_3.2mm_M3_Pad", "", in_bom=False)
    c.R("FE", "GND", "1M", 40, 200, R1206_)
    c.C("FE", "GND", "4n7 2kV", 52, 200, "Capacitor_SMD:C_1812_4532Metric")
    s.add("#FLG10", "power:PWR_FLAG", 60, 190, {"1": "FE"})
    # input voltage sense for the SoC SAR ADC (1.8 V range): 200 k / 6.81 k gives 1.19 V at 36 V and 1.52 V at the
    # 46.3 V hold-up bank, which reaches VIN_OR during a dump (Stage 2)
    c.R("VIN_OR", "VIN_SENSE_ADC", "200k", 80, 200, R0603)
    c.R("VIN_SENSE_ADC", "GND", "6.81k", 92, 200, R0603)
    c.C("VIN_SENSE_ADC", "GND", "100n", 104, 200, C0402)


R1206_ = "Resistor_SMD:R_1206_3216Metric"


def _tps56637(c, x, y, vout, rtop, ind, ind_mpn, en):
    """TPS56637 per SLVSEG1A Figure 17 / Table 4. FCCM (MODE open, sec. 7.3.2). VOUT = 0.6 x (1 + R6/R7), Eq. 5."""
    s = c.s
    u = c.ref("U")
    sw, bst, fb, pg = f"SW_{vout}", f"BST_{vout}", f"FB_{vout}", f"PG_{vout}"
    s.add(u, vsym("TPS56637"), x, y, {"8": "12V_SOM", "1": en, "2": fb, "3": "GND", "4": pg, "5": "NC", "6": sw,
                                      "7": bst, "9": "GND", "10": "NC"}, "TPS56637", V + "TI_RPA0010A_VQFN-HR-10_3x3mm",
          "TI TPS56637RPAR")
    for i in range(2):
        c.C("12V_SOM", "GND", "10u 25V X7R", x - 30 + 10 * i, y + 20, C1210)
    c.C("12V_SOM", "GND", "100n 50V", x - 10, y + 20, C0603)
    c.C(bst, sw, "100n 25V", x + 15, y - 15, C0402)
    lr = c.ref("L")
    s.add(lr, "Device:L", x + 30, y, {"1": sw, "2": vout}, ind, V + "Coilcraft_XAL7070", ind_mpn)
    for i in range(3):
        c.C(vout, "GND", "22u 25V X7R", x + 45 + 10 * i, y + 20, C1210)
    c.R(vout, fb, rtop, x + 15, y + 30, R0402)
    c.R(fb, "GND", "10.0k", x + 15, y + 42, R0402)
    c.C(vout, f"FF_{vout}", "150p C0G", x + 27, y + 30, C0402, dnp=True)   # optional feed-forward, Table 4 note 4
    c.R(f"FF_{vout}", fb, "20k", x + 27, y + 42, R0402, dnp=True)
    c.R("3V3_SYS", pg, "100k", x + 39, y + 42, R0402)


def _efuse(c, x, y, vin, vout, en, rilim, ilim_txt, pg_out="NC", flt="NC"):
    """TPS25940-Q1 eFuse. ILIM from the data sheet table (20 k 4.45 A, 42.2 k 2.08 A, 88.7 k 0.99 A: I = ~88/R[k]).
    DEVSLP, OVP, PGTH to GND (unused, pin table and test conditions); dVdT 22 nF for a slow start into slot bulk."""
    s = c.s
    u = c.ref("U")
    ilim, dvdt = f"ILIM_{vout}", f"DVDT_{vout}"
    nets = {"1": "GND", "2": pg_out, "3": "GND", "14": en, "15": "GND", "16": "GND", "17": ilim, "18": dvdt,
            "19": "NC", "20": flt, "21": "GND"}
    nets.update({p: vout for p in ("4", "5", "6", "7", "8")})
    nets.update({p: vin for p in ("9", "10", "11", "12", "13")})
    s.add(u, vsym("TPS25940-Q1"), x, y, nets, f"TPS25940-Q1 {ilim_txt}", V + "TI_RVC0020A_WQFN-20_3x4mm_P0.5mm_EP1.6x2.6mm",
          "TI TPS25940AQRVCRQ1")
    c.R(ilim, "GND", rilim, x + 20, y + 15, R0402)
    c.C(dvdt, "GND", "22n", x + 30, y + 15, C0402)
    c.C(vin, "GND", "1u 25V", x - 20, y + 15, C0603)
    c.C(vout, "GND", "10u 10V", x + 40, y + 15, C0805)


def sheet_pol(s):
    c = Ctx(s, 2)
    # 5 V (USB VBUS, HDMI, logic 5 V): 0.6 x (1 + 73.2/10) = 4.99 V, L 3.3 uH (Table 4)
    _tps56637(c, 60, 40, "5V", "73.2k", "3u3 XAL7070-332ME", "Coilcraft XAL7070-332MEC", "PG_12V")
    # 3V3_M2A (AI + NVMe) and 3V3_M2B (Key-B + Key-E): 45.3 k / 10 k = 3.32 V, L 2.2 uH (Table 4). 6.4 A total at +85 C
    # (architecture sec. 4) is above one 6 A converter, so the slots are split across two.
    _tps56637(c, 60, 120, "3V3_M2A", "45.3k", "2u2 XAL7070-222ME", "Coilcraft XAL7070-222MEC", "PG_12V")
    _tps56637(c, 60, 200, "3V3_M2B", "45.3k", "2u2 XAL7070-222ME", "Coilcraft XAL7070-222MEC", "PG_12V")
    # 3V3_SYS: TPS62132 fixed 3.3 V, EN = CARRIER_EN from the SoM (architecture sec. 2), SLVSAG7F Figure 9-1 / Table 9-1
    u = c.ref("U")
    s.add(u, vsym("TPS62132"), 230, 40, {"11": "12V_SOM", "12": "12V_SOM", "10": "12V_SOM", "13": "CARRIER_EN",
                                         "7": "GND", "8": "GND", "9": "SS_3V3", "6": "GND", "15": "GND", "16": "GND",
                                         "17": "GND", "1": "SW_3V3", "2": "SW_3V3", "3": "SW_3V3", "14": "3V3_SYS",
                                         "5": "GND", "4": "PG_3V3"},
          "TPS62132", V + "TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm", "TI TPS62132RGTR")
    c.C("12V_SOM", "GND", "10u 25V X7R", 200, 60, C1210)
    c.C("12V_SOM", "GND", "100n 25V", 210, 60, C0603)
    c.C("SS_3V3", "GND", "3n3", 220, 60, C0603)
    lr = c.ref("L")
    s.add(lr, "Device:L", 260, 40, {"1": "SW_3V3", "2": "3V3_SYS"}, "2u2 XFL4020-222ME", V + "Coilcraft_XFL4020", "Coilcraft XFL4020-222MEC")
    c.C("3V3_SYS", "GND", "22u 10V", 275, 60, C0805)
    c.C("3V3_SYS", "GND", "22u 10V", 285, 60, C0805)
    c.R("3V3_SYS", "PG_3V3", "100k", 295, 60, R0402)
    c.R("CARRIER_EN", "GND", "100k", 200, 30, R0402)      # holds 3V3_SYS off until the SoM drives CARRIER_EN [FL 3.5.1]
    s.add("#FLG20", "power:PWR_FLAG", 300, 30, {"1": "3V3_SYS"})
    # 1V8_SYS: TLV75518P from 3V3_SYS, EN = PG_3V3 (so 1V8 follows 3V3), 1 uF in / out minimum (TLV755P pin table)
    u = c.ref("U")
    s.add(u, vsym("TLV755P"), 230, 100, {"1": "3V3_SYS", "2": "GND", "3": "PG_3V3", "4": "NC", "5": "1V8_SYS"},
          "TLV75518P", V + "TI_DBV0005A_SOT-23-5", "TI TLV75518PDBVR")
    c.C("3V3_SYS", "GND", "1u 10V", 210, 110, C0402)
    c.C("1V8_SYS", "GND", "2u2 10V", 250, 110, C0603)
    s.add("#FLG21", "power:PWR_FLAG", 260, 95, {"1": "1V8_SYS"})
    s.add("#FLG22", "power:PWR_FLAG", 120, 30, {"1": "5V"})
    s.add("#FLG23", "power:PWR_FLAG", 120, 110, {"1": "3V3_M2A"})
    s.add("#FLG24", "power:PWR_FLAG", 120, 190, {"1": "3V3_M2B"})
    # eFuses per slot / port (architecture sec. 4). Enables from the logic-side expander (sheet 11) or the SoM (USB).
    _efuse(c, 200, 160, "3V3_M2A", "3V3_AI", "M2AI_PWR_EN", "29.4k", "3.0 A")
    _efuse(c, 200, 200, "3V3_M2A", "3V3_NVME", "M2NVME_PWR_EN", "29.4k", "3.0 A")
    _efuse(c, 200, 240, "3V3_M2B", "3V3_KEYB", "M2B_PWR_EN", "29.4k", "3.0 A")
    _efuse(c, 200, 280, "3V3_M2B", "3V3_KEYE", "M2E_PWR_EN", "59k", "1.5 A")
    _efuse(c, 300, 160, "5V", "VBUS_A1", "USBA1_VBUS_EN", "73.2k", "1.2 A", flt="USBA1_OC_L")
    _efuse(c, 300, 200, "5V", "VBUS_A2", "USBA2_VBUS_EN", "73.2k", "1.2 A", flt="USBA2_OC_L")
    for i, (net, val) in enumerate((("USBA1_OC_L", "10k"), ("USBA2_OC_L", "10k"))):
        c.R("3V3_SYS", net, val, 340, 240 + 10 * i, R0402)
    # bleed the enables low while the driver is unpowered (slots start off)
    for i, net in enumerate(("M2AI_PWR_EN", "M2NVME_PWR_EN", "M2B_PWR_EN", "M2E_PWR_EN", "USBA1_VBUS_EN", "USBA2_VBUS_EN")):
        c.R(net, "GND", "100k", 360, 160 + 10 * i, R0402)
    for i, net in enumerate(("12V_SOM", "5V", "3V3_M2A", "3V3_M2B", "3V3_SYS", "1V8_SYS", "PG_3V3")):
        c.TP(net, 380 + 10 * i, 30)
    return c
