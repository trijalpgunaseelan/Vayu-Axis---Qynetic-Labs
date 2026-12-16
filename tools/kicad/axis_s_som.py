# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Sheet 3: FET3588J-C SoM, four 100-pin board-to-board connectors (P1-P4), boot and service pads.

Pin names and carrier nets come from tools/data/som_connector_map.csv (Stage 1, from the Forlinx OK3588-C hardware
manual V1.6 sec. 2.5.2), so every SoM pin here matches the reviewed allocation one for one. Changes made in Stage 4
(D27, D28) are applied in RENAME below and listed in docs/04-schematic.md.
The connector footprint is blocked on the Forlinx drawing (O4); the symbols carry an empty footprint until then.
"""
import csv
from schlib import custom_symbol
from axis_common import Ctx, ROOT, R0402, C0402, vsym, V

MAP = ROOT / "tools" / "data" / "som_connector_map.csv"
# Stage 4 net changes on the SoM side
RENAME = {"VCC12_SOM": "12V_SOM"}
# D28: CSI FPC build option deferred (no camera module chosen, its FPC pinout is module-specific): pins left open
NC_PREFIX = ("CSI_FPC_",)


def som_rows():
    rows = list(csv.DictReader(open(MAP)))
    out = {}
    for r in rows:
        net = RENAME.get(r["carrier_net"], r["carrier_net"])
        if net.startswith(NC_PREFIX):
            net = "NC"
        out.setdefault(r["conn"], []).append((int(r["pin"]), r["som_signal"], net))
    return out


def som_symbol(conn, rows):
    rows = sorted(rows)
    left = [(str(p), nm.split("/")[0][:28], "passive") for p, nm, _ in rows if p % 2]
    right = [(str(p), nm.split("/")[0][:28], "passive") for p, nm, _ in rows if not p % 2]
    name = f"FET3588J-C_{conn}"
    return (f"VayuAxisMain:{name}", custom_symbol(name, "P", left, right, "", "Forlinx OK3588-C hardware manual V1.6 sec. 2.5.2",
                                              body_w=55.88))


def sheet_som(s):
    c = Ctx(s, 3)
    rows = som_rows()
    for i, conn in enumerate(("P1", "P2", "P3", "P4")):
        sym = som_symbol(conn, rows[conn])
        nets = {str(p): net for p, _, net in rows[conn]}
        s.add(f"{conn}", sym, 60 + i * 110, 160, nets, f"FET3588J-C {conn} (100-pin, 0.4 mm)", "",
              "Forlinx FET3588J-C+228GSE64GI (Axis 8) / +2216GSE128GI (Axis 16 AI); carrier receptacle MPN [O4]",
              extra={"Stage3": "B2B receptacle footprint and MPN blocked on the Forlinx drawing (O4)"})
        c.todo(conn, "Forlinx B2B receptacle (4 x 100-pin, 0.4 mm, 1.5 mm mated)", "MPN, drawing, SoM DXF (O4)")
    # ---- boot and service: the SoM pulls BOOT_SARADC_IN0 and SARADC_VIN1 up with 10 k, RESET_L / PWRON_L are key inputs
    # [FL sec. 4.x: 'BOOT_SARADC_IN0 on SoM is 10K pull-up ... connects BOOT_SARADC_IN0 to GND by the touch key to achieve
    # Maskrom mode'; 'SARADC_VIN1 ... short circuit to the ground' for recovery; RESET_L and PWRON_L 'connected to the key'].
    # Rev A uses pad pairs (shorted with tweezers or the production fixture) instead of tactile switches: no switch rated
    # to -40 C has been chosen, and a sealed box has no buttons.
    y = 330
    for i, (net, what) in enumerate((("BOOT_SARADC", "MASKROM (short to GND)"), ("RECOVERY_KEY", "RECOVERY (short to GND)"),
                                      ("SOM_RESET_L", "RESET (short to GND)"), ("SOM_PWRON_L", "PWRON (short to GND)"))):
        c.TP(net, 40 + 30 * i, y, what)
        c.TP("GND", 50 + 30 * i, y, "GND for " + what.split()[0])
    # ---- board ID: 1.8 V divider into SARADC (Rev A0 = mid-scale); the SoC ADC range is 1.8 V
    c.R("1V8_SYS", "BOARD_ID_ADC", "100k", 170, y, R0402)
    c.R("BOARD_ID_ADC", "GND", "100k", 182, y, R0402)
    c.C("BOARD_ID_ADC", "GND", "100n", 194, y, C0402)
    # ---- D27: no microSD socket on Rev A (no holder rated to -40 C found; Hirose DM3AT -25 C). SDMMC_DET held high so the
    # SoC brings SDMMC pins up as ARM JTAG [FL 3.5.4]: SD_D2 = JTAG_TCK_M0, SD_D3 = JTAG_TMS_M0 [FL pin table]; all to pads.
    c.R("1V8_SYS", "SD_DET_L", "10k", 210, y, R0402)
    for i, (net, what) in enumerate((("SD_D3", "JTAG_TMS"), ("SD_D2", "JTAG_TCK"), ("SD_D0", "SD_D0"), ("SD_D1", "SD_D1"),
                                      ("SD_CLK", "SD_CLK"), ("SD_CMD", "SD_CMD"))):
        c.TP(net, 230 + 10 * i, y, what)
    # ---- debug console UART2 (3.3 V): 100 ohm series and ESD at the pads, back-feed protection per [FL 3.5.5]
    c.R("DBG_UART2_TX", "DBG_TX_PAD", "100", 300, y, R0402)
    c.R("DBG_RX_PAD", "DBG_UART2_RX", "100", 312, y, R0402)
    u = c.ref("U")
    s.add(u, vsym("TPD2E2U06"), 330, y, {"1": "NC", "2": "NC", "3": "DBG_TX_PAD", "4": "GND", "5": "DBG_RX_PAD"},
          "TPD2E2U06", V + "TI_DRL0005A_SOT-5X3", "TI TPD2E2U06DRLR")
    for i, net in enumerate(("DBG_TX_PAD", "DBG_RX_PAD", "GND")):
        c.TP(net, 350 + 10 * i, y, "DEBUG " + ("TX", "RX", "GND")[i])
    return c
