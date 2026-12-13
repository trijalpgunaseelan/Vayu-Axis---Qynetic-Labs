# Vayu Axis: hardware design package

Industrial fanless DIN-rail edge-AI controller from Qynetic Labs: an RK3588J module on a 120 × 90 mm carrier, 9–36 V DC dual input, −40 to +85 °C, isolated CAN FD, RS485, RS232 and 24 V digital I/O.

**Revision:** A0 · **Date:** 13 December 2026 · **Status:** Stage 2 power front end waiting for review. Power front-end schematic only; no PCB yet.

## Where things are

| Path | Contents |
|---|---|
| [`docs/00-som-comparison.md`](docs/00-som-comparison.md) | RK3588J module comparison and recommendation (gate before Stage 1) |
| [`docs/01-architecture.md`](docs/01-architecture.md) | Stage 1: connector map summary, serial allocation, PCIe/USB lanes, power tree and budget, isolation, thermal |
| [`docs/01a-som-connector-map.md`](docs/01a-som-connector-map.md) | All 400 SoM B2B pins and their carrier nets (generated) |
| [`docs/02-power-front-end.md`](docs/02-power-front-end.md) | Stage 2: power front end, surge, stress, hold-up, losses, derating review |
| [`docs/06-open-items.md`](docs/06-open-items.md) | Decisions, open items with owners, risks |
| [`docs/evidence/`](docs/evidence/) | Source extracts and check outputs (ERC, DRC, scripts) for each stage |
| [`docs/brand/logos/`](docs/brand/logos/) | Qynetic logo files, copied from the Vayu One repository |
| `hardware/kicad/` | KiCad 9 projects; `vayu-axis-power/` is the generated Stage 2 sheet |
| `hardware/datasheets/` | Vendor PDFs the design cites |
| `bom/` | BOM with MPN, temperature grade and an alternate per line (Stage 7) |
| `tools/` | `som_mux.py`, `som_alloc.py`, `map_md.py` (connector map and checks), `power_budget.py`, `stage2_stress.py` (stress and derating), `kicad/` (schematic generator) |
| `archive/` | Superseded files. Nothing is deleted |

## Stages

| # | Stage | Status |
|---|---|---|
| 0 | SoM comparison | Done: Forlinx FET3588J-C chosen |
| 1 | Architecture pack | Approved 13 December 2026 |
| 2 | Power front end | Waiting for review: `docs/02-power-front-end.md` |
| 3–10 | Library → qualification plan | Not started |

## Support

contact@qyneticlabs.com

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
