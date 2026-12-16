STAGE 3 · VAYU AXIS REV A0 · CONFIDENTIAL

# Component library

Symbols and footprints for every Vayu Axis part whose manufacturer drawing is in hand, built from those drawings and checked by script. 13 December 2026, revised 14 December 2026 for D14 and for D22 (no active part below +105 °C), Rev A0.

**Gate status: not passed.** 51 parts are built, plus the SE050 symbol, and every check on them passes, including the D14 temperature rule. But 10 parts are still blocked, the SoM board-to-board connectors among them, so the library is not complete:

```
passed   E-load    kicad-cli fp export svg: 48 of 48 footprints rendered (exit 0)
passed   E-load    kicad-cli sym export svg: 39 files for 39 symbols (exit 0)
passed   E-load    kicad-cli sym upgrade parses the library (exit 0)
warning  stage3    302 checks passed, 0 failed; 48 footprints, 39 symbols built; 10 parts blocked on vendor drawings or datasheets
```

The blocked parts need vendor drawings or datasheets that this session cannot download (section 5). The gate cannot pass until they are built and pass the same checks.

Full outputs are in `docs/evidence/stage3/`:

- `stage3_lib-output.txt`: every check line, one or more per part.
- `footprints/`, `symbols/`: KiCad 9.0.9 SVG renders of every footprint and symbol.
- `pin1-render-sheet-no-stock-equivalent.png`: the 13 footprints with no KiCad stock equivalent, rendered together for the visual pin-1 check.
- `kicad-cli-output.txt`: raw kicad-cli output.

---

## 1. What is in the library

| Path | Contents |
|---|---|
| `hardware/kicad/lib/vayu-axis.kicad_sym` | 37 symbols, library nickname `VayuAxis` |
| `hardware/kicad/lib/vayu-axis.pretty/` | 45 footprints |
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
| A, pins | Every symbol pin (number and name) appears in the datasheet pin table. It must be a table row starting with that name, in the package's column, or the pinout figure with the name written beside the number. Pins the text search cannot pair were read on the rendered page and are listed in the script (`MANUAL`) with page and reason | 41 of 41 parts |
| B, match | Symbol pin numbers equal footprint pad numbers. One listed exception: LM74800-Q1 pad 13 (RTN thermal pad) has no pin, because the datasheet says to leave it floating | 41 of 41 built parts |
| C, geometry | Pitch, row span and pad sizes re-measured from the written `.kicad_mod` file against the drawing numbers | 38 of 38 footprints |
| D, pin 1 | Pin 1 is where the drawing puts it, and pads run counter-clockwise seen from the top | 38 of 38 |
| D, stock | A second, independent check of the same thing: each pad points the same way from the package centre as in the KiCad 9 stock footprint for that package (within 25°). Footprints with no stock equivalent were checked by eye on the render sheet against the drawing | 25 against stock, 13 by eye |
| E, load | kicad-cli 9.0.9 opens and renders every footprint and symbol | passed |
| F, temperature | The temperature range claimed appears in the datasheet text, the part works at −40 °C or below, and (D14) every active part is rated to +105 °C or more. One listed exception: MSD1278 (section 4) | 41 of 41 |

Pins checked by hand (check A, `MANUAL` in `tools/stage3_lib.py`):

- **BSC070N10LS5.** Infineon prints "Gate Pin 4, Drain Pin 5–8, Source Pin 1–3" beside the package picture on page 1.
- **ZA9368.** Coilcraft gives no pin names. The page 1 schematic shows primary 1–2–3 and secondary 4–5–6, with centre taps 2 and 5. Notes 3 and 4 confirm the primary is measured between pins 1 and 3.
- **TPS25940-Q1.** Table 6-1 (p4) stacks the numbers 4–8 (OUT) and 9–13 (IN) one per line beside a single name cell. The RVC top-view figure on the same page confirms them.
- **TPD12S016 (superseded, kept in the script).** The pin table lists "D–, D+ 17, 18, 20 to 23" without pairing. The PW top-view figure on page 4 gives the order, top to bottom on the right side: VCCA 24, D2+ 23, D2− 22, D1+ 21, D1− 20, GND 19, D0+ 18, D0− 17, CLK+ 16, CLK− 15.

## 3. Parts built

Temperature ranges come from the orderable-part table, or the stated operating range, of the datasheet cited in the register.

| Part | Function | Footprint | Temperature (°C) | Alternate |
|---|---|---|---|---|
| LM74800QDRRRQ1 | Ideal-diode controller, back-to-back FETs (x2) | `TI_DRR0012E_WSON-12_3x3mm_P0.5mm_EP1.3x2.5mm` | −40 to +125 | LM74810QDRRRQ1 (same package, [CONFIRM] pin-compatible) |
| CSD19532Q5B | 100 V N-FET, OR-ing and dump switch (x6) | `TI_Q5B_SON-8_5x6mm_P1.27mm` | −55 to +150 | Infineon BSC070N10LS5 (same SON-8 pinout, lower IDM; not for the OR-ing path) |
| SMC50J48CA | Input surge TVS, bidirectional (x2) | `ST_SMC_DO-214AB` | −55 to +175 | SMC50J51CA |
| LM5177DCPR | Four-switch buck-boost controller to 12V_SOM | `TI_DCP0038A_HTSSOP-38_4.4x9.7mm_P0.5mm_EP2.9x4.7mm` | −40 to +125 | LM5177-Q1 |
| BSC070N10LS5 | 100 V N-FET, buck-boost bridge and SEPIC switch (x5) | `Infineon_PG-TDSON-8_SuperSO8_P1.27mm` | −55 to +150 | BSC070N10NS5 |
| XAL1010-103MED | Buck-boost inductor 10 uH | `Coilcraft_XAL1010` | −40 to +125 | XAL1010-822MED [CONFIRM ratings] |
| LM5156DSSR | SEPIC hold-up bank charger | `TI_DSS0012B_WSON-12_2x3mm_P0.5mm_EP1.0x2.65mm` | −40 to +125 | LM5156-Q1 |
| MSD1278-473MLD | SEPIC coupled inductor 47 uH | `Coilcraft_MSD1278` | −40 to +85 | MSD1278-473MLB (packaging) |
| STPS3H100U | SEPIC rectifier 100 V 3 A | `ST_SMB_DO-214AA` | −65 to +175 | STPS3150U |
| STPS1H100A | Power-fail sense diode-OR (x2) | `ST_SMA_DO-214AC` | −65 to +175 | STPS1L60A [CONFIRM] |
| TPS3700DDCR | Window comparator, power-fail detect | `TI_DDC0006A_SOT-23-6_THIN` | −40 to +125 | TPS3701DDCR |
| TPS48110AQDGXRQ1 | Hold-up dump switch driver | `TI_DGX0019A_VSSOP-19_P0.5mm` | −40 to +125 | TPS48111AQDGXRQ1 [CONFIRM] |
| WSL25124L000FEA | Buck-boost current sense 4 mOhm, Kelvin | `Vishay_WSL2512_Kelvin` | −65 to +170 | WSLP25124L000FEA [CONFIRM] |
| WSL2010R0500FEA | SEPIC current sense 50 mOhm | `Vishay_WSL2010` | −65 to +170 | WSL2010R0500FEB |
| TPS56637RPAR | 12 V to 5V and 3V3_M2 bucks, 6 A (x3) | `TI_RPA0010A_VQFN-HR-10_3x3mm` | −40 to +150 | TPS566238 [CONFIRM] |
| TPS62132RGTR | 12 V to 3V3_SYS buck, 3 A fixed 3.3 V (corrected 14 December 2026, D16: the TPS62133 is the 5.0 V version, SLVSAG7F section 5) | `TI_RGT0016C_VQFN-16_3x3mm_P0.5mm_EP1.68mm` | −40 to +125 | TPS62132RGTT (250-piece reel, same part) |
| TLV75518PDBVR | 3V3_SYS to 1V8_SYS LDO, 500 mA | `TI_DBV0005A_SOT-23-5` | −40 to +125 | TLV75718PDBVR [CONFIRM] |
| TPS25940AQRVCRQ1 | eFuse per M.2 slot and USB VBUS (x6); D14 replaces TPS25940ARVCR (85 °C) | `TI_RVC0020A_WQFN-20_3x4mm_P0.5mm_EP1.6x2.6mm` | −40 to +125 | TPS25940LQRVCRQ1 (latch-off) |
| TPS3431SDRBR | External watchdog | `TI_DRB0008A_VSON-8_3x3mm_P0.65mm_EP1.5x1.75mm` | −40 to +125 | TPS3430 [CONFIRM] |
| MCP7940N-E/SN | RTC with VBAT backup (BR1632A primary cell, D24); D14 replaces BQ32002 (85 °C) | `Microchip_SN_SOIC-8_3.9x4.9mm_P1.27mm` | −40 to +125 | MCP79410-E/SN [CONFIRM] (adds EEPROM) |
| LMKDB1104Z100REXR | PCIe 1:4 LP-HCSL clock buffer, 100 Ohm (SoM ports 0/1, AI and NVMe slots); D14 replaces LMK3H0102 (85 °C) | `TI_REX0028A_VQFN-28_4x4mm_P0.4mm_EP2.6mm` | −40 to +105 | LMKDB1104FS85REXR (85 Ohm, fail-safe outputs) |
| MCP2518FDT-E/SL | SPI CAN FD controller (x4) | `Microchip_SL_SOIC-14_3.9x8.65mm_P1.27mm` | −40 to +125 | MCP2518FDT-H/SL [CONFIRM] |
| ISO7721DWVR | CAN TXD/RXD digital isolator, 5 kVrms (x4) | `TI_DWV0008A_SOIC-8W_P1.27mm` | −55 to +125 | ISO7721BDWVR (basic) |
| TCAN1462VDRQ1 | CAN FD SIC transceiver, field side (x4) | `TI_D0008A_SOIC-8_3.9x4.9mm_P1.27mm` | −40 to +125 | TCAN1462VDRBRQ1 (VSON) |
| ISO1430DWR | Isolated RS485, 12 Mbit/s half duplex (x8) | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −40 to +125 | ISO1430BDWR (basic) |
| ISO7742DWR | RS232 group isolator, 2 forward / 2 reverse | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −55 to +125 | ISO7742FDWR (default low) |
| TRS3232EQPWRQ1 | RS232 transceiver, field side; D14 replaces TRS3232EIPWR (85 °C) | `TI_PW0016A_TSSOP-16_4.4x5mm_P0.65mm` | −40 to +125 | none in TI -Q1 family [CONFIRM] |
| ISO1228DFBR | 8-channel isolated 24 V digital input | `TI_DFB0038A_SSOP-38_P0.5mm_HV` | −40 to +125 | none in family [CONFIRM] |
| TPS27S100APWPR | 24 V high-side switch, digital output (x8) | `TI_PWP0014K_HTSSOP-14_4.4x5mm_P0.65mm_EP2.6x2.59mm` | −40 to +125 | TPS27S100BPWPR (IMON instead of FLT) |
| ISO1640DWR | Isolated I2C to DO and AI groups (x2) | `TI_DW0016B_SOIC-16W_P1.27mm_HV` | −40 to +125 | ISO1640BDWR (basic) |
| TCA9539QPWRQ1 | 16-bit I2C expander, DO group field side; D14 replaces TCA9535 (85 °C) | `TI_PW0024A_TSSOP-24_4.4x7.8mm_P0.65mm` | −40 to +125 | TCAL9539 [CONFIRM grade] |
| ADS1115IDGSR | 16-bit ADC, analog input option | `TI_DGS0010A_VSSOP-10_3x3mm_P0.5mm` | −40 to +125 | ADS1115IRUGR (X2QFN) |
| UCC12050DVER | Isolated DC/DC 500 mW, low-power groups | `TI_DVE0016A_SO-MOD-16_P1.27mm_HV` | −40 to +125 | UCC12051DVER [CONFIRM] |
| SN6505BDBVR | Push-pull transformer driver, CAN and RS485 groups (x4) | `TI_DBV0006A_SOT-23-6` | −55 to +125 | SN6505ADBVR |
| ZA9368-AED | Isolation transformer for SN6505, 3500 Vrms (x4) | `Coilcraft_ZA9368` | −40 to +125 | none [CONFIRM with Coilcraft] |
| PCA9306IDCURQ1 | HDMI DDC level shifter 3.3 V to 5 V; with TPS2553-Q1 and 3x TPD4E05U06 replaces TPD12S016 (85 °C, D14) | `TI_DCU0008A_VSSOP-8_2.3x2mm_P0.5mm` | −40 to +105 | PCA9306TDCURQ1 |
| TPS2553QDBVRQ1 | HDMI 5 V current-limited switch (and spare USB use) | `TI_DBV0006A_SOT-23-6` | −40 to +125 | TPS2552-Q1 [CONFIRM] |
| TPD4E05U06DQAR | 4-channel ESD: USB 3 SuperSpeed pairs, HDMI TMDS (x2) and HDMI DDC/HPD/CEC (x1) | `TI_DQA0010A_USON-10_1x2.5mm_P0.5mm` | −40 to +125 | TPD4E1U06DCKR [CONFIRM] |
| TPD2E2U06DRLR | 2-channel ESD, USB 2.0 and misc lines | `TI_DRL0005A_SOT-5X3` | −40 to +125 | TPD2E2U06DCKR (SC70) |
| XAL7070-472MEC | TPS56637 inductor 4.7 uH (x3) [value set in Stage 4] | `Coilcraft_XAL7070` | −40 to +125 | XAL7070-332MEC |
| XFL4020-222MEC | TPS62132 inductor 2.2 uH [value set in Stage 4] | `Coilcraft_XFL4020` | −40 to +125 | XFL4020-152MEC |

KiCad stock symbols used: Device:L, Device:L_Coupled, Device:R, Device:R_Shunt, Device:D_TVS and Device:D_Schottky. I read their pin numbers from the KiCad 9.0.9 library:

- **L_Coupled.** Pins 1–3 are one winding and 2–4 the other, the same as the Coilcraft MSD1278 numbering.
- **R_Shunt.** Pins 1 and 4 carry the current; 2 and 3 are the sense pins.
- **D_Schottky.** Pin 1 is the cathode, matching pad 1 at the band end on the SMA and SMB footprints.

Notes on individual footprints:

- **TI_Q5B_SON-8.** Drawn from the CSD19532Q5B recommended PCB pattern and rotated 180° so pin 1 is top-left. The drain is one large pad plus four fingers numbered 5–8.
- **Infineon_PG-TDSON-8.** Drawn from the BSC070N10LS5 footprint figure and rotated 90° clockwise. The KiCad stock version numbers every drain pad 5, so the stock comparison uses pins 1–4 only.
- **TI_RPA0010A.** Copied unchanged from the Vayu Ultra library, which was built from TI drawing 4224047/A. The Vayu Ultra repository itself was not modified. I checked its pad coordinates against the drawing labels again in this stage.
- **TI_RVC0020A.** Rebuilt from TI drawing 4219150/B in the TPS25940-Q1 datasheet, which shows pin 1 top-left (rev A in the TPS25940 datasheet drew the same land pattern turned 90°). Pad sizes, pitch and the 1.6 × 2.6 mm thermal pad are unchanged.
- **TI_REX0028A (LMKDB1104).** From TI drawing 4229744/A, page 148: 28 pads 0.6 × 0.2 mm at 0.4 mm pitch, rows 3.8 mm centre to centre, 2.6 mm square thermal pad. Checked on the rendered drawing as well as the text.
- **TI_DCU0008A (PCA9306-Q1).** From TI drawing 4225266/A, page 28: 0.85 × 0.3 mm pads at 0.5 mm pitch, rows 3.1 mm centre to centre, checked on the rendered drawing.
- **Vishay_WSL2512_Kelvin.** Two WSL2512 lands carry the current (pads 1 and 4). A copper-only sense tap sits at the inner edge of each land (pads 2 and 3), where Vishay's sensing-trace guidance places it. Each tap is tied to its land with `net_tie_pad_groups`, so DRC accepts the copper join and the schematic keeps separate sense nets. **Changed 14 December 2026 (TB-3):** the taps were 0.5 × 0.5 mm and lay wholly inside the lands, so any sense trace also touched the land. KiCad's net-tie exemption covers the tied pads, not tracks, and DRC reported a CSA-to-SW1 short. Each tap is now 0.8 × 0.5 mm. 0.3 mm of it overlaps its land and 0.5 mm stands in the 1.27 mm slot. Both taps sit 1.2 mm off centre on the same side, so CSA and CSB leave the slot as a pair with 0.25 mm to the lands. Check C now expects 0.8 × 0.5 mm for pads 2 and 3; Stage 3 reruns at 240 passed.
- **TI_DRB0008A.** The core thermal pad only (1.5 × 1.75 mm). TI's drawing adds side tabs, which I left out because the TPS3431 thermal pad carries no current.

## 4. D14: no active part below +105 °C

You approved D14 on 14 December 2026. Vayu Axis is rated to +85 °C outside a sealed fanless box, so the air at the board runs hotter, and parts rated only to +85 °C ambient would be past their rating at the top of the range. Check F now fails any active part rated below +105 °C unless it is listed as an exception with a reason.

| Was (+85 °C) | Now | Rating | Change to the design |
|---|---|---|---|
| TPS25940ARVCR | TPS25940AQRVCRQ1 | −40 to +125 °C, AEC-Q100 grade 1 | None: same die family, pinout and RVC land pattern |
| TRS3232EIPWR | TRS3232EQPWRQ1 | −40 to +125 °C | None: same pinout and PW land pattern |
| TCA9535PWR | TCA9539QPWRQ1 | −40 to +125 °C, grade 1 | Pin 3 is RESET (was A2), so two address pins instead of three: four addresses, one expander per DO group needs only one |
| BQ32002DR | MCP7940N-E/SN | −40 to +125 °C (E grade) | No trickle charger, which suits the BR1632A primary cell chosen in D24 (no charging allowed). VBAT range 1.3–5.5 V |
| LMK3H0102 ×2 | LMKDB1104Z100REXR + 100 MHz HCSL oscillator | Buffer −40 to +105 °C; oscillator −40 to +105 °C (DSC1124 option L) | One 1:4 buffer feeds SoM ports 0 and 1 and the AI and NVMe slots. The buffer needs a differential reference; the Microchip DSC1124 HCSL MEMS oscillator, ordering option L, is rated −40 to +105 °C and is now built (section 4a) |
| TPD12S016PWR | PCA9306IDCURQ1 + TPS2553QDBVRQ1 + 3 × TPD4E05U06 | −40 to +105 °C, −40 to +125 °C, −40 to +125 °C | PCA9306-Q1 shifts HDMI DDC from 3.3 V (SoM HDMITX0_SCL/SDA are 3.3 V [FL pin table]) to 5 V; TPS2553-Q1 is the current-limited 5 V supply to the connector; two TPD4E05U06 cover the eight TMDS lines and one covers SCL, SDA, HPD and CEC. HPD is divided down to 3.3 V with resistors (Stage 4) |

**Exception.** Coilcraft MSD1278 states −40 to +85 °C ambient at full Irms, with a +125 °C maximum part temperature. The SEPIC is a low-current charger, so the inductor stays inside that limit with derated current. I will confirm this with a loss figure in Stage 4.

Passives (resistors, shunts, TVS, Schottky diodes, power inductors) are judged on their own ratings, all +125 °C or above, and are not part of the D14 rule.

The superseded datasheets are in `archive/datasheets-superseded/`, and the superseded symbol renders are in `archive/stage3-renders-superseded/`.

### Pin types for repeated pins (14 December 2026, found by the power test board ERC)

TPS62132 SW (pins 1–3), TPS25940-Q1 OUT (pins 4–8) and TPS27S100A OUT (pins 5–7) had every repeated pin typed as a power output. Tied together, KiCad ERC reads that as several drivers on one net. Now the first pin of each group is a power output and the rest are passive. Pin numbers, names and footprints are unchanged. After the fix: `warning  stage3    240 checks passed, 0 failed`. Details: docs/02b-power-test-board.md sec. 4.

## 4a. Main-board ICs added on 14 December 2026

Five data sheets were found on distributor and maker hosts this session can reach. Four parts are fully built; the SE050 has its symbol only.

| Part | Footprint | Land pattern source | Temperature | Notes |
|---|---|---|---|---|
| SLB 9672AU2.0 FW16 TPM | `Infineon_PG-UQFN-32-1_5x5mm_P0.5mm_EP3.6x3.6mm` | Data sheet Rev 1.1 Figure 6, p. 16. The 4.1 mm dimension runs between inner pad edges, so the pad centres are 4.8 mm apart; exposed pad 3.6 mm to GND | −40 to +105 °C (Table 1, AU variant) | The XU variant is +85 °C and is not allowed. Order code [CONFIRM] (O41). Pin 8 NCI/VDD and pin 16 NCI/GND tie to VDD and GND for TCG compliance |
| DP83867ERGZR Gigabit PHY ×2 | `TI_RGZ0048B_VQFN-48_7x7mm_P0.5mm_EP4.1mm` | RGZ0048B example board layout 4218795/B, p. 127 | −40 to +105 °C (p. 1, orderable table) | **D22**: replaces RTL8211FI, which is rated −40 to +85 °C (Realtek rev 1.4, Table 55) |
| DSC1124CL2-100.0000T HCSL oscillator | `Microchip_H5A_VDFN-6_3.2x2.5mm_P1.05mm` | Drawing C04-3007A, p. 16. Pads 1, 3, 4, 6 are 1.00 mm wide; pads 2 and 5 are 0.60 mm | −40 to +105 °C (ordering option L) | The ordering page names package C "CDFN" while the land-pattern page says VDFN for the same 3.2 × 2.5 mm body [CONFIRM with Microchip]. Pin 1 is bottom-left as drawn; checked on the render |
| STM32G071KBT3 RS232 UART bridge (D23) | `ST_LQFP32_7x7mm_P0.8mm` | DS12232 Rev 5 Figure 40, p. 120: pads 1.2 × 0.45 mm, pitch 0.8 mm, 7.4 mm inner and 9.8 mm outer, so 8.6 mm centre to centre | −40 to +125 °C (code 3, p. 139) | Pins from the GP-version LQFP32 pinout, Figure 5, p. 38 only (the check searches only that page, so another package's numbering cannot pass). The 16 top- and bottom-row names are rotated in the figure and were read on the rendered page |
| SE050C2HQ1/Z01SDZ secure element | not built | SOT1969-1, not in the data sheet (O40) | −40 to +105 °C (grade 2) | Order code confirmed in Table 3. Pins 9 and 10 are the I²C target to the SoM; pins 3 and 16 are the I²C controller for sensors and stay unconnected |

Pins read by hand for these parts: STM32G071 top and bottom rows (Figure 5, p. 38, rotated labels), SLB 9672 NCI pins (Table 5, p. 8, two-line row with spaced ranges) and SE050 I2C_SDA/I2C_SCL (Table 5, p. 11, superscript 2 split off by the text layer). Both are in `MANUAL` with the reason.

**RS232 bridge (D23, decided 14 December 2026).** The SC16IS752 and the MAX14830 are both −40 to +85 °C and no I²C/SPI UART bridge rated to +105 °C turned up, so an STM32G071KBT3 does the job with Qynetic firmware (O42). Pin allocation and update path are in D23.

## 4b. Clocks and RTC backup, added on 15 December 2026 (D24, D25, D26)

| Part | Footprint | Land pattern source | Temperature | Notes |
|---|---|---|---|---|
| Micro Crystal CM7V-T1A 32.768 kHz 7.0 pF TB QA ×2 | `MicroCrystal_CM7V-T1A_3.2x1.5mm` | Data sheet p. 1, recommended solder pad: 1.0 × 1.8 mm pads, 1.5 mm gap | −40 to +125 °C (option TB) | RTC and STM32 LSE. Symbol: stock `Device:Crystal`, no polarity |
| Ecliptek EB2532YA18-25.000M TR ×2 | `Ecliptek_EB2532_3.2x2.5mm` | Data sheet p. 3, suggested solder pad layout: four 1.30 × 1.30 mm lands, 0.40 mm and 0.80 mm gaps | −40 to +125 °C (option Y) | PHY reference. The data sheet numbers the pins on the bottom view; the footprint mirrors it to the top view, so pin 1 is top-left. Pins 1 and 3 are the crystal and 2 and 4 the lid, as in stock `Device:Crystal_GND24` |
| Microchip DSC1001DL5-040.0000 ×4 | `Microchip_CDFN2520-4LD_2.5x2.0mm` | Drawing CDFN2520-4LD-PL-1, p. 17: 0.85 × 0.65 mm pads, 0.70 mm gap, 1.65 mm row pitch | −40 to +105 °C (option L) | CAN FD clock (D25). Pins from Table 3-1, p. 7 |

The three footprints have no KiCad stock equivalent with the same orientation; pin 1 was checked by eye on `docs/evidence/stage3/pin1-render-clocks-2026-12-15.png`. The BR1632A cell (D24) is rated −40 to +125 °C, but its footprint waits for the tab-variant drawing (O44).

## 4c. Parts added on 16 December 2026 (Stage 4)

| Part | Footprint | Land source | Temperature | Notes |
|---|---|---|---|---|
| Littelfuse 0456020.ER input fuse (F1, F2) | `Littelfuse_456_NANO2_20A` | 456 data sheet "Recommended Pad Layout", 20/25/30 A: pads 3.25 × 3.43, gap 6.10, overall 12.60 (9.35 centre to centre); body 10.08 × 3.05 | −55 to +125 °C with derating | Stock `Device:Fuse` symbol. No stock equivalent: pin 1 checked on the render. Copper condition: D38 |
| TI TLV76750DRVR isolated-group 5 V LDO (D34) | `TI_DRV0006A_WSON-6_2x2mm_P0.65mm` | DRV0006A example board layout (TLV767 data sheet, 4222173/D): 6 × 0.45 × 0.3, pitch 0.65, rows 1.95, pad 7 1.1 × 1.6 | −40 to +125 °C (orderable TLV76750DRVR) | Pins from Table 5-1, DRV fixed column. The KiCad stock WSON-6 has a 1.0 mm thermal pad against TI's 1.1 mm, so the TI pattern is used |
| TI TMP117AIDRVR board temperature sensor | `TI_DRV0006B_WSON-6_2x2mm_P0.65mm` | DRV0006B land pattern example (TMP117 data sheet): 6 × 0.45 × 0.3, pitch 0.65, rows 1.95. No centre land: the thermal pad is to be left unsoldered for accuracy (sec. 9) | −55 to +150 °C (orderable TMP117AIDRVR) | Do not substitute TMP117MAIDRVR (0 to +85 °C) |

Check output: `docs/evidence/stage3/stage3_lib-output.txt` (302 checks passed, 0 failed; 48 footprints, 39 symbols).

## 5. Parts blocked

None of these has a footprint yet (the SE050 has its symbol). Each needs a document that this session's network refuses: the sites return 403, 404 or bot pages to automated download.

| Part | Needed | Who |
|---|---|---|
| SoM board-to-board receptacles ×4 (FET3588J-C) | Connector MPN, drawing, and the SoM DXF with connector positions and pin 1 (O4) | Forlinx, via Trijal |
| SE050 footprint | NXP package drawing SOT1969-1 (O40) | Trijal: download |
| ~~Littelfuse 0456020.ER fuse~~ | Built 16 December 2026 (sec. 4c) | — |
| 63 V 100 µF hybrid and 63 V 1000 µF hold-up capacitors | Part choice and datasheets (O21) | Trijal |
| Pluggable terminal headers (3.5 mm I/O, 5.08 mm power) | MPN and drawing (Phoenix Contact) | Trijal: download |
| Industrial RJ45 with magnetics ×2 | MPN and drawing (Würth or other) | Trijal: download |
| USB-A 3.0 stacked, USB-C 2.0, HDMI A, microSD, nano-SIM | Drawings (Molex, Hirose, GCT) | Trijal: download |
| M.2 Key-M ×2, Key-B, Key-E | TE drawings. Vayu Ultra has Key-M and Key-E footprints from TE C-2199230; I will copy them once the drawing is here to check them against | Trijal: download |
| BR1632A RTC cell, tab variant | Tab or pin drawing (O44) | Trijal: download |
| MLCC and chip resistors | Standard IPC-7351 chip footprints from the KiCad library; Murata DC-bias data (O22) | Stage 4 |

Please drop the downloaded PDFs into `hardware/datasheets/<maker>/`. I will add each part to `parts_lib.py` and rerun the checks.

## 6. Datasheets added in this stage

Added on 14 December 2026 for D14: TI TPS25940-Q1, TCA9539-Q1, TRS3232E-Q1, LMKDB1104, PCA9306-Q1, TPS2553-Q1 and Microchip MCP7940N.

All in `hardware/datasheets/`:

- **TI:** TLV755P, TPD4E05U06, TPD2E2U06, ISO7721, ISO1430, ISO7742, ADS1115, SN6505B, UCC12050, and the DDC0006A drawing MPDS124I. TPD12S016, TRS3232E, TCA9535, BQ32002, LMK3H0102 and TPS25940 were added on 13 December 2026 and moved to `archive/datasheets-superseded/` under D14.
- **Microchip:** MCP2518FD. The DS20006027B datasheet gives an 8 Mbit/s CAN FD data rate and an E grade of −40 to +125 °C, which closes most of O16.
- **Coilcraft:** ZA9368, XFL4020.
- **Vishay:** WSL, WSK2512, CRCW.

Added on 14 December 2026 for the main board: Infineon SLB9672, TI DP83867, Microchip DSC1104-24, NXP SE050 (Rev 3.8), ST STM32G071 (DS12232 Rev 5) and ST AN2606 (bootloader). On 15 December 2026: Micro Crystal CM7V-T1A, Ecliptek EB2532, Microchip DSC1001/3/4 and Panasonic BR1632A. EA2532 and BR2330A are in `archive/datasheets-unused/`. The Realtek RTL8211F data sheet was read but is not committed: the copy is marked confidential to development partners. MAX14830 and SLB9670 are in `archive/datasheets-unused/` as evidence for D23 and the TPM choice.

TPS2116, TPD1E10B06, ESD351 and TPS7A20 were fetched as candidates and are not used. They are in `archive/datasheets-unused/`.

Added on 16 December 2026 for the Stage 4 schematic (docs/04-schematic.md):
- **TI:** TLV767 (TLV76750DRVR, isolated-group post-regulator, D34), TMP117 (board temperature) and ESD2CAN24-Q1 (CAN bus TVS).
- **Littelfuse:** 456 series (0456020.ER input fuse; the "Recommended Pad Layout" is the source for the F1/F2 footprint).
- **GCT:** USB4105 (USB-C, −40 to +85 °C) and SIM8060 (nano-SIM, −20 to +85 °C, which fails the −40 °C rule: O56).
- **Hirose:** DM3AT microSD (−25 to +85 °C), kept as the evidence for D27.
- **Würth:** 74990101210, a magjack candidate (O57).

The project symbols written by the schematic generator (`hardware/kicad/vayu-axis/vayu-axis-main.kicad_sym`) are not Stage 3 library parts. They cover the SoM connector halves, a nano-SIM symbol with a shield pin, a magjack placeholder, a 2N7002 symbol, and M.2 socket copies with retyped clock pins. The TLV767 moved into the Stage 3 library on the same day (sec. 4c).

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
