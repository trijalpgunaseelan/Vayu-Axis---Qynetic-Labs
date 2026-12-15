OPEN ITEMS · VAYU AXIS REV A0 · CONFIDENTIAL

# Vayu Axis: decisions, risks and open items

Last updated: 14 December 2026 (Stage 3, D14; power test board TB-3 and TB-4 approved with D20 and D21; O38, O39). Each item names who must answer it.

## 1. Decisions

| # | Item | Status | Decided by |
|---|---|---|---|
| D1 | SoM: Forlinx FET3588J-C (RK3588J) | **Decided** 13 December 2026 | Trijal |
| D2 | All 4 CAN FD on external SPI controllers (SoC CAN unused) | **Decided** 13 December 2026 | Trijal |
| D3 | RS232 x2 on an SC16IS752 I2C dual UART | **Superseded** by D23 on 14 December 2026: the part is rated to +85 °C only | Trijal |
| D4 | [Proposed] items in spec Rev A0 accepted as defaults | Per the brief | Trijal |
| D5 | CAN FD transceiver: digital isolator + TCAN1462V (8 Mbit/s) instead of ISO1042 (5 Mbit/s) | **Decided** 13 December 2026 | Trijal |
| D6 | RS485: ISO1430 (12 Mbit/s) instead of ISO1410 (500 kbit/s) | **Decided** 13 December 2026 | Trijal |
| D7 | Power: 60 W electrical design, 25 W sustained thermal envelope, Key-B / Key-E exclusive per SKU | **Decided** 13 December 2026 | Trijal |
| D8 | Key-E is PCIe-only (no Bluetooth); USB-C service port is USB 2.0 device-only | **Decided** 13 December 2026 | Trijal |
| D9 | Isolation per group: 8 groups | **Decided** 13 December 2026 | Trijal |
| D10 | Axis 16 AI ships with 128 GB eMMC (FET3588J-C+2216GSE128GI) | **Decided** 13 December 2026 | Trijal |
| D11 | Power front end: LM74800-Q1 back-to-back OR-ing with 39 V OV cut-off; LM5177 buck-boost (85 V abs max); 46.3 V hold-up bank (5 × 1000 µF 63 V) with TPS48110-Q1 dump switch (docs/02-power-front-end.md sec. 1) | **Decided** 13 December 2026 | Trijal |
| D12 | Built-in surge level ±0.5 kV line to line (2 Ω) on DC inputs; 1 kV needs an external DIN-rail protector stated in the installation manual | **Decided** 13 December 2026; cert lab still to confirm the level (O23) | Trijal + cert lab |
| D13 | Derating policy for steady state, transient and temperature as written in docs/02-power-front-end.md sec. 7 | **Decided** 13 December 2026 | Trijal |
| D14 | No active part rated below +105 °C. Six +85 °C parts replaced: TPS25940-Q1, TRS3232E-Q1, TCA9539-Q1, MCP7940N-E, LMKDB1104 with a 105 °C HCSL oscillator, and PCA9306-Q1 + TPS2553-Q1 + TPD4E05U06 for HDMI (docs/03-library.md sec. 4). Exception: MSD1278 inductor at derated current | **Decided** 14 December 2026 | Trijal |
| D15 | Power test board: 2 oz outer copper; the Eaton CP6125L20A runs outside its 100 µm land condition and is tested on the bench only (temperature rise at 8 A and 20 A). Heavy copper is not possible with the 0.20 mm pad gaps of the LM5177, TPS48110 and LM5156 land patterns (docs/02b-power-test-board.md sec. 8) | **Decided** 14 December 2026 | Trijal |
| D16 | 3V3_SYS buck is the TPS62132RGTR, not the TPS62133RGTR. Error found in TB-4: SLVSAG7F sec. 5 Device Comparison Table (page 3) lists the TPS62132 at 3.3 V and the TPS62133 at 5.0 V, so the old part would have put 5 V on 3V3_SYS. Same package, pins and land pattern; TI orderable table gives −40 to +125 °C | **Decided** 14 December 2026 (autonomous, under "take decisions which is best for my products") | Qynetic; Trijal to ratify |
| D17 | Test-board hybrid capacitors: C30–C32 KEMET A780MS107M1JLAV030 (100 µF 63 V polymer, −55 to +125 °C, LCSC C3275652); C54/C55 Panasonic EEH-ZA1E101XP (100 µF 25 V hybrid, 30 mΩ, −55 to +105 °C, LCSC C264047). Stage 2 values unchanged; land patterns [CONFIRM] (O33, O36) | **Decided** 14 December 2026 (autonomous) | Qynetic; Trijal to ratify |
| D18 | Unrated small-signal capacitors on the test board are X7R 50 V 0603 (−55 to +125 °C); resistors are Vishay CRCW e3 1 % (−55 to +155 °C, doc 20035 page 1) | **Decided** 14 December 2026 (autonomous) | Qynetic |
| D19 | Test-board spacing: 0.21 mm minimum between tracks, zones and vias of any voltage (0.20 mm between pads inside the TI land patterns; the router works to 0.22 mm), 0.3 mm from pours to other nets. Basis: IPC-2221B Table 6-1 B4 (external, permanent polymer coating: solder mask) 0.13 mm at 31–100 V [CONFIRM: that the fabricator's mask qualifies as B4]. Bench use only. The main board is held to IEC 62368-1 / IEC 61010-1 creepage and clearance, which are larger, and the 0.6 mm HV rule returns there | **Decided** 14 December 2026 (autonomous); the main-board rule is unchanged | Qynetic; cert lab for the main board |
| D20 | Test board: C41 (LM5177 VCC capacitor) on the bottom side over the U3 pin 31 via, fitted by hand. VCC loop: pin, 2.2 mm, via, C41, its own GND via. Basis: LM5177 datasheet p. 5 (VCC pin) and sec. 10.1.2 p. 49 ("minimize the current loop path from the VCC ... pins through their respective capacitors"); no room on the top side within 3 mm of pins 30/31. Bring-up checks VCC at B3a and B9a | **Accepted** 14 December 2026 with TB-3 and TB-4 | Trijal |
| D21 | Test board: gate drives 0.25–0.30 mm, HO1/LO1/HO2/LO2 through vias on B.Cu, not paired with their return. Below the TB-2 rule and LM5177 sec. 10.1.2 because the half-bridges sit 15–18 mm from U3. Accepted for the bench board; T3 and B9a measure edges and ringing. Main board (Stage 5): Q10–Q13 within about 10 mm of U3, gates on F.Cu over In1 beside SW or PGND | **Accepted** 14 December 2026 with TB-3 and TB-4 | Trijal |
| D22 | Gigabit PHY: TI DP83867ERGZR replaces the Realtek RTL8211FI. The RTL8211FI is rated −40 to +85 °C ambient (Realtek data sheet rev 1.4, Table 55, p. 54), which fails D14. The DP83867ERGZR is rated −40 to +105 °C ambient (TI SNLS504G p. 1 and orderable table), has RGMII and is in the TI library. Stage 4 effect: 48-pin VQFN instead of 40-pin QFN, two extra rails shared by both PHYs, 2.5 V ±5% (VDDA2P5) and 1.0 V +15.5/−5% (VDD1P0), plus VDDIO at 1.8, 2.5 or 3.3 V (SNLS504G Table 5-1); the RTL8211FI made its own 1.0 V, so this adds two small regulators, 25 MHz reference, and a Linux driver change (`dp83867` is in mainline). Forlinx BSP device tree to update | **Decided** 14 December 2026 under your instruction to take the best decision for the product; tell me to revert | Qynetic |
| D23 | RS232 x2 on an ST STM32G071KBT3 (LQFP32, −40 to +125 °C, code 3, DS12232 p. 139) used as an I²C-to-UART bridge. Replaces D3's SC16IS752 (+85 °C). Pins (DS12232 Tables 13–14, p. 49–50): I2C1 target PB6 SCL / PB7 SDA (AF6) on the system I²C bus; RS232-1 on USART1 PA9 TX, PA10 RX, PA11 CTS, PA12 RTS (AF1); RS232-2 on USART2 PA2 TX, PA3 RX, PA0 CTS, PA1 RTS (AF1); IRQ to the SoM (the old `UARTX_IRQ_L`, P1.56) on PB0; USART3 on PB8/PB9 left on test pads for a third port. Field update: the ROM bootloader serves I2C1 on PB6/PB7 at 7-bit address 0x51 (AN2606 sec. 48), so the SoM reflashes it over the same bus by driving BOOT0 (PA14) and NRST (PF2) from two GPIOs; SWD on PA13/PA14 test pads for production. Clock: HSI16 drifts −2% to +1.5% over −40 to +125 °C plus ±0.75% trim (DS12232 HSI16 table), too loose for RS232 against field equipment, and the LQFP32 has no HSE pins, so a 32.768 kHz crystal on PC14/PC15 and firmware trims HSI16 against it (O42) | **Decided** 14 December 2026 by Trijal | Trijal |
| DEV-01 | LM74800-Q1 C-to-A at 85 % (72 V of 85 V abs max) when one input is reversed at −36 V and the other is live at +36 V; fault case only | **Accepted** 13 December 2026 as a miswiring-fault exception (option a) | Trijal |

## 2. Open items

| # | Question | Who answers | Blocks |
|---|---|---|---|
| O1 | ~~FET3588-C pin definition~~: found in the public OK3588-C User's Hardware Manual V1.6. Still needed: OK3588-C carrier schematic PDF and the SoM DXF | SoM vendor (Forlinx) | Stages 3–4 |
| O2 | ~~RK3588J order codes~~: in the 23 November 2026 brief. Still open: a 16 GB / 64 GB code if 128 GB is not wanted | SoM vendor (Forlinx) | D10 |
| O3 | Written 10-year supply commitment; price at 100 and 1K | SoM vendor (Forlinx) | BOM (Stage 7) |
| O4 | B2B connector MPNs (SoM and carrier side), connector drawing, SoM DXF with connector positions and pin 1. Known: 4 × 100-pin, 0.4 mm pitch, 1.5 mm mated height [FL 2.2, Forlinx brief]. The drawing in the manual is an image, and docs.forlinx.net now blocks this session (Cloudflare 403) | SoM vendor (Forlinx), via Trijal | Stage 3 gate (SoM footprint), Stage 5 |
| O5 | RK3588J on-chip CAN FD: no longer needed after D2 | Rockchip | closed |
| O6 | Industrial-grade Hailo-8 M.2: datasheet PDF (8.25 W max read via search only), Key-M 2280 −40 °C qualification, throughput at Gen3 ×2, India price, 500-unit MOQ | Hailo | AI slot, BOM |
| O7 | −40 °C rated 4G/5G M.2 Key-B module and its peak current | Cellular module vendor | Key-B power |
| O8 | 6–8 layer stack-up and impedance for the carrier | PCB fab (JLC) | Stage 5 |
| O9 | Confirm creepage and clearance targets (sec. 5 of 01-architecture) against IEC 60664-1 / IEC 61131-2; surge, EFT and CS test levels for DC power, I/O and Ethernet ports under IEC 61000-6-2; IEC 62368-1 and BIS scope | Cert lab | Stages 5–7 |
| O10 | Advantech ROM-6881: closed (Forlinx chosen) | — | closed |
| O11 | The `vayu-one/` folder (som-carrier method) is not on GitHub and no Mac folder is connected | Trijal | Method reuse |
| O12 | ~~KiCad 9 / kicad-cli~~: closed. The official `kicad/kicad:9.0.9` container runs in this session (`kicad-cli version` 9.0.9) | — | closed |
| O13 | Forlinx pin table lists GPIO3_A2 at both P4.54 and P4.56 (kernel: gmac1_rxd1 = GPIO3_B0) | SoM vendor (Forlinx) | none (RGMII pin) |
| O14 | Forlinx pin table: P4.49 GMAC0_MDC has no GPIO entry (kernel: GPIO4_C4) | SoM vendor (Forlinx) | none |
| O15 | Forlinx 6.1 BSP: RS485 DE via RTS and via `rts-gpios` on dw-apb-uart | SoM vendor (Forlinx) | RS485-4/5/7 |
| O16 | ~~MCP2518FD data rate and grade~~: DS20006027B now in hand; 8 Mbit/s CAN FD, E grade −40 to +125 °C. Still open: bench check of 8 Mbit/s over 10 m with TCAN1462V (Stage 10) | Qynetic (Stage 10) | D5 |
| O17 | USB-A on a Type-C combo PHY: which SS lane pair, lane swap setting | Rockchip HDG / SoM vendor | USB-A #1 layout |
| O18 | RK3588J junction limit and θJC; whether the SoM's −40 to +85 °C is ambient or case | Rockchip / SoM vendor | Thermal (Stage 9) |
| O19 | TPM SLB9672 1.8 V supply option and SE050 supply range | Infineon / NXP | Stage 4 |
| O20 | Fuse datasheet: Littelfuse 456 series 20 A (0456020.ER) DC rating, temperature rerating, I²t (littelfuse.com refuses automated download) | Trijal: download the PDF | BOM gate. **Reopened by D15:** the main-board fuse must be rated on 70 µm copper, at least 60 V DC and at least 500 A DC interrupting. Eaton CP6125L20A needs 100 µm, and CP6125L15A breaks only 50 A. The Littelfuse product page lists 0456020.ER at 65 V DC max, not 125 V DC as Stage 2 recorded [CONFIRM from the datasheet] |
| O21 | Capacitor datasheets. **Bank: named** on 14 December 2026: Vishay MAL215058102E3 (150 RMI, 1000 µF 63 V, −55 to +105 °C, Z 0.295 Ω at −40 °C), datasheet in `hardware/datasheets/vishay/150RMI.pdf`; cold capacitance loss is not tabulated, so the 30 % allowance stays until the test board measures it. **Hybrid:** candidate KEMET A780MS107M1JLAS030, datasheet needed (O33) | Trijal (O33); Qynetic (bench, TB-5) | Hold-up margin, BOM gate |
| O22 | Murata 100 V / 50 V / 25 V X7R DC-bias curves for VIN_OR, SEPIC and 12V_SOM ceramics | Trijal or Stage 4 | Stage 4 |
| O23 | Is ±0.5 kV line-to-line surge (2 Ω) the required DC-port level under IEC 61000-6-2 and IEC 61131-2, or 1 kV? (D12) | Cert lab | D12, enclosure manual |
| O24 | LM5177 and LM5156 loop compensation: datasheet start values, bench tuning and switch-over gap measurement at −40 °C | Qynetic (Stage 10) | Stage 10 |
| O25 | Board area and height of the 5 × 16 mm hold-up capacitors: about 1,300 mm². **Height is 33.5 mm max, not 25 mm**: the Vishay 150 RMI 1000 µF 63 V is the 16 × 31 case (doc 28323 Table 2). Options: shorter 63 V series in 18 mm diameter, capacitors laid flat, or accept 33.5 mm | Qynetic (Stage 5/9), Trijal decides | Placement, enclosure |
| O26 | Datasheets to download (sites refuse this session): Infineon SLB9672, NXP SE050 and SC16IS752, Realtek RTL8211FI. Drop into `hardware/datasheets/<maker>/` | Trijal: download | Stage 3 gate |
| O27 | ~~Six +85 °C parts~~: replaced under D14 on 14 December 2026. Still open: MSD1278 loss figure at the SEPIC operating current (Stage 4) | Qynetic (Stage 4) | D14 exception |
| O28 | Microchip DSC1124 100 MHz HCSL MEMS oscillator datasheet (DS20005625) and the −40 to +105 °C order code; confirm PCIe Gen3 jitter with the LMKDB1104 buffer. ww1.microchip.com refuses this file here. (The LMK3H0102 RER drawing is no longer needed) | Trijal: download | Stage 3 gate (clock reference) |
| O29 | Connector drawings and MPNs: Phoenix Contact pluggable headers (3.5 mm and 5.08 mm), industrial RJ45 with magnetics, USB-A 3.0 stacked, USB-C 2.0, HDMI A, microSD, nano-SIM, TE M.2 Key-M / Key-B / Key-E (TE C-2199230 for Key-M). The makers' sites return 403 here | Trijal: download | Stage 3 gate, Stage 5 |
| O30 | Crystals (40 MHz MCP2518FD, 25 MHz PHY, 32.768 kHz RTC) and RTC supercap: −40 °C parts and datasheets | Qynetic (Stage 4), Trijal downloads | Stage 3 gate |
| O31 | ~~Copper weight for the test board~~: closed by D15 (2 oz outer, fuse on the bench only). Main board: 2 oz outer as Stage 2 already needs; the fuse choice is O20 | — | — |
| O32 | Eaton CP6125L public datasheet (only the Eaton engineering specification, marked confidential, was found; it is cited but not committed). eaton.com refuses this session. Confirms land pattern, ratings and temperature correction | Trijal: download into `hardware/datasheets/eaton/` | Test board TB-4 BOM; fuse footprint into the Stage 3 library |
| O33 | KEMET A780MS107M1JLAV030 (D17; the earlier JLAS030 suffix is superseded) datasheet: footprint for the D10 × L12.7 case (placed on `CP_Elec_10x12.6`), ESR and ripple at −40 °C. The LCSC copy gives the series ratings; search.kemet.com refuses this session | Trijal: download into `hardware/datasheets/kemet/` | Test board fab release (land pattern) |
| O34 | Fuse interrupting rating 500 A at 72 V DC: acceptable with an installation rule (supply prospective short-circuit current ≤ 500 A, or an upstream breaker)? | Cert lab; Trijal for the manual | Main board fuse choice, installation manual |
| O35 | JLC, for the power test board quote: (a) 0.20 mm pad gaps in 2 oz outer copper (TI LM5177, TPS48110, LM5156 land patterns; JLC's 2 oz note says more than 8 mil); (b) the 4-layer 1.6 mm stack-up with 2 oz outer, 1 oz inner; (c) via and annular-ring minimums for 2 oz | Trijal: ask JLC with the quote | Test board TB-4 fab package; same answer applies to the main board |
| O36 | Panasonic EEH-ZA1E101XP datasheet (C54/C55, D17): land pattern for the D6.3 × 7.7 case (placed on `CP_Elec_6.3x7.7`) and ripple at 105 °C | Trijal: download into `hardware/datasheets/panasonic/` | Test board fab release (land pattern) |
| O37 | Prices and LCSC codes for 57 of 67 BOM lines (10 priced from LCSC on 14 December 2026; see `docs/02b-power-test-board.md` sec. 11). Planning rate Rs 96.5 per USD [CONFIRM] | Trijal: JLC/LCSC quote with the BOM | Test board cost estimate only, not the build |
| O38 | LM5177 VCC capacitance: the datasheet asks for at least 10 µF effective (p. 7, C(VCC)). C41 + C42 are 2 × 10 µF 10 V X7R 0805; at 5 V DC bias each may give about half its rating [CONFIRM from the chosen part's DC-bias curve]. If the pair falls below 10 µF, change C41 to a 22 µF 10 V X7R 0805 (same land pattern) [CONFIRM availability] | Trijal: maker's DC-bias data at order | Test board VCC stability; carry to the main board |
| O39 | FET drain copper on the test board: 0.35–2.8 cm² of F.Cu per drain tab against the 6 cm² Stage 2 assumed (docs/02b-power-test-board.md sec. 10); Q2, Q4, Q10, Q12 also reach In2 planes through vias. Bring-up B10 measures case rise at 9 V, 60 W | Qynetic: bench measurement (B10) | Sets the Stage 5 copper rule per FET |
| O40 | SE050 footprint: NXP package drawing SOT1969-1 (HX2QFN20, 3 × 3 mm, 0.4 mm pitch). The SE050 data sheet (Rev 3.8, now in `hardware/datasheets/nxp/`) refers to it but does not include it, and nxp.com returns 404 here. Symbol is built and checked | Trijal: download SOT1969-1 from nxp.com | Stage 3 gate |
| O41 | Order codes to confirm with distributors: SLB9672AU20FW1613XTMA1 (Infineon gives the device name SLB 9672AU2.0 FW16, not the order code), DSC1124CL2-100.0000T (L grade ±25 ppm stock), DP83867ERGZR stock | Qynetic purchasing | BOM gate |
| O42 | UART bridge firmware: I²C register map, two USARTs with RTS/CTS, IRQ, HSI16 trim against the 32.768 kHz LSE with a target of baud error under 1% from −40 to +85 °C (chamber test in Stage 10), boot and reflash procedure through the ROM bootloader, Linux driver on the SoM side. Also check that 0x51 (bootloader) and the chosen application address do not clash on I2C2 | Qynetic firmware | Before EVT bring-up |

## 3. Top risks

| Risk | Impact | Mitigation |
|---|---|---|
| Thermal: 55–65 W worst case in a fanless DIN housing | Throttling or over-temperature at +70 °C | D7 25 W sustained envelope; CFD in Stage 9 |
| Board area and edge length on 120 × 90 mm | Analog option may not fit | Two-level terminal blocks; M.2 cards on both sides; Stage 5 placement decides |
| CAN FD at 8 Mbit/s over 10 m | Stage 10 test fails with ISO1042 | D5 |
| SoM vendor gives no 10-year commitment | Product life shorter than industrial buyers expect | O3 before the PO |
| Hold-up bank size and cold capacitance | 100 ms target missed at −40 °C | 46.3 V bank gives 108 ms with a 30 % cold allowance; a sixth capacitor if the datasheet shows more loss (O21) |
| Surge level 1 kV demanded by the cert lab | On-board TVS and FETs over-stressed | External protector (D12), or a DO-218AB TVS with more board area |
| Board air above +105 °C at +85 °C outside | Even D14 parts past rating | Stage 9 thermal model gives board-air temperature; D14 parts give 20 °C margin |
| Switch-over gap to hold-up has 0.5 V margin above UVLO | Brown-out on input loss at −40 °C | Measured on the power test board (T4) before main-board layout; more VIN_OR capacitance if needed |
| 20 A fuse needs 100 µm copper (O31, closed by D15) | Fuse runs warmer than its land condition | Test board measures the rise (docs/02c-power-tb-bringup.md F-1 to F-3); main-board fuse choice is O20 |
| Hold-up capacitors 33.5 mm tall (O25) | Enclosure height on that side | Stage 5/9 option choice; the test board does not depend on it |
| Test-board gate drive below the LM5177 layout guidance (D21) | Ringing or slow edges distort the T3 loop measurement | Edges measured at B9a/T3; Stage 5 places the FETs next to the controller |
