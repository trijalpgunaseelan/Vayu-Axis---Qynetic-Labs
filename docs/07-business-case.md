BUSINESS CASE · VAYU AXIS REV A0 · CONFIDENTIAL

# Vayu Axis business case: competitors, platform, certification, reliability, margin and market

Date: 15 December 2026. Prepared by Qynetic for Trijal P G.

Workbook: `docs/business/vayu-axis-margin-model-2026-12-15.xlsx` (built by `tools/margin_model.py`; all results are formulas, all inputs are blue cells with their basis beside them).

How to read this page:

- **Estimate** means the figure is not from a quote or a datasheet. Each one says how to verify it.
- **Listed** means a public web page showed the figure on the date given. Prices change; treat them as indicative.
- **Design target** means a Vayu Axis figure that is not yet proved by test.
- Your competitor workbook did not arrive in this chat. This page is built from public sources only and should be reconciled with the workbook when it is re-uploaded.
- Design basis as you chose: FET3588J-C (RK3588J, 6 TOPS NPU) plus one Hailo-8 M.2 (26 TOPS) = 32 TOPS, 8 GB LPDDR4. A 16 GB SKU already exists in the design (Axis 16 AI, D10). "16 isolated GPIO" is read as 8 isolated DI + 8 isolated DO, as in the architecture pack.

## Summary

1. **Rs 1,09,999 does not reach 40% gross margin on any SKU** at 100 or 1,000 units on the current cost estimates. The nearest is Axis 8 (no accelerator) at 1,000 units: 36.4%. With the Hailo-8 (Axis 8 AI) it is 21.6% at 1,000 units and −1.3% at 100.
2. **Rs 64,999 loses money on every SKU** (gross margin −6% to −120%). Remove it from the website.
3. **Recommended prices**, incl. GST: Axis 8 Rs 1,19,999; Axis 8 AI Rs 1,49,999; Axis 16 AI Rs 1,69,999. Each reaches 41.6 to 42.7% at 1,000 units. The first 100 units come in at 23–27%. No price that a buyer would accept gives 40% at 100 units, so the launch lot should be priced as pilots with NRE recovered at volume.
4. **Make in India Class-I (at least 50% local content) is reached only at the recommended prices**, and only just (50.5–51.7% at 1,000 units). At Rs 1,09,999 every SKU is Class-II or non-local. Local content is the main lever for government sales, so the price and the Indian share of the build are one decision.
5. **Platform:** keep the RK3588J (FET3588J-C) and Hailo-8 for Rev A. Name the **TI AM69A** (on the Toradex Aquila AM69 module) as the backup. It has inline ECC, a 32 TOPS on-chip accelerator, a −40 to +105 °C SoC rating, and published availability to 2034+.
6. **ECC:** Vayu Axis Rev A cannot offer ECC DRAM. No Rockchip document read so far shows DRAM ECC on the RK3588. Do not advertise ECC on Rev A. Offer it through the AM69A variant for buyers who require it.
7. **58 TOPS** needs a second Hailo-8. That adds Rs 13,500 to 15,700 per module and up to 8.25 W per module, which breaks the 25 W sustained thermal envelope (D7) at +85 °C. Keep 32 TOPS as the catalogue figure.
8. **Certification budget:** about Rs 60 lakh in total, of which Rs 38.7 lakh is needed for the industrial product (estimates). The rest is the rail and sealed-enclosure variants.
9. **Two segment risks need answers before you sell:**
   - Power utilities and defence may restrict equipment with Chinese-origin components (sec. 2.4). The RK3588J is from Rockchip, China.
   - Substations need IEC 61850-3 class EMC, which is more severe than IEC 61000-6-2.

## 1. Competitors

### 1.1 Industrial edge AI computers sold or orderable in India

| Product | Compute | TOPS (vendor figure) | Operating range | Isolation and I/O | Certifications found | Warranty | Price found | India availability |
|---|---|---|---|---|---|---|---|---|
| Seeed reComputer Industrial J4012 | Jetson Orin NX 16 GB | 100 (sparse INT8) | −20 to +60 °C with 0.7 m/s airflow ([Seeed datasheet](https://files.seeedstudio.com/Bazaar/product_pdf/110110191.pdf)) | Not isolated per port in the datasheet read | CE/FCC per Seeed (verify) | 2 years ([Seeed datasheet](https://files.seeedstudio.com/Bazaar/product_pdf/110110191.pdf)) | Rs 1.38 lakh (your figure); listed Rs 2,58,150 out of stock at [Thinkrobotics](https://thinkrobotics.com/products/j4012); Mouser India Rs 1,50,356 (model to confirm) | Resellers; imported |
| Advantech MIC-713 | Jetson Orin NX | Up to 100 | −10 to +60 °C at 0.7 m/s ([Advantech store](https://buy.advantech.com/Boards-Cards/AI-Video-Solutions/model-MIC-713-OX4A1.htm)) | Not found | CB, UL, CE, FCC, BSMI, CCC; no EN 50155 found | 12 months (PB Tech listing) | $1,847 kit at [DigiKey](https://www.digikey.com/en/product-highlight/a/advantech/mic-713-series-ai-solution-kit); NZ$4,167 + GST (PB Tech) | Advantech India; imported |
| Advantech MIC-733 / MIC-733-TS | Jetson AGX Orin | 275 | −10 to +60 °C; TS variant −34 to +74 °C | Not found | As above | Not found | $5,288 at [CDW](https://www.cdw.com/product/advantech-mic-733-ao6a1-cff-jetson-agx-orin-cortex-a78ae-64-gb-ssd-64/8525915) | Advantech India; imported |
| Neousys NRU-220S / NRU-222S | Jetson AGX Orin | Up to 275 | −25 to +70 °C | Not found | EN 50121-3-2 (per EN 50155:2017 cl. 13.4.8) EMC; NRU-222S IEC 61373 Cat 1 Class B | Not found | From $5,060 at [Coast IPC](https://coastipc.com/nru-220s-nvidia-jetson-agx-orin-fanless-computer) | Through distributors; imported |
| Vecow EAC-5100 | Jetson AGX Orin | Up to 275 | −25 (or −20) to +70 °C; 9 to 50 V input | Not found | Not checked | Not found | $7,365 (Assured Systems) | Through distributors; imported |
| AAEON BOXER-8641AI | Jetson AGX Orin | Up to 275 | −20 to +55 °C | Not found | Not checked | Not found | From $2,733 (AAEON eShop) | Through distributors; imported |
| OnLogic Karbon 804 / 520 | Intel 13th gen / Core Ultra (NPU) | Not stated as one figure | −40 to +70 °C (35 W CPU); Karbon 520 MIL-STD-810H | Not found | Not checked | Not found | No price found | Imported |
| Siemens SIMATIC IPC227G | Atom x6413E, Industrial Edge | No accelerator | Not checked | Not found | Industrial approvals (not checked) | Not found | Mouser India lists other SIMATIC IPCs at Rs 5.8 to 15.3 lakh | Siemens India |
| RDP QUASAR / DRACO (Indian) | Jetson AGX Orin / Thor | Up to 275 / Thor | Not stated | Not stated | Not stated | Not stated | Price on request | Made to order in India; rdp.in |
| RK3588J boxes: Forlinx FCU3501, Chipsee CS-RK3588-BOX, JWIPC JEA-E88I | RK3588 or RK3588J | 6 | Not confirmed to −40 to +85 °C | DIN mounting on JEA-E88I | Not checked | Not found | Not found | Imported |

Not yet researched (next pass): rail-specific EN 50155 boxes (Elma JetSys-2010, Forecr RAIBOX-AGX), Kontron, and Indian defence suppliers. The table has gaps where a page did not state a figure. Fill them from your workbook or by asking each vendor's Indian distributor for a datasheet and a quote.

### 1.2 What this means for Vayu Axis

- **Temperature.** No Jetson box found is rated below −25 °C at full AI load, apart from Neousys NRU-230V-AWP, which reaches −40 to +60 °C in a 35 W mode. Their tops are +55 to +74 °C. A Vayu Axis box rated −40 to +70 °C at full load would be wider than every Jetson box in the table. That is the selling point.
- **Wording risk.** Your target says "SoC screened −40 to +85 °C". That is a rating of the chip, not of the box. At +85 °C outside a fanless box, board air is near +105 °C (architecture pack sec. 6, top risks), and the design sheds load at +85 °C (power table, "After load shed, +85 °C"). Proposed published rating, a design target to prove in the chamber (Stage 10):
  - −40 to +70 °C ambient at full load;
  - −40 to +85 °C with the accelerator throttled.
- **I/O.** None of the boxes found has 4 CAN FD, 8 RS-485, and 16 isolated DI/DO with group isolation. Competitors add this with expansion modules. This is the second selling point.
- **TOPS.** 32 TOPS against the J4012's 100 sparse (about 50 dense, your figure). TOPS are not comparable across NPU architectures. Publish measured frames per second on a standard model (for example YOLOv8s at 640 × 640, INT8) against a J4012 bought for the purpose, not TOPS alone.
- **Memory bandwidth.** The J4012 has 102 GB/s (your figure). A 64-bit LPDDR4 bus at 4,266 MT/s gives at most 34 GB/s (calculation). The FET3588J-C may run its memory slower (estimate; ask Forlinx for the RK3588J memory rate). Large vision models will be slower on Vayu Axis. Choose pilot applications that suit the Hailo-8: detection and classification on 1 to 4 camera streams.
- **Price position.** At Rs 1,49,999 the Axis 8 AI sits close to the J4012 (Rs 1.38 to 1.50 lakh, depending on source). It undercuts AGX Orin boxes by a wide margin. It competes on temperature range, isolated I/O, Indian support, and Class-I status, not on TOPS.

## 2. Platform: SoC, accelerator, and ECC

### 2.1 Options checked

| Option | AI | Temperature | Availability | DRAM ECC | Notes |
|---|---|---|---|---|---|
| **Rockchip RK3588J on Forlinx FET3588J-C** (current, D1) | 6 TOPS NPU | Module −40 to +85 °C ([Forlinx FET3588-C page](https://www.forlinx.net/product/134.html)) | Forlinx's catalogue claims "10–15 years longevity" for its range ([Forlinx catalogue](https://www.forlinx.net/resources/product-catalog.html)). No module-specific written commitment found; Rockchip publishes none | Not shown in any Rockchip document read. A 2026 barebox mailing-list thread says it is not available on the RK3588 ([lore.barebox.org](https://lore.barebox.org/barebox/20260304141419.6905c8d8@erd003.prtnl)); unverified | Design in progress; 16 GB SKU exists (D10). Price on request |
| **TI AM69A on Toradex Aquila AM69** | 32 TOPS on chip (4 × 8 TOPS MMA) ([TI AM69A](https://www.ti.com/product/AM69A)) | SoC −40 to +105 °C (TI); module −40 to +85 °C ([Toradex](https://toradex.com/computer-on-modules/aquila-arm-family/ti-am69)) | Toradex states 2034+ ([Toradex](https://toradex.com/computer-on-modules/aquila-arm-family/ti-am69)) | Yes: inline ECC on LPDDR4 ([TI AM69A](https://www.ti.com/product/AM69A)); costs 1/8 of capacity when enabled (TI forum) | Listed about €879 for a 32 GB variant at Farnell ([Farnell](https://ie.farnell.com/toradex/00761200/com-2ghz-32gb-arm-cortex-a72-r5f/dp/4759331)). Other listings disagree; get a quote |
| TI AM68A | 8 TOPS | −40 to +105 °C ([TI AM68A](https://www.ti.com/product/AM68A)) | Not stated | Inline ECC | Would still need a Hailo-8 |
| NXP i.MX 95 | 2 TOPS (eIQ Neutron) | Industrial grade in a separate data sheet (not read) | 10 years minimum; 15 years only for designated parts ([NXP i.MX 95](https://www.nxp.com/products/i.MX95)) | Inline ECC on LPDDR5 and LPDDR4X | Too little AI on its own; would need a Hailo-8 |
| Hailo-8 M.2 ET (accelerator) | 26 TOPS | −40 to +85 °C, "tested in a test fixture" with proper heat dissipation ([Hailo ET datasheet](https://hailo.ai/hailo-files/hailo-8-m-2-key-m-et-datasheet-en/)) | No public longevity statement. Datasheet revised to Rev 2.5 in November 2025 | n/a | Listed Rs 15,747 at qty 1 on [Mouser India](https://www.mouser.in/new/hailo/hailo-hailo-8-m2-ai-acceleration-modules/) (ET status of that listing to confirm) |

### 2.2 Recommendation

- **Primary: keep FET3588J-C + Hailo-8 for Rev A.** Reasons:
  - Stages 1 to 3 are built on it.
  - The module is rated −40 to +85 °C.
  - It is the lowest-cost route to 32 TOPS.
  - The accelerator is on a standard M.2 socket, so it can be replaced.
- **Condition:** obtain from Forlinx a written supply commitment for the FET3588J-C order codes (at least 10 years) and a last-time-buy notice period. This is already open with Forlinx sales (docs/00-som-comparison.md). Ask Hailo's distributor for the Hailo-8 ET lifecycle statement.
- **Backup: TI AM69A (Toradex Aquila AM69).** Reasons:
  - Its 32 TOPS on chip removes the Hailo-8, its cost, and its 8.25 W.
  - It has inline ECC.
  - It has published availability to 2034+.
  - It comes from a US silicon vendor and a Swiss module vendor, which answers the country-of-origin risk in sec. 2.4.
  - Cost: a new carrier (different connector and pinout) and a new BSP.

  Plan it as a later variant ("Axis E", estimate 6 to 9 months of carrier work) once Rev A is in pilots, not as a parallel design now.
- **Not recommended:**
  - NXP i.MX 95 (2 TOPS) and AM68A (8 TOPS): each still needs a Hailo-8, so neither removes the accelerator dependency.
  - An Orin NX module: it is not rated to −40 °C at full load in any box found (sec. 1.1). It would also make Vayu Axis a copy of the competitors.

### 2.3 ECC decision

**Decision proposed: no ECC on Rev A; ECC offered on the AM69A variant.** Reasons:

1. No document read shows DRAM ECC on the RK3588. Inline ECC is a memory-controller feature. It cannot be added on the carrier.
2. ECC matters most where a silent bit flip changes an output that acts on equipment, for example protection, interlocks, or a defence system. Vayu Axis Rev A is a monitoring and vision computer. Its outputs (8 DO) should be backed by interlocks outside the box. State this in the safety manual.
3. Mitigations on Rev A, all in firmware:
   - checksums on the model weights and configuration at load and periodically;
   - a hardware watchdog;
   - CRC on all fieldbus frames (CAN FD and Modbus already carry one).
   - eMMC and NVMe have their own internal ECC on stored data.
4. Ask Rockchip, through Forlinx, whether the RK3588J DDR controller supports inline ECC with the binary DRAM initialiser. If yes, the decision changes at no hardware cost.

### 2.4 Segment risk: country of origin

- **Power sector.** The Ministry of Power issued an order in 2020 (recalled, not re-read for this page) requiring prior permission and testing for imported power-system equipment from "prior reference" countries. Whether it reaches a component (an SoC) inside an Indian-made controller is not settled in anything read for this page. Verify the current order text, and ask one state utility's procurement cell, before the substation pilot.
- **Defence.** Buyers commonly ask for a bill of materials by country of origin. Expect questions on the Rockchip SoC and the Forlinx module (both China). This is the strongest reason to keep the AM69A backup alive.
- **Rail.** No restriction found. Check RDSO vendor-approval conditions (sec. 3).

### 2.5 What 58 TOPS or 16 GB would cost

| Change | Cost effect at 1,000 units (estimate, from the workbook) | Engineering effect |
|---|---|---|
| 16 GB memory: Axis 8 AI → Axis 16 AI | About +Rs 8,300 build cost (SoM estimate $300 against $220, landed) | None: FET3588J-C+2216GSE128GI is already in the design (D10) |
| 58 TOPS: second Hailo-8 (Axis 16 AI-2) | About +Rs 14,400 build cost (module plus extra heatsinking) | Second module on the Key-B socket (Gen2 ×1, which limits its throughput), loss of the 5G/LTE option, +8.25 W. This breaks the 25 W sustained envelope (D7). **Not recommended** until a thermal test shows it fits |

## 3. Certification plan and budget

All costs are estimates excluding GST, for budgeting only. Replace each with a written quote. The workbook's NRE sheet holds the same figures.

| Order | Test or approval | Standard | Applies to | Budget (Rs lakh) | Time (estimate) | Candidate labs in India |
|---|---|---|---|---|---|---|
| 1 | EMC pre-compliance, two rounds | IEC 61000-6-4 emissions scan; ESD and EFT spot checks | All | 1.5 | 2 days per round | Any NABL EMC lab by the day; ITI and IIT Kanpur publish tariffs ([ITI tariff](https://itiltd.in/EMC_EMI_LAB_input/TARIFF%20CHART%20FOR%20EMI_as_on_30_12_2021.pdf), [IIT Kanpur](https://www.iitk.ac.in/emc/testing-charges)) |
| 2 | Industrial EMC | IEC 61000-6-2 (immunity) and IEC 61000-6-4 (emissions) | All | 5 | 2 to 3 weeks plus queue | STQC ERTL labs ([STQC EMI/EMC](https://stqc.gov.in/emiemc-testing)); SAMEER; [TÜV Rheinland India](https://www.tuv.com/india/en/lp/mecf/navi/emc-testing-services/) lists IEC 61000-6-2 |
| 3 | Product safety | IEC 62368-1 (CB report) | All | 8 | 6 to 10 weeks | TÜV SÜD, TÜV Rheinland, UL, Intertek India |
| 4 | Climatic | IEC 60068-2-1, -2-2, -2-14, -2-30 | All | 4 | 2 to 4 weeks | STQC ERTL; private NABL labs |
| 5 | Vibration and shock | IEC 60068-2-6, -2-64, -2-27 | All | 2 | 1 to 2 weeks | Same |
| 6 | BIS Compulsory Registration (if in scope) | IS 13252 (Part 1) / IS/IEC 62368-1 | All | 3 | 4 to 8 weeks after the test | BIS-recognised lab |
| 7 | Rail | EN 50155 including EN 50121-3-2 EMC and IEC 61373 vibration | Rail SKU | 15 | 8 to 12 weeks | STQC ERTL scopes list IEC 61373 random vibration ([STQC NABL scope](https://www.stqc.gov.in/sites/default/files/2024-01/TEST%20NABL%2023-25.pdf)); [Matrix Test Labs](https://matrixtestlabs.com/services/equipment-intended-for-use-on-railway-vehicles-testing-services) lists IEC 61373. No Indian lab confirmed for the full EN 50155 test set; TÜV SÜD does this work in Germany ([TÜV SÜD rail](https://www.tuvsud.com/en-in/industries/rail/component-inspections-for-railway-suitability)) |
| 8 | Ingress | IEC 60529 (IP65 or IP67, sealed enclosure) | Sealed SKU | 1.5 | 1 week | Most environmental labs |
| — | Retest allowance | 30% of test items | | 12.0 | | |
| — | Tooling, test jig, GeM vendor assessment | | | 8.1 | | |
| | **Total** | | | **about 60** | | |
| | **Without rail and sealed SKU** | | | **about 38.7** | | |

Notes:

- **BIS scope is the open question.** The CRS lists "Automatic Data Processing Machine" under IS 13252 (Part 1) ([BIS scheme II](https://www.bis.gov.in/product-certification/products-under-compulsory-certification/scheme-ii-registration-scheme)). Consultant pages say registration applies to ADP machines with mains power ([EVTL](https://evtlindia.com/bis-crs/bis-certification-for-automatic-data-processing-machine-is-13252-part-1-2010)). Vayu Axis has a 9 to 36 V DC input and no mains adaptor. Ask BIS (or a BIS-recognised lab) in writing whether a DC-input industrial controller is in scope before you budget the Rs 3 lakh.
- **Substations.** A substation pilot will be asked for IEC 61850-3 (or IEEE 1613) environmental and EMC levels. These are more severe than IEC 61000-6-2. That includes surge levels above the ±0.5 kV built into Rev A (D12). The test is not in the budget above; add about Rs 6 to 10 lakh (estimate) at CPRI Bengaluru or an equivalent lab, after the pilot shows demand. The D12 surge decision must be reviewed if substations become a core segment.
- **Indian Railways.** EN 50155 is what rolling-stock integrators ask for. Selling to Indian Railways directly normally needs RDSO vendor approval against an RDSO specification. Ask RDSO which specification, if any, covers an on-board or wayside edge computer before paying for EN 50155. The pilot in sec. 6.3 is wayside, which avoids rolling-stock certification.
- **Order.** Do pre-compliance (1) on EVT boards. Then do EMC, safety, and climatic tests (2 to 5) together on DVT boards, so one design freeze serves all of them. Do BIS (6) once the safety report exists. Do rail and IP (7, 8) only when a rail or outdoor order is in sight.

## 4. Reliability plan

| Step | What | When | Pass criterion (design target) |
|---|---|---|---|
| Design | Derating per D13 and D14 (all active parts ≥ +105 °C); thermal model (Stage 9) | Stage 4 to 9 | Every part within its derating at +70 °C full load |
| HALT | Step-stress temperature, then vibration, then combined, on 3 to 5 EVT units, to find the design's operating and destruct limits | EVT | Operating margin of at least 10 °C beyond the published rating; each failure root-caused |
| Qualification | IEC 60068-2 climatic and mechanical tests from sec. 3 on DVT units | DVT | No functional loss during or after the test |
| Production screening (every unit) | Thermal cycling −40 to +85 °C, about 10 cycles, then 24 to 48 h powered burn-in at +70 °C running a self-test (NPU, memory, all I/O ports looped back) | Each unit | Zero failures; failures logged by part and lot. Reduce cycles once 1,000 units show no early failures (screen tailoring per MIL-HDBK-344A) |
| Conformal coating | IPC-CC-830 qualified acrylic or urethane on the carrier, with connectors, the SoM connector, and the M.2 sockets masked; inspected under UV | Each unit | Coverage per drawing; workmanship to IPC-A-610 Class 2, Class 3 for rail and defence orders |
| MTBF | Parts-count prediction to Telcordia SR-332, ground fixed, +40 °C ambient, from the Stage 4 BOM | Stage 4 | Target at least 150,000 h (design target, estimate; to be computed, not claimed until then) |
| Field | Return-rate tracking with failure analysis | After shipment | Annualised return rate below 1% (target) |

The SoM and the Hailo-8 are bought-in. Ask Forlinx and Hailo for their MTBF figures and the method used, so that the system prediction uses vendor numbers rather than generic ones.

## 5. BOM and margin

Full detail is in the workbook (sheets: Margin, Inputs, BOM, NRE). Costs exclude GST because input GST is recovered as credit. Gross margin = (price excl. GST − cost of goods) / price excl. GST. Cost of goods includes yield loss and a 2% warranty provision. NRE is shown separately.

### 5.1 At Rs 1,09,999 incl. GST (Rs 93,219 excl. GST), direct sale

| SKU | Build cost at 100 | Gross margin at 100 | Build cost at 1,000 | Gross margin at 1,000 | Local content at 1,000 |
|---|---|---|---|---|---|
| Axis 8 (6 TOPS, 8 GB) | Rs 74,097 | 16.1% | Rs 56,278 | 36.4% | 47.4% (Class-II) |
| Axis 8 AI (32 TOPS, 8 GB) | Rs 89,844 | −1.3% | Rs 69,778 | 21.6% | 32.6% (Class-II) |
| Axis 16 AI (32 TOPS, 16 GB) | Rs 99,224 | −11.6% | Rs 78,116 | 12.5% | 23.5% (Class-II) |
| Axis 16 AI-2 (58 TOPS, 16 GB) | Rs 1,16,471 | −30.7% | Rs 92,516 | −3.2% | 8.7% (non-local) |

**Answer: Rs 1,09,999 does not work for an AI SKU.** It comes close only for Axis 8 at 1,000 units. If system integrators take a 15% discount, Axis 8 at 1,000 units falls to 25.6%.

### 5.2 Recommended prices

| SKU | Price incl. GST | Gross margin at 100 | Gross margin at 1,000 | Local content at 1,000 |
|---|---|---|---|---|
| Axis 8 | Rs 1,19,999 | 23.0% | 41.6% | 51.7% (Class-I) |
| Axis 8 AI | Rs 1,49,999 | 25.2% | 42.0% | 50.6% (Class-I) |
| Axis 16 AI | Rs 1,69,999 | 27.1% | 42.7% | 50.5% (Class-I) |

Points to act on:

- The largest cost lines are bought-in: SoM (about Rs 23,000 to 36,500 landed), Hailo-8 (Rs 13,500 to 15,700), and NVMe (Rs 5,000 to 6,000). They are 50 to 60% of build cost, and all three are estimates or single listings. **A Forlinx quote at 100 and 1,000 units is the single most important input.** Each $10 on the SoM moves gross margin about 0.8 points.
- Class-I is marginal (50.5 to 51.7%). It depends on the PCB being made in India and on the enclosure, assembly, test, and coating being Indian. Moving the PCB to an Indian fabricator, and keeping firmware and integration value in India, protects it. Check whether MeitY's product-specific local-content method applies. The November 2026 revision covers servers, PCs, and similar products ([eGov](https://egov.eletsonline.com/2026/11/meity-revises-local-content-norms-for-six-it-hardware-products/)) and may not name industrial controllers.
- At 100 units, 40% is not reachable at any competitive price. Price the first lot as paid pilots at the list price, and recover NRE over the first 1,000 units. At the recommended prices, NRE of Rs 38.7 lakh is recovered after about 63 (Axis 16 AI) to 92 (Axis 8) units of gross margin at 1,000-unit cost (calculation from the workbook).
- Integrator discounts reduce the margin. At Rs 1,49,999 and a 15% integrator discount, Axis 8 AI drops below 40%. Either set integrator prices separately (a list price with an integrator margin built in) or accept about 32% on integrator sales (estimate).

## 6. Go to market

### 6.1 Government buying: GeM and Make in India

1. **Register on GeM as an OEM:** brand approval, then vendor assessment.
   - Fee: Rs 11,200 + GST to the assessment agency in the 2023 policy ([GeM vendor validation policy](https://assets-bg.gem.gov.in/resources/upload/shared_doc/vendor-validation-policy-v3_1675690072.pdf)).
   - Agency: the 2024 policy names RITES rather than QCI ([2024 policy](https://assets-bg.gem.gov.in/resources/upload/shared_doc/gem-2024-vendor-validation-policy-v-3_1704955566.pdf)). Check both before applying.
   - Category: find the closest GeM category (industrial PC, edge computing device) and its mandatory parameters. Ask GeM to create one if none fits.
2. **Claim Class-I local supplier status:**
   - Threshold: Class-I is at least 50% local content; Class-II is more than 20% (Public Procurement (Preference to Make in India) Order, as revised to 2024: [DPIIT circular via BHEL](https://tenders.bhel.com/sites/default/files/DoPIIT_MII_Circular-2024-07-27-04%3A02%3A07.pdf)).
   - Award preference: if the lowest bid is not Class-I, the lowest Class-I bidder may match it for the order. Bids are filtered on GeM with the Make in India filter.
   - Penalty: a false declaration can cost up to 10% of the contract value. Keep the local-content calculation per SKU on file, signed by a chartered accountant or cost accountant as required for the tender value.
3. Register on the Tamil Nadu e-procurement portal (tntenders.gov.in) and other state portals, and use the **MSME procurement** route (Udyam registration), so that MSME preferences apply. Verify the current MSME purchase-preference rules.

### 6.2 System integrators

Sell through integrators that already hold the customer:

- machine-vision integrators for automotive and electronics plants in Tamil Nadu and Karnataka;
- rail signalling and telecom integrators who bid on Indian Railways and metro tenders;
- substation-automation integrators who build IEC 61850 panels for state transmission utilities;
- defence electronics partners who need an Indian-made rugged computer for a larger system.

Offer each a demo unit, an integrator price, training, and a named support engineer in Chennai. Do not sign exclusives before the pilots finish.

### 6.3 Three pilots

| Pilot | Setup (estimate) | What it proves | Success measure (target) | Certification needed first |
|---|---|---|---|---|
| Machine vision on a production line | 3 to 5 Axis 8 AI units, 1 to 2 GigE or USB3 cameras each, defect detection on one line at a Chennai-area plant, 3 months | Hailo-8 throughput, wide temperature next to process heat, isolated DO to a reject actuator, Modbus or CAN link to the PLC | Detection rate agreed with the plant; at least 99% uptime; no I/O faults | EMC pre-compliance; IEC 61000-6-2 and 6-4 before deployment beyond the pilot |
| Rail condition monitoring, wayside | 2 to 3 units in a trackside cabinet: vibration and acoustic sensors on passing wheels and bearings, camera for pantograph or wheel profile, 6 months | −40 to +70 °C in an unconditioned cabinet, 9 to 36 V from a battery bank, remote update | Data from every passing train; alarm agreement with manual inspection | Industrial EMC and climatic; EN 50155 not needed for wayside (confirm with RDSO or the zonal railway) |
| Substation monitoring | 2 units in a control room: thermal camera on the transformer, IEC 61850 MMS client reading relays, partial-discharge sensor input, 6 months | IEC 61850 software, electrical noise, the country-of-origin question (sec. 2.4) | Alarms agreed with the utility's engineers; no resets from switching transients | Ask the utility before deployment: IEC 61850-3 level tests are likely to be requested |

## 7. Open items added by this study

These are added to `docs/06-open-items.md` as O47 to O55.

| # | Item | Who must answer |
|---|---|---|
| O47 | FET3588J-C prices at 100 and 1,000 units (8 GB and 16 GB codes) and a written supply commitment of at least 10 years with last-time-buy notice | Forlinx (SoM vendor), through Trijal |
| O48 | Does the RK3588J DDR controller support inline ECC with the DRAM initialiser? | Rockchip, through Forlinx |
| O49 | Hailo-8 M.2 ET (HM218B1C2FAE) price at 1,000, lifecycle statement, and MTBF | Hailo, through its Indian distributor |
| O50 | BIS: is a 9 to 36 V DC industrial controller an "Automatic Data Processing Machine" under the CRS? | BIS or a BIS-recognised lab |
| O51 | Lab quotes for IEC 61000-6-2/6-4, IEC 62368-1, and IEC 60068 set; EN 50155 capability in India | Cert lab (STQC ERTL, SAMEER, TÜV, UL, Intertek) |
| O52 | Ministry of Power order on imported equipment: does it reach a Chinese-origin SoC inside an Indian-made controller? | Trijal, with a state utility procurement cell |
| O53 | RDSO: which specification and approval route applies to an on-board or wayside edge computer? | RDSO |
| O54 | Toradex Aquila AM69 quote and evaluation kit for the backup variant | Toradex (SoM vendor) |
| O55 | Competitor workbook: re-upload and reconcile with sec. 1 | Trijal |

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
