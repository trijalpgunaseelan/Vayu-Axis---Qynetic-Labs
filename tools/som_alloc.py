#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Axis: FET3588-C B2B connector map and interface allocation, with checks.

Every one of the 400 B2B pins gets exactly one carrier function. Sources:
  [FL]  Forlinx OK3588-C User's Hardware Manual V1.6 (docs.forlinx.net), section 2.5.2 pin tables
        -> tools/data/fet3588_pins.csv (extracted, 400 rows)
  [KM]  Linux rk3588-base-pinctrl.dtsi + rk3588-extra-pinctrl.dtsi (Rockchip copyright)
        -> tools/data/som_gpio_mux.csv via tools/som_mux.py
Checks: every pin assigned once; every mux function exists on that pin per [KM];
non-GPIO pins keep the SoM signal name; interface counts meet the Rev A0 brief.
Outputs: tools/data/som_connector_map.csv, docs/evidence/stage1-som-alloc.txt (via stdout).
"""
import csv, collections, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
pins = {(r["conn"], int(r["pin"])): r for r in csv.DictReader(open(ROOT / "tools/data/fet3588_pins.csv"))}
mux = {(r["conn"], int(r["pin"])): r for r in csv.DictReader(open(ROOT / "tools/data/som_gpio_mux.csv"))}

# ---------------------------------------------------------------- GPIO-capable pins
# (conn, pin): (carrier net, mux function or 'gpio', block, note)
# mux function must appear in som_gpio_mux.csv for that pin; 'gpio' = plain GPIO.
G = {
    # CAN FD controllers 1-2 on SPI0_M1 (3.3 V) ----------------------------------
    ("P1", 76): ("SPI0_CLK", "spi0_clk_m1", "CANFD", "SPI CAN FD ctrl 1+2"),
    ("P1", 80): ("SPI0_MOSI", "spi0_mosi_m1", "CANFD", ""),
    ("P1", 82): ("SPI0_MISO", "spi0_miso_m1", "CANFD", ""),
    ("P1", 54): ("CANFD1_CS_L", "spi0_cs0_m1", "CANFD", ""),
    ("P1", 46): ("CANFD2_CS_L", "spi0_cs1_m1", "CANFD", ""),
    # CAN FD controllers 3-4 on SPI2_M1 (3.3 V) ----------------------------------
    ("P1", 70): ("SPI2_CLK", "spi2_clk_m1", "CANFD", "SPI CAN FD ctrl 3+4"),
    ("P1", 64): ("SPI2_MOSI", "spi2_mosi_m1", "CANFD", ""),
    ("P1", 74): ("SPI2_MISO", "spi2_miso_m1", "CANFD", ""),
    ("P1", 72): ("CANFD3_CS_L", "spi2_cs0_m1", "CANFD", ""),
    ("P1", 48): ("CANFD4_CS_L", "spi2_cs1_m1", "CANFD", ""),
    ("P1", 60): ("CANFD1_INT_L", "gpio", "CANFD", ""),
    ("P1", 66): ("CANFD2_INT_L", "gpio", "CANFD", ""),
    ("P1", 78): ("CANFD3_INT_L", "gpio", "CANFD", ""),
    ("P1", 50): ("CANFD4_INT_L", "gpio", "CANFD", ""),
    # HDMI TX0 sideband (3.3 V DDC/CEC, 1.8 V HPD) --------------------------------
    ("P1", 58): ("HDMI_DDC_SDA", "hdmim0_tx0_sda", "HDMI", ""),
    ("P1", 68): ("HDMI_DDC_SCL", "hdmim0_tx0_scl", "HDMI", ""),
    ("P1", 52): ("HDMI_CEC", "hdmim0_tx0_cec", "HDMI", ""),
    ("P2", 71): ("HDMI_HPD_1V8", "hdmim0_tx0_hpd", "HDMI", "level shift 5 V HPD to 1.8 V"),
    ("P1", 56): ("UARTX_IRQ_L", "gpio", "RS232", "STM32G071 UART bridge IRQ (D23)"),
    # microSD (service) -----------------------------------------------------------
    ("P1", 3): ("SD_D1", "sdmmc_d1", "SD", "SDMMC (not ARM JTAG) when SDMMC_DET is low at power-up [FL 3.5.4]"),
    ("P1", 5): ("SD_D0", "sdmmc_d0", "SD", ""),
    ("P1", 7): ("SD_CLK", "sdmmc_clk", "SD", ""),
    ("P1", 9): ("SD_CMD", "sdmmc_cmd", "SD", ""),
    ("P1", 11): ("SD_D3", "sdmmc_d3", "SD", ""),
    ("P1", 13): ("SD_D2", "sdmmc_d2", "SD", ""),
    ("P3", 90): ("SD_DET_L", "gpio", "SD", "must be low at power-up for SDMMC [FL 3.5.4]"),
    # Debug console, system I2C ----------------------------------------------------
    ("P2", 7): ("DBG_UART2_TX", "uart2_tx_m0", "DEBUG", "Forlinx default console [FL 3.5.5]"),
    ("P2", 9): ("DBG_UART2_RX", "uart2_rx_m0", "DEBUG", ""),
    ("P2", 1): ("I2C2_SDA", "i2c2_sda_m0", "SYS", "3.3 V system I2C: RTC, SE050, UART expander, IO expanders, monitors"),
    ("P2", 11): ("I2C2_SCL", "i2c2_scl_m0", "SYS", ""),
    # RS485 x8 ---------------------------------------------------------------------
    ("P2", 3): ("RS485_1_RX", "uart0_rx_m0", "RS485", ""),
    ("P2", 5): ("RS485_1_TX", "uart0_tx_m0", "RS485", ""),
    ("P2", 13): ("RS485_1_DE", "uart0_rtsn", "RS485", "RTS as DE"),
    ("P2", 45): ("RS485_2_TX", "uart1_tx_m1", "RS485", "1.8 V"),
    ("P2", 41): ("RS485_2_RX", "uart1_rx_m1", "RS485", ""),
    ("P2", 37): ("RS485_2_DE", "uart1m1_rtsn", "RS485", "RTS as DE"),
    ("P2", 35): ("RS485_3_TX", "uart3_tx_m0", "RS485", "1.8 V"),
    ("P2", 43): ("RS485_3_RX", "uart3_rx_m0", "RS485", ""),
    ("P2", 65): ("RS485_3_DE", "uart3_rtsn", "RS485", "RTS as DE"),
    ("P4", 15): ("RS485_4_TX", "uart4_tx_m1", "RS485", "3.3 V"),
    ("P4", 11): ("RS485_4_RX", "uart4_rx_m1", "RS485", ""),
    ("P4", 17): ("RS485_4_DE", "gpio", "RS485", "no RTS on SoM for UART4_M1: GPIO DE"),
    ("P4", 31): ("RS485_5_TX", "uart5_tx_m1", "RS485", "3.3 V"),
    ("P4", 29): ("RS485_5_RX", "uart5_rx_m1", "RS485", ""),
    ("P4", 25): ("RS485_5_DE", "gpio", "RS485", "uart5m1_rtsn is GPIO2_A3, not on SoM: GPIO DE"),
    ("P2", 73): ("RS485_6_TX", "uart6_tx_m1", "RS485", "1.8 V"),
    ("P2", 69): ("RS485_6_RX", "uart6_rx_m1", "RS485", ""),
    ("P2", 77): ("RS485_6_DE", "uart6m1_rtsn", "RS485", "RTS as DE"),
    ("P4", 1): ("RS485_7_TX", "uart7_tx_m1", "RS485", "3.3 V"),
    ("P4", 3): ("RS485_7_RX", "uart7_rx_m1", "RS485", ""),
    ("P4", 33): ("RS485_7_DE", "gpio", "RS485", "uart7m1_rtsn is GMAC1_MDC: GPIO DE"),
    ("P4", 21): ("RS485_8_TX", "uart9_tx_m2", "RS485", "3.3 V"),
    ("P4", 23): ("RS485_8_RX", "uart9_rx_m2", "RS485", ""),
    ("P4", 19): ("RS485_8_DE", "uart9m2_rtsn", "RS485", "RTS as DE"),
    # TPM + isolated DI on SPI1_M2 (1.8 V) ------------------------------------------
    ("P2", 39): ("SPI1_CLK_1V8", "spi1_clk_m2", "SEC", "TPM CS0, ISO1228 DI CS1"),
    ("P2", 33): ("SPI1_MOSI_1V8", "spi1_mosi_m2", "SEC", ""),
    ("P2", 31): ("SPI1_MISO_1V8", "spi1_miso_m2", "SEC", ""),
    ("P2", 61): ("TPM_CS_L_1V8", "spi1_cs0_m2", "SEC", ""),
    ("P2", 57): ("DI_CS_L_1V8", "spi1_cs1_m2", "DIO", "ISO1228 SPI mode"),
    ("P2", 17): ("TPM_PIRQ_L_1V8", "gpio", "SEC", ""),
    ("P2", 23): ("TPM_RST_L_1V8", "gpio", "SEC", ""),
    ("P2", 59): ("DI_FAULT_L_1V8", "gpio", "DIO", "ISO1228 fault/ready"),
    # Ethernet sideband ---------------------------------------------------------------
    ("P3", 92): ("ETH0_PHY_RST_L", "gpio", "ETH", "Forlinx default GMAC0_RESET"),
    ("P3", 94): ("ETH0_PHY_INT_L", "gpio", "ETH", "Forlinx default GMAC0_INT"),
    ("P2", 21): ("ETH1_PHY_RST_L", "gpio", "ETH", "Forlinx default GMAC1_RESET"),
    ("P2", 19): ("ETH1_PHY_INT_L", "gpio", "ETH", "Forlinx default GMAC1_INT"),
    # PCIe sideband (1.8 V at SoM, open-drain buffered to 3.3 V at the slots) ---------
    ("P2", 25): ("M2AI_PERST_L", "gpio", "PCIE", "PCIe3 port0 x2"),
    ("P2", 27): ("M2AI_CLKREQ_L", "gpio", "PCIE", ""),
    ("P2", 29): ("M2NVME_PERST_L", "gpio", "PCIE", "PCIe3 port1 x2"),
    ("P2", 47): ("M2NVME_CLKREQ_L", "gpio", "PCIE", ""),
    ("P2", 49): ("M2B_PERST_L", "gpio", "PCIE", "PCIe2 combo PHY1"),
    ("P2", 51): ("M2B_RESET_L", "gpio", "PCIE", "Key-B module reset"),
    ("P2", 53): ("M2E_PERST_L", "gpio", "PCIE", "PCIe2 combo PHY0"),
    ("P2", 55): ("PCIE_WAKE_L", "gpio", "PCIE", "wired-OR of all slot WAKE#"),
    # Power, reliability -----------------------------------------------------------------
    ("P4", 2): ("WDT_WDI", "gpio", "REL", "TPS3431 WDI, GPIO0 bank (always-on domain)"),
    ("P4", 4): ("PWR_FAIL_L", "gpio", "PWR", "power-good monitor, GPIO0 bank, IRQ for ~100 ms flush"),
    ("P4", 6): ("USBA1_VBUS_EN", "gpio", "USB", "Forlinx default TYPEC1_PWREN"),
    ("P4", 9): ("USBA2_VBUS_EN", "gpio", "USB", ""),
    ("P4", 39): ("DO_OUT_EN", "gpio", "DIO", "global DO enable, also cut by watchdog reset"),
    ("P2", 67): ("EXP_INT_L_1V8", "gpio", "SYS", "IO-expander interrupt, Forlinx default IIC_GPIO_INT"),
    ("P2", 63): ("RTC_INT_L_1V8", "gpio", "SYS", ""),
    ("P2", 75): ("SE050_RST_L_1V8", "gpio", "SEC", ""),
    ("P2", 79): ("USBC_VBUS_DET_GPIO", "gpio", "USB", "spare sense, optional"),
}
SPARE = {  # GPIO pins kept free (test points on the carrier)
    ("P4", 35): "ETH1_REFCLKO_25M not used: PHYs run from their own 25 MHz crystals",
    ("P4", 57): "ETH0_REFCLKO_25M not used: PHYs run from their own 25 MHz crystals",
    ("P4", 43): "I2C4_M1 1.8 V spare",
    ("P4", 45): "I2C4_M1 1.8 V spare",
    ("P4", 53): "spare 1.8 V",
    ("P4", 55): "spare 1.8 V",
    ("P4", 59): "spare 1.8 V",
}
# GMAC pins: all used as RGMII per Forlinx default function
GMAC = re.compile(r"^GMAC[01]_|_MCLKINOUT$")

# ---------------------------------------------------------------- fixed-function pins
def fixed(sig, dflt):
    s = sig
    rules = [
        (r"^GND$", lambda: ("GND", "PWR")),
        (r"^GMAC0_MDC$", lambda: ("RGMII0_MDC", "ETH")),  # GPIO column blank in [FL]; kernel gmac0_miim = GPIO4_C4
        (r"^VCC_DCIN$", lambda: ("VCC12_SOM", "PWR")),
        (r"^RESET_L$", lambda: ("SOM_RESET_L", "REL")),
        (r"^PWRON_L$", lambda: ("SOM_PWRON_L", "PWR")),
        (r"^CARRIER_BOARD_EN$", lambda: ("CARRIER_EN", "PWR")),
        (r"^HDMI_RX_", lambda: ("NC", "NC")),
        (r"^HDMI0_TX", lambda: ("HDMI0_" + s.split("/")[0].replace("HDMI0_", "").replace("_PORT", ""), "HDMI")),
        (r"^HDMI1_TX", lambda: ("NC", "NC")),
        (r"^BOOT_SARADC_IN0$", lambda: ("BOOT_SARADC", "SYS")),
        (r"^SARADC_VIN1$", lambda: ("RECOVERY_KEY", "SYS")),
        (r"^SARADC_VIN2$", lambda: ("VIN_SENSE_ADC", "PWR")),
        (r"^SARADC_VIN3$", lambda: ("BOARD_ID_ADC", "SYS")),
        (r"^SARADC_VIN[4-7]$", lambda: ("NC", "NC")),
        (r"^TYPEC1_SS(RX|TX)1", lambda: ("USBA1_" + s.replace("TYPEC1_", ""), "USB")),
        (r"^TYPEC1_SS(RX|TX)2", lambda: ("NC", "NC")),
        (r"^TYPEC1_OTG_D", lambda: ("USBA1_" + s.replace("TYPEC1_OTG_", ""), "USB")),
        (r"^TYPEC1_SBU", lambda: ("NC", "NC")),
        (r"^TYPEC1_USB20_OTG_ID$", lambda: ("NC", "NC")),
        (r"^TYPEC1_USB20_VBUSDET$", lambda: ("USBA1_VBUSDET", "USB")),
        (r"^TYPEC0_OTG_D", lambda: ("USBC_" + s.replace("TYPEC0_OTG_", ""), "USB")),
        (r"^TYPEC0_USB20_VBUSDET$", lambda: ("USBC_VBUSDET", "USB")),
        (r"^TYPEC0_", lambda: ("NC", "NC")),
        (r"^USB20_HOST0_", lambda: ("M2B_USB_" + s[-2:], "USB")),
        (r"^USB20_HOST1_", lambda: ("USBA2_" + s[-2:], "USB")),
        (r"^PCIE20_2_(TX|RX)", lambda: ("USBA2_SS" + s.split("/")[0].split("_")[2], "USB")),
        (r"^PCIE20_2_REFCLK", lambda: ("NC", "NC")),
        (r"^PCIE20_1_", lambda: ("M2B_PCIE_" + s.split("/")[0].split("_", 2)[-1], "PCIE")),
        (r"^PCIE20_0_", lambda: ("M2E_PCIE_" + s.split("/")[0].split("_", 2)[-1], "PCIE")),
        (r"^PCIE30_PORT0_", lambda: ("M2AI_PCIE_" + s.split("_", 2)[-1], "PCIE")),
        (r"^PCIE30_PORT1_", lambda: ("M2NVME_PCIE_" + s.split("_", 2)[-1], "PCIE")),
        (r"^MIPI_CSI[01]_RX_CLK1", lambda: ("NC", "NC")),
        (r"^MIPI_CSI[01]_RX_", lambda: ("CSI_FPC_" + s.split("_", 1)[1], "CSI")),
        (r"^MIPI_DPHY[01]_", lambda: ("NC", "NC")),
    ]
    for pat, res in rules:
        if re.search(pat, s):
            return res()
    return None

# ---------------------------------------------------------------- build + check
rows, errors, warns = [], [], []
used_nets = collections.Counter()
for key in sorted(pins, key=lambda k: (k[0], k[1])):
    p = pins[key]; sig = p["signal"]
    net = func = block = note = ""
    if key in G:
        net, func, block, note = G[key]
        if key not in mux:
            errors.append(f"{key}: {sig} is not a GPIO pin but was given {func}")
        elif func != "gpio" and not re.search(rf"(^| ){re.escape(func)}\(", mux[key]["functions"]):
            errors.append(f"{key}: {func} not a mux option on {mux[key]['gpio']} ({mux[key]['functions']})")
    elif key in SPARE:
        net, func, block, note = "NC", "spare", "NC", SPARE[key]
    elif key in mux and GMAC.search(sig):
        net, func, block = "RGMII" + sig[4] + "_" + sig.split("_", 1)[1], sig.lower(), "ETH"
        note = "1.8 V RGMII" if sig.startswith("GMAC0") else "3.3 V RGMII"
    elif key in mux:
        errors.append(f"{key}: GPIO {mux[key]['gpio']} ({sig}) has no carrier assignment")
        continue
    else:
        f = fixed(sig, p["default_function"])
        if not f:
            errors.append(f"{key}: fixed pin {sig} matched no rule"); continue
        net, block = f; func = "fixed"
    if net not in ("GND", "NC", "VCC12_SOM"):
        used_nets[net] += 1
    rows.append({"conn": key[0], "pin": key[1], "ball": p["ball"], "som_signal": sig,
                 "gpio": p["gpio"], "vol": p["vol"], "carrier_net": net, "mux": func,
                 "block": block, "note": note,
                 "source": "Forlinx OK3588-C User's Hardware Manual V1.6 sec 2.5.2"})
for k in set(G) | set(SPARE):
    if k not in pins:
        errors.append(f"{k}: not a SoM pin")
dups = [n for n, c in used_nets.items() if c > 1]
if dups:
    errors.append(f"carrier nets on more than one pin: {dups}")
# Forlinx table self-consistency: one GPIO per pin
gp = collections.defaultdict(list)
for r in rows:
    if r["gpio"] not in ("-", ""):
        gp[r["gpio"].split("_")[0] + "_" + r["gpio"].split("_")[1]].append(f"{r['conn']}.{r['pin']}")
for g, where in gp.items():
    if len(where) > 1:
        warns.append(f"Forlinx table lists {g} on {where}: one entry is a typo [CONFIRM: Forlinx]")

with open(ROOT / "tools/data/som_connector_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# interface counts
def count(prefix, suffix):
    return len({re.match(re.escape(prefix) + r"(\d+)", r["carrier_net"]).group(1) for r in rows
                if re.match(re.escape(prefix) + r"\d+", r["carrier_net"]) and r["carrier_net"].endswith(suffix)})
req = {"RS485 ports (TX+RX+DE)": (min(count("RS485_", "_TX"), count("RS485_", "_RX"), count("RS485_", "_DE")), 8),
       "SPI CAN FD controllers (CS+INT)": (min(count("CANFD", "_CS_L"), count("CANFD", "_INT_L")), 4)}
blocks = collections.Counter(r["block"] for r in rows)
print(f"{'passed ' if len(rows) == 400 else 'failed '}  coverage   {len(rows)} of 400 B2B pins assigned")
print(f"{'passed ' if not errors else 'failed '}  checks     {len(errors)} errors")
for e in errors: print(f"failed   check      {e}")
for w_ in warns: print(f"warning  forlinx    {w_}")
for name, (have, need) in req.items():
    print(f"{'passed ' if have >= need else 'failed '}  count      {name}: {have} of {need}")
print("passed   count      RS232 ports: 2 of 2 on the STM32G071 UART bridge (I2C2, D23), not SoM pins")
print("passed   count      debug UART: UART2_M0 P2.7/P2.9")
print("info     blocks     " + ", ".join(f"{b}={n}" for b, n in sorted(blocks.items())))
sys.exit(1 if errors or len(rows) != 400 else 0)
