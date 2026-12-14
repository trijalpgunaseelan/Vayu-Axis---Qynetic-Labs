TB-2 · VAYU AXIS POWER TEST BOARD · CONFIDENTIAL

# Power-only test board

The Stage 2 power front end on its own board. It lets us measure surge, hold-up, loop stability and the switch-over gap, including at −40 °C, while Stages 3–8 of the main board wait on Forlinx drawings. 14 December 2026, TB-A0.

**Gate status, TB-2 (stack-up and placement).** Every footprint is placed, KiCad DRC finds 0 violations, and the board matches the schematic (parity 0). The 365 unconnected items are the nets still to route in TB-3:

```
passed   tbpcb     152 of 152 footprints placed on 165 x 112 mm, 4 layers, written to hardware/kicad/vayu-axis-power-tb/vayu-axis-power-tb.kicad_pcb
Found 0 violations
Found 365 unconnected items
Found 0 schematic parity issues
```

Details are in section 8, and section 9 lists what needs you. Outputs:

- `tb2-checks-run-log.txt`: the full TB-2 run
- `tb2-drc-report.txt`: KiCad DRC with schematic parity
- `tb2-placement-report.txt`: gate-drive, sense and hot-loop distances, and FET orientation
- `tb2-placement-silk.png`, `tb2-placement-assembly.png`: renders

TB-1 (approved 14 December 2026, specification and schematic) passed these checks: The generator, KiCad ERC and the netlist parity check all pass:

```
passed   tbgen     152 parts, every footprint resolves to a file
passed   tbgen     every symbol pin has a pad of the same number and the reverse (NOPIN: LM74800 pad 13)
passed   tbgen     160 symbols, 72 nets written to hardware/kicad/vayu-axis-power-tb/vayu-axis-power-tb.kicad_sch
passed   tbgen     every local net has two or more pins
 ** ERC messages: 0  Errors 0  Warnings 0
passed   parity    72 nets, 426 pin connections match KiCad's netlist exactly
```

TB-1 outputs, also in `docs/evidence/power-tb/`:

- `checks-run-log.txt`: commands and their output
- `tb-erc-report.txt`: KiCad 9.0.9 ERC
- `tb-netlist.txt`, `tb-kicad-netlist.net`, `tb-parity-output.txt`: intended netlist, KiCad netlist, parity result
- `vayu-axis-power-tb-schematic.pdf`: plotted sheet
- `Eaton_CP6125L.svg`: the one footprint built for this board only
- `stage2-erc-after-refactor.txt`: Stage 2 sheet ERC after the circuit moved into a shared module

---

## 1. What the board is for

The Stage 2 analysis (docs/02-power-front-end.md) leaves five things that only hardware can settle. The test board exists to settle them before the main board is laid out.

| # | Question | Stage 2 reference | How the board answers it |
|---|---|---|---|
| T1 | Does the input survive ±0.5 kV line to line (2 Ω) and the reverse and over-voltage cases? | D12, sec. 3; O23 | M4 lug inputs take a surge generator; test pads on VIN_A_F, HG_A, DG_A and VIN_OR |
| T2 | Is the hold-up at least 100 ms at full load, and at −40 °C? | sec. 5; risk "cold capacitance" | Load on the 12V_SOM lugs; scope on 12V_SOM, BANK, PWR_FAIL_L and DUMP_EN |
| T3 | Are the LM5177 and LM5156 loops stable across 9–36 V, load and temperature? | O24 | 20 Ω injection resistor at the top of each feedback divider, test pads either side |
| T4 | What is the gap between input loss and the dump switch taking over, and is the 0.5 V margin above UVLO real? | risk "switch-over gap"; O24 | PF_SNS, PWR_FAIL_L, DUMP_EN, G_DMP and 12V_SOM on one capture |
| T5 | Do the Stage 3 footprints solder and fit? | Stage 3 | Every custom part uses the Stage 3 library footprint |

The board does not test the SoM's load profile. The bench load is an electronic load set to the Stage 2 power budget (60 W electrical, D7).

## 2. What it contains

The circuit is the Stage 2 power front end, with the same parts, values and nets, built by the same code. On 14 December 2026 the circuit moved from `tools/kicad/gen_power_sch.py` into `tools/kicad/power_circuit.py`, so both sheets come from one source (backup: `archive/gen_power_sch-2026-12-14-pre-tb.py`). After the move:

- the Stage 2 netlist is byte-identical to the committed one;
- Stage 2 ERC is still 0 (`stage2-erc-after-refactor.txt`);
- Stage 2 parity passes, 67 nets and 364 pin connections.

The committed Stage 2 sheet was left as it was.

Differences from the Stage 2 sheet:

| Item | Stage 2 sheet | Test board | Why |
|---|---|---|---|
| Inputs J1–J4 | 2-pole pluggable header [CONFIRM] | Plated M4 ring-lug pads, + and − per input (KiCad `MountingHole_4.3mm_M4_Pad`) | No connector drawing needed (O29); surge generator and supply leads bolt on |
| Output J5, J6 | Global label to the SoM | M4 ring-lug pads on 12V_SOM and GND | Electronic load |
| Fuses F1, F2 | Littelfuse 0456020.ER [CONFIRM] | Eaton CP6125L20A (sec. 3) | A datasheet for the part is in hand; the Littelfuse one is not (O20) |
| Bulk C30–C32 | 63 V 100 µF hybrid [CONFIRM] | KEMET A780MS107M1JLAS030 [CONFIRM] | Candidate named; datasheet still needed (O33) |
| Bank C80–C84 | 63 V 1000 µF, −40 °C [CONFIRM] | Vishay MAL215058102E3, 150 RMI | Datasheet in `hardware/datasheets/vishay/150RMI.pdf` |
| R47 top, R72 top | 12V_SOM, BANK | FB_TOP_BB, FB_TOP_CH through R100, R101 (20 Ω) | Loop injection (T3) |
| 3V3_SYS | From the SoM carrier | U7 TPS62132 from 12V_SOM | Pull-ups R62, R63, R74 need 3.3 V |
| Test pads | None | TP1–TP27, 2 mm pads, four of them GND | Probing; no part to buy |
| Mounting | — | H1–H4, M3 | Bench standoffs and the cold chamber |
| Symbols and footprints | Stage 2 symbols, stock or empty footprints | Stage 3 library for every custom part | Tests the library (T5) |

The injection resistors move the set points by a negligible amount: 20 Ω in series with 71.5 kΩ is 0.03 %, and with 453 kΩ under 0.01 %. Proposal for the main board: keep a 0603 position at the same place, fitted with 0 Ω. That way a production unit can still be loop-tested.

### 3V3_SYS buck (U7)

This follows the TPS6213x datasheet SLVSAG7F (the TPS62132 is the fixed 3.3 V version, section 5 Device Comparison Table, page 3; TB-4 decision D16), Figure 9-1 and Table 9-1 (page 13): 10 µF 25 V input, 100 nF, 3.3 nF soft-start, 2.2 µH XFL4020, 22 µF output and a 100 kΩ PG pull-up. Pin choices, from Table 6-1 (page 3):

- FB goes to AGND, as recommended for the fixed-output version.
- FSW is low (2.5 MHz). The datasheet makes low mandatory at start-up.
- DEF is low (nominal output).
- EN is tied to 12V_SOM. That is within the EN limit of VIN + 0.3 V (Absolute Maximum Ratings, page 4).
- AVIN and PVIN take 12V_SOM, inside their 20 V absolute maximum.

The only change from Table 9-1: the output capacitor is 10 V, not 6.3 V, for DC-bias margin [CONFIRM MPN].

## 3. Parts new to this board

| Ref | Part | Key ratings | Temperature | Source |
|---|---|---|---|---|
| F1, F2 | Eaton CP6125L20A | 20 A; 72 V DC; 500 A DC interrupting; 2.3 mΩ; pre-arcing I²t 210 A²s | −55 to +125 °C "with proper correction factor" | Eaton Engineering Product Specification, CP6125L Series Rev C (copy hosted by Digi-Key). Marked confidential by Eaton, so it is not committed: public datasheet needed (O32) |
| C80–C84 | Vishay MAL215058102E3 (150 RMI) | 1000 µF 63 V; 16 × 31 mm (Ø max 16.5, L max 33.5, lead 0.8, pitch 7.5); IR 1900 mA (105 °C, 100 kHz); Z 0.042 Ω at +20 °C, 0.295 Ω at −40 °C | −55 to +105 °C | Vishay doc 28323, 11-Oct-2023: page 1 (category temperature), Table 2 page 4 (electrical row), dimensions pages 2–3 |
| C30–C32 | KEMET A780MS107M1JLAV030 (D17; replaces the JLAS030 suffix) | 100 µF 63 V polymer, 30 mΩ; D10 × L12.7 mm | −55 to +125 °C | LCSC C3275652 listing and the KEMET A780 series datasheet copy hosted by LCSC; land pattern [CONFIRM] (O33) |
| C54, C55 | Panasonic EEH-ZA1E101XP (D17) | 100 µF 25 V hybrid, 30 mΩ; D6.3 × 7.7 mm | −55 to +105 °C | LCSC C264047 listing; land pattern [CONFIRM] (O36) |
| U7 | TI TPS62132RGTR (D16; the TPS62133 first drawn here is the 5.0 V version) | 3–17 V in, fixed 3.3 V, 3 A | −40 to +125 °C | SLVSAG7F sec. 5 Device Comparison Table (page 3); TI orderable table |
| L3 | Coilcraft XFL4020-222MEC | 2.2 µH | −40 to +125 °C ambient | Stage 3 library |
| R100, R101 and all resistors | Vishay CRCW e3, 1 % (D18), e.g. CRCW060320R0FKEA | — | −55 to +155 °C | Vishay doc 20035, page 1 (`hardware/datasheets/vishay/CRCW-e3.pdf`) |
| C100–C103 and unrated small-signal capacitors | X7R 50 V 0603 MLCC (D18) | — | X7R −55 to +125 °C | Order codes [CONFIRM] at the JLC BOM match (O37) |
| J1–J6, TP1–TP27, H1–H4 | Copper pads and holes | — | No part | KiCad 9 stock footprints |

### Fuse checks against Stage 2

| Check | Value | Result |
|---|---|---|
| DC voltage rating against the highest steady input | 72 V DC against 36 V | Passes |
| Pre-arcing I²t against one 0.5 kV, 2 Ω surge | Upper bound: 250 A peak held flat for 20 µs = 1.25 A²s, against 210 A²s | Passes with more than 150× margin. The real waveform decays and the TVS clamps, so the real figure is lower |
| Interrupting rating against the prospective DC fault current | 500 A at 72 V DC | **Risk.** An industrial 24 V supply limits its own short-circuit current. A battery bank or a large bus may not. Proposal: state "supply with prospective short-circuit current ≤ 500 A, or an upstream breaker" in the installation manual, and ask the cert lab (O34) |
| Copper under the land | Eaton sec. 8.1 (page 10 of 13): minimum 100 µm copper for 20–40 A ratings | **Not met on this board, by decision (D15, sec. 8).** Outer copper is 2 oz (70 µm). The fuse is tested on the bench, and the main-board fuse is reopened (O20) |

The fuse footprint `VayuAxisTB:Eaton_CP6125L` lives in `hardware/kicad/vayu-axis-power-tb/vayu-axis-tb.pretty`, not in the Stage 3 library. It moves into the library once Eaton's public datasheet confirms the same land (O32).

- Pads: 3.76 × 4.0 mm, 6.36 mm centre to centre.
- Courtyard: from the 6.2 × 2.6 mm body (spec section 5).

### Hold-up bank: what the datasheet changes

- **Cold impedance.** 0.295 Ω per capacitor at −40 °C, so five in parallel give about 0.06 Ω. At a 5 A dump current that is about 0.3 V of drop, small against the 46.3 V bank. The cold capacitance loss is not tabulated in Table 2. The Stage 2 30 % allowance stays until T2 measures it.
- **Height.** The 1000 µF 63 V part in this series is the 16 × 31 mm case, up to 33.5 mm tall. Stage 2 assumed 25 mm (O25, docs/02-power-front-end.md sec. 5). This matters for the main board enclosure, not for this board. Options for Stage 5 and Stage 9:
  - a shorter 63 V series in an 18 mm diameter case;
  - laying the capacitors flat;
  - accepting 33.5 mm.

  Recorded in O25.

## 4. Stage 3 library change found by this board

The first TB-1 ERC run found 2 errors. TPS6213x pins 1, 2 and 3 (all SW) were typed as power outputs, so tying them together read as three drivers on one net.

The same pattern was in two other parts:

- TPS25940-Q1: OUT, pins 4–8;
- TPS27S100A: OUT, pins 5–7.

The fix in `tools/kicad/parts_lib.py` (backup: `archive/parts_lib-2026-12-14-pre-tb-pintype.py`):

- the first pin of each group stays a power output;
- the rest are passive.

The Stage 3 checks were rerun afterwards:

```
warning  stage3    240 checks passed, 0 failed; 38 footprints, 31 symbols built; 15 parts blocked on vendor drawings or datasheets
```

Only electrical types changed. Pin numbers, names and footprints did not.

## 5. Checks run for TB-1

| Check | Tool | Result |
|---|---|---|
| Every part has a footprint, and every footprint file exists | `gen_power_tb.py` | Passed, 152 parts |
| Symbol pins and footprint pads match both ways | `gen_power_tb.py` | Passed. The only exception is LM74800 pad 13 (RTN, leave floating per SNOSD95C Table 6-1), as in Stage 3 |
| No local net with a single pin | `gen_power_tb.py` | Passed |
| ERC, all severities | `kicad-cli sch erc` 9.0.9 | 0 errors, 0 warnings |
| Intended netlist against KiCad's netlist | `tools/kicad/net_parity.py` | Passed, 72 nets, 426 connections. Stage 2: 67 nets, 364 connections |

## 6. Plan for the rest of the test board

| Phase | Output | Gate |
|---|---|---|
| TB-1 | This spec and the schematic | ERC 0, parity 0: approved 14 December 2026 |
| TB-2 | Stack-up, board outline, rules, placement | DRC 0 and parity 0 with every part placed: **reached, waiting for your approval** (sec. 8) |
| TB-3 | Routing, pours, thermal copper | DRC 0, 0 unconnected, parity 0, creepage between VIN and the 46 V BANK checked, FET copper areas measured |
| TB-4 | BOM with temperature ratings and alternates, fab and assembly package | No part below −40 °C; every [CONFIRM] closed or accepted |
| TB-5 | Bring-up and test plan for T1–T5, with pass limits taken from Stage 2 | Your approval |

Board size is set in TB-2 from placement. The bank alone takes about 1,300 mm².

## 7. Waiting for you at TB-1 (answered 14 December 2026)

1. **Copper weight (O31).** The fuse needs 100 µm copper under its land. Choose one:
   - (a) a heavy-copper stack-up for this board, at extra cost and lead time;
   - (b) 2 oz outer copper, with the fuse run under Eaton's rating conditions only on the bench, and the main board decision deferred;
   - (c) a different fuse.

   Recommendation: (a) for the test board, because that is what the main board will need, and the board proves it.
2. **Eaton public datasheet (O32).** Please download the CP6125L datasheet from eaton.com (the site refuses this session) into `hardware/datasheets/eaton/`.
3. **KEMET A780 datasheet (O33).** Needed for case size and footprint, the ESR and ripple ratings, and the −40 °C figures. Drop it into `hardware/datasheets/kemet/`.
4. **Approval of TB-1**, including the injection-resistor proposal for the main board (sec. 2).


## 8. TB-2: stack-up, rules and placement

### Copper weight: why not heavy copper

At TB-1 I recommended heavy copper without checking it against the fine-pitch parts. That was a mistake. Before drawing the stack-up, I measured the smallest pad-to-pad gap on every footprint this board uses:

| Smallest gap | Parts (land pattern from TI) |
|---|---|
| 0.20 mm | LM5177 (DCP), TPS48110 (DGX), LM5156 (DSS) |
| 0.25 mm | LM74800 (DRR) |
| 0.26 mm | TPS62132 (RGT) |

Fabricators quote about 10 mil (0.25 mm) minimum spacing for 3 oz outer copper, and JLC lists only 1 and 2 oz for outer layers. Copper weight applies to a whole layer, so the board cannot carry 100 µm under the fuse and 0.20 mm gaps under the controllers. You chose to keep 2 oz outer and test the fuse on the bench (**D15**, 14 December 2026):

- The Eaton 100 µm land condition is not met on this board.
- The bench plan (TB-5) measures the fuse body temperature rise at 8 A (the 9 V full-load input, 7.76 A in Stage 2) and at 20 A. That is evidence for us, not a rating.
- The main-board fuse is reopened (O20). It must be rated on 70 µm copper, at least 60 V DC and at least 500 A DC interrupting.

Side finding: the Littelfuse product page lists the Stage 2 candidate 0456020.ER at 65 V DC maximum, not the 125 V DC Stage 2 recorded [CONFIRM from the datasheet, which this session cannot download]. Recorded in O20.

### Stack-up

4 layers, 1.6 mm, ENIG. Dielectrics are JLC-class values [CONFIRM against the stack-up JLC offers for 2 oz outer at order, O35].

| Layer | Copper | Use |
|---|---|---|
| F.Cu | 70 µm (2 oz) | All parts; power pours; FET thermal copper |
| prepreg | 0.21 mm | — |
| In1.Cu | 35 µm (1 oz) | Solid GND plane. The LM5177 datasheet asks for at least one inner ground plane (sec. 10.1) |
| core | 0.965 mm | — |
| In2.Cu | 35 µm (1 oz) | Power pours: VIN_OR, 12V_SOM, BANK; GND elsewhere |
| prepreg | 0.21 mm | — |
| B.Cu | 70 µm (2 oz) | GND and FET thermal copper; no parts |

Stage 2 assumes about 6 cm² of 2 oz copper per FET for its junction temperatures (docs/02-power-front-end.md, sec. 6). TB-3 measures the poured areas against that.

### Rules (`vayu-axis-power-tb.kicad_dru`)

| Rule | Value | Source |
|---|---|---|
| Clearance, pads | 0.20 mm | TI land patterns above. JLC's 2 oz note asks for more than 8 mil (0.203 mm), so JLC must confirm 0.20 mm gaps in 2 oz (O35) |
| Clearance, tracks, zones and vias | 0.21 mm | JLC help, copper weight: "larger than 8mil" for 2 oz |
| Track width | 0.21 mm minimum | Same |
| Via | 0.6 mm / 0.3 mm drill | Conservative for 2 oz [CONFIRM, O35] |
| Copper to edge | 0.5 mm | Conservative |

### Placement

`tools/kicad/gen_power_tb_pcb.py` builds the board from KiCad's own netlist of the TB-1 sheet. Every footprint, pad net and symbol link therefore comes from the drawn schematic, and KiCad's parity check confirms it.

- **Outline:** 165 × 112 mm with an M3 hole at each corner, sized for probing and thermal copper. The bank capacitors are 33.5 mm tall; that does not matter on the bench.
- **Flow:** inputs A and B on the left, then the VIN_OR bulk, then the LM5177 stage at the top right, with the 12V_SOM lugs on the right edge. The charger, dump switch and power-fail monitor sit across the middle, and the five bank capacitors run along the bottom edge.
- **Fixed parts:** power parts are placed by hand. Every SON-8 FET is turned so its drain faces the capacitor or fuse it connects to, and each half-bridge shares its switch node on one side. The buck and boost hot loops (LM5177 sec. 10.1.1) therefore close across the FET pair. The input ceramics sit 8–11 mm from the buck FETs, and the output ceramics 9–10 mm from the boost FETs.
- **Small parts:** a greedy search puts each passive and test pad at the free spot nearest the pins it connects to, with 1.2 mm between courtyards.
- **Labels:** reference labels go on silk wherever they clear every pad and silk outline. Three (R43, R47, R71) would not fit and are on the assembly (Fab) layer only.

Distances to watch in routing (`tb2-placement-report.txt`, straight line between pads):

| Net | Span | TB-3 rule |
|---|---|---|
| HO1, LO1, HO2, LO2 | 17.9, 16.3, 15.9, 18.5 mm | Route each gate with its return (SW1, SW2 or PGND) as a pair, 0.5 mm wide, on F.Cu over the In1 ground (LM5177 sec. 10.1.2) |
| HB1, HB2 | 4.3, 4.2 mm | Shortest path |
| CSA, CSB (R50 Kelvin sense) | 7.2, 10.4 mm | Route as a pair from the R50 sense pads |
| HG_A/B, DG_A/B (LM74800) | 13.8, 8.9 mm | Not switching; 0.3 mm |

The gate runs are longer than ideal: the two half-bridges are 30 mm apart because L1 and R50 sit between them. That is acceptable for loop and hold-up tests. The main board (Stage 5) should do better, and the bench measurements of switching edges will show by how much.

### Checks run for TB-2

| Check | Result |
|---|---|
| Schematic regenerated (deterministic UUIDs; lugs, test pads and holes out of the BOM): ERC | 0 errors, 0 warnings |
| Schematic parity (intended against KiCad netlist) | 72 nets, 426 connections |
| Every footprint placed, inside the 1 mm edge allowance, no fixed-part overlap | 152 of 152 |
| KiCad DRC, all severities, with schematic parity | 0 violations, 0 parity issues; 365 unconnected (routing) |
| Stage 2 sheet with the edited `schlib.py` | Netlist identical to the committed one |

## 9. Waiting for you at TB-2

1. **Approval of TB-2:** the stack-up, rules and placement above.
2. **JLC questions (O35)**, to send with the quote request:
   - (a) Can you etch 0.20 mm pad gaps in 2 oz outer copper?
   - (b) Which 4-layer, 1.6 mm stack-up do you offer with 2 oz outer and 1 oz inner?
   - (c) What are your minimum via and annular-ring rules for 2 oz?
3. **Still open from TB-1:** the KEMET A780 datasheet (O33) and the Eaton public datasheet (O32).

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
