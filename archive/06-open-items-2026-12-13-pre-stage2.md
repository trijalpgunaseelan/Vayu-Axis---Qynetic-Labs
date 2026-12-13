OPEN ITEMS · VAYU AXIS REV A0 · CONFIDENTIAL

# Vayu Axis: decisions, risks and open items

Last updated: 13 December 2026 (Stage 1). Each item names who must answer it.

## 1. Decisions

| # | Item | Status | Decided by |
|---|---|---|---|
| D1 | SoM: Forlinx FET3588J-C (RK3588J) | **Decided** 13 December 2026 | Trijal |
| D2 | All 4 CAN FD on external SPI controllers (SoC CAN unused) | **Decided** 13 December 2026 | Trijal |
| D3 | RS232 x2 on an SC16IS752 I2C dual UART | Proposed in Stage 1 | Trijal |
| D4 | [Proposed] items in spec Rev A0 accepted as defaults | Per the brief | Trijal |
| D5 | CAN FD transceiver: digital isolator + TCAN1462V (8 Mbit/s) instead of ISO1042 (5 Mbit/s) | Proposed in Stage 1 | Trijal |
| D6 | RS485: ISO1430 (12 Mbit/s) instead of ISO1410 (500 kbit/s) | Proposed in Stage 1 | Trijal |
| D7 | Power: 60 W electrical design, 25 W sustained thermal envelope, Key-B / Key-E exclusive per SKU | Proposed in Stage 1 | Trijal |
| D8 | Key-E is PCIe-only (no Bluetooth); USB-C service port is USB 2.0 device-only | Proposed in Stage 1 | Trijal |
| D9 | Isolation per group: 8 groups | Proposed in Stage 1 | Trijal |
| D10 | Axis 16 AI ships with 128 GB eMMC (FET3588J-C+2216GSE128GI) | Proposed in Stage 1 | Trijal |

## 2. Open items

| # | Question | Who answers | Blocks |
|---|---|---|---|
| O1 | ~~FET3588-C pin definition~~: found in the public OK3588-C User's Hardware Manual V1.6. Still needed: OK3588-C carrier schematic PDF and the SoM DXF | SoM vendor (Forlinx) | Stages 3–4 |
| O2 | ~~RK3588J order codes~~: in the 23 November 2026 brief. Still open: a 16 GB / 64 GB code if 128 GB is not wanted | SoM vendor (Forlinx) | D10 |
| O3 | Written 10-year supply commitment; price at 100 and 1K | SoM vendor (Forlinx) | BOM (Stage 7) |
| O4 | B2B connector MPNs (SoM and carrier side); the connector drawing in the manual is an image only | SoM vendor (Forlinx) | Stage 3 |
| O5 | RK3588J on-chip CAN FD: no longer needed after D2 | Rockchip | closed |
| O6 | Industrial-grade Hailo-8 M.2: datasheet PDF (8.25 W max read via search only), Key-M 2280 −40 °C qualification, throughput at Gen3 ×2, India price, 500-unit MOQ | Hailo | AI slot, BOM |
| O7 | −40 °C rated 4G/5G M.2 Key-B module and its peak current | Cellular module vendor | Key-B power |
| O8 | 6–8 layer stack-up and impedance for the carrier | PCB fab (JLC) | Stage 5 |
| O9 | Confirm creepage and clearance targets (sec. 5 of 01-architecture) against IEC 60664-1 / IEC 61131-2; surge, EFT and CS test levels for DC power, I/O and Ethernet ports under IEC 61000-6-2; IEC 62368-1 and BIS scope | Cert lab | Stages 5–7 |
| O10 | Advantech ROM-6881: closed (Forlinx chosen) | — | closed |
| O11 | The `vayu-one/` folder (som-carrier method) is not on GitHub and no Mac folder is connected | Trijal | Method reuse |
| O12 | KiCad 9 / kicad-cli is not in this cloud session | Trijal: connect the Mac, or approve an install here | Stages 3–8 checks |
| O13 | Forlinx pin table lists GPIO3_A2 at both P4.54 and P4.56 (kernel: gmac1_rxd1 = GPIO3_B0) | SoM vendor (Forlinx) | none (RGMII pin) |
| O14 | Forlinx pin table: P4.49 GMAC0_MDC has no GPIO entry (kernel: GPIO4_C4) | SoM vendor (Forlinx) | none |
| O15 | Forlinx 6.1 BSP: RS485 DE via RTS and via `rts-gpios` on dw-apb-uart | SoM vendor (Forlinx) | RS485-4/5/7 |
| O16 | MCP2518FD datasheet: CAN FD max data rate, VDD range, temperature grade (Microchip download host blocked in this session) | Microchip / Trijal to allow ww1.microchip.com | D5 |
| O17 | USB-A on a Type-C combo PHY: which SS lane pair, lane swap setting | Rockchip HDG / SoM vendor | USB-A #1 layout |
| O18 | RK3588J junction limit and θJC; whether the SoM's −40 to +85 °C is ambient or case | Rockchip / SoM vendor | Thermal (Stage 9) |
| O19 | TPM SLB9672 1.8 V supply option and SE050 supply range | Infineon / NXP | Stage 4 |

## 3. Top risks

| Risk | Impact | Mitigation |
|---|---|---|
| Thermal: 55–65 W worst case in a fanless DIN housing | Throttling or over-temperature at +70 °C | D7 25 W sustained envelope; CFD in Stage 9 |
| Board area and edge length on 120 × 90 mm | Analog option may not fit | Two-level terminal blocks; M.2 cards on both sides; Stage 5 placement decides |
| CAN FD at 8 Mbit/s over 10 m | Stage 10 test fails with ISO1042 | D5 |
| SoM vendor gives no 10-year commitment | Product life shorter than industrial buyers expect | O3 before the PO |
| Hold-up bank size and cold capacitance | 100 ms target missed at −40 °C | Dedicated 33 V bank, sized in Stage 2 with datasheet curves |
