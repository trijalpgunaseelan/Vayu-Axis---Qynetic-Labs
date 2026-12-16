# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Sheets 4-11 of the Vayu Axis main board: Ethernet, USB/HDMI, PCIe/M.2, CAN FD, RS485, RS232, DI/DO/AI, housekeeping.

Every SoM-side net name comes from tools/data/som_connector_map.csv (Stage 1). Pin numbers come from the Stage 3
symbols (hardware/kicad/lib/vayu-axis.kicad_sym, each checked against its data sheet in Stage 3) or from KiCad 9 stock
symbols whose footprints match pad for pad (checked by gen_axis_sch.py). Values carry their data-sheet source in the
comment next to them; values not yet confirmed carry [CONFIRM] and are listed in docs/04-schematic.md.
Parts with no footprint yet are registered with ctx.todo() and listed in docs/evidence/stage4/stage3-todo.tsv.
"""
from schlib import custom_symbol, lib_symbol, parse, dump, q
from axis_common import (Ctx, R0402, R0603, R1206, C0402, C0603, C0805, C1206, vsym, _SYMS, unq, SOT23)

# ------------------------------------------------------------------ part data
# MPN per Stage 3 symbol (tools/kicad/parts_lib.py register). Footprint is read from the symbol's Footprint property.
MPN = {
    "DP83867E": "TI DP83867ERGZR", "TLV755P": "TI TLV755xxPDBVR", "TPS62132": "TI TPS62130RGTR",
    "DSC1124": "Microchip DSC1124CL2-100.0000T [CONFIRM stock]", "LMKDB1104": "TI LMKDB1104Z100REXR",
    "MCP2518FD": "Microchip MCP2518FDT-E/SL", "ISO7721": "TI ISO7721DWVR", "TCAN1462V": "TI TCAN1462VDRQ1",
    "ISO1430": "TI ISO1430DWR", "ISO7742": "TI ISO7742DWR", "TRS3232E": "TI TRS3232EQPWRQ1", "ISO1228": "TI ISO1228DFBR",
    "TPS27S100A": "TI TPS27S100APWPR", "ISO1640": "TI ISO1640DWR", "TCA9539": "TI TCA9539QPWRQ1",
    "ADS1115": "TI ADS1115IDGSR", "UCC12050": "TI UCC12050DVER", "SN6505B": "TI SN6505BDBVR", "ZA9368": "Coilcraft ZA9368-AED",
    "PCA9306": "TI PCA9306IDCURQ1", "TPS2553-Q1": "TI TPS2553QDBVRQ1", "TPD4E05U06": "TI TPD4E05U06DQAR",
    "TPD2E2U06": "TI TPD2E2U06DRLR", "SLB9672": "Infineon SLB9672AU20FW1613XTMA1 [CONFIRM order code]",
    "SE050": "NXP SE050C2HQ1/Z01SDZ", "STM32G071KxT": "ST STM32G071KBT3", "DSC1001": "Microchip DSC1001DL5-040.0000",
    "TPS3431": "TI TPS3431SDRBR", "MCP7940N": "Microchip MCP7940N-E/SN", "TLV767": "TI TLV76750DRVR",
    "TMP117": "TI TMP117AIDRVR",
}
FET = (None, SOT23, "Nexperia 2N7002P,215 (-55 to +150 C) [CONFIRM order code]")
TVS_CAN = "TI ESD2CAN24QDBZRQ1 (-55 to +150 C, ESD2CAN24-Q1 data sheet sec. 7) [CONFIRM order code]"
TVS_485 = "Semtech SM712.TCT, -7/+12 V asymmetric [CONFIRM -40 C rating: data sheet download failed]"
SCHOTTKY2 = ("Diode:BAT54C", SOT23, "ST BAT54CFILM (Tj -40 to +150 C, BAT54 data sheet Table 2)")
MC = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_{n}-G-3.5_1x{n:02d}_P3.50mm_Horizontal"
MC_MPN = "Phoenix Contact MC 1,5/{n}-G-3,5 [CONFIRM order code and -40 C rating, O56]"
CRYSTAL25 = ("Device:Crystal_GND24", "VayuAxis:Ecliptek_EB2532_3.2x2.5mm", "Ecliptek EB2532YA18-25.000M TR")
CRYSTAL32K = ("Device:Crystal", "VayuAxis:MicroCrystal_CM7V-T1A_3.2x1.5mm",
              "Micro Crystal CM7V-T1A 32.768kHz 7.0pF +/-20ppm TB QA [CONFIRM order code]")


def _fp(name):
    for p in _SYMS[name]:
        if isinstance(p, list) and p[0] == "property" and unq(p[1]) == "Footprint":
            return unq(p[2])
    return ""


def ic(c, name, nets, value=None, mpn=None, dnp=False, pre="U"):
    r = c.ref(pre)
    c.s.add(r, vsym(name), 0, 0, nets, value or name, _fp(name), mpn or MPN[name], dnp=dnp)
    return r


def part(c, pre, sym, fp, mpn, nets, value=None, dnp=False, extra=None):
    r = c.ref(pre)
    c.s.add(r, sym, 0, 0, nets, value, fp, mpn, dnp=dnp, extra=extra)
    return r


def flag(c, net):
    c.s.add(c.ref("#FLG"), "power:PWR_FLAG", 0, 0, {"1": net})


def conn(c, nets, what):
    """Phoenix MC 1,5 3.5 mm pluggable header (stock footprint), pins in order."""
    n = len(nets)
    return part(c, "J", f"Connector_Generic:Conn_01x{n:02d}", MC.format(n=n), MC_MPN.format(n=n),
                {str(i + 1): x for i, x in enumerate(nets)}, what)


# ------------------------------------------------------------------ project-local custom symbols (VayuAxisMain)
def _csym(name, ref, left, right, ds, w=20.32):
    return (f"VayuAxisMain:{name}", custom_symbol(name, ref, [(a, b, "passive") for a, b in left],
                                                 [(a, b, "passive") for a, b in right], "", ds, body_w=w))


# Nano-SIM holder GCT SIM8060-6-0-14-00: contacts C1 VCC, C2 RST, C3 CLK, C5 GND, C6 VPP, C7 I/O and shell (stock footprint)
NANOSIM = _csym("NanoSIM_SH", "J", [("1", "VCC"), ("2", "RST"), ("3", "CLK")],
                [("5", "GND"), ("6", "VPP"), ("7", "I/O"), ("SH", "SHIELD")], "GCT SIM8060 drawing")
# Gigabit RJ45 with integrated magnetics and two LEDs. Placeholder pin-out until the part is chosen (Stage 3, O57):
# four PHY-side pairs, four PHY-side centre taps, two LEDs, shield.
MAGJACK = _csym("RJ45_GbE_MagJack", "J",
                [("1", "TD0+"), ("2", "TD0-"), ("3", "TD1+"), ("4", "TD1-"), ("5", "TD2+"), ("6", "TD2-"),
                 ("7", "TD3+"), ("8", "TD3-")],
                [("9", "CT0"), ("10", "CT1"), ("11", "CT2"), ("12", "CT3"), ("13", "LED1_A"), ("14", "LED1_K"),
                 ("15", "LED2_A"), ("16", "LED2_K"), ("SH", "SHIELD")], "placeholder: part chosen in Stage 3 (O57)", w=25.4)


def _passive_copy(libid, nums):
    """Project-local copy of a stock connector symbol with the listed pins retyped passive. The stock M.2 socket
    symbols type REFCLK as an output and CLKREQ# as bidirectional; on this board REFCLK is driven by the clock buffer
    and CLKREQ# of Key-B / Key-E is tied low, so the stock types raise false ERC conflicts."""
    name = libid.split(":")[1] + "_Axis"
    node = parse(dump(lib_symbol(libid)[0]))[0]

    def walk(n):
        for x in n:
            if isinstance(x, list):
                if x[0] == "pin":
                    num = next((unq(y[1]) for y in x if isinstance(y, list) and y[0] == "number"), None)
                    if num in nums:
                        x[1] = "passive"
                walk(x)
    walk(node)
    old = libid.split(":")[1]
    for x in node:
        if isinstance(x, list) and x[0] == "symbol" and unq(x[1]).startswith(old + "_"):
            x[1] = q(name + unq(x[1])[len(old):])
    node[1] = q("VayuAxisMain:" + name)
    return ("VayuAxisMain:" + name, node)


M2_M = _passive_copy("Connector:Bus_M.2_Socket_M", {"55", "53", "52"})
M2_B = _passive_copy("Connector:Bus_M.2_Socket_B", {"55", "53", "52"})
M2_E = _passive_copy("Connector:Bus_M.2_Socket_E", {"47", "49", "53"})

# N-MOSFET G 1, S 2, D 3 (SOT-23 2N7002 pin-out, Nexperia 2N7002P data sheet)
NMOS = _csym("NMOS_GSD", "Q", [("1", "G")], [("3", "D"), ("2", "S")], "Nexperia 2N7002P data sheet")


def tlv767(c, vin, vout, gnd):
    """TLV76750 fixed 5.0 V, VIN 2.5-16 V, 1 A, -40 to +125 C (SLVSE84D p1, orderable TLV76750DRVR). 1 uF minimum caps."""
    r = ic(c, "TLV767", {"6": vin, "4": vin, "3": gnd, "5": gnd, "1": vout, "2": vout, "7": gnd}, "TLV76750",
           "TI TLV76750DRVR")
    c.C(vin, gnd, "10u 16V", 0, 0, C0805)
    c.C(vout, gnd, "10u 10V", 0, 0, C0805)
    return r


def iso_supply(c, grp):
    """Isolated 5 V for a CAN or RS485 group: SN6505B push-pull driver from 3V3_SYS into a Coilcraft ZA9368-AED
    (3.3 V in, 1:1.75, 5 V 700 mA out, -40 to +125 C, ZA9368 data sheet), BAT54C full-wave rectifier on the
    centre-tapped secondary (SN6505B data sheet typical application), TLV76750 post-regulator."""
    gnd, vrect, v5 = f"GNDISO_{grp}", f"VRECT_{grp}", f"5VISO_{grp}"
    d1, d2 = f"{grp}_D1", f"{grp}_D2"
    ic(c, "SN6505B", {"1": d1, "2": "3V3_SYS", "3": d2, "4": "GND", "5": "3V3_SYS", "6": "GND"})  # EN to VCC, CLK to GND
    c.C("3V3_SYS", "GND", "10u 10V", 0, 0, C0805)
    c.C("3V3_SYS", "GND", "100n", 0, 0, C0402)
    ic(c, "ZA9368", {"1": d1, "2": "3V3_SYS", "3": d2, "4": f"{grp}_S4", "5": gnd, "6": f"{grp}_S6"}, pre="T")
    part(c, "D", SCHOTTKY2[0], SCHOTTKY2[1], SCHOTTKY2[2], {"1": f"{grp}_S4", "2": f"{grp}_S6", "3": vrect}, "BAT54C")
    c.C(vrect, gnd, "10u 16V", 0, 0, C0805)
    tlv767(c, vrect, v5, gnd)
    flag(c, vrect)                                                  # rectifier output; the LDO OUT drives 5VISO
    flag(c, gnd)
    c.TP(v5, 0, 0)
    c.TP(gnd, 0, 0)


def shifter(c, low, high, vhigh):
    """1.8 V <-> 3.3 V open-drain level shifter, N-FET with gate at 1V8_SYS and pull-ups on both sides (NXP AN10441)."""
    part(c, "Q", NMOS, FET[1], FET[2], {"1": "1V8_SYS", "2": low, "3": high}, "2N7002")
    c.R("1V8_SYS", low, "10k", 0, 0)
    c.R(vhigh, high, "10k", 0, 0)


# ================================================================== sheet 4: Ethernet x2 (D22)
def sheet_eth(s):
    c = Ctx(s, 4)
    # 1V0_ETH for both PHYs: TPS62130 (adjustable, same RGT package and pin-out as TPS62132), VFB 0.8 V,
    # R1 = R2 (VOUT / 0.8 - 1) = 100k x 0.25 = 24.9k -> 0.999 V (SLVSAG7F sec. 9.2.2). 2 x 108 mA (DP83867 IDD10).
    ic(c, "TPS62132", {"11": "3V3_SYS", "12": "3V3_SYS", "10": "3V3_SYS", "13": "3V3_SYS", "7": "GND", "8": "GND",
                       "9": "SS_1V0", "6": "GND", "15": "GND", "16": "GND", "17": "GND", "1": "SW_1V0", "2": "SW_1V0",
                       "3": "SW_1V0", "14": "1V0_ETH", "5": "FB_1V0", "4": "NC"}, "TPS62130")
    c.C("3V3_SYS", "GND", "10u 10V", 0, 0, C0805)
    c.C("SS_1V0", "GND", "3n3", 0, 0, C0402)
    part(c, "L", "Device:L", "VayuAxis:Coilcraft_XFL4020", "Coilcraft XFL4020-222MEC", {"1": "SW_1V0", "2": "1V0_ETH"},
         "2u2 XFL4020-222ME")
    c.R("1V0_ETH", "FB_1V0", "24.9k", 0, 0)
    c.R("FB_1V0", "GND", "100k", 0, 0)
    c.decouple("1V0_ETH", ["22u 6V3", "22u 6V3"], 0, 0)
    flag(c, "1V0_ETH")
    c.TP("1V0_ETH", 0, 0)
    for i in (0, 1):
        pre, rg = f"ETH{i}", f"RGMII{i}"
        vio = "1V8_SYS" if i == 0 else "3V3_SYS"      # RGMII0 is a 1.8 V bank, RGMII1 3.3 V (connector map)
        v25 = f"2V5_{pre}"
        # RESET_N / INT are on the PHY's VDDIO. ETH1_PHY_RST_L / _INT_L come from a 1.8 V SoM bank (connector map) while
        # PHY 1 runs VDDIO at 3.3 V, so they cross N-FET shifters (found by tools/kicad/check_domains.py).
        rst, intr = (f"{pre}_PHY_RST_L", f"{pre}_PHY_INT_L") if i == 0 else (f"{pre}_RST_3V3", f"{pre}_INT_3V3")
        # 2.5 V analogue supply per PHY: TLV75525P, 137 mA per PHY (DP83867 IDD25, two-supply mode)
        ic(c, "TLV755P", {"1": "3V3_SYS", "2": "GND", "3": "3V3_SYS", "4": "NC", "5": v25}, "TLV75525P", "TI TLV75525PDBVR")
        c.C("3V3_SYS", "GND", "1u 10V", 0, 0, C0402)
        c.C(v25, "GND", "2u2 10V", 0, 0, C0603)
        nets = {"1": f"{pre}_MDI0P", "2": f"{pre}_MDI0N", "4": f"{pre}_MDI1P", "5": f"{pre}_MDI1N",
                "7": f"{pre}_MDI2P", "8": f"{pre}_MDI2N", "10": f"{pre}_MDI3P", "11": f"{pre}_MDI3N",
                "3": v25, "9": v25, "6": "1V0_ETH", "24": "1V0_ETH", "31": "1V0_ETH", "42": "1V0_ETH",
                "12": f"{pre}_RBIAS", "13": "NC", "48": "NC",          # VDDA1P8 open in two-supply mode (Fig. 9-7)
                "14": f"{pre}_XO", "15": f"{pre}_XI", "16": f"{rg}_MDC", "17": f"{rg}_MDIO", "18": f"{pre}_CLKOUT",
                "19": vio, "30": vio, "41": vio, "20": "NC", "21": "NC", "22": "NC", "23": "NC",
                "25": f"{rg}_TXD3", "26": f"{rg}_TXD2", "27": f"{rg}_TXD1", "28": f"{rg}_TXD0", "29": f"{rg}_TXCLK",
                "37": f"{rg}_TXEN", "32": f"{pre}_RXCLK_S", "33": f"{pre}_RXD0_S", "34": f"{pre}_RXD1_S",
                "35": f"{pre}_RXD2_S", "36": f"{pre}_RXD3_S", "38": f"{pre}_RXCTL_S", "39": "NC", "40": "NC",
                "43": rst, "44": intr, "45": "NC", "46": f"{pre}_LED_ACT",
                "47": f"{pre}_LED_LINK", "49": "GND"}
        ic(c, "DP83867E", nets, "DP83867E")
        c.R(f"{pre}_RBIAS", "GND", "11k 1%", 0, 0)                  # RBIAS 11 kOhm 1% (pin table)
        # RX_CTRL strap mode 3 (5.76k to VDDIO, 2.49k to GND): RX_CTRL may not be mode 1 or 2 (Table 7-6 note)
        c.R(vio, f"{pre}_RXCTL_S", "5.76k", 0, 0)
        c.R(f"{pre}_RXCTL_S", "GND", "2.49k", 0, 0)
        for a, b in (("RXCLK_S", "RXCLK"), ("RXD0_S", "RXD0"), ("RXD1_S", "RXD1"), ("RXD2_S", "RXD2"), ("RXD3_S", "RXD3"),
                     ("RXCTL_S", "RXDV_CRS")):
            c.R(f"{pre}_{a}", f"{rg}_{b}", "22", 0, 0)              # source series termination at the PHY
        c.R(f"{pre}_CLKOUT", f"{rg}_MCLKINOUT", "0", 0, 0, dnp=True)   # SoC MCLK option, not needed for RGMII [CONFIRM]
        c.R(vio, f"{rg}_MDIO", "2.2k", 0, 0)                         # MDIO pull-up (pin table)
        if i == 0:
            c.R(vio, rst, "10k", 0, 0)
            c.R(vio, intr, "10k", 0, 0)
        else:
            shifter(c, f"{pre}_PHY_RST_L", rst, vio)
            shifter(c, f"{pre}_PHY_INT_L", intr, vio)
        c.C(rst, "GND", "100n", 0, 0)
        part(c, "Y", CRYSTAL25[0], CRYSTAL25[1], CRYSTAL25[2],
             {"1": f"{pre}_XI", "3": f"{pre}_XO", "2": "GND", "4": "GND"}, "25 MHz 18 pF")
        c.C(f"{pre}_XI", "GND", "27p C0G", 0, 0)                     # 2 x (CL - Cstray): 2 x (18 - 4.5) [CONFIRM stray]
        c.C(f"{pre}_XO", "GND", "27p C0G", 0, 0)
        c.decouple(vio, ["100n", "100n", "100n", "10u 10V"], 0, 0)
        c.decouple("1V0_ETH", ["100n", "100n", "100n", "100n"], 0, 0)
        c.decouple(v25, ["100n", "100n", "10u 10V"], 0, 0)
        # magjack: voltage-mode PHY, so PHY-side centre taps go to GND through 100 nF only (DP83867 sec. 9.2)
        j = c.ref("J")
        s.add(j, MAGJACK, 0, 0, {"1": f"{pre}_MDI0P", "2": f"{pre}_MDI0N", "3": f"{pre}_MDI1P", "4": f"{pre}_MDI1N",
                                 "5": f"{pre}_MDI2P", "6": f"{pre}_MDI2N", "7": f"{pre}_MDI3P", "8": f"{pre}_MDI3N",
                                 "9": f"{pre}_CT0", "10": f"{pre}_CT1", "11": f"{pre}_CT2", "12": f"{pre}_CT3",
                                 "13": f"{pre}_LEDL_A", "14": f"{pre}_LED_LINK", "15": f"{pre}_LEDA_A",
                                 "16": f"{pre}_LED_ACT", "SH": "FE"},
              f"RJ45 GbE magjack ETH{i + 1}", "", "Industrial GbE RJ45 with magnetics and LEDs, -40 to +85 C or wider [O57]")
        c.todo(j, "Gigabit RJ45 magjack with LEDs, -40 C rated", "MPN, drawing, symbol and footprint (O57)")
        for k in range(4):
            c.C(f"{pre}_CT{k}", "GND", "100n", 0, 0)
        # LED pins double as straps; LEDs to VDDIO keep the strap at its default only if the pin reads low at reset
        c.R(vio, f"{pre}_LEDL_A", "470", 0, 0)                       # [CONFIRM LED polarity against strap, Table 7-7]
        c.R(vio, f"{pre}_LEDA_A", "470", 0, 0)
        c.TP(f"{pre}_MDI0P", 0, 0, f"{pre} MDI test")
    return c


# ================================================================== sheet 5: USB and HDMI
def sheet_usb_hdmi(s):
    c = Ctx(s, 5)
    for n, ss, vb in ((1, ("USBA1_SSRX1P", "USBA1_SSRX1N", "USBA1_SSTX1P", "USBA1_SSTX1N"), "VBUS_A1"),
                      (2, ("USBA2_SSRXP", "USBA2_SSRXN", "USBA2_SSTXP", "USBA2_SSTXN"), "VBUS_A2")):
        rxp, rxn, txp, txn = ss
        part(c, "J", "Connector:USB3_A", "Connector_USB:USB3_A_Receptacle_Wuerth_692122030100",
             "Wurth 692122030100 [CONFIRM -40 C rating, O56]",
             {"1": vb, "2": f"USBA{n}_DM", "3": f"USBA{n}_DP", "4": "GND", "5": rxn, "6": rxp, "7": "GND",
              "8": f"{txn}_C", "9": f"{txp}_C", "10": "FE"}, f"USB-A {n} (USB 3)")
        c.C(txp, f"{txp}_C", "100n", 0, 0)                          # host TX AC coupling
        c.C(txn, f"{txn}_C", "100n", 0, 0)
        ic(c, "TPD4E05U06", {"1": rxp, "2": rxn, "3": "GND", "4": f"{txp}_C", "5": f"{txn}_C", "6": "NC", "7": "NC",
                             "8": "GND", "9": "NC", "10": "NC"}, pre="D")
        ic(c, "TPD2E2U06", {"1": "NC", "2": "NC", "3": f"USBA{n}_DP", "4": "GND", "5": f"USBA{n}_DM"}, pre="D")
        c.C(vb, "GND", "100u 10V", 0, 0, C1206)                     # [CONFIRM USB 2.0 120 uF downstream rule vs inrush]
        c.C(vb, "GND", "100n", 0, 0)
    # USBA1_VBUSDET: SoC VBUS sense from the switched VBUS, 10k / 20k -> 3.3 V [CONFIRM level, RK3588 HDG, O17]
    c.R("VBUS_A1", "USBA1_VBUSDET", "10k", 0, 0)
    c.R("USBA1_VBUSDET", "GND", "20k", 0, 0)
    # USB-C device / service port (USB 2.0 OTG, takes no power): Rd 5.1k on each CC (USB Type-C spec, sink)
    part(c, "J", "Connector:USB_C_Receptacle_USB2.0_16P",
         "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
         "GCT USB4105-GF-A (-40 to +85 C, GCT data sheet via LCSC C3020560)",
         {"S1": "FE", "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "USBC_VBUS", "A9": "USBC_VBUS",
          "B4": "USBC_VBUS", "B9": "USBC_VBUS", "A5": "USBC_CC1", "B5": "USBC_CC2", "A7": "USBC_DM", "B7": "USBC_DM",
          "A6": "USBC_DP", "B6": "USBC_DP", "A8": "NC", "B8": "NC"}, "USB-C service")
    c.R("USBC_CC1", "GND", "5.1k", 0, 0)
    c.R("USBC_CC2", "GND", "5.1k", 0, 0)
    ic(c, "TPD2E2U06", {"1": "NC", "2": "NC", "3": "USBC_DP", "4": "GND", "5": "USBC_DM"}, pre="D")
    c.R("USBC_VBUS", "USBC_VBUSDET", "10k", 0, 0)                   # [CONFIRM level, O17]
    c.R("USBC_VBUSDET", "GND", "20k", 0, 0)
    c.R("USBC_VBUS", "USBC_VBUS_DET_GPIO", "100k", 0, 0)            # 5.25 V -> 1.71 V into the 1.8 V GPIO
    c.R("USBC_VBUS_DET_GPIO", "GND", "47.5k", 0, 0)
    c.C("USBC_VBUS", "GND", "1u 10V", 0, 0, C0402)
    # HDMI 5 V: TPS2553-Q1, RILIM 210k -> 100 to 150 mA (data sheet IOS table); HDMI needs >= 55 mA at the connector
    ic(c, "TPS2553-Q1", {"1": "5V", "2": "GND", "3": "HDMI_5V_EN", "4": "HDMI_5V_FLT_L", "5": "HDMI_ILIM", "6": "HDMI_5V"})
    c.R("HDMI_ILIM", "GND", "210k", 0, 0)
    c.C("5V", "GND", "1u 10V", 0, 0, C0402)
    c.C("HDMI_5V", "GND", "1u 10V", 0, 0, C0402)
    c.R("3V3_SYS", "HDMI_5V_FLT_L", "10k", 0, 0)
    c.R("HDMI_5V_EN", "GND", "100k", 0, 0)
    # DDC level shift 3.3 V <-> 5 V: PCA9306, VREF2 tied to EN with 200k to the 5 V side (PCA9306 typical application)
    ic(c, "PCA9306", {"1": "GND", "2": "3V3_SYS", "3": "HDMI_DDC_SCL", "4": "HDMI_DDC_SDA", "5": "HDMI_SDA_5V",
                      "6": "HDMI_SCL_5V", "7": "HDMI_DDC_REF", "8": "HDMI_DDC_REF"})
    c.R("HDMI_5V", "HDMI_DDC_REF", "200k", 0, 0)
    c.C("HDMI_DDC_REF", "GND", "100n", 0, 0)
    flag(c, "HDMI_DDC_REF")
    c.R("3V3_SYS", "HDMI_DDC_SCL", "4.7k", 0, 0)
    c.R("3V3_SYS", "HDMI_DDC_SDA", "4.7k", 0, 0)
    c.R("HDMI_5V", "HDMI_SCL_5V", "2k", 0, 0)                       # HDMI source pull-up 1.5-2 kOhm
    c.R("HDMI_5V", "HDMI_SDA_5V", "2k", 0, 0)
    c.R("3V3_SYS", "HDMI_CEC", "27k", 0, 0)
    # HPD 5 V -> 1.8 V GPIO: 22k / 12k = 1.76 V at 5 V; 100k keeps it low with no sink attached
    c.R("HDMI_HPD", "HDMI_HPD_1V8", "22k", 0, 0)
    c.R("HDMI_HPD_1V8", "GND", "12k", 0, 0)
    c.R("HDMI_HPD", "GND", "100k", 0, 0)
    # TMDS: TX3 carries the clock in TMDS mode [CONFIRM RK3588 HDMI lane map, O17]; DC coupled [CONFIRM]
    part(c, "J", "Connector:HDMI_A", "Connector_Video:HDMI_A_Molex_208658-1001_Horizontal",
         "Molex 208658-1001 [CONFIRM -40 C rating: LCSC data sheet was the wrong product, O56]",
         {"1": "HDMI0_TX2P", "3": "HDMI0_TX2N", "4": "HDMI0_TX1P", "6": "HDMI0_TX1N", "7": "HDMI0_TX0P", "9": "HDMI0_TX0N",
          "10": "HDMI0_TX3P", "12": "HDMI0_TX3N", "13": "HDMI_CEC", "15": "HDMI_SCL_5V", "16": "HDMI_SDA_5V",
          "14": "NC", "19": "HDMI_HPD", "2": "GND", "5": "GND", "18": "HDMI_5V", "8": "GND", "11": "GND", "17": "GND",
          "SH": "FE"}, "HDMI")
    for a, b, cc, d in (("HDMI0_TX2P", "HDMI0_TX2N", "HDMI0_TX1P", "HDMI0_TX1N"),
                        ("HDMI0_TX0P", "HDMI0_TX0N", "HDMI0_TX3P", "HDMI0_TX3N"),
                        ("HDMI_SCL_5V", "HDMI_SDA_5V", "HDMI_HPD", "HDMI_CEC")):
        ic(c, "TPD4E05U06", {"1": a, "2": b, "3": "GND", "4": cc, "5": d, "6": "NC", "7": "NC", "8": "GND", "9": "NC",
                             "10": "NC"}, pre="D")
    # HDMI sideband pair (SBD): use not settled for Rev A [CONFIRM RK3588 HDG, O17]; brought to pads
    c.TP("HDMI0_TX_SBDP", 0, 0)
    c.TP("HDMI0_TX_SBDN", 0, 0)
    return c


# ================================================================== sheet 6: PCIe clocks and M.2
M_PER = {0: ("43", "41"), 1: ("31", "29"), 2: ("19", "17"), 3: ("7", "5")}     # PERp, PERn (card RX)
M_PET = {0: ("49", "47"), 1: ("37", "35"), 2: ("25", "23"), 3: ("13", "11")}   # PETp, PETn (card TX)
M_PWR = ("2", "4", "12", "14", "16", "18", "70", "72", "74")
M_GND = ("1", "3", "9", "15", "21", "27", "33", "39", "45", "51", "57", "71", "73", "75")
M_NC = ("6", "8", "20", "22", "24", "26", "28", "30", "32", "34", "36", "40", "42", "44", "46", "48", "56", "58", "67")


def _key_m(c, slot, rail, lanes, refp, refn, what, mpn):
    """M.2 Key-M socket, x2 link on card lanes 0/1. Host TX -> 220 nF -> PER; card PET -> host RX (Vayu Ultra method)."""
    nets = {p: rail for p in M_PWR}
    nets.update({p: "GND" for p in M_GND})
    nets.update({p: "NC" for p in M_NC})
    for k in range(4):
        if k < len(lanes):
            tx, rx = lanes[k]
            nets[M_PER[k][0]], nets[M_PER[k][1]] = f"{slot}_PER{k}P", f"{slot}_PER{k}N"
            nets[M_PET[k][0]], nets[M_PET[k][1]] = rx + "P", rx + "N"
            c.C(tx + "P", f"{slot}_PER{k}P", "220n", 0, 0)
            c.C(tx + "N", f"{slot}_PER{k}N", "220n", 0, 0)
        else:
            for p in M_PER[k] + M_PET[k]:
                nets[p] = "NC"
    nets.update({"50": f"{slot}_PERST_3V3", "52": f"{slot}_CLKREQ_3V3", "54": "M2_WAKE_3V3", "55": refp, "53": refn,
                 "38": "NC", "10": "NC", "69": "NC", "68": "NC"})
    j = part(c, "J", M2_M, "", mpn, nets, what)
    c.todo(j, mpn, "footprint: copy Vayu Ultra TE 1-2199230-5 after checking against TE drawing C-2199230")
    c.decouple(rail, ["22u 6V3", "22u 6V3", "100n"], 0, 0)


def sheet_pcie(s):
    c = Ctx(s, 6)
    # 100 MHz HCSL reference: DSC1124 (L grade -40 to +105 C) into LMKDB1104. Each leg: series Rs (0 ohm) then 50 ohm to
    # GND at the receiver (DSC1124 Fig. 5-1).
    ic(c, "DSC1124", {"1": "3V3_SYS", "2": "NC", "3": "GND", "4": "PCLK_OUTP", "5": "PCLK_OUTN", "6": "3V3_SYS"}, pre="X")
    c.decouple("3V3_SYS", ["100n", "10u 10V"], 0, 0)
    c.R("PCLK_OUTP", "PCLK_INP", "0", 0, 0)
    c.R("PCLK_OUTN", "PCLK_INN", "0", 0, 0)
    c.R("PCLK_INP", "GND", "49.9", 0, 0)
    c.R("PCLK_INN", "GND", "49.9", 0, 0)
    # LMKDB1104Z100: outputs have 100 ohm internal termination (LP-HCSL), so no external resistors. SBI_EN low (internal
    # pull-down) makes pins 11/14/21/22 OE#; tied low to enable all four. PWRGD/PWRDN# pulled high to run.
    # SMBus unused: pulled up (address range not mapped onto I2C2, avoids clashing with the RTC).
    ic(c, "LMKDB1104", {"1": "NC", "2": "NC", "3": "PU_CLK_SDA", "4": "PU_CLK_SCL", "5": "VDDA_CLK", "6": "PCLK_INP",
                        "7": "PCLK_INN", "8": "NC", "9": "PU_CLK_PG", "10": "3V3_SYS", "11": "GND",
                        "12": "M2AI_PCIE_REFCLKP_IN", "13": "M2AI_PCIE_REFCLKN_IN", "14": "GND", "15": "3V3_SYS",
                        "16": "M2NVME_PCIE_REFCLKP_IN", "17": "M2NVME_PCIE_REFCLKN_IN", "18": "3V3_SYS",
                        "19": "M2AI_REFCLKP", "20": "M2AI_REFCLKN", "21": "GND", "22": "CLK_OE3_L", "23": "M2NVME_REFCLKP",
                        "24": "M2NVME_REFCLKN", "25": "3V3_SYS", "26": "NC", "27": "NC", "28": "NC", "29": "GND"})
    c.R("CLK_OE3_L", "GND", "1k", 0, 0)                           # pin 22 is SBI_OUT if SBI_EN is ever high: no hard tie
    for n in ("PU_CLK_SDA", "PU_CLK_SCL", "PU_CLK_PG"):
        c.R("3V3_SYS", n, "10k", 0, 0)
    c.FB("3V3_SYS", "VDDA_CLK", "600R@100MHz", 0, 0)
    c.decouple("VDDA_CLK", ["100n", "10u 10V"], 0, 0)
    flag(c, "VDDA_CLK")
    c.decouple("3V3_SYS", ["100n", "100n", "100n", "100n"], 0, 0)
    # Key-M AI (SoM PCIe3 port 0, x2) and Key-M NVMe (port 1, lanes 2/3 of the SoM map onto card lanes 0/1)
    _key_m(c, "M2AI", "3V3_AI", [("M2AI_PCIE_TX0", "M2AI_PCIE_RX0"), ("M2AI_PCIE_TX1", "M2AI_PCIE_RX1")],
           "M2AI_REFCLKP", "M2AI_REFCLKN", "M.2 Key-M AI (2280)", "TE 1-2199230-5 M.2 Key-M socket [CONFIRM -40 C rating]")
    _key_m(c, "M2NVME", "3V3_NVME", [("M2NVME_PCIE_TX2", "M2NVME_PCIE_RX2"), ("M2NVME_PCIE_TX3", "M2NVME_PCIE_RX3")],
           "M2NVME_REFCLKP", "M2NVME_REFCLKN", "M.2 Key-M NVMe (2280)", "TE 1-2199230-5 M.2 Key-M socket [CONFIRM -40 C rating]")
    # sideband: SoM GPIOs are 1.8 V, M.2 sideband is 3.3 V, so each crosses an N-FET shifter
    shifter(c, "M2AI_PERST_L", "M2AI_PERST_3V3", "3V3_AI")
    shifter(c, "M2AI_CLKREQ_L", "M2AI_CLKREQ_3V3", "3V3_AI")
    shifter(c, "M2NVME_PERST_L", "M2NVME_PERST_3V3", "3V3_NVME")
    shifter(c, "M2NVME_CLKREQ_L", "M2NVME_CLKREQ_3V3", "3V3_NVME")
    shifter(c, "M2B_PERST_L", "M2B_PERST_3V3", "3V3_KEYB")
    shifter(c, "M2B_RESET_L", "M2B_RESET_3V3", "3V3_KEYB")
    shifter(c, "M2E_PERST_L", "M2E_PERST_3V3", "3V3_KEYE")
    shifter(c, "PCIE_WAKE_L", "M2_WAKE_3V3", "3V3_SYS")             # wired-OR of all slot WAKE# (connector map)
    # Key-B (LTE / 5G modem): PCIe2 lane 0, USB 2.0 host, nano-SIM. CLKREQ# unused (clock always on): tied low.
    nb = {p: "3V3_KEYB" for p in ("2", "4", "70", "72", "74")}
    nb.update({p: "GND" for p in ("3", "5", "11", "27", "33", "39", "45", "51", "57", "71", "73")})
    nb.update({"49": "M2B_PCIE_RXP", "47": "M2B_PCIE_RXN", "43": "M2B_PER0P", "41": "M2B_PER0N",
               "37": "NC", "35": "NC", "31": "NC", "29": "NC", "7": "M2B_USB_DP", "9": "M2B_USB_DM",
               "66": "NC", "36": "SIM_VCC", "34": "SIM_IO", "32": "SIM_CLK", "30": "SIM_RST", "38": "NC",
               "6": "M2B_FCPO_L", "67": "M2B_RESET_3V3", "50": "M2B_PERST_3V3", "52": "GND", "54": "M2_WAKE_3V3",
               "55": "M2B_PCIE_REFCLKP", "53": "M2B_PCIE_REFCLKN", "58": "NC", "56": "NC", "21": "NC", "69": "NC",
               "75": "NC", "1": "NC", "59": "NC", "61": "NC", "63": "NC", "65": "NC", "8": "M2B_WDIS_L", "40": "NC",
               "42": "NC", "44": "NC", "46": "NC", "48": "NC", "20": "NC", "22": "NC", "24": "NC", "28": "NC",
               "10": "NC", "26": "NC", "23": "NC", "25": "NC", "68": "NC", "64": "NC", "62": "NC", "60": "NC"})
    j = part(c, "J", M2_B, "", "M.2 Key-B socket [MPN, CONFIRM -40 C rating]", nb,
             "M.2 Key-B modem (3042/3052)")
    c.todo(j, "M.2 Key-B socket", "MPN, drawing and footprint")
    c.C("M2B_PCIE_TXP", "M2B_PER0P", "220n", 0, 0)
    c.C("M2B_PCIE_TXN", "M2B_PER0N", "220n", 0, 0)
    c.R("3V3_KEYB", "M2B_FCPO_L", "10k", 0, 0)                      # FULL_CARD_POWER_OFF# high: card on with its rail
    c.R("3V3_KEYB", "M2B_WDIS_L", "10k", 0, 0)                      # radio enabled
    c.decouple("3V3_KEYB", ["22u 6V3", "22u 6V3", "100n"], 0, 0)
    j = part(c, "J", NANOSIM, "Connector_Card:nanoSIM_GCT_SIM8060-6-0-14-00",
             "GCT SIM8060-6-0-14-00 [-20 C only per GCT data sheet: fails the -40 C rule, O56]",
             {"1": "SIM_VCC", "2": "SIM_RST", "3": "SIM_CLK", "5": "GND", "6": "NC", "7": "SIM_IO", "SH": "GND"}, "nano-SIM")
    c.C("SIM_VCC", "GND", "100n", 0, 0)
    ic(c, "TPD4E05U06", {"1": "SIM_CLK", "2": "SIM_RST", "3": "GND", "4": "SIM_IO", "5": "SIM_VCC", "6": "NC", "7": "NC",
                         "8": "GND", "9": "NC", "10": "NC"}, pre="D")
    # Key-E (Wi-Fi, PCIe only: no USB or UART left, architecture sec. 3 note 1)
    ne = {p: "3V3_KEYE" for p in ("2", "4", "72", "74")}
    ne.update({p: "GND" for p in ("1", "7", "18", "33", "39", "45", "51", "57", "63", "69", "75")})
    ne.update({"35": "M2E_PCIE_RXP", "37": "M2E_PCIE_RXN", "41": "M2E_PER0P", "43": "M2E_PER0N",
               "47": "M2E_PCIE_REFCLKP", "49": "M2E_PCIE_REFCLKN", "52": "M2E_PERST_3V3", "53": "GND",
               "55": "M2_WAKE_3V3", "56": "M2E_WDIS1_L", "54": "M2E_WDIS2_L"})
    for p in ("59", "61", "65", "67", "3", "5", "66", "68", "70", "9", "11", "13", "15", "17", "19", "21", "23", "71",
              "73", "64", "38", "40", "42", "58", "60", "62", "8", "10", "12", "14", "20", "22", "32", "34", "36", "6",
              "16", "50", "48", "46", "44"):
        ne[p] = "NC"
    j = part(c, "J", M2_E, "", "TE 1-2199230-1 M.2 Key-E socket [CONFIRM -40 C rating]", ne,
             "M.2 Key-E Wi-Fi (2230)")
    c.todo(j, "TE 1-2199230-1 M.2 Key-E socket", "footprint: copy Vayu Ultra after checking against the TE drawing")
    c.C("M2E_PCIE_TXP", "M2E_PER0P", "220n", 0, 0)
    c.C("M2E_PCIE_TXN", "M2E_PER0N", "220n", 0, 0)
    c.R("3V3_KEYE", "M2E_WDIS1_L", "10k", 0, 0)
    c.R("3V3_KEYE", "M2E_WDIS2_L", "10k", 0, 0)
    c.decouple("3V3_KEYE", ["22u 6V3", "100n"], 0, 0)
    part(c, "H", "Mechanical:MountingHole_Pad", "MountingHole:MountingHole_2.5mm_Pad", "M.2 standoff, M2 [CONFIRM part]",
         {"1": "GND"}, "M.2 standoff AI")
    part(c, "H", "Mechanical:MountingHole_Pad", "MountingHole:MountingHole_2.5mm_Pad", "M.2 standoff, M2 [CONFIRM part]",
         {"1": "GND"}, "M.2 standoff NVMe")
    part(c, "H", "Mechanical:MountingHole_Pad", "MountingHole:MountingHole_2.5mm_Pad", "M.2 standoff, M2 [CONFIRM part]",
         {"1": "GND"}, "M.2 standoff Key-B")
    part(c, "H", "Mechanical:MountingHole_Pad", "MountingHole:MountingHole_2.5mm_Pad", "M.2 standoff, M2 [CONFIRM part]",
         {"1": "GND"}, "M.2 standoff Key-E")
    return c


# ================================================================== sheet 7: CAN FD x4 (D20, D25)
def sheet_can(s):
    c = Ctx(s, 7)
    for grp, ports in (("CANA", (1, 2)), ("CANB", (3, 4))):
        iso_supply(c, grp)
        gnd, v5 = f"GNDISO_{grp}", f"5VISO_{grp}"
        jn = []
        for n in ports:
            spi = "SPI0" if n <= 2 else "SPI2"                      # connector map: SPI0 ctrl 1+2, SPI2 ctrl 3+4
            ic(c, "MCP2518FD", {"1": f"CAN{n}_TXD_L", "2": f"CAN{n}_RXD_L", "3": "NC", "4": f"CANFD{n}_INT_L",
                                "5": "NC", "6": f"CAN{n}_OSC", "7": "GND", "8": "NC", "9": "NC", "10": f"{spi}_CLK",
                                "11": f"{spi}_MOSI", "12": f"{spi}_MISO", "13": f"CANFD{n}_CS_L", "14": "3V3_SYS"})
            c.decouple("3V3_SYS", ["100n", "1u 10V"], 0, 0)
            c.R("3V3_SYS", f"CANFD{n}_INT_L", "10k", 0, 0)
            c.R("3V3_SYS", f"CANFD{n}_CS_L", "10k", 0, 0)
            # 40 MHz MEMS oscillator into OSC1, OSC2 open (D25; MCP2518FD external clock input)
            ic(c, "DSC1001", {"1": "3V3_SYS", "2": "GND", "3": f"CAN{n}_CLK", "4": "3V3_SYS"}, "40 MHz", pre="X")
            c.C("3V3_SYS", "GND", "100n", 0, 0)
            c.R(f"CAN{n}_CLK", f"CAN{n}_OSC", "33", 0, 0)
            # ISO7721: side 1 INB(3) -> OUTB(6) carries TXD to the field, INA(7) -> OUTA(2) brings RXD back (pin table)
            ic(c, "ISO7721", {"1": "3V3_SYS", "2": f"CAN{n}_RXD_L", "3": f"CAN{n}_TXD_L", "4": "GND", "5": gnd,
                              "6": f"CAN{n}_TXD_F", "7": f"CAN{n}_RXD_F", "8": v5})
            c.C("3V3_SYS", "GND", "100n", 0, 0)
            c.C(v5, gnd, "100n", 0, 0)
            # TCAN1462V: VIO from the group 5 V (VIO 1.7-5.5 V), STB low = normal mode
            ic(c, "TCAN1462V", {"1": f"CAN{n}_TXD_F", "2": gnd, "3": v5, "4": f"CAN{n}_RXD_F", "5": v5, "6": f"CAN{n}_L",
                                "7": f"CAN{n}_H", "8": gnd})
            c.C(v5, gnd, "100n", 0, 0)
            c.C(v5, gnd, "4u7 10V", 0, 0, C0805)
            part(c, "D", "Device:D_TVS_Dual_AAC", SOT23, TVS_CAN, {"1": f"CAN{n}_H", "2": f"CAN{n}_L", "3": gnd},
                 "ESD2CAN24-Q1")
            # split termination 2 x 60.4 ohm + 4.7 nF, fitted by order option (DNP by default)
            c.R(f"CAN{n}_H", f"CAN{n}_SPLIT", "60.4", 0, 0, R0603, dnp=True)
            c.R(f"CAN{n}_SPLIT", f"CAN{n}_L", "60.4", 0, 0, R0603, dnp=True)
            c.C(f"CAN{n}_SPLIT", gnd, "4n7 50V", 0, 0, C0603, dnp=True)
            jn += [f"CAN{n}_H", f"CAN{n}_L", gnd]
        conn(c, jn, f"{grp} field connector")
    return c


# ================================================================== sheet 8: RS485 x8 (D6)
def sheet_rs485(s):
    c = Ctx(s, 8)
    vio18 = {2, 3, 6}                                               # 1.8 V UART pins (connector map)
    for grp, ports in (("R485A", (1, 2, 3, 4)), ("R485B", (5, 6, 7, 8))):
        iso_supply(c, grp)
        gnd, v5 = f"GNDISO_{grp}", f"5VISO_{grp}"
        jn = []
        for n in ports:
            vio = "1V8_SYS" if n in vio18 else "3V3_SYS"
            de = f"RS485_{n}_DE"
            # ISO1430: VCC1 1.71-5.5 V, so 1.8 V ports need no level shift. RE tied to DE (no echo); R pulled up so
            # the SoC RX idles high while RE is off.
            ic(c, "ISO1430", {"1": vio, "2": "GND", "3": f"RS485_{n}_RX", "4": de, "5": de, "6": f"RS485_{n}_TX",
                              "7": "NC", "8": "GND", "9": gnd, "10": "NC", "11": "NC", "12": f"R485_{n}_A",
                              "13": f"R485_{n}_B", "14": "NC", "15": gnd, "16": v5})
            c.decouple(vio, ["100n", "1u 10V"], 0, 0)
            c.decouple(v5, ["100n", "1u 10V"], 0, 0, gnd=gnd)
            c.R(vio, f"RS485_{n}_RX", "10k", 0, 0)
            c.R(de, "GND", "10k", 0, 0)                             # driver off until the UART drives DE
            part(c, "D", "Device:D_TVS_Dual_AAC", SOT23, TVS_485, {"1": f"R485_{n}_A", "2": f"R485_{n}_B", "3": gnd}, "SM712")
            c.R(f"R485_{n}_A", f"R485_{n}_B", "120", 0, 0, R0805_, dnp=True)      # termination, order option
            c.R(v5, f"R485_{n}_A", "680", 0, 0, dnp=True)                         # bias, only if the bus has none
            c.R(f"R485_{n}_B", gnd, "680", 0, 0, dnp=True)
            jn += [f"R485_{n}_A", f"R485_{n}_B"]
        conn(c, jn + [gnd, gnd], f"{grp} field connector")
    return c


R0805_ = "Resistor_SMD:R_0805_2012Metric"


# ================================================================== sheet 9: RS232 bridge (D23, D29)
def sheet_rs232(s):
    c = Ctx(s, 9)
    gnd, vi = "GNDISO_R232", "VISO_R232"
    # STM32G071KBT3 pins per D23 (DS12232 Tables 13-14): I2C1 PB6/PB7; USART1 PA9 TX, PA10 RX, PA11 CTS, PA12 RTS;
    # USART2 PA2 TX, PA3 RX, PA0 CTS, PA1 RTS; IRQ PB0; USART3 PB8/PB9 to pads; SWD PA13/PA14; BOOT0 on PA14.
    nets = {str(p): "NC" for p in range(1, 33)}
    nets.update({"1": "STM_PB9", "2": "STM_X32_IN", "3": "STM_X32_OUT", "4": "3V3_SYS", "5": "GND", "6": "STM_NRST",
                 "7": "R232_2_CTS_L", "8": "R232_2_RTS_L", "9": "R232_2_TX_L", "10": "R232_2_RX_L", "15": "UARTX_IRQ_L",
                 "19": "R232_1_TX_L", "21": "R232_1_RX_L", "22": "R232_1_CTS_L", "23": "R232_1_RTS_L",
                 "24": "STM_SWDIO", "25": "STM_BOOT0", "30": "I2C2_SCL", "31": "I2C2_SDA", "32": "STM_PB8"})
    ic(c, "STM32G071KxT", nets, "STM32G071KBT3")
    c.decouple("3V3_SYS", ["100n", "100n", "4u7 10V"], 0, 0)
    c.C("STM_NRST", "GND", "100n", 0, 0)
    c.R("STM_BOOT0", "GND", "10k", 0, 0)                            # boots from flash unless the SoM drives BOOT0
    c.R("3V3_SYS", "UARTX_IRQ_L", "10k", 0, 0)
    part(c, "Y", CRYSTAL32K[0], CRYSTAL32K[1], CRYSTAL32K[2], {"1": "STM_X32_IN", "2": "STM_X32_OUT"}, "32.768 kHz 7 pF")
    c.C("STM_X32_IN", "GND", "10p C0G", 0, 0)                       # 2 x (7 - ~2 pF stray) [CONFIRM stray]
    c.C("STM_X32_OUT", "GND", "10p C0G", 0, 0)
    for net, what in (("STM_SWDIO", "SWDIO"), ("STM_BOOT0", "SWCLK/BOOT0"), ("STM_NRST", "NRST"), ("STM_PB8", "USART3 PB8"),
                      ("STM_PB9", "USART3 PB9")):
        c.TP(net, 0, 0, what)
    # isolated 5 V for the RS232 group: UCC12050, SEL tied to VISO -> 5.0 V (pin table)
    ic(c, "UCC12050", {"1": "5V", "2": "GND", "3": "5V", "4": "GND", "5": "NC", "6": "NC", "7": "NC", "8": "NC",
                       "9": gnd, "10": "NC", "11": "NC", "12": "NC", "13": vi, "14": vi, "15": gnd, "16": gnd})
    c.decouple("5V", ["10u 10V", "100n"], 0, 0)
    c.decouple(vi, ["10u 10V", "100n"], 0, 0, gnd=gnd)
    flag(c, gnd)                                                    # VISO is a power output itself
    jn = []
    for n in (1, 2):
        # D29: one ISO7742 per port so RTS/CTS cross the barrier (2 forward: TX, RTS; 2 reverse: RX, CTS)
        ic(c, "ISO7742", {"1": "3V3_SYS", "2": "GND", "3": f"R232_{n}_TX_L", "4": f"R232_{n}_RTS_L",
                          "5": f"R232_{n}_RX_L", "6": f"R232_{n}_CTS_L", "7": "3V3_SYS", "8": "GND", "9": gnd, "10": vi,
                          "11": f"R232_{n}_CTS_F", "12": f"R232_{n}_RX_F", "13": f"R232_{n}_RTS_F", "14": f"R232_{n}_TX_F",
                          "15": gnd, "16": vi})
        c.C("3V3_SYS", "GND", "100n", 0, 0)
        c.C(vi, gnd, "100n", 0, 0)
        # TRS3232E at 5 V: C1 = 47 nF, C2-C4 = 330 nF (data sheet table note 1)
        cp = f"R232_{n}_"
        ic(c, "TRS3232E", {"1": cp + "C1P", "2": cp + "VP", "3": cp + "C1N", "4": cp + "C2P", "5": cp + "C2N", "6": cp + "VN",
                           "7": f"R232_{n}_RTS", "8": f"R232_{n}_CTS", "9": f"R232_{n}_CTS_F", "10": f"R232_{n}_RTS_F",
                           "11": f"R232_{n}_TX_F", "12": f"R232_{n}_RX_F", "13": f"R232_{n}_RX", "14": f"R232_{n}_TX",
                           "15": gnd, "16": vi})
        c.C(cp + "C1P", cp + "C1N", "47n 16V", 0, 0, C0603)
        c.C(cp + "C2P", cp + "C2N", "330n 16V", 0, 0, C0603)
        c.C(cp + "VP", gnd, "330n 16V", 0, 0, C0603)
        c.C(cp + "VN", gnd, "330n 16V", 0, 0, C0603)
        c.C(vi, gnd, "100n", 0, 0)
        jn += [f"R232_{n}_TX", f"R232_{n}_RX", f"R232_{n}_RTS", f"R232_{n}_CTS", gnd]
    conn(c, jn, "RS232 field connector")
    return c


# ================================================================== sheet 10: DI, DO, AI option
def sheet_dio(s):
    c = Ctx(s, 10)
    # ---- 8 DI: ISO1228 sinking inputs, SPI mode on SPI1 (1.8 V). Field side powered from the DI field supply
    # (AVCC 8.5-36 V). RTHR 1k pulse-proof, RILIM 1k, RSURGE + CSURGE 4.7 uF, CFIL 1 nF (data sheet sec. 8.2.1).
    fg = "FGND_DI"
    nets = {"7": fg, "17": fg, "16": "DI_AVCC", "20": "NC", "22": "NC", "21": "GND", "25": "GND", "36": "GND",
            "23": "GND", "24": "GND", "26": "DI_FAULT_L_1V8", "27": "1V8_SYS", "28": "DI_SYNC", "29": "DI_BURST",
            "30": "PU_DI_RST", "31": "NC", "32": "DI_CS_L_1V8", "33": "SPI1_CLK_1V8", "34": "SPI1_MOSI_1V8",
            "35": "SPI1_MISO_1V8", "37": "1V8_SYS", "38": "1V8_SYS"}
    for k, (pin, led) in enumerate((("1", "2"), ("3", "4"), ("5", "6"), ("8", "9"), ("10", "11"), ("12", "13"),
                                    ("14", "15"), ("18", "19")), start=1):
        nets[pin], nets[led] = f"DI{k}_IN", f"DI{k}_LED"
    ic(c, "ISO1228", nets)
    c.decouple("1V8_SYS", ["100n", "1u 10V"], 0, 0)
    c.R("1V8_SYS", "DI_FAULT_L_1V8", "4.7k", 0, 0)                  # nFAULT 4.7k pull-up to VCC1 (pin table)
    c.R("1V8_SYS", "PU_DI_RST", "10k", 0, 0)
    c.R("DI_SYNC", "GND", "10k", 0, 0)                              # SYNC / BURST_EN inputs in serial mode: held low;
    c.R("DI_BURST", "GND", "10k", 0, 0)                             # they are OUT8 / OUT7 in parallel mode, so no hard tie
    c.R("DI_24V", "DI_VS", "100", 0, 0, R1206)                      # RSURGE [CONFIRM value with TI calculator]
    c.C("DI_VS", fg, "4u7 50V", 0, 0, C1206)                        # CSURGE 4.7 uF
    c.R("DI_VS", "DI_AVCC", "1k", 0, 0, R1206)                      # RILIM 1k (Type 3 test condition)
    c.C("DI_AVCC", fg, "1n 50V", 0, 0, C0603)                       # CFIL 1 nF at the pin
    flag(c, "DI_AVCC")
    for k in range(1, 9):
        c.R(f"DI{k}_T", f"DI{k}_IN", "1k", 0, 0, R1206)             # RTHR, pulse-proof
        c.C(f"DI{k}_IN", fg, "1n 50V", 0, 0, C0603, dnp=True)       # CIN footprint, fit after test
        c.LED(fg, f"DI{k}_LED", "DI LED green", 0, 0)               # sink type: LED from LEDx to AVSS (sec. 8.2.2)
    conn(c, [f"DI{k}_T" for k in range(1, 9)] + ["DI_24V", fg], "DI field connector")
    flag(c, fg)
    # ---- 8 DO: TPS27S100A high-side switches from the DO field supply. Field logic (TCA9539 + ISO1640 side 2 + ISO7721
    # side 2) from a UCC12050 at 3.3 V (SEL to GNDS), referenced to the DO field ground.
    fd, v3 = "FGND_DO", "3V3_DO"
    ic(c, "UCC12050", {"1": "5V", "2": "GND", "3": "5V", "4": "GND", "5": "NC", "6": "NC", "7": "NC", "8": "NC",
                       "9": fd, "10": "NC", "11": "NC", "12": "NC", "13": fd, "14": v3, "15": fd, "16": fd})
    c.decouple("5V", ["10u 10V", "100n"], 0, 0)
    c.decouple(v3, ["10u 10V", "100n"], 0, 0, gnd=fd)
    flag(c, fd)
    ic(c, "ISO1640", {"1": "GND", "2": "NC", "3": "3V3_SYS", "4": "NC", "5": "I2C2_SDA", "6": "I2C2_SCL", "7": "GND",
                      "8": "NC", "9": fd, "10": "NC", "11": "DO_SCL", "12": "DO_SDA", "13": "NC", "14": v3, "15": "NC",
                      "16": fd})
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.C(v3, fd, "100n", 0, 0)
    c.R(v3, "DO_SCL", "4.7k", 0, 0)
    c.R(v3, "DO_SDA", "4.7k", 0, 0)
    # D30: DO_OUT_EN crosses on an ISO7721 to the field expander's RESET#: low resets the TCA9539, its ports go to
    # inputs and the 100k pull-downs switch every output off (also when the SoM is held in reset by the watchdog).
    ic(c, "ISO7721", {"1": "3V3_SYS", "2": "NC", "3": "DO_OUT_EN", "4": "GND", "5": fd, "6": "DO_RST_F", "7": fd, "8": v3})
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.C(v3, fd, "100n", 0, 0)
    c.R("DO_OUT_EN", "GND", "100k", 0, 0)
    c.R("DO_RST_F", fd, "100k", 0, 0)
    tca = {"1": "NC", "2": fd, "21": v3, "3": "DO_RST_F", "12": fd, "22": "DO_SCL", "23": "DO_SDA", "24": v3}
    for k in range(8):
        tca[str(4 + k)] = f"DO{k + 1}_CTL"
        tca[str(13 + k)] = f"DO{k + 1}_FLT"
    ic(c, "TCA9539", tca, "TCA9539 (0x75)")
    c.C(v3, fd, "100n", 0, 0)
    c.C("DO_LP", fd, "220n 50V", 0, 0, C0805)                       # CVIN (TPS27S100 Table 3)
    flag(c, "DO_LP")
    part(c, "D", "Device:D_TVS", "VayuAxis:ST_SMB_DO-214AA", "36 V unidirectional TVS, SMB [CONFIRM MPN and rating]",
         {"1": "DO_LP", "2": fd}, "36V TVS")
    c.R(v3, "DO_DIAG_EN", "10k", 0, 0)                              # diagnostics always on, faults read on P1x
    for k in range(1, 9):
        ic(c, "TPS27S100A", {"1": "NC", "2": fd, "3": f"DO{k}_EN", "4": "NC", "5": f"DO{k}_T", "6": f"DO{k}_T",
                             "7": f"DO{k}_T", "8": "DO_LP", "9": "DO_LP", "10": "DO_LP", "11": "NC", "12": "DO_DIAG_EN",
                             "13": f"DO{k}_ILIM", "14": f"DO{k}_FLT", "15": fd})
        c.R(f"DO{k}_CTL", f"DO{k}_EN", "15k", 0, 0)                 # RSER 15k (Table 3)
        c.R(f"DO{k}_CTL", fd, "100k", 0, 0)
        c.R(f"DO{k}_ILIM", fd, "820", 0, 0)                         # RILIM 0.82k (Table 3) [CONFIRM limit vs DO spec]
        c.R(v3, f"DO{k}_FLT", "10k", 0, 0)
        c.C(f"DO{k}_T", fd, "22n 50V", 0, 0, C0603)                 # COUT 22 nF (Table 3)
        c.C("DO_LP", fd, "4n7 50V", 0, 0, C0603)
    conn(c, [f"DO{k}_T" for k in range(1, 9)] + ["DO_LP", fd], "DO field connector")
    # ---- AI option (DNP on Rev A0): UCC12050 + ISO1640 + ADS1115 (0x4A, ADDR to SDA; data sheet address table), 4 x 0-10 V inputs through
    # 100k / 43.2k (10 V -> 3.02 V, inside the +-4.096 V range). Input range [CONFIRM product spec].
    fa, va = "FGND_AIN", "VISO_AIN"
    ic(c, "UCC12050", {"1": "5V", "2": "GND", "3": "5V", "4": "GND", "5": "NC", "6": "NC", "7": "NC", "8": "NC",
                       "9": fa, "10": "NC", "11": "NC", "12": "NC", "13": fa, "14": va, "15": fa, "16": fa}, dnp=True)
    c.C(va, fa, "10u 10V", 0, 0, C0805, dnp=True)
    flag(c, fa)
    ic(c, "ISO1640", {"1": "GND", "2": "NC", "3": "3V3_SYS", "4": "NC", "5": "I2C2_SDA", "6": "I2C2_SCL", "7": "GND",
                      "8": "NC", "9": fa, "10": "NC", "11": "AI_SCL", "12": "AI_SDA", "13": "NC", "14": va, "15": "NC",
                      "16": fa}, dnp=True)
    c.R(va, "AI_SCL", "4.7k", 0, 0, dnp=True)
    c.R(va, "AI_SDA", "4.7k", 0, 0, dnp=True)
    ic(c, "ADS1115", {"1": "AI_SDA", "2": "NC", "3": fa, "4": "AIN0", "5": "AIN1", "6": "AIN2", "7": "AIN3", "8": va,
                      "9": "AI_SDA", "10": "AI_SCL"}, "ADS1115 (0x4A)", dnp=True)
    c.C(va, fa, "100n", 0, 0, dnp=True)
    for k in range(4):
        c.R(f"AI{k + 1}_T", f"AIN{k}", "100k", 0, 0, dnp=True)
        c.R(f"AIN{k}", fa, "43.2k", 0, 0, dnp=True)
        c.C(f"AIN{k}", fa, "10n", 0, 0, dnp=True)
    jr = conn(c, [f"AI{k}_T" for k in range(1, 5)] + [fa, fa], "AI field connector (option)")
    for p in c.s.parts:
        if p["ref"] == jr:
            p["dnp"] = True
    return c


# ================================================================== sheet 11: housekeeping and security
def sheet_house(s):
    c = Ctx(s, 11)
    # I2C2 (3.3 V system bus) pull-ups [CONFIRM none on the SoM, Forlinx manual]
    c.R("3V3_SYS", "I2C2_SDA", "2.2k", 0, 0)
    c.R("3V3_SYS", "I2C2_SCL", "2.2k", 0, 0)
    # TPM 2.0 on SPI1 at 1.8 V (SLB9672 supports 1.8 V and 3.3 V)
    nets = {"1": "1V8_SYS", "8": "1V8_SYS", "14": "1V8_SYS", "22": "1V8_SYS", "2": "GND", "9": "GND", "16": "GND",
            "23": "GND", "32": "GND", "33": "GND", "17": "TPM_RST_L_1V8", "18": "TPM_PIRQ_L_1V8", "19": "SPI1_CLK_1V8",
            "20": "TPM_CS_L_1V8", "21": "SPI1_MOSI_1V8", "24": "SPI1_MISO_1V8"}
    for p in ("3", "4", "5", "6", "7", "10", "11", "12", "13", "15", "25", "26", "27", "28", "29", "30", "31"):
        nets[p] = "NC"
    ic(c, "SLB9672", nets)
    c.decouple("1V8_SYS", ["100n", "100n", "100n", "10u 10V"], 0, 0)
    c.R("1V8_SYS", "TPM_PIRQ_L_1V8", "10k", 0, 0)
    c.R("1V8_SYS", "TPM_CS_L_1V8", "10k", 0, 0)
    # SE050 on I2C2: VIN 3.3 V (I2C reference), VCC fed from VOUT so ENA can use deep power-down; ENA from the expander.
    # RST_N has no effect with only I2C enabled, so it goes to VSS (SE050 data sheet Rev 3.8, sec. 4.2 and Table 5); the SoM's
    # SE050_RST_L_1V8 is brought to a pad.
    u = ic(c, "SE050", {"1": "GND", "2": "NC", "3": "NC", "4": "NC", "5": "NC", "6": "NC", "7": "NC", "8": "NC",
                        "9": "I2C2_SDA", "10": "I2C2_SCL", "11": "SE050_ENA", "12": "3V3_SYS", "13": "NC", "14": "GND",
                        "15": "SE050_VCC", "16": "NC", "17": "GND", "18": "SE050_VCC", "19": "GND", "20": "NC"})
    c.todo(u, "NXP SE050C2HQ1/Z01SDZ (HX2QFN20)", "package drawing for the footprint (O40)")
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.C("SE050_VCC", "GND", "100n", 0, 0)
    c.R("3V3_SYS", "SE050_ENA", "100k", 0, 0)
    c.TP("SE050_RST_L_1V8", 0, 0, "SE050 RST spare")
    # RTC: MCP7940N, 32.768 kHz CM7V crystal, BR1632A primary cell through a series resistor and diode (UL 1642
    # reverse-charge protection, O44). MFP open drain, pulled to 1.8 V for the SoM GPIO.
    ic(c, "MCP7940N", {"1": "RTC_X1", "2": "RTC_X2", "3": "VBAT_RTC", "4": "GND", "5": "I2C2_SDA", "6": "I2C2_SCL",
                       "7": "RTC_INT_L_1V8", "8": "3V3_SYS"})
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    part(c, "Y", CRYSTAL32K[0], CRYSTAL32K[1], CRYSTAL32K[2], {"1": "RTC_X1", "2": "RTC_X2"}, "32.768 kHz 7 pF")
    c.C("RTC_X1", "GND", "10p C0G", 0, 0)                           # [CONFIRM against MCP7940N CL guidance]
    c.C("RTC_X2", "GND", "10p C0G", 0, 0)
    c.R("1V8_SYS", "RTC_INT_L_1V8", "10k", 0, 0)
    b = part(c, "BT", "Device:Battery_Cell", "", "Panasonic BR1632A/HAN or tabbed variant (-40 to +125 C) [CONFIRM tab code]",
             {"1": "VBAT_CELL", "2": "GND"}, "BR1632A")
    c.todo(b, "Panasonic BR1632A with PCB tabs", "tab variant, drawing and footprint (O44)")
    c.R("VBAT_CELL", "VBAT_D", "1k", 0, 0)
    part(c, "D", "Device:D_Schottky", "Diode_SMD:D_SOD-323", "ST BAT54JFILM (Tj -40 to +150 C, BAT54 data sheet)",
         {"1": "VBAT_RTC", "2": "VBAT_D"}, "BAT54J")
    c.C("VBAT_RTC", "GND", "100n", 0, 0)
    flag(c, "VBAT_RTC")
    # watchdog: TPS3431, CWD open + SET1 high = 1.6 s typ (1.36-1.84 s, data sheet tWD), EN from the expander so it
    # starts only once Linux is up; WDO (open drain) pulls the SoM reset key line.
    ic(c, "TPS3431", {"1": "3V3_SYS", "2": "NC", "3": "WDT_EN", "4": "GND", "5": "3V3_SYS", "6": "WDT_WDI",
                      "7": "SOM_RESET_L", "8": "NC", "9": "GND"})
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.R("WDT_EN", "GND", "100k", 0, 0)
    # logic-side expander (0x74): slot power, HDMI 5 V, watchdog enable, STM32 boot control, faults, LEDs
    pmap = ["M2AI_PWR_EN", "M2NVME_PWR_EN", "M2B_PWR_EN", "M2E_PWR_EN", "HDMI_5V_EN", "WDT_EN", "STM_BOOT0", "STM_NRST",
            "USBA1_OC_L", "USBA2_OC_L", "HDMI_5V_FLT_L", "SE050_ENA", "LED_RUN_L", "LED_FLT_L", "TEMP_ALERT_L", "EXP_P17"]
    tca = {"1": "EXP_INT_L_1V8", "2": "GND", "21": "GND", "3": "PU_EXP_RST", "12": "GND", "22": "I2C2_SCL",
           "23": "I2C2_SDA", "24": "3V3_SYS"}
    for k, n in enumerate(pmap):
        tca[str(4 + k if k < 8 else 13 + k - 8)] = n
    ic(c, "TCA9539", tca, "TCA9539 (0x74)")
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.R("3V3_SYS", "PU_EXP_RST", "10k", 0, 0)
    c.R("1V8_SYS", "EXP_INT_L_1V8", "10k", 0, 0)                   # open-drain INT pulled to the 1.8 V GPIO bank
    c.TP("EXP_P17", 0, 0, "spare P17")
    # board temperature: TMP117 at 0x49 (ADD0 to V+, Table 7-2), -55 to +150 C; 100 nF bypass (sec. 9); thermal pad not
    # soldered (sec. 9), so the footprint has no centre land. ALERT (open drain) to expander P16.
    ic(c, "TMP117", {"5": "3V3_SYS", "4": "3V3_SYS", "2": "GND", "1": "I2C2_SCL", "6": "I2C2_SDA", "3": "TEMP_ALERT_L"},
       "TMP117 (0x49)")
    c.C("3V3_SYS", "GND", "100n", 0, 0)
    c.R("3V3_SYS", "TEMP_ALERT_L", "10k", 0, 0)
    for net, col in (("LED_RUN_L", "green"), ("LED_FLT_L", "red")):
        c.R("3V3_SYS", f"{net}_A", "1k", 0, 0)
        c.LED(net, f"{net}_A", f"LED {col}", 0, 0)
    return c


SHEETS = [("04-ethernet", "Gigabit Ethernet x2 (DP83867)", sheet_eth),
          ("05-usb-hdmi", "USB 3 host x2, USB-C service, HDMI", sheet_usb_hdmi),
          ("06-pcie-m2", "PCIe clocks, M.2 Key-M x2, Key-B, Key-E, nano-SIM", sheet_pcie),
          ("07-canfd", "CAN FD x4, two isolated groups", sheet_can),
          ("08-rs485", "RS485 x8, two isolated groups", sheet_rs485),
          ("09-rs232", "RS232 x2 on the STM32G071 bridge", sheet_rs232),
          ("10-dio", "Isolated DI x8, DO x8, AI option", sheet_dio),
          ("11-housekeeping", "TPM, secure element, RTC, watchdog, expander", sheet_house)]
