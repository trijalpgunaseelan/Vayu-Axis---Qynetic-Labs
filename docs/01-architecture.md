STAGE 1 · VAYU AXIS REV A0 · CONFIDENTIAL

# Architecture pack

Vayu Axis carrier for the Forlinx FET3588J-C SoM (RK3588J, −40 to +85 °C). 13 December 2026, Rev A0.

**SoM:** Forlinx FET3588J-C, chosen 13 December 2026. Order codes from the Forlinx product brief dated 23 November 2026 (`hardware/datasheets/forlinx/`):

| Axis SKU | Order code | RAM / eMMC | Grade | Status |
|---|---|---|---|---|
| Axis 8 | `FET3588J-C+228GSE64GI` | 8 GB LPDDR4 / 64 GB | −40 to +85 °C | Mass production |
| Axis 16 AI | `FET3588J-C+2216GSE128GI` | 16 GB / **128 GB** | −40 to +85 °C | Mass production |

The 16 GB industrial module comes with 128 GB eMMC, not the 64 GB the spec assumed. The Axis 16 AI SKU table needs that change. [CONFIRM a 16 GB / 64 GB code with Forlinx if 64 GB is required.]

**Sources used in this stage**

| Tag | Document | Where |
|---|---|---|
| [FL] | Forlinx OK3588-C User's Hardware Manual V1.6 (pins section 2.5.2; power 2.3.2; carrier circuits 3.5; power table section 5) | docs.forlinx.net; text copy in `docs/evidence/sources/` |
| [FB] | Forlinx FET3588J-C product brief, 23 November 2026 | `hardware/datasheets/forlinx/` |
| [KM] | Linux `rk3588-base-pinctrl.dtsi`, `rk3588-extra-pinctrl.dtsi` (Rockchip copyright), sha256 in `pinctrl.sha256` | `docs/evidence/sources/` |
| [TI-x] | TI datasheets, page 1 features (ISO1042, ISO1044, ISO1228, ISO14xx, ISO164x, ISO774x, TCAN1462-Q1, TCAN4550-Q1) | `hardware/datasheets/ti/` |
| [HL] | Hailo-8 M.2 Key M ET datasheet Rev 2.5 (max 8.25 W), read through a search result only | [CONFIRM: Hailo PDF] |

**Check outputs** (full logs in `docs/evidence/stage1/`):

```
passed   coverage   400 of 400 B2B pins assigned
passed   checks     0 errors
warning  forlinx    Forlinx table lists GPIO3_A2 on ['P4.54', 'P4.56']: one entry is a typo [CONFIRM: Forlinx]
passed   count      RS485 ports (TX+RX+DE): 8 of 8
passed   count      SPI CAN FD controllers (CS+INT): 4 of 4
passed   count      RS232 ports: 2 of 2 on the STM32G071 UART bridge (I2C2, D23), not SoM pins
passed   count      debug UART: UART2_M0 P2.7/P2.9
passed   map_md     400 rows written to docs/01a-som-connector-map.md
warning  budget    worst-case input 64.8 W vs 40 W design point in spec Rev A0
```

---

## 1. SoM connector map

The full 400-pin table is in [`01a-som-connector-map.md`](01a-som-connector-map.md), generated from [`tools/data/som_connector_map.csv`](../tools/data/som_connector_map.csv). Each row cites [FL] section 2.5.2.

How the map is built and checked (`tools/som_mux.py`, then `tools/som_alloc.py`):

1. The 8 Forlinx pin tables are extracted to `tools/data/fet3588_pins.csv`. P1–P4 each hold pins 1–100 exactly once.
2. Each of the 119 GPIO-capable pins is crossed with every mux function the kernel pinctrl files list for it [KM].
3. Each pin gets one carrier net. The script fails if a mux function isn't available on its pin, if a GPIO pin is left unassigned, or if a net lands on two pins.

| Block | Pins | | Block | Pins |
|---|---:|---|---|---:|
| Power and ground (`VCC_DCIN` ×7, GND ×100, control ×4) | 111 | | Ethernet (2 × RGMII + MDIO + PHY reset/IRQ) | 34 |
| PCIe (3.0 ×2 + ×2, 2.0 ×1 + ×1, sideband) | 40 | | USB | 21 |
| CSI FPC build option (2 × 4-lane) | 20 | | RS485 ×8 | 24 |
| CAN FD (2 SPI buses, 4 CS, 4 IRQ) | 14 | | HDMI TX0 | 14 |
| SD, debug, system, security, DIO, reliability | 28 | | Not connected (HDMI RX, HDMI1/eDP1, DSI/DCPHY, spare) | 93 |

**Defects found in the Forlinx table** (open items O13 and O14):
- P4.54 and P4.56 both list `GPIO3_A2`. The kernel puts `gmac1_rxd1` on `GPIO3_B0` [KM], so P4.56's GPIO column is a typo. No effect on the design: the pin is used as RGMII.
- P4.49 `GMAC0_MDC` has no GPIO entry. The kernel `gmac0_miim` group puts it on `GPIO4_C4` [KM].

---

## 2. Serial interface allocation: 4 CAN FD + 8 RS485 + 2 RS232 + debug

The RK3588 has 10 UARTs [FB]. UART2 is the console, which leaves 9. The 8 RS485 ports take native UARTs because their direction control (DE) is timing-critical. The 2 RS232 ports go through an I2C dual-UART expander. All 4 CAN FD ports use external SPI controllers, as decided on 13 December 2026. The SoM's CAN is listed at 1 Mbit/s maximum [FL 2.3.4], so it is left unused.

| Function | Controller / mux [KM] | SoM pins (TX, RX, DE) | IO V | Notes |
|---|---|---|---|---|
| Debug console | UART2_M0 | P2.7, P2.9 | 3.3 | 100 Ω series + TVS, back-feed protection per [FL 3.5.5] |
| RS485-1 | UART0_M0 | P2.5, P2.3, P2.13 (RTS) | 3.3 | |
| RS485-2 | UART1_M1 | P2.45, P2.41, P2.37 (RTS) | 1.8 | |
| RS485-3 | UART3_M0 | P2.35, P2.43, P2.65 (RTS) | 1.8 | |
| RS485-4 | UART4_M1 | P4.15, P4.11, P4.17 (GPIO) | 3.3 | RTS pin not on the SoM |
| RS485-5 | UART5_M1 | P4.31, P4.29, P4.25 (GPIO) | 3.3 | `uart5m1_rtsn` = GPIO2_A3, not on the SoM |
| RS485-6 | UART6_M1 | P2.73, P2.69, P2.77 (RTS) | 1.8 | |
| RS485-7 | UART7_M1 | P4.1, P4.3, P4.33 (GPIO) | 3.3 | `uart7m1_rtsn` is GMAC1_MDC |
| RS485-8 | UART9_M2 | P4.21, P4.23, P4.19 (RTS) | 3.3 | |
| RS232-1, -2 | STM32G071KBT3 UART bridge on I2C2 (D23; was SC16IS752, +85 °C only) | via I2C2, IRQ P1.56 | 3.3 | USART1 and USART2 with RTS/CTS; USART3 spare. Firmware O42 |
| CAN FD 1, 2 | SPI0_M1, CS0 / CS1 | CLK P1.76, MOSI P1.80, MISO P1.82, CS P1.54 / P1.46, IRQ P1.60 / P1.66 | 3.3 | MCP2518FD class |
| CAN FD 3, 4 | SPI2_M1, CS0 / CS1 | CLK P1.70, MOSI P1.64, MISO P1.74, CS P1.72 / P1.48, IRQ P1.78 / P1.50 | 3.3 | MCP2518FD class |
| TPM 2.0 | SPI1_M2 CS0 | CLK P2.39, MOSI P2.33, MISO P2.31, CS P2.61, PIRQ P2.17, RST P2.23 | 1.8 | SLB9672 1.8 V supply option [CONFIRM: Infineon] |
| 8 DI (ISO1228, SPI mode) | SPI1_M2 CS1 | CS P2.57, FAULT P2.59 | 1.8 | ISO1228 VCC1 1.71–5.5 V, SPI and parallel modes [TI-ISO1228 p1] |
| System I2C | I2C2_M0 | SDA P2.1, SCL P2.11 | 3.3 | RTC, SE050, UART bridge (STM32G071, D23), IO expanders (DO drive, M.2 power enables, LEDs), power monitor, temperature sensor |
| HDMI DDC / CEC / HPD | HDMIM0_TX0 | P1.58, P1.68, P1.52, P2.71 | 3.3 / 1.8 | HPD shifted from 5 V to 1.8 V |

Why it works:
- **9 of 10 UARTs used, 1 spare.** UART8 has no free pins because its M0 pins carry SPI chip selects. If a third RS232 port is ever needed, the STM32G071 bridge has USART3 spare on test pads (D23).
- **DE on GPIO for 4 ports.** RS485-4, -5 and -7 have no RTS pin on the SoM; RS485-1, -2, -3, -6 and -8 use RTS as DE. The GPIO-DE ports need Linux `rs485` with `rts-gpios` on the dw-apb-uart driver in the Forlinx 6.1 BSP [CONFIRM: SoM vendor, O15]. Fallback: drive DE by hardware from TX activity, a one-shot per port.
- **ISO1430, not ISO1410.** The ISO1410 is the 500 kbit/s member of its family; the ISO1430 is the 12 Mbit/s half-duplex member in the same 16-pin DW package [TI-ISO14xx table 4]. The RK3588 UART runs up to 4 Mbit/s [FB], so the ISO1430 is needed for "RS485 at full rate". Logic supply is 1.71–5.5 V, so the 1.8 V ports need no level shifter [TI-ISO14xx p1].
- **Mixed 1.8 V / 3.3 V banks.** The SoM exposes no IO supply rail [FL pins]. The carrier makes its own `1V8_SYS` and `3V3_SYS`, both enabled by `CARRIER_BOARD_EN` (3.3 V, 10 kΩ pull-up drive [FL 3.5.1]). That stops the carrier back-feeding SoM IOs before the SoM's rails are up.

> **Decision needed (D5): CAN FD transceiver.** The ISO1042 datasheet says "FD (Flexible Data Rate) up to 5Mbps", and so does the ISO1044 [TI-ISO1042 p1, TI-ISO1044 p1]. The Stage 10 test is 8 Mbit/s over 10 m, which ISO1042-class parts aren't specified for. Two ways forward:
> - **A (recommended):** keep 8 Mbit/s. Per port, use a 2-channel digital isolator (ISO77xx class, 5 kVrms DW [TI-ISO774x p1]) for TXD/RXD plus a TCAN1462V signal-improvement transceiver ("Classical CAN and CAN FD up to 8Mbps", VIO 1.7–5.5 V [TI-TCAN1462 p1]) on the field side, fed from the group's isolated 5 V. It costs one extra IC per port.
> - **B:** keep the integrated ISO1042 and change the Stage 10 test to 5 Mbit/s.
>
> The MCP2518FD's own data-rate limit still needs confirming from Microchip's datasheet [O16]. Its download host is blocked here.

---

## 3. PCIe and USB lane map

The RK3588 PCIe 3.0 PHYs run as 2 × 2 lanes (controller 0 on PHY0, controller 1 on PHY1) [FL 3.5.17]. The 3.0 reference clocks are **inputs only, HCSL** [FL 3.5.17], so the carrier needs a PCIe clock generator. The Forlinx image hangs at boot if those clocks are missing and the device tree still enables PCIe 3.0 [FL section 6 note].

| Lane / PHY | SoM pins | Carrier use | Link | Ref clock |
|---|---|---|---|---|
| PCIe 3.0 PHY0, port 0, lanes 0–1 (controller 0) | P2.34–P2.60 | **M.2 Key-M 2280: Hailo-8 AI** | Gen3 ×2 | carrier clock gen → SoM `PORT0_REFCLK_IN` + slot |
| PCIe 3.0 PHY1, port 1 (B2B names TX2/TX3, RX2/RX3) (controller 1) | P2.4–P2.30 | **M.2 Key-M 2242: NVMe** (screw) | Gen3 ×2 | carrier clock gen → SoM `PORT1_REFCLK_IN` + slot |
| PCIe 2.0 combo PHY1 | P2.64–P2.78 | **M.2 Key-B**: 5G modem PCIe | Gen2 ×1 | SoC `PCIE20_1_REFCLK` output [FL 3.5.17] |
| PCIe 2.0 combo PHY0 | P2.82–P2.96 | **M.2 Key-E**: Wi-Fi (option) | Gen2 ×1 | SoC `PCIE20_0_REFCLK` output |
| Combo PHY2 as USB 3.0 HOST2 + USB 2.0 HOST1 | P2.89–P2.97, P1.92/94 | **USB-A #2** (USB 3.0) | 5 Gbit/s | n/a. HOST2 + HOST1 pairing is [FL 3.5.15] configuration I |
| TYPEC1: USB 3.0 OTG1, SS lane pair 1 + OTG1 USB 2.0 | P1.77–P1.85, P3.4/6 | **USB-A #1** (USB 3.0, host mode) | 5 Gbit/s | n/a |
| TYPEC0: OTG0 USB 2.0 only + VBUSDET | P3.16–P3.20 | **USB-C service / flashing** (device) | 480 Mbit/s | n/a. The only port that can flash firmware [FL 3.5.15] |
| USB 2.0 HOST0 | P1.86/88 | **M.2 Key-B** USB (4G modules need USB) | 480 Mbit/s | n/a |
| HDMI0 TX (TMDS ×4 + SBD) | P1.17–P1.43 | **HDMI** connector | HDMI 2.1 | n/a |
| MIPI CSI0 / CSI1 RX (4 lanes + CLK0 each) | P4.65–P4.92 | **2 × internal CSI FPC** (build option) | | n/a |

Notes:
1. **Key-E has no Bluetooth.** Both USB 2.0 hosts are taken (USB-A #2, Key-B) and no UART is free, so a Key-E card gets PCIe only, i.e. Wi-Fi. [Proposed]
2. **Hailo-8 runs at ×2.** The module is a Gen3 ×4 card; it trains at ×2 here, which halves host bandwidth. Inference throughput at ×2 is [CONFIRM: Hailo, O6].
3. **USB-A #1 lane choice.** It uses TYPEC1 lane pair 1 (SSRX1/SSTX1) with lane swap off, following the USB/DP lane table [FL 3.5.15.1]. Check against the RK3588 hardware design guide before layout [O17].
4. **Clock generator.** 4 HCSL outputs (SoM port 0, SoM port 1, AI slot, NVMe slot), rated −40 °C. Part chosen in Stage 4.

---

## 4. Power tree

> Stage 2 update (13 December 2026): the OR-ing stage is now LM74800-Q1 with back-to-back FETs, the buck-boost is the LM5177, and the hold-up bank is 46.3 V. See [`02-power-front-end.md`](02-power-front-end.md), section 1. The Stage 1 text below is kept as reviewed.

```
 VIN_A 9-36 V ─┬─ fuse ─ TVS ─ LM74700-class ideal diode ─┐
 VIN_B 9-36 V ─┴─ fuse ─ TVS ─ LM74700-class ideal diode ─┴─ VIN_OR ──┬── input monitor ── PWR_FAIL_L (P4.4, GPIO0, IRQ)
                                                                     ├── hold-up bank (33 V boost charger + ideal-diode dump)
                                                                     └── wide-input buck-boost ─ 12V_SOM (VCC_DCIN 5-13 V [FL 2.3.2])
                                                                            ├── SoM VCC_DCIN (7 pins)
                                                                            ├── buck ─ 3V3_M2 (eFuse per slot: AI, NVMe, Key-B, Key-E)
                                                                            ├── buck ─ 5V (USB-A x2 current-limit switches, HDMI 5 V, isolated DC/DCs)
                                                                            └── buck ─ 3V3_SYS (EN = CARRIER_BOARD_EN) ─ LDO ─ 1V8_SYS
 Field side:  8 isolated DC/DC (one per group)  ·  DI powered from the field  ·  DO powered from a separate field L+/M input
```

The SoM accepts 5–13 V, 12 V typical [FL 2.3.2]. The 12 V rail's tolerance plus load-step overshoot must stay below 13 V.

**Budget** (`tools/power_budget.py`, output in `docs/evidence/stage1/power_budget-output.txt`; tags explained in the script header):

| Case | 3V3_M2 W | 3V3_SYS W | 5V W | 12 V out W | P_in W | I_in at 9 V | I_in at 36 V |
|---|---:|---:|---:|---:|---:|---:|---:|
| All loads at max, −40 °C | 21.8 | 2.9 | 13.8 | 54.4 | 61.2 | 6.80 A | 1.70 A |
| All loads at max, +25 °C | 21.2 | 2.9 | 13.8 | 53.9 | 59.9 | 6.65 A | 1.66 A |
| All loads at max, +85 °C | 21.2 | 3.0 | 13.8 | 57.0 | **64.8** | **7.20 A** | 1.80 A |
| After load shed, +85 °C | 5.0 | 3.0 | 4.5 | 28.9 | 32.8 | 3.64 A | 0.91 A |

Converter sizing at +85 °C: 3V3_M2 6.4 A, 3V3_SYS 0.9 A, 5V 2.8 A, 12V 4.75 A.

> **Decision needed (D7): power envelope.** With every load at its maximum (SoM 15 W at +85 °C, Hailo-8 8.25 W [HL], NVMe 5 W, Key-B 5 W, Key-E 3 W, 2 USB-A at 0.9 A, I/O), input is about 65 W. The spec's 40 W design point (12 + 8 + 5 W loads) is only met if loads are limited. Proposal:
> - Size the input protection, OR-ing and buck-boost for **60 W electrical**, so no plug-in combination can brown the board out.
> - Set the **thermal envelope at 25 W sustained** internal dissipation at +70 °C ambient (section 6). Above that, software caps power: SoM DVFS, Hailo duty cycle, modem class.
> - Make Key-B and Key-E mutually exclusive per SKU, which removes about 3 W.

**Hold-up for 100 ms.** On `PWR_FAIL_L` the board sheds the AI card, Key-B, Key-E, USB VBUS and HDMI 5 V, leaving 32.8 W to supply. That is 3.3 J. Bulk capacitance across the 9 V input would need about 146 mF, which isn't practical. **Proposal:** a dedicated bank charged to 33 V by a small boost charger and dumped into the buck-boost input through an ideal diode. It needs ≥ 6.3 mF at 25 °C, or ≥ 9.0 mF allowing for an assumed 30 % capacitance loss at −40 °C (a [CONFIRM] value until the capacitor datasheet). That's roughly 6 × 1.5 mF / 50 V parts. Stage 2 sizes it against real capacitor curves.

---

## 5. Isolation domains

```
                      ┌──────────────────────────── LOGIC DOMAIN (GND = input return) ──────────────────────────┐
  VIN_A/VIN_B ──────▶ │ power front end · SoM · M.2 · USB · HDMI · TPM · SE050 · RTC · watchdog                    │
  9-36 V SELV         │                                                                                           │
                      │  ║ISO-CAN-A║  ║ISO-CAN-B║  ║ISO-485-A║  ║ISO-485-B║  ║ISO-232║  ║ISO-DI║  ║ISO-DO║  ║ISO-AI║   │
                      └──╫─────────╫──╫─────────╫──╫─────────╫──╫─────────╫──╫───────╫──╫──────╫──╫──────╫──╫──────╫───┘
                     CAN1,CAN2   CAN3,CAN4   RS485 1-4   RS485 5-8   RS232 1-2   8 DI     8 DO     4 AI (option)
                     (own GND)   (own GND)   (own GND)   (own GND)   (own GND)  field    field L+/M  (own GND)
  ETH1, ETH2: magnetics barrier (IEEE 802.3), Bob Smith termination to chassis/FE
  Chassis / FE: DIN clip + FE terminal; logic GND to FE through an RC network (Stage 7)
```

- **8 isolated groups.** Each has its own isolated DC/DC, and ports within a group share a field ground. The spec says "2.5–3 kVrms per group". Per-port isolation for 12 serial ports would need 12 DC/DCs and doesn't fit 120 × 90 mm (section 7).
- **Isolation here is functional, not safety.** Every circuit is ES1/SELV (≤ 60 V DC), so IEC 62368-1 asks for no basic or reinforced insulation between them. The barriers exist for ground loops, common-mode surge and IEC 61131-2 isolated I/O. The parts chosen are rated 5 kVrms [TI p1 of ISO1042 / ISO14xx / ISO774x] or 3 kVrms (ISO164x in D-8) [TI-ISO164x p1].

**Creepage and clearance targets** (design targets, to be confirmed by the cert lab against IEC 60664-1 and IEC 61131-2; open item O9):

| Barrier | Clearance (air) | Creepage (surface) | Inner layers | How |
|---|---|---|---|---|
| Group ↔ logic | ≥ 3.0 mm | ≥ 4.0 mm | ≥ 3.0 mm copper-to-copper | Wide-body (16-pin DW) isolators and transformers straddle a keep-out. Milled slot where creepage is short |
| Group ↔ group | ≥ 3.0 mm | ≥ 4.0 mm | ≥ 3.0 mm | Same |
| Ethernet line side ↔ logic | ≥ 2.0 mm | ≥ 2.5 mm | ≥ 2.0 mm | Magjack internal barrier + PCB keep-out |
| Within a group (≤ 36 V) | IPC-2221 | IPC-2221 | IPC-2221 | Normal spacing |

The targets are set so a **3 kVrms, 60 s** hipot (4.24 kV peak) passes with margin, without counting the Humiseal 1A33 coating. IEC 60664-3 allows coating credit only for a qualified process. Exact table values from IEC 60664-1 (overvoltage category, pollution degree 2, material group) are listed for the cert lab to confirm. I don't have the standard text, so I don't quote it.

---

## 6. Thermal path

```
RK3588J die ─▶ SoM top surface ─▶ gap pad ─▶ aluminium boss on the enclosure lid ─▶ finned lid ─▶ cabinet air
Hailo-8 (M.2 2280, top side next to the SoM) ─▶ gap pad ─▶ second boss on the lid
NVMe 2242, Key-B modem (bottom side) ─▶ gap pad ─▶ base plate / DIN side
```

- **SoM on the carrier's top side.** It sits 4.92 mm high when mated [FL 2.2]. Fix it with M2 anti-loosening screws at 0.15 N·m in the four 2.2 mm holes, the configuration Forlinx tested to IEC 60068-2-6 (10–150 Hz, 5 g, 0.35 mm) [FL 2.6.2]. Forlinx's own heatsink is 38 × 38 × 23 mm with an insulating thermal pad [FL 3.2]; the enclosure boss replaces it.
- **Pad estimate.** A 38 × 38 mm, 1.0 mm, 3 W/m·K gap pad adds R = t / (k·A) ≈ 0.23 K/W, about 3 K at 12 W. That's small next to enclosure-to-air.
- **Enclosure-to-air estimate.** Assuming natural convection plus radiation from a black anodised finned surface at h ≈ 10 W/m²·K (an assumption to be verified by CFD in Stage 9), with a 15 K surface rise at +70 °C ambient:
  - 25 W needs about 0.17 m² of effective surface.
  - 55 W needs about 0.37 m².
- **Risk: full load at +70 °C isn't credible fanless in a DIN-rail housing.** Hence the 25 W thermal envelope in D7.
- **Open data.**
  - The SoM's −40 to +85 °C rating is "Operating Environment" [FL 2.3.3]: ambient around the SoM, not case.
  - RK3588J junction limit and θJC aren't in the Forlinx documents [CONFIRM: Rockchip / Forlinx, O18].
  - The spec's "+85 °C with throttling" can only be judged once those numbers are known.

---

## 7. Board area check (120 × 90 mm = 10,800 mm² per side)

| Item | Area | Side |
|---|---:|---|
| SoM 68 × 50 mm [FL 2.2] | 3,400 mm² | top |
| M.2 2280 AI card, 22 × 80 mm | 1,760 mm² | top |
| M.2 2242 NVMe, 22 × 42 mm | 924 mm² | bottom |
| M.2 Key-B 3042, 30 × 42 mm | 1,260 mm² | bottom |
| M.2 Key-E 2230, 22 × 30 mm | 660 mm² | bottom, may overlap Key-B footprint as alternates |
| 8 isolated groups, ~20 × 25 mm each (isolators, DC/DC, TVS, termination) | ~4,000 mm² | top + bottom |
| Power front end + hold-up bank | ~2,000 mm² | top |
| Edge connectors | | all edges |

**Edge length.**
- Field I/O needs about 76 terminal poles: CAN 4 × 3, RS485 8 × 3, RS232 2 × 3, DI 8 + 2, DO 8 + 2, power 2 × 2 + FE, AI 4 × 2 + 1.
- At 3.5 mm pitch that's about 270 mm single-level, or 135 mm with **two-level pluggable blocks** [Proposed].
- 2 RJ45, 2 USB-A (stacked), HDMI, USB-C and SIM add about 70 mm.
- The 420 mm perimeter fits this only with two-level blocks on both long edges. **Area is the second-largest risk after thermal.** Stage 5 placement will show whether the analog-input option still fits.

---

## 8. Decisions for this gate

| # | Decision | Recommendation |
|---|---|---|
| D2 | All 4 CAN FD via SPI controllers | **Done**, approved 13 December 2026 |
| D3 | RS232 on an I2C UART bridge; part changed by D23 to an STM32G071 | Yes: no native UART left |
| D5 | CAN FD transceiver for 8 Mbit/s | A: digital isolator + TCAN1462V per port |
| D6 | RS485 transceiver | ISO1430 (12 Mbit/s) instead of ISO1410 (500 kbit/s) |
| D7 | Power envelope | 60 W electrical, 25 W sustained thermal, Key-B / Key-E exclusive per SKU |
| D8 | Key-E without Bluetooth; USB-C service port USB 2.0 device-only | Yes |
| D9 | Isolation per group (8 groups), not per port | Yes, matches the spec wording |
| D10 | Axis 16 AI eMMC becomes 128 GB (Forlinx order code) | Accept, or ask Forlinx for a 64 GB code |

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
