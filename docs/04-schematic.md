STAGE 4 · VAYU AXIS REV A0 · CONFIDENTIAL

# Main-board schematic

The full Vayu Axis Rev A0 carrier schematic: 11 sheets, 882 parts, every SoM pin wired from the Stage 1 connector map. 16 December 2026, Rev A0.

**Gate status.** All checks pass: the generator's own checks, the voltage-domain check and KiCad ERC (0 errors, 0 warnings). The stage gate stays open. 14 Stage 3 items are still open (section 5), several parts are not yet shown to be rated to −40 °C (section 6), and the [CONFIRM] values in section 7 need answers before layout. Layout (Stages 5–10) cannot start until the Forlinx B2B connector drawing arrives (O4).

---

## 1. How it is built

The schematic is generated, not drawn. `tools/kicad/gen_axis_sch.py` runs the sheet scripts and writes the KiCad 9 hierarchical project to `hardware/kicad/vayu-axis/`. Edit the scripts, never the sheets.

```
docker run --rm -u 0 -v $PWD:/w -w /w kicad/kicad:9.0.9 python3 tools/kicad/gen_axis_sch.py
docker run --rm -u 0 -v $PWD:/w -w /w/hardware/kicad/vayu-axis kicad/kicad:9.0.9 kicad-cli sch erc --severity-all -o /w/docs/evidence/stage4/erc.rpt vayu-axis.kicad_sch
```

| File | Sheets |
|---|---|
| `tools/kicad/axis_s_power.py` | 01 power input (reuses the Stage 2 `power_circuit.py`, same references as the test board), 02 point-of-load rails and eFuses |
| `tools/kicad/axis_s_som.py` | 03 SoM connectors P1–P4, boot and service pads, board ID, debug UART |
| `tools/kicad/axis_s_io.py` | 04 Ethernet, 05 USB and HDMI, 06 PCIe clocks and M.2, 07 CAN FD, 08 RS485, 09 RS232, 10 DI/DO/AI, 11 housekeeping |
| `tools/kicad/check_domains.py` | Voltage-domain check, run by the generator (section 2a) |
| `tools/kicad/axis_common.py` | Footprint names, the reference ranges per sheet (sheet k uses k×100+1 to k×100+99), the Stage 3 to-do register |

The method is the Vayu Ultra one. Every pin gets a short stub and a net label, or a no-connect flag. So the drawn connectivity is exactly the scripted netlist, and the netlist can be checked without reading the drawing. Parts are packed in rows with room for their labels, so no two parts touch. Nets used on more than one sheet become global labels.

Symbols come from three places:
- Stage 3 parts from `hardware/kicad/lib/vayu-axis.kicad_sym`.
- KiCad stock symbols whose stock footprint matches pad for pad.
- Project symbols in `hardware/kicad/vayu-axis/vayu-axis-main.kicad_sym`, written by the generator:
  - the four SoM connector halves
  - the nano-SIM with its shield pin
  - the magjack placeholder
  - a 2N7002 symbol
  - copies of the stock M.2 socket symbols with REFCLK and CLKREQ# typed passive. The stock types raise false ERC conflicts when a clock buffer drives REFCLK.

## 2. Check results

Full outputs: `docs/evidence/stage4/gen_axis_sch-output.txt` and `docs/evidence/stage4/erc.rpt`. The netlist, the draft BOM and the Stage 3 to-do list are in the same folder.

```
passed   sch       every net has two or more pins (641 nets)
passed   sch       every footprint named resolves to a file
passed   sch       symbol pins equal footprint pads on every part with a footprint (exception: LM74800 pad 13)
warning  sch       12 parts wait for a Stage 3 footprint (all listed): BT1101, J401, J402, J601, J602, J603, J605, P1, P2, P3, P4, U1102
passed   sch       no IC has two signal pins on one net
passed   domain    117 SoM GPIO nets checked against their 1.8 / 3.3 V bank: no pull-up to a higher rail, every IC on a matching I/O rail (5 reviewed exceptions: EXP_INT_L_1V8/U1105, PWR_FAIL_L/U4, RTC_INT_L_1V8/U1103, USBA1_VBUS_EN/U210, USBA2_VBUS_EN/U211)
passed   isolation 9 ground domains stay separate across 27 barrier parts; every isolator and isolated supply spans two domains
passed   sch       11 sheets, 882 parts, 190 global nets written to hardware/kicad/vayu-axis
 ** ERC messages: 0  Errors 0  Warnings 0
```

The 12 parts in the warning line have no footprint at all. J1 and J2, the input terminals, use a stock footprint but still wait for their data sheet, which makes 14 Stage 3 items (section 5). The input fuses F1/F2, the TLV76750 and the TMP117 were built in Stage 3 on 16 December 2026 from their data-sheet land patterns (docs/03-library.md sec. 4c).

Exceptions, each intended:
- LM74800 pad 13 is the exposed pad, which has no symbol pin (Stage 2).
- The same-IC check allows supply pins, the RE/DE tie on each ISO1430, the paralleled OUT and IN pins of each TPS27S100A, and the SE050 VOUT–VCC link.

## 2a. Voltage-domain check

ERC cannot see voltage. `tools/kicad/check_domains.py` reads the I/O voltage of every SoM GPIO pin from the connector map (1.8 V or 3.3 V). It then checks, for each of those nets:
- that no resistor pulls it to a higher rail;
- that every IC on it, or behind one series resistor, has an I/O rail of the same voltage.

Every exception carries the data-sheet reason it is safe:

| Net | Part | Why it is safe |
|---|---|---|
| EXP_INT_L_1V8 | TCA9539 | INT is open drain, pulled to 1.8 V |
| RTC_INT_L_1V8 | MCP7940N | MFP is open drain, pulled to 1.8 V |
| PWR_FAIL_L | TPS3700 | Open-drain output, pulled to 3.3 V |
| USBA1/2_VBUS_EN | TPS25940-Q1 | EN/UVLO is an input rated to 20 V |

**Fault found and fixed.** ETH1_PHY_RST_L and ETH1_PHY_INT_L come from a 1.8 V SoM bank, but PHY 2 runs its I/O at 3.3 V (RGMII1 is a 3.3 V bank). The first version pulled both lines up to 3.3 V, which would back-drive the SoC's 1.8 V pins. A 1.8 V reset level is also below the PHY's 3.3 V input threshold. Both lines now cross 2N7002 shifters, like the M.2 sideband (D35). ERC had passed with the fault in place.

## 2b. Isolation-barrier check

`tools/kicad/check_isolation.py` runs inside the generator. It treats every part as joining all of its nets, except the barrier parts (ISO7721, ISO1430, ISO7742, ISO1640, ISO1228, UCC12050, the ZA9368 transformers and the magjack). It then confirms that the nine grounds (GND, GNDISO_CANA, GNDISO_CANB, GNDISO_R485A, GNDISO_R485B, GNDISO_R232, FGND_DI, FGND_DO, FGND_AIN) stay in separate groups, and that every barrier part spans two of them. A capacitor, TVS, resistor or IC placed across a barrier by mistake would merge two grounds and fail the run. The check was proved by adding a test capacitor from GND to GNDISO_CANA, which it reported as `failed isolation 1 barrier faults: GND and GNDISO_CANA are joined`.

The check covers schematic connectivity only. Creepage and clearance across each barrier (the 0.5 kV working figure accepted at Stage 2) is a layout check at Stage 6 and is not covered here.

## 3. Sheets

| Sheet | Parts | DNP | Contents |
|---|---:|---:|---|
| 01 power input | 114 | 0 | Stage 2 front end: OR-ing, surge, LM5177 buck-boost to 12V_SOM, 46.3 V hold-up bank, power-fail window. FE bond: M3 pad, 1 MΩ and 4.7 nF 2 kV to GND. VIN_SENSE_ADC divider 200k / 6.81k: 1.19 V at 36 V, 1.52 V at the 46.3 V bank |
| 02 POL rails | 99 | 6 | Three TPS56637 buck converters: 5V, 3V3_M2A and 3V3_M2B. TPS62132 for 3V3_SYS (EN = CARRIER_EN). TLV75518P for 1V8_SYS. Six TPS25940-Q1 eFuses: four M.2 slots and two USB VBUS |
| 03 SoM | 28 | 0 | P1–P4 pin for pin from `tools/data/som_connector_map.csv`. MASKROM, RECOVERY, RESET and PWRON pad pairs. Board ID divider. SD pins to JTAG pads (D27). Debug UART with 100 Ω and ESD |
| 04 Ethernet | 93 | 2 | Two DP83867E PHYs with RGMII0 at 1.8 V and RGMII1 at 3.3 V (D22). One TPS62130 for 1V0_ETH and a TLV75525P for each PHY (D33). 25 MHz EB2532 crystals. RX_CTRL strap mode 3. 22 Ω series on the PHY outputs. PHY 2 reset and interrupt through FET shifters (section 2a). Magjack placeholders |
| 05 USB / HDMI | 48 | 0 | Two USB-A 3.0 ports, each with 100 nF TX AC caps, TPD4E05U06 and TPD2E2U06. USB-C service port: Rd 5.1k, VBUS sense only, no power taken. HDMI: TPS2553-Q1 5 V (100–150 mA), PCA9306 for DDC, HPD divider to 1.8 V, three TPD4E05U06 |
| 06 PCIe / M.2 | 81 | 0 | DSC1124 into the LMKDB1104, feeding SoM ports 0/1 and the AI and NVMe slots. Two Key-M sockets at ×2, Key-B (PCIe, USB 2.0, nano-SIM) and Key-E (PCIe only). 220 nF host-TX caps. 2N7002 shifters for PERST#, CLKREQ#, RESET# and WAKE# (D35) |
| 07 CAN FD | 96 | 12 | Four ports in two isolated groups. Each port: MCP2518FD, DSC1001 40 MHz, ISO7721, TCAN1462V and ESD2CAN24-Q1. Split termination is DNP. Group supply per D34 |
| 08 RS485 | 112 | 24 | Eight ISO1430 in two isolated groups. RE tied to DE, SM712 TVS. 120 Ω termination and 680 Ω bias are DNP order options |
| 09 RS232 | 39 | 0 | STM32G071 bridge per D23: I2C1 target on I2C2, CM7V LSE. Two ISO7742 and two TRS3232E (D29). UCC12050 at 5.0 V |
| 10 DI / DO / AI | 133 | 28 | DI: ISO1228 in SPI mode on SPI1, sinking inputs, field-powered. DO: eight TPS27S100A, with field logic (TCA9539 0x75, ISO1640, ISO7721) on a UCC12050 at 3.3 V; DO_OUT_EN resets the expander (D30). AI option, DNP: ADS1115 0x4A behind its own ISO1640 and UCC12050 |
| 11 housekeeping | 39 | 0 | SLB9672 TPM on SPI1 at 1.8 V. TMP117 board temperature sensor at 0x49, ALERT to the expander. SE050 on I2C2 (D36). MCP7940N with CM7V and BR1632A through 1 kΩ and a BAT54J (D24). TPS3431 watchdog (D37). Logic-side TCA9539 at 0x74. Run and fault LEDs |

I2C2 addresses:

| Address | Device |
|---|---|
| 0x48 | SE050 |
| 0x49 | TMP117 board temperature |
| 0x4A | ADS1115 (option) |
| 0x6F | MCP7940N |
| 0x74 | Logic-side expander |
| 0x75 | DO field expander |

The STM32 bridge takes a firmware address (O42); its ROM bootloader answers at 0x51. The LMKDB1104's SMBus pins are pulled up and not wired to I2C2, so its address range cannot clash with the RTC.

Logic-side expander at 0x74:

| Port | Signal |
|---|---|
| P00–P03 | M.2 slot power enables |
| P04 | HDMI_5V_EN |
| P05 | WDT_EN |
| P06 | STM_BOOT0 |
| P07 | STM_NRST |
| P10, P11 | USB-A over-current inputs |
| P12 | HDMI_5V_FLT_L |
| P13 | SE050_ENA |
| P14, P15 | LEDs |
| P16 | TEMP_ALERT_L (TMP117) |
| P17 | Spare, to a pad |

## 4. Decisions taken in Stage 4

Taken under "complete the full board, take decisions which are best for my products". Each is logged in `docs/06-open-items.md` for Trijal to ratify.

| # | Decision | Why |
|---|---|---|
| D27 | No microSD socket on Rev A. SD_DET_L is pulled high, so the SoC brings the SDMMC pins up as ARM JTAG [FL 3.5.4], and the SD pins go to pads | The only holder found, Hirose DM3AT, is rated −25 to +85 °C (data sheet in `hardware/datasheets/hirose/`). That fails the −40 °C rule. eMMC on the SoM is the boot device |
| D28 | Camera FPC build option deferred. The CSI_FPC_* SoM pins are left open | FPC pin-outs are module-specific and no camera is chosen (O58) |
| D29 | RS232: one ISO7742 and one TRS3232E per port | D23 calls for RTS/CTS on both ports, which is 4 forward and 4 reverse channels. One ISO7742 (2/2) and one TRS3232E (2 drivers, 2 receivers) carry only one port |
| D30 | DO_OUT_EN crosses an ISO7721 to the field expander's RESET# | Reset sets every port to input, and 100k pull-downs switch all outputs off. A watchdog reset of the SoM drops DO_OUT_EN, so outputs fail off with no software in the loop |
| D31 | Service functions (MASKROM, RECOVERY, RESET, PWRON) are pad pairs, not switches | No tactile switch rated to −40 °C was chosen, and the sealed box has no buttons |
| D32 | 3V3_M2 is split into 3V3_M2A (AI and NVMe) and 3V3_M2B (Key-B and Key-E) on two TPS56637 | 6.4 A at +85 °C (architecture sec. 4) is above one 6 A converter |
| D33 | DP83867 1.0 V from one TPS62130 shared by both PHYs; 2.5 V from a TLV75525P for each PHY | An LDO from 3.3 V to 1.0 V at 216 mA would burn 0.5 W. The 2.5 V LDO burns 0.11 W per PHY |
| D34 | Isolated 5 V for each CAN and RS485 group: SN6505B from 3V3_SYS into a ZA9368-AED, a BAT54C full-wave rectifier, and a TLV76750 (WSON-6) post-regulator | The ZA9368-AED is specified for 3.3 V in, 5 V 700 mA out, −40 to +125 °C. The TLV767 takes up to 16 V and is rated −40 to +125 °C. Its fixed 5.0 V comes only in DRV or DGN (the DBV fixed option is 8.0 V only) |
| D35 | M.2 sideband through 2N7002 open-drain shifters: 1.8 V SoM GPIO to 3.3 V slot pins. Key-B and Key-E CLKREQ# tied low | The SoM pins are 1.8 V and the M.2 sideband is 3.3 V. The slot clocks from the SoM run all the time |
| D36 | SE050: VIN 3.3 V, VCC fed from VOUT, ENA from the expander. RST_N to VSS. The SoM's SE050_RST_L_1V8 goes to a pad | With only I²C enabled, RST_N has no effect (SE050 data sheet Rev 3.8, sec. 4.2, and Table 5). ENA references VIN at 3.3 V, so a 1.8 V GPIO cannot drive it directly |
| D37 | Watchdog TPS3431 at 1.6 s (CWD open, SET1 high). EN comes from the expander, off at power-up, so the watchdog runs only once Linux enables it | Boot takes longer than 1.6 s. With EN tied high, the watchdog would reset the SoM during boot |
| D38 | Keep the Littelfuse 0456020.ER on 2 oz (70 µm) outer copper, using the data sheet's alternative to 100 µm copper: fuse body at most 90 °C in a 25 °C environment, measured on the first main board at the 7.2 A worst-case input current | Breaking capacity passes O20 (500 A at 72 V DC, 125 V max). Derated rating at +85 °C is about 13 A against 7.2 A, so the fuse runs at about a third of its rating. If the measurement fails: 3 oz outer copper or a wider pour |

## 5. Stage 3 items raised by the schematic

From `docs/evidence/stage4/stage3-todo.tsv`. None blocks the schematic; all block layout.

| Ref | Part | Needed | Who |
|---|---|---|---|
| P1–P4 | Forlinx B2B receptacle, 4 × 100-pin, 0.4 mm | MPN, drawing, SoM DXF (O4) | SoM vendor (Forlinx), via Trijal |
| J401, J402 | Gigabit RJ45 magjack with LEDs, −40 °C | MPN, drawing, symbol and footprint (O57). The stock KiCad magjacks are 10/100 only | Trijal (we-online.com returns 403 here) |
| J601, J602 | TE 1-2199230-5 Key-M | Copy the Vayu Ultra footprint after checking it against TE drawing C-2199230 | Me, with the TE drawing from Trijal |
| J605 | TE 1-2199230-1 Key-E | Same as J601 | Me, with the TE drawing from Trijal |
| J603 | M.2 Key-B socket | MPN, drawing and footprint | Me |
| J1, J2 | Phoenix MSTBA 2,5/2-G-5,08 | Data sheet for the temperature rating; stock footprint used | Trijal (phoenixcontact.com returns 403 here) |
| BT1101 | Panasonic BR1632A with tabs | Tab variant and drawing (O44) | Trijal or distributor |
| U1102 | NXP SE050 HX2QFN20 | Package drawing SOT1969-1 (O40) | NXP |

## 6. Parts not yet shown to meet −40 °C

These block the BOM gate.

| Part | Status | Source |
|---|---|---|
| GCT SIM8060 nano-SIM | **Fails:** −20 to +85 °C operating | GCT data sheet, now in `hardware/datasheets/gct/` |
| Molex 208658-1001 HDMI | Unknown: the LCSC download was another maker's part | O56 |
| Würth 692122030100 USB-A | Unknown | O56 |
| Würth 74990101210 magjack candidate | Temperature section is a graphic, value not read | O57 |
| Phoenix MC 1,5 and MSTBA 2,5 terminals | Unknown (vendor site blocked) | O56 |
| TE M.2 sockets, Key-B socket | Unknown | O56 |
| Semtech SM712 | Data sheet download failed | O56 |
| GCT USB4105 USB-C | Passes: −40 to +85 °C | GCT data sheet |
| Littelfuse 456 series | Passes: −55 to +125 °C with derating. Copper condition open (D38) | Littelfuse data sheet |

**SIM holder risk.** The SIM holder fails as specified. The fix is a holder rated to −40 °C (O56), or an eSIM (MFF2) footprint beside the holder so the −40 °C build fits the eSIM.

## 7. Values still marked [CONFIRM]

All appear in the Value or MPN fields; `bom-draft.tsv` lists 374 lines that carry the tag. The design items:

| Item | Sheet | Who |
|---|---|---|
| USB VBUSDET divider level (10k / 20k to 3.3 V) for USBA1 and USBC | 05 | Rockchip HDG via Forlinx (O17) |
| HDMI lane map (TX3 as the TMDS clock), DC coupling, and the use of the SBD pair (at pads for now) | 05 | Rockchip HDG via Forlinx (O17) |
| Bulk on each USB-A VBUS: 100 µF against the USB inrush rule | 05 | Me, on bring-up |
| DP83867 LED polarity against the LED strap pins | 04 | Me (Table 7-7) |
| Crystal load-cap values with layout stray (27 pF on the 25 MHz, 10 pF on 32.768 kHz) | 04, 09, 11 | Me, at bring-up (O46) |
| ISO1228 RSURGE value and F0/F1 filter setting | 10 | Me (TI calculator) |
| TPS27S100A current limit (RILIM 0.82k) against the DO current in the spec | 10 | Trijal: DO current per channel |
| AI input range (0–10 V assumed) | 10 | Trijal |
| I2C2 pull-ups: are any fitted on the SoM? | 11 | SoM vendor (Forlinx) |
| BAT54C rectifier current in a fully loaded RS485 group (4 ports driving) | 08 | Me, on the test bench |

## 8. What this does not yet include

- **Power monitor.** Named in the architecture, not yet chosen: a shunt in the 12V_SOM path would change the Stage 2 circuit proven on the test board. The board temperature sensor (TMP117) is on sheet 11.
- **Key-E Bluetooth.** No USB or UART is left (architecture sec. 3 note 1).
- **Power-fail shedding.** Every load named in architecture sec. 4 can be switched off from the expander or the SoM. The shedding order is firmware (O42 covers the bridge only).
- **eSIM footprint.** See section 6.

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
