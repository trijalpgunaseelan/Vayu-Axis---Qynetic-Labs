STAGE 3 · VAYU AXIS REV A0 · CONFIDENTIAL

# Component library

Symbols and footprints for every Vayu Axis part whose manufacturer drawing is in hand, built from those drawings and checked by script. 13 December 2026, Rev A0.

**Gate status: not passed.** Every check on the parts that are built passes. But 15 parts are still blocked, the SoM board-to-board connectors among them, so the library is not complete:

```
passed   E-load    kicad-cli fp export svg: 35 of 35 footprints rendered (exit 0)
passed   E-load    kicad-cli sym export svg: 30 files for 30 symbols (exit 0)
passed   E-load    kicad-cli sym upgrade parses the library (exit 0)
warning  stage3    227 checks passed, 0 failed; 35 footprints, 30 symbols built; 15 parts blocked on vendor drawings or datasheets
```

The blocked parts need vendor drawings or datasheets that this session cannot download (section 5). The gate cannot pass until they are built and pass the same checks.

Full outputs are in `docs/evidence/stage3/`:

- `stage3_lib-output.txt`: every check line, one or more per part.
- `footprints/`, `symbols/`: KiCad 9.0.9 SVG renders of every footprint and symbol.
- `pin1-render-sheet-no-stock-equivalent.png`: the 12 footprints with no KiCad stock equivalent, rendered together for the visual pin-1 check.
- `kicad-cli-output.txt`: raw kicad-cli output.

---

## 1. What is in the library

| Path | Contents |
|---|---|
| `hardware/kicad/lib/vayu-axis.kicad_sym` | 30 symbols, library nickname `VayuAxis` |
| `hardware/kicad/lib/vayu-axis.pretty/` | 35 footprints |
| `hardware/kicad/lib/sym-lib-table`, `fp-lib-table` | Tables for a project that includes the library |
| `tools/data/parts_register.csv` | One row per part: MPN, maker, function, symbol, footprint, temperature range and basis, datasheet, pin-table and land-pattern source, alternate, status, blocker, owner |
| `tools/kicad/parts_lib.py` | Part definitions: pin tables, land-pattern numbers, temperature claims, each with its source |
| `tools/kicad/fpgen.py` | Footprint writer. It only places pads from the numbers given; it never sizes a pad itself |
| `tools/stage3_lib.py` | Builds the library, runs checks A–F, renders through kicad-cli, writes the register |

Run `python3 tools/stage3_lib.py`. It needs `pdftotext` and the `kicad/kicad:9.0.9` Docker image.

Footprint names give the maker's package code first (`TI_DW0016B_...`), so each one traces back to a single drawing. Isolator footprints carry `_HV`: they use TI's "isolation" land-pattern option, which keeps the full package creepage (8.1 mm for DW, 9.1 mm for DWV, 4.1 mm for DFB). The Stage 5 board must not pour copper under the package body between the two pad rows.

## 2. Checks

| Check | What it proves | Result |
|---|---|---|
| A, pins | Every symbol pin (number and name) appears in the datasheet pin table. It must be a table row starting with that name, in the package's column, or the pinout figure with the name written beside the number. Pins the text search cannot pair were read on the rendered page and are listed in the script (`MANUAL`) with page and reason | 40 of 40 parts |
| B, match | Symbol pin numbers equal footprint pad numbers. One listed exception: LM74800-Q1 pad 13 (RTN thermal pad) has no pin, because the datasheet says to leave it floating | 39 of 39 built parts |
| C, geometry | Pitch, row span and pad sizes re-measured from the written `.kicad_mod` file against the drawing numbers | 35 of 35 footprints |
| D, pin 1 | Pin 1 is where the drawing puts it, and pads run counter-clockwise seen from the top | 35 of 35 |
| D, stock | A second, independent check of the same thing: each pad points the same way from the package centre as in the KiCad 9 stock footprint for that package (within 25°). Footprints with no stock equivalent were checked by eye on the render sheet against the drawing | 22 against stock, 13 by eye |
| E, load | kicad-cli 9.0.9 opens and renders every footprint and symbol | passed |
| F, temperature | The temperature range claimed appears in the datasheet text, and the part works at −40 °C or below | 40 of 40 |

Pins checked by hand (check A, `MANUAL` in `tools/stage3_lib.py`):

- **BSC070N10LS5.** Infineon prints "Gate Pin 4, Drain Pin 5–8, Source Pin 1–3" beside the package picture on page 1.
- **ZA9368.** Coilcraft gives no pin names. The page 1 schematic shows primary 1–2–3 and secondary 4–5–6, with centre taps 2 and 5. Notes 3 and 4 confirm the primary is measured between pins 1 and 3.
- **TPD12S016.** The pin table lists "D–, D+ 17, 18, 20 to 23" without pairing. The PW top-view figure on page 4 gives the order, top to bottom on the right side: VCCA 24, D2+ 23, D2− 22, D1+ 21, D1− 20, GND 19, D0+ 18, D0− 17, CLK+ 16, CLK− 15.

## 3. Parts built

Temperature ranges come from the orderable-part table, or the stated operating range, of the datasheet cited in the register. Ranges marked **(85)** stop at +85 °C; see section 4.

| Part | Function | Footprint | Temperature (°C) | Alternate |
|---|---|---|---|---|
| LM74800QDRRRQ1 | Ideal-diode controller, back-to-back FETs (x2) | `TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm` | −40 to +125 | LM74810QDRRRQ1 (same package, [CONFIRM] pin-compatible) |
| CSD19532Q5B | 100 V N-FET, OR-ing and dump switch (x6) | `TI_Q5B_SON-8_5x6mm_P1.27mm` | −55 to +150 | Infineon BSC070N10LS5 (same SON-8 pinout, lower IDM; not for the OR-ing path) |
| SMC50J48CA | Input surge TVS, bidirectional (x2) | `ST_SMC_DO-214AB` | −55 to +175 | SMC50J51CA |
| LM5177DCPR | Four-switch buck-boost controller to 12V_SOM | `TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm` | −40 to +125 | LM5177-Q1 |
| BSC070N10LS5 | 100 V N-FET, buck-boost bridge and SEPIC switch (x5) | `Infineon_PG-TDSON-8_SuperSO8_P1.27mm` | −55 to +150 | BSC070N10NS5 |
| XAL1010-103MED | Buck-boost inductor 10 uH | `Coilcraft_XAL1010` | −40 to +125 | XAL1010-822MED [CONFIRM ratings] |
| LM5156DSSR | SEPIC hold-up bank charger | `TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm` | −40 to +125 | LM5156-Q1 |
| MSD1278-473MLD | SEPIC coupled inductor 47 uH | `Coilcraft_MSD1278` | −40 to +85 **(85)** | MSD1278-473MLB (packaging) |
| STPS3H100U | SEPIC rectifier 100 V 3 A | `ST_SMB_DO-214AA` | −65 to +175 | STPS3150U |
| STPS1H100A | Power-fail sense diode-OR (x2) | `ST_SMA_DO-214AC` | −65 to +175 | STPS1L60A [CONFIRM] |
| TPS3700DDCR | Window comparator, power-fail detect | `TI_DDC0006A_SOT-23-6_THIN` | −40 to +125 | TPS3701DDCR |
| TPS48110AQDGXRQ1 | Hold-up dump switch driver | `TI_DGX0019A_VSSOP-19_P0.5mm` | −40 to +125 | TPS48111AQDGXRQ1 [CONFIRM] |
| WSL25124L000FEA | Buck-boost current sense 4 mOhm, Kelvin | `Vishay_WSL2512_Kelvin` | −65 to +170 | WSLP25124L000FEA [CONFIRM] |
| WSL2010R0500FEA | SEPIC current sense 50 mOhm | `Vishay_WSL2010` | −65 to +170 | WSL2010R0500FEB |
| TPS56637RPAR | 12 V to 5V and 3V3_M2 bucks, 6 A (x3) | `TI_RPA0010A_VQFN-HR-10_3x3mm` | −40 to +150 | TPS566238 [CONFIRM] |
| TPS62133RGTR | 12 V to 3V3_SYS buck, 3 A fixed 3.3 V | `TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm` | −40 to +125 | TPS62133ARGTR [CONFIRM] |
| TLV75518PDBVR | 3V3_SYS to 1V8_SYS LDO, 500 mA | `TI_DBV0005A_SOT-23-5` | −40 to +125 | TLV75718PDBVR [CONFIRM] |
| TPS25940ARVCR | eFuse per M.2 slot and USB VBUS (x6) | `TI_RVC0020A_WQFN-20_3x4mm_P0.5mm_EP1.6x2.6mm` | −40 to +85 **(85)** | TPS25940LRVCR (latch-off) |
| TPS3431SDRBR | External watchdog | `TI_DRB0008A_VSON-8_3x3mm_P0.65mm_EP1.5x1.75mm` | −40 to +125 | TPS3430 [CONFIRM] |
| BQ32002DR | RTC with trickle charger for supercap backup | `TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm` | −40 to +85 **(85)** | BQ32000DR [CONFIRM] |
| MCP2518FDT-E/SL | SPI CAN FD controller (x4) | `Microchip_SL_SOIC-14_3.9x8.65mm_P1.27mm` | −40 to +125 | MCP2518FDT-H/SL [CONFIRM] |
| ISO7721DWVR | CAN TXD/RXD digital isolator, 5 kVrms (x4) | `TI_DWV0008A_SOIC-8W_P1.27mm` | −55 to +125 | ISO7721BDWVR (basic) |
| TCAN1462VDRQ1 | CAN FD SIC transceiver, field side (x4) | `TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm` | −40 to +125 | TCAN1462VDRBRQ1 (VSON) |
| ISO1430DWR | Isolated RS485, 12 Mbit/s half duplex (x8) | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −40 to +125 | ISO1430BDWR (basic) |
| ISO7742DWR | RS232 group isolator, 2 forward / 2 reverse | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −55 to +125 | ISO7742FDWR (default low) |
| TRS3232EIPWR | RS232 transceiver, field side | `TI_PW0016A_TSSOP-16_4.4x5mm_P0.65mm` | −40 to +85 **(85)** | TRS3232EIDR (SOIC) |
| ISO1228DFBR | 8-channel isolated 24 V digital input | `TI_DFB0038A_SSOP-38_P0.5mm_HV` | −40 to +125 | none in family [CONFIRM] |
| TPS27S100APWPR | 24 V high-side switch, digital output (x8) | `TI_PWP0014K_HTSSOP-14_4.4x5mm_P0.65mm_EP2.6x2.59mm` | −40 to +125 | TPS27S100BPWPR (IMON instead of FLT) |
| ISO1640DWR | Isolated I2C to DO and AI groups (x2) | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −40 to +125 | ISO1640BDWR (basic) |
| TCA9535PWR | 16-bit I2C expander, DO group field side | `TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm` | −40 to +85 **(85)** | TCA9555PWR [CONFIRM] |
| ADS1115IDGSR | 16-bit ADC, analog input option | `TI_DGS0010A_VSSOP-10_3x3mm_P0.5mm` | −40 to +125 | ADS1115IRUGR (X2QFN) |
| UCC12050DVER | Isolated DC/DC 500 mW, low-power groups | `TI_DVE0016A_SO-MOD-16_P1.27mm_HV` | −40 to +125 | UCC12051DVER [CONFIRM] |
| SN6505BDBVR | Push-pull transformer driver, CAN and RS485 groups (x4) | `TI_DBV0006A_SOT-23-6` | −55 to +125 | SN6505ADBVR |
| ZA9368-AED | Isolation transformer for SN6505, 3500 Vrms (x4) | `Coilcraft_ZA9368` | −40 to +125 | none [CONFIRM with Coilcraft] |
| TPD12S016PWR | HDMI companion: ESD, level shift, 5 V switch | `TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm` | −40 to +85 **(85)** | TPD12S521 [CONFIRM] |
| TPD4E05U06DQAR | 4-channel ESD, USB 3 SuperSpeed pairs | `TI_DQA0010A_USON-10_1x2.5mm_P0.5mm` | −40 to +125 | TPD4E1U06DCKR [CONFIRM] |
| TPD2E2U06DRLR | 2-channel ESD, USB 2.0 and misc lines | `TI_DRL0005A_SOT-5X3` | −40 to +125 | TPD2E2U06DCKR (SC70) |
| XAL7070-472MEC | TPS56637 inductor 4.7 uH (x3) [value set in Stage 4] | `Coilcraft_XAL7070` | −40 to +125 | XAL7070-332MEC |
| XFL4020-222MEC | TPS62133 inductor 2.2 uH [value set in Stage 4] | `Coilcraft_XFL4020` | −40 to +125 | XFL4020-152MEC |

KiCad stock symbols used: Device:L, Device:L_Coupled, Device:R, Device:R_Shunt, Device:D_TVS and Device:D_Schottky. I read their pin numbers from the KiCad 9.0.9 library:

- **L_Coupled.** Pins 1–3 are one winding and 2–4 the other, the same as the Coilcraft MSD1278 numbering.
- **R_Shunt.** Pins 1 and 4 carry the current; 2 and 3 are the sense pins.
- **D_Schottky.** Pin 1 is the cathode, matching pad 1 at the band end on the SMA and SMB footprints.

Notes on individual footprints:

- **TI_Q5B_SON-8.** Drawn from the CSD19532Q5B recommended PCB pattern and rotated 180° so pin 1 is top-left. The drain is one large pad plus four fingers numbered 5–8.
- **Infineon_PG-TDSON-8.** Drawn from the BSC070N10LS5 footprint figure and rotated 90° clockwise. The KiCad stock version numbers every drain pad 5, so the stock comparison uses pins 1–4 only.
- **TI_RPA0010A.** Copied unchanged from the Vayu Ultra library, which was built from TI drawing 4224047/A. The Vayu Ultra repository itself was not modified. I checked its pad coordinates against the drawing labels again in this stage.
- **TI_RVC0020A.** Kept in TI's drawn orientation: pin 1 is at the left end of the bottom row. Silk and Fab marks show it.
- **Vishay_WSL2512_Kelvin.** Two WSL2512 lands carry the current (pads 1 and 4). A copper-only sense tap sits at the inner edge of each land (pads 2 and 3), where Vishay's sensing-trace guidance places it. Each tap is tied to its land with `net_tie_pad_groups`, so DRC accepts the copper join and the schematic keeps separate sense nets.
- **TI_DRB0008A.** The core thermal pad only (1.5 × 1.75 mm). TI's drawing adds side tabs, which I left out because the TPS3431 thermal pad carries no current.
- **LMK3H0102.** Symbol built, with all 17 pins checked against Table 4-1. No footprint yet: the RER land pattern is not in the datasheet and I could not find its drawing number (section 5).

## 4. Risk: parts that stop at +85 °C

Six parts are rated −40 to +85 °C ambient (TA): TPS25940A, BQ32002, LMK3H0102, TRS3232E, TCA9535 and TPD12S016. Vayu Axis is specified to +85 °C outside the enclosure. In a sealed fanless DIN housing the air at the board runs hotter than outside, so at the top of the range these parts would be past their rating. That does not meet an industrial design rule as written.

Coilcraft MSD1278 states −40 to +85 °C ambient at full Irms, with a +125 °C maximum part temperature. The SEPIC is a low-current charger, so it stays inside that limit with derated current. I will confirm this with a loss figure in Stage 4.

**Proposal (D14).** Before the BOM gate, replace each of the six with a part rated to +105 °C or +125 °C where one exists, and keep +85 °C parts only where none does, with a measured board-air temperature from the Stage 9 thermal model. Candidates I have not yet checked against datasheets are marked [CONFIRM]:

| Part | Candidate | Note |
|---|---|---|
| TPS25940A eFuse | TPS25947 (−40 to +125 °C TJ, datasheet in hand) | RPW land pattern was hard to read; I need the TI drawing or a clean render |
| TCA9535 | TCAL9539 or a −40 to +125 °C expander [CONFIRM] | Field side of DO group |
| TRS3232E | TRS3232E-Q1 [CONFIRM] | RS232 transceiver |
| TPD12S016 | Discrete ESD (TPD4E05U06, −40 to +125 °C, already in the library) plus a separate 5 V load switch | Loses the level shifter; RK3588 HDMI DDC is 3.3 V tolerant [CONFIRM] |
| BQ32002 | −40 to +105 °C RTC [CONFIRM] | Few RTCs go above 85 °C |
| LMK3H0102 | 105 °C PCIe clock buffer with a crystal [CONFIRM] | Or accept with a measured board-air limit |

This is open item O27 and decision D14 in `docs/06-open-items.md`.

## 5. Parts blocked

None of these has a symbol or footprint yet. Each needs a document that this session's network refuses: the sites return 403, 404 or bot pages to automated download.

| Part | Needed | Who |
|---|---|---|
| SoM board-to-board receptacles ×4 (FET3588J-C) | Connector MPN, drawing, and the SoM DXF with connector positions and pin 1 (O4) | Forlinx, via Trijal |
| SLB9672 TPM | Datasheet (infineon.com links return 404 here) | Trijal: download |
| SE050 secure element | Datasheet (nxp.com blocks download) | Trijal: download |
| SC16IS752 dual UART (D3) | Datasheet (nxp.com) | Trijal: download |
| RTL8211FI Ethernet PHY ×2 | Datasheet. The Vayu One symbol exists but cannot be re-verified without it | Trijal: download |
| LMK3H0102 RER footprint | TI RER0016 package drawing | Trijal: download from the TI product page (Packaging tab) |
| Littelfuse 0456020.ER fuse | Datasheet (O20) | Trijal: download |
| 63 V 100 µF hybrid and 63 V 1000 µF hold-up capacitors | Part choice and datasheets (O21) | Trijal |
| Pluggable terminal headers (3.5 mm I/O, 5.08 mm power) | MPN and drawing (Phoenix Contact) | Trijal: download |
| Industrial RJ45 with magnetics ×2 | MPN and drawing (Würth or other) | Trijal: download |
| USB-A 3.0 stacked, USB-C 2.0, HDMI A, microSD, nano-SIM | Drawings (Molex, Hirose, GCT) | Trijal: download |
| M.2 Key-M ×2, Key-B, Key-E | TE drawings. Vayu Ultra has Key-M and Key-E footprints from TE C-2199230; I will copy them once the drawing is here to check them against | Trijal: download |
| Crystals (40 MHz, 25 MHz, 32.768 kHz) and RTC supercap | Part choice and datasheets | Qynetic (Stage 4), Trijal downloads |
| MLCC and chip resistors | Standard IPC-7351 chip footprints from the KiCad library; Murata DC-bias data (O22) | Stage 4 |

Please drop the downloaded PDFs into `hardware/datasheets/<maker>/`. I will add each part to `parts_lib.py` and rerun the checks.

## 6. Datasheets added in this stage

All in `hardware/datasheets/`:

- **TI:** TLV755P, TPD12S016, TPD4E05U06, TPD2E2U06, ISO7721, ISO1430, ISO7742, TRS3232E, TCA9535, ADS1115, SN6505B, UCC12050, BQ32002, LMK3H0102, TPS25940, and the DDC0006A drawing MPDS124I.
- **Microchip:** MCP2518FD. The DS20006027B datasheet gives an 8 Mbit/s CAN FD data rate and an E grade of −40 to +125 °C, which closes most of O16.
- **Coilcraft:** ZA9368, XFL4020.
- **Vishay:** WSL, WSK2512, CRCW.

TPS2116, TPD1E10B06, ESD351 and TPS7A20 were fetched as candidates and are not used. They are in `archive/datasheets-unused/`.

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
