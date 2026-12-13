# Vayu Axis: hardware design package

Industrial fanless DIN-rail edge-AI controller from Qynetic Labs: an RK3588J module on a 120 × 90 mm carrier, 9–36 V DC dual input, −40 to +85 °C, isolated CAN FD, RS485, RS232 and 24 V digital I/O.

**Revision:** A0 (pre-architecture) · **Date:** 13 December 2026 · **Status:** Stage 1 architecture pack waiting for review. No schematic or PCB yet.

## Where things are

| Path | Contents |
|---|---|
| [`docs/00-som-comparison.md`](docs/00-som-comparison.md) | RK3588J module comparison and recommendation (gate before Stage 1) |
| [`docs/01-architecture.md`](docs/01-architecture.md) | Stage 1: connector map summary, serial allocation, PCIe/USB lanes, power tree and budget, isolation, thermal |
| [`docs/01a-som-connector-map.md`](docs/01a-som-connector-map.md) | All 400 SoM B2B pins and their carrier nets (generated) |
| [`docs/06-open-items.md`](docs/06-open-items.md) | Decisions, open items with owners, risks |
| [`docs/evidence/`](docs/evidence/) | Source extracts and check outputs (ERC, DRC, scripts) for each stage |
| [`docs/brand/logos/`](docs/brand/logos/) | Qynetic logo files, copied from the Vayu One repository |
| `hardware/kicad/` | KiCad 9 project (from Stage 3) |
| `hardware/datasheets/` | Vendor PDFs the design cites |
| `bom/` | BOM with MPN, temperature grade and an alternate per line (Stage 7) |
| `tools/` | `som_mux.py`, `som_alloc.py`, `map_md.py` (connector map and checks), `power_budget.py` |
| `archive/` | Superseded files. Nothing is deleted |

## Stages

| # | Stage | Status |
|---|---|---|
| 0 | SoM comparison | Done: Forlinx FET3588J-C chosen |
| 1 | Architecture pack | Waiting for review: `docs/01-architecture.md` |
| 2–10 | Power front end → qualification plan | Not started |

## Support

contact@qyneticlabs.com

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
