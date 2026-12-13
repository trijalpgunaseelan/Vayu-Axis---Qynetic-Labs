OPEN ITEMS · VAYU AXIS REV A0 · CONFIDENTIAL

# Vayu Axis: decisions, risks and open items

Last updated: 13 December 2026. Each item names who must answer it.

## 1. Decisions

| # | Spec Rev A0 said | Status | Decided by |
|---|---|---|---|
| D1 | SoM: Forlinx FET3588-C, RK3588J | **Pending your choice**: see `00-som-comparison.md` (recommended: Forlinx) | Trijal |
| D2 | CAN FD: 3 SoC CAN + 1 SPI controller | **Proposed change**: 4 × SPI CAN FD controllers (SoC CAN is listed as 2.0B, and Linux CAN-FD on RK3588 is unsettled) | Trijal |
| D3 | 8 RS485 + 2 RS232 on native UARTs | **Proposed**: RS232 on a SPI/USB UART expander (11 UARTs needed, 10 max) | Trijal, after the Stage 1 allocation |
| D4 | [Proposed] items in the spec | Accepted as defaults per the brief | Trijal |

## 2. Open items

| # | Question | Who answers | Blocks |
|---|---|---|---|
| O1 | FET3588-C pin definition / pinmux sheet, hardware design guide, OK3588-C carrier schematic (PDFs) | SoM vendor (Forlinx) / Trijal to download | Stage 1 |
| O2 | RK3588J order codes at 8 GB / 64 GB and 16 GB / 64 GB | SoM vendor (Forlinx) | Stage 1, BOM |
| O3 | Written 10-year supply commitment; price at 100 and 1K | SoM vendor (Forlinx; Geniatech as the fallback) | SoM choice |
| O4 | B2B connector MPNs (SoM and carrier side) and the SoM mechanical drawing | SoM vendor (Forlinx) | Stage 3 |
| O5 | RK3588J on-chip CAN: 2.0B or FD, and at what data rate | Rockchip (via distributor) | D2 |
| O6 | Industrial-grade Hailo-8 M.2: temperature grade, supply, India price, 500-unit MOQ | Hailo | AI slot, BOM |
| O7 | −40 °C rated 4G/5G M.2 Key-B module | Cellular module vendor | Key-B slot |
| O8 | 6–8 layer stack-up and impedance for the carrier | PCB fab (JLC) | Stage 5 |
| O9 | Pre-compliance plan: IEC 61000-6-2 / -6-4, IEC 62368-1, BIS test scope | Cert lab | Stages 7 and 10 |
| O10 | Advantech ROM-6881 values were read only from a distributor copy | Advantech (only if you want it compared further) | SoM choice |
| O11 | "vayu-one/" folder (som-carrier method, connection-map scripts, START-HERE) is not on GitHub, and no Mac folder is connected to this session | Trijal: connect the Mac through Remote Control or push the folder | Stage 1 method reuse |
| O12 | KiCad 9 / kicad-cli is not in this cloud session | Trijal: connect the Mac, or approve a KiCad install here | Stages 3–8 checks |

## 3. Top risks

| Risk | Impact | Mitigation |
|---|---|---|
| SoC CAN FD unusable at 8 Mbit/s | Fails the Stage 10 CAN FD test | D2: external SPI CAN FD controllers |
| SoM vendor gives no 10-year commitment | Product life shorter than industrial buyers expect | Get it in writing before the PO; Geniatech as the fallback |
| Pinout sits behind a vendor login | Stage 1 stalls | O1 |
