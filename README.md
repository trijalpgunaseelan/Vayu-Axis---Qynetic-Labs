# Vayu Axis: hardware design package

Industrial fanless DIN-rail edge-AI controller from Qynetic Labs: an RK3588J module on a 120 × 90 mm carrier, 9–36 V DC dual input, −40 to +85 °C, isolated CAN FD, RS485, RS232 and 24 V digital I/O.

**Revision:** A0 · **Date:** 14 December 2026 · **Status:** Stage 3 library built for 41 parts (D14: none below +105 °C); gate waiting on vendor drawings for 15 more. Power-only test board: routed (TB-3: DRC 0, unconnected 0, parity 0), BOM and JLC fabrication files generated (TB-4), bring-up plan written (TB-5); TB-3 and TB-4 approved 14 December 2026. Next: close the pre-order items (O32, O33, O35–O38) and order. Main board Stages 4–10 wait on the Forlinx SoM drawings.

## Where things are

| Path | Contents |
|---|---|
| [`docs/00-som-comparison.md`](docs/00-som-comparison.md) | RK3588J module comparison and recommendation (gate before Stage 1) |
| [`docs/01-architecture.md`](docs/01-architecture.md) | Stage 1: connector map summary, serial allocation, PCIe/USB lanes, power tree and budget, isolation, thermal |
| [`docs/01a-som-connector-map.md`](docs/01a-som-connector-map.md) | All 400 SoM B2B pins and their carrier nets (generated) |
| [`docs/02-power-front-end.md`](docs/02-power-front-end.md) | Stage 2: power front end, surge, stress, hold-up, losses, derating review |
| [`docs/02b-power-test-board.md`](docs/02b-power-test-board.md) | Power-only test board: purpose, new parts, stack-up, placement, routing (TB-3), BOM and fabrication files (TB-4) |
| [`docs/02c-power-tb-bringup.md`](docs/02c-power-tb-bringup.md) | Power-only test board: bring-up and test plan with pass limits (TB-5) |
| [`docs/03-library.md`](docs/03-library.md) | Stage 3: component library, checks A–F, D14 temperature swaps, blocked parts |
| [`docs/06-open-items.md`](docs/06-open-items.md) | Decisions, open items with owners, risks |
| [`docs/evidence/`](docs/evidence/) | Source extracts and check outputs (ERC, DRC, scripts) for each stage |
| [`docs/brand/logos/`](docs/brand/logos/) | Qynetic logo files, copied from the Vayu One repository |
| `hardware/kicad/` | KiCad 9 projects; `vayu-axis-power/` is the generated Stage 2 sheet; `vayu-axis-power-tb/` is the power-only test board (routed); `lib/` is the Vayu Axis symbol and footprint library |
| `hardware/fab/vayu-axis-power-tb-A0/` | Test board Gerbers, drill, JLC placement and BOM files, fabrication notes |
| `hardware/datasheets/` | Vendor PDFs the design cites |
| `bom/` | BOM with MPN, temperature grade and an alternate per line (Stage 7) |
| `tools/` | `som_mux.py`, `som_alloc.py`, `map_md.py` (connector map and checks), `power_budget.py`, `stage2_stress.py` (stress and derating), `stage3_lib.py` (library build and checks), `kicad/` (schematic and footprint generators, part definitions, `net_parity.py`); `data/parts_register.csv` |
| `archive/` | Superseded files. Nothing is deleted |

## Stages

| # | Stage | Status |
|---|---|---|
| 0 | SoM comparison | Done: Forlinx FET3588J-C chosen |
| 1 | Architecture pack | Approved 13 December 2026 |
| 2 | Power front end | Approved 13 December 2026 (DEV-01 accepted) |
| 3 | Library | 41 parts built, all checks pass, D14 applied; gate blocked on 15 parts (vendor drawings): `docs/03-library.md` |
| TB | Power-only test board | TB-1 and TB-2 approved 14 December 2026. TB-3 routed: DRC 0, unconnected 0, parity 0. TB-4 BOM (temperature gate 67 of 67) and JLC files generated. TB-5 bring-up plan written. TB-3 and TB-4 approved 14 December 2026 with D20 and D21; pre-order items open: `docs/02b-power-test-board.md` sec. 10–12 |
| 4–10 | Schematic → qualification plan | Not started |

## Support

contact@qyneticlabs.com

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
