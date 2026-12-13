SOM SELECTION · VAYU AXIS REV A0 · CONFIDENTIAL

# RK3588J module comparison

This page picks the SoM that the Vayu Axis carrier will be designed around. Stage 1 cannot start until Trijal chooses one. Date: 13 December 2026. Sources were read on that date; extracts are in `docs/evidence/som-comparison/`.

## Candidates

| | Forlinx FET3588-C (RK3588J option) | Advantech ROM-6881WO-SFA1 | Geniatech SOM3588 |
|---|---|---|---|
| SoC named by vendor | RK3588J: 4 × A76 at 1.6 GHz + 4 × A55 at 1.3 GHz [F1] | RK3588J [A1] | "RK3588 … up to 2.4GHz"; RK3588J **not named** [G1] |
| Temperature grade | −40 to +85 °C (Industrial) [F1] | −40 to 85 °C [A1] | −40 to 85 °C ("Work gauge" grade) [G1] |
| RAM / eMMC | 4 / 8 / 16 GB LPDDR4x, 32 / 64 / 128 GB eMMC 5.1 [F1] | 4 GB / 32 GB only on the listed RK3588J SKU [A1] | 4 GB LPDDR4 (8 / 16 / 32 GB optional), 32–256 GB [G1] |
| Meets Axis 8 / Axis 16 AI SKUs (8 / 16 GB) | Yes, if a J SKU exists at 8 and 16 GB [CONFIRM] | **No** on the listed SKU [CONFIRM a larger SKU] | Yes, if the industrial grade covers those options [CONFIRM] |
| Interface to the carrier | 4 × 100-pin B2B, 0.4 mm pitch, 1.5 mm mating height [F1] | SMARC 2.1, 314-pin MXM 3.0 edge connector [A1] | SODIMM 314-pin edge connector [G1] |
| Module size | 50 × 68 mm [F1] | 82 × 50 mm (SMARC full size) [CONFIRM on the datasheet] | 82 × 53 mm [G1] |
| Supply | 12 V DC [F1] | 4.75–5.25 V DC, 8.32 W max at 5 V [A1] | 5 V / 3 A [G1] |
| Fits the locked power tree (buck-boost to 12 V) | Yes | No: needs a 5 V main rail | No: needs a 5 V main rail |
| BSP | Linux 6.1.118, Linux 5.10, Android 12 / 14, Yocto [F1] | not read [CONFIRM] | Android, Debian, Buildroot, RTLinux; kernel version not stated [G1] |
| 10-year supply | Not stated on the pages read [CONFIRM] | Not read [CONFIRM] | "10+ year ultra-long life cycle" [G1] |
| Carrier documentation | Carrier schematic, carrier PCB (Altium), datasheet, DXF, pinmux sheet [F2]; login terms [CONFIRM] | SMARC 2.1 pinout is a public SGET standard; Advantech design guide [CONFIRM] | SoM schematic, SoM specification, carrier HW user guide, all public downloads [G1] |
| Pinout available today | No: the pin definition sits behind the Forlinx download centre [CONFIRM] | Yes for the standard SMARC pinout; module-specific mux [CONFIRM] | Yes: public SoM schematic [G1] (download host not allowed in this session yet) |
| Price at 100 / 1K | No public price; RFQ [CONFIRM] | No public price; RFQ [CONFIRM] | "we do not quote to individual buyers"; RFQ [G1] |
| On-chip CAN (as the vendor lists it) | "3 CAN2.0B" [F2] | not read | not listed [G1] |

Sources: [F1] forlinx.net FET3588-C product page (`forlinx-forlinx.net-product-134-2026-12-13.txt`). [F2] Forlinx FET3588-C product brief, 2022, via Digi-Key (`forlinx-FET3588-C-brief-2022-digikey.txt`, pages 1, 3 and 4). [A1] Advantech ROM-6881 datasheet dated 25 June 2024, read only as a distributor copy through search (csi.pl). advantech.com did not return the product page, so treat every [A1] value as [CONFIRM]. [G1] geniatech.com SOM3588 product page (`geniatech-som3588-2026-12-13.txt`).

Not compared: Firefly Core-3588J (vendor site redirects to a host this session can't reach; search results give −20 to 60 °C, so it doesn't meet the grade), Theobroma / Cherry Tiger RK3588 (site not reachable), MYIR (no RK3588J module page found), JWIPC JSOM-R88C (no official page found).

## Recommendation: Forlinx FET3588-C with RK3588J

1. It is the only module where the vendor names RK3588J at 8 and 16 GB with a −40 to +85 °C grade.
2. B2B connectors hold up better under IEC 60068-2-6 vibration and -2-27 shock than SODIMM or MXM edge connectors, which need extra retention.
3. 12 V input matches the locked power tree. The other two would turn the 40 W buck-boost into a 5 V, roughly 8 A stage.
4. The Linux 6.1 BSP matches the Stage 10 bring-up plan.

Geniatech is the fallback. It has a stated 10-year life cycle and a public schematic. It loses on the SODIMM edge connector and 5 V input, and it never names the RK3588J.

## Before Stage 1 can start on Forlinx

| Need | From | Why it blocks |
|---|---|---|
| FET3588-C pin definition / pinmux sheet and hardware design guide (PDF) | Forlinx download centre (login) or FAE | Stage 1 maps every B2B pin from this document. I won't invent pins |
| OK3588-C carrier schematic | Forlinx | Reference for power-up, boot straps and the RGMII / PCIe circuits |
| Exact RK3588J order code at 8 GB / 64 GB and 16 GB / 64 GB | Forlinx sales | The order table on the page lists RK3588 SKUs only |
| Written 10-year supply commitment and price at 100 / 1K | Forlinx sales | Comparison criteria. Price is the biggest BOM line |
| B2B connector part numbers (SoM and carrier side) and the mechanical drawing | Forlinx | Stage 3 footprints |

These downloads need a Forlinx account, so you'll have to put the PDFs in `hardware/datasheets/forlinx/` (or in your Mac folder, once that's connected).

## Risks found during the comparison (they affect the locked A0 decisions)

1. **On-chip CAN FD can't be relied on.** Forlinx lists the RK3588 CAN as "3 CAN2.0B" [F2]. July 2026 Linux patch series for RK3588 CAN disagree: v6 keeps CAN-FD disabled because of a bus-off failure, while v5 reports bit-rate switching only at 500 kbit/s (linux-rockchip list). CAN FD at 8 Mbit/s (Stage 10) is not credible on the SoC controller today. **Proposal:** run all four CAN FD ports from external SPI CAN FD controllers (MCP2518FD class), not "3 SoC + 1 SPI". Datasheet temperature grade [CONFIRM at Stage 2/3]. This changes a locked decision, so it needs your OK.
2. **UART count.** 8 RS485 + 2 RS232 + 1 debug console need 11 UARTs. The RK3588 has at most 10 [F1], and the SoM may use some of them itself. **Proposal:** use a SPI or USB UART expander for the 2 RS232 ports. Details in the Stage 1 allocation.
