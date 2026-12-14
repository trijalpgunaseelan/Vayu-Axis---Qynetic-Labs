TB-4 · VAYU AXIS POWER TEST BOARD · CONFIDENTIAL

# Power-only test board

The Stage 2 power front end on its own board. It lets us measure surge, hold-up, loop stability and the switch-over gap, including at −40 °C, while Stages 3–8 of the main board wait on Forlinx drawings. 14 December 2026, TB-A0.

**Gate status, TB-3 (routing) and TB-4 (BOM and fabrication files).** The board is routed:
- KiCad DRC finds 0 violations and 0 unconnected items, and the board matches the schematic (parity 0).
- Every high-current pad sits in its pour, and every power pour fills as one piece.
- The BOM passes the −40 °C temperature gate on all 67 lines.
- The Gerber, drill, placement and BOM files for JLC are generated.

```
** Found 0 DRC violations **
** Found 0 unconnected pads **
Found 0 schematic parity issues
passed   tbroute   pour coverage 61 of 61 high-current pads
passed   tbroute   pour integrity: 25 of 25 F.Cu power pours fill as one piece
passed   tbbom     temperature gate: 67 of 67 lines rated to -40 C or below
passed   tbfab     CPL: 115 placements for 115 BOM parts
```

Section 10 covers TB-3 and section 11 covers TB-4. TB-3 and TB-4 were approved on 14 December 2026, with both deviations accepted: C41 on the bottom side (D20), and gate drives below the TB-2 rule (D21). Section 12 lists what remains before the order. The bring-up and test plan (TB-5) is docs/02c-power-tb-bringup.md.

TB-2 (approved 14 December 2026, stack-up and placement) passed with DRC 0, parity 0 and 365 unconnected items before routing. Its outputs:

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

## 9. Waiting for you at TB-2 (approved 14 December 2026)

1. **Approval of TB-2:** the stack-up, rules and placement above.
2. **JLC questions (O35)**, to send with the quote request:
   - (a) Can you etch 0.20 mm pad gaps in 2 oz outer copper?
   - (b) Which 4-layer, 1.6 mm stack-up do you offer with 2 oz outer and 1 oz inner?
   - (c) What are your minimum via and annular-ring rules for 2 oz?
3. **Still open from TB-1:** the KEMET A780 datasheet (O33) and the Eaton public datasheet (O32).


## 10. TB-3: routing and copper

**Gate status, TB-3.** KiCad DRC on the routed board, with schematic parity:

```
** Found 0 DRC violations **
** Found 0 unconnected pads **
Found 0 schematic parity issues
passed   tbroute   pour coverage 61 of 61 high-current pads
passed   tbroute   pour integrity: 25 of 25 F.Cu power pours fill as one piece
```

Full output: `tb3-checks-run-log.txt` (prep, route, finish, DRC and the route report), `tb3-drc-report.txt` and `tb3-route-report.txt`. Renders: `tb3-routed-fcu.png`, `tb3-routed-bcu.png`, `tb3-routed-in2.png` and `tb3-u3-fanout-fcu.png`.

### How the board is routed

`tools/kicad/route_power_tb.py` rebuilds the board from the TB-2 placement script every time, so the routed board always matches the schematic and the placement code:

1. **prep:**
   - pours the F.Cu power copper and the In1/In2 planes (`tools/kicad/tb_layout.py`) and adds the plane vias;
   - gives every GND pad its own via to In1;
   - fans out the pins the router cannot reach;
   - writes the Specctra DSN.
2. **route:** Freerouting 1.9.0, 60 passes.
3. **finish:**
   - imports the result and puts back the fixed fan-out copper;
   - removes fan-out vias the router did not use;
   - pours GND on F.Cu and B.Cu, stitches it and fills every zone.

The router never sees GND: every GND pad already has a via to the solid In1 plane.

| Net class | Track | Clearance (router) | Nets |
|---|---|---|---|
| Default | 0.25 mm | 0.22 mm | Signals |
| HV | 0.25 mm | 0.22 mm | Input, VIN_OR, switch nodes, sense, BANK and their gate drives |
| GATE | 0.30 mm | 0.22 mm | LO1, HO2, LO2 |
| POWER | 0.30 mm | 0.22 mm | 3V3_SYS, SW_3V3, 12V_SOM (sense and small loads; the current runs in pours) |

DRC limits stay as set at TB-2: 0.21 mm tracks, zones and vias; 0.20 mm pads. The router works to 0.22 mm because its own geometry lands up to 0.01 mm inside its target. Narrowest track on the board: 0.24 mm.

### Changes made to get a clean route

| Change | Why |
|---|---|
| A 2 mm free ring round U1, U2, U3, U5, U6 and U7 in the greedy placement | Passives were placed against the fine-pitch pins and blocked their escape |
| R50 Kelvin taps moved into the slot between the current pads (Stage 3 library, `tools/stage3_lib.py`; footprint regenerated, 240 checks pass) | Tracks from the old taps touched the current pads |
| Fixed fan-out patterns: LM74800 (U1, U2) pins 7–12, and LM5177 (U3) pins 27, 29, 31, 32 and 34 | At 0.5 mm pitch a greedy fan-out boxed in two pins of each group. The patterns stagger the vias in two rows, with every via at least 0.645 mm from a passing track centre |
| Each F.Cu power pour goes to the router as the single pad of a virtual part on its net | Freerouting routed other nets straight through pours given to it as planes or as protected copper, cutting six pours in two |
| LX1, SW2 and 12V_SOM pours extended over L1 pins 1 and 2 and C55 pin 1 | Those pads were half outside their pour |
| U7 SS (pin 9) joined to C102 by a fixed 4 mm track through the GND pour | The shortest path; the router could not reach it |
| **C41 (LM5177 VCC capacitor) moved to the bottom side, over the pin 31 via (D20)** | See below |

### LM5177 VCC capacitor (D20)

U3 pin 31 is VCC, the internal regulator output (LM5177 datasheet p. 5): "Connect a ceramic decoupling capacitor from VCC to PGND." The layout guidance asks to "minimize the current loop path from the VCC, HB1, and HB2 pins through their respective capacitors as these provide the high instantaneous current" (sec. 10.1.2, p. 49).

The TB-2 placement had both VCC capacitors, C41 and C42, by the bottom pin row, about 11 mm from pin 31. Routed, that loop would have run over 20 mm through a via. On the top side there is no room within 3 mm of pins 30/31: the bootstrap capacitors C46 and C47 and the four gate-drive vias fill it.

C41 therefore sits on B.Cu directly over the pin 31 via. The VCC loop is now:

- pin 31;
- 2.2 mm of track to the via;
- a 0.4 mm B.Cu track to C41;
- C41's own GND via, 1.2 mm from its pad.

C42 stays by the bottom row, where pins 6 and 10–12 strap to VCC. C41 is the only bottom-side part and is fitted by hand (TB-4). The bring-up plan checks VCC at C41 (B3a and B9a in docs/02c-power-tb-bringup.md).

Whether two 10 µF 10 V X7R 0805 capacitors give the 10 µF minimum effective capacitance at 5 V (datasheet p. 7) depends on the chosen part's DC-bias curve: O38.

### Gate drive: below the TB-2 rule (D21)

TB-2 set gate drives at 0.5 mm, routed on F.Cu as a pair with their return over In1 (LM5177 sec. 10.1.2). The routed board does not meet that rule:

- Gate tracks are 0.25–0.30 mm. A 0.5 mm track cannot leave a 0.5 mm-pitch pin; the pin stubs are 0.25 mm.
- HO1, LO1, HO2 and LO2 leave U3 through vias and run on B.Cu. B.Cu's nearest plane is In2 (VIN_OR and 12V_SOM, with GND elsewhere), not the In1 GND plane.
- The router does not pair a gate with its return.

The cause is placement. The half-bridges sit 15–18 mm from U3, with the SW1/SW2 pours and C46/C47 between them and the pins. For a bench board that measures loop stability, hold-up and switch-over, I accept this. Switching edges and ringing are measured at T3 and B9a.

The main board (Stage 5) must put Q10–Q13 within about 10 mm of U3, so that the gates run on F.Cu over In1 beside SW or PGND. That is a placement rule for Stage 5, not a change to this board.

### Copper for the FETs

Stage 2 sec. 6 assumes the datasheet RθJA of 50 °C/W, about 6 cm² of 2 oz copper per FET. The F.Cu copper on each drain tab, from the routed board:

| FET | Drain net | F.Cu on the tab | Also on the drain |
|---|---|---|---|
| Q1, Q3 | VIN_A_F, VIN_B_F | 1.25 cm² | — |
| Q2, Q4 | VIN_OR | 1.8–1.9 cm² | In2 VIN_OR plane, 47.5 cm², 75 vias |
| Q10 | VIN_OR | 2.0 cm² | Same plane |
| Q11 | SW1 | 0.69 cm² | — |
| Q12 | 12V_SOM | 2.8 cm² | In2 12V_SOM plane, 37.1 cm², 44 vias |
| Q13 | SW2 | 0.35 cm² | — |
| Q30 | BANK | 0.57 cm² | In2 BANK plane, 21.6 cm², 8 vias |
| Q31 | VIN_OR | 0.35 cm² | VIN_OR plane |
| Q20 | SW_CH | none (charger, 5 W) | — |

No FET has 6 cm² of F.Cu on its tab:

- Q2, Q4, Q10 and Q12 are tied to large In2 planes through vias, which spreads the heat.
- The switch-node pours (Q11, Q13) are kept small on purpose, because switch-node area radiates (LM5177 sec. 10.1.1).
- Q1/Q3 (input OR-ing) and Q13 are the parts to watch.

B10 in the bring-up plan measures every FET's case rise at 9 V and 60 W and checks Tj against 125 °C at +85 °C. That turns the 6 cm² assumption into a measured number for Stage 5 (O39).

### Spacing between VIN and the 46 V bank

BANK (46.3 V) and VIN (up to 36 V, 40 V in the over-voltage test) are never more than 100 V apart, and DRC holds every gap on the board to at least 0.21 mm (0.20 mm inside TI land patterns). D19 takes IPC-2221B Table 6-1 B4 (coated, 31–100 V) at 0.13 mm [CONFIRM: that JLC's mask qualifies as B4]. So 0.20 mm is the governing gap and meets it. Pours keep 0.3 mm from other nets.

This is a bench-board rule only. The main board returns to the IEC 62368-1 / IEC 61010-1 spacing (D19).

### Other findings

- One BANK F.Cu pour (the strip at local 98.4, 98.6) has no room for a plane via. It connects to BANK through its pads on F.Cu; the 0 unconnected result and pour integrity confirm it.
- R44's reference label has no clear silk spot and is on the assembly (Fab) layer only.
- Freerouting does not give the same result on every run (one of three runs left one connection open). The board in the repository is the one the checks above ran on. A re-run must pass the same checks before it replaces it.

## 11. TB-4: BOM and fabrication package

**Gate status, TB-4.** The BOM temperature gate passes; the fabrication files are generated from the TB-3 board:

```
passed   tbbom     temperature gate: 67 of 67 lines rated to -40 C or below
passed   tbfab     16 Gerber and drill files in hardware/fab/vayu-axis-power-tb-A0/vayu-axis-power-tb-A0-gerbers.zip
passed   tbfab     CPL: 115 placements for 115 BOM parts, written to hardware/fab/vayu-axis-power-tb-A0/vayu-axis-power-tb-A0-cpl.csv
```

Full output: `tb4-fab-run-log.txt` and `tb4-part-changes-run-log.txt`.

### BOM (`hardware/kicad/vayu-axis-power-tb/bom/vayu-axis-power-tb-bom.csv`)

- 67 lines, 115 parts. Every line carries its temperature range and its source, and all 67 are rated to −40 °C or below.
- Part changes made at TB-4: D16 (TPS62132), D17 (hybrid capacitors) and D18 (CRCW resistors and X7R 50 V capacitors). See sec. 3 and docs/06-open-items.md.
- 28 lines still carry [CONFIRM]: an order code, a datasheet or a land pattern (listed by the BOM script). None of them changes the board; all must be closed before the order.

### Cost (O37)

| Quantity | Per board, priced lines | Coverage |
|---|---|---|
| 100 boards | Rs 2,931 | 10 of 67 lines, 20 of 115 parts |
| 1,000 boards | Rs 2,809 | Same |

Only 10 lines have an LCSC price so far, so these figures are a floor, not an estimate of the board. The planning rate is Rs 96.5 per USD [CONFIRM]. JLC's quote prices the rest.

### Fabrication package (`hardware/fab/vayu-axis-power-tb-A0/`)

| File | Content |
|---|---|
| `vayu-axis-power-tb-A0-gerbers.zip` | Gerber X2 for 11 layers, Excellon plated and non-plated drill, drill maps, job file |
| `vayu-axis-power-tb-A0-cpl.csv` | JLC placement file, 115 parts; C41 is the only bottom-side row |
| `vayu-axis-power-tb-A0-bom-jlc.csv` | JLC BOM, 67 lines, 10 with an LCSC number |
| `fab-notes.md` | Stack-up, copper, finish, via tenting, and the checks to make before ordering |

Assembly: order top-side assembly only and fit C41 by hand (D20). Also hand-fit the lugs, the bank capacitors and the fuses if JLC does not stock them.

## 12. Waiting for you at TB-3 and TB-4 (approved 14 December 2026, D20 and D21 accepted)

1. **Approval of TB-3 and TB-4,** including two deviations:
   - D20: C41 on the bottom side, fitted by hand.
   - D21: gate drives below the TB-2 rule on this board, and a Stage 5 placement rule to fix it on the main board.
2. **Before the order** (none blocks approval):
   - O35: the JLC questions.
   - O33 and O36: hybrid capacitor land patterns.
   - O32: the Eaton public datasheet.
   - O37: prices.
   - O38: the C41/C42 DC-bias check.
   - The rotation check in JLC's assembly preview.
3. **Board count:** five assembled boards (docs/02c-power-tb-bringup.md sec. 8).

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
