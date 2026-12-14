TB-5 · VAYU AXIS POWER TEST BOARD · CONFIDENTIAL

# Power test board: bring-up and test plan

How to power the test board for the first time, then run tests T1 to T5 (docs/02b-power-test-board.md sec. 1) with pass limits taken from Stage 2. 14 December 2026, board revision A0.

Every limit below names its source. A limit marked [CONFIRM] is a bench target I set, not a datasheet number; it is listed in sec. 9 and in docs/06-open-items.md.

---

## 1. Equipment

| Item | Needed for | Minimum |
|---|---|---|
| Two bench supplies, 0–40 V | Inputs A and B | 10 A each, current limit, remote sense |
| Electronic load | 12V_SOM output | 100 W, constant power and transient modes |
| Oscilloscope | All tests | 4 channels, 200 MHz, a 100 V differential probe, a current probe to 30 A |
| Frequency-response analyser with an injection transformer | T3 | 10 Hz to 1 MHz |
| Surge generator, IEC 61000-4-5 combination wave | T1 | ±0.5 kV, 2 Ω coupling, line to line; done at the cert lab if not owned (O9) |
| Thermal chamber | Cold tests | −40 °C, with feed-throughs for the lug cables |
| Thermocouples (type K) and a thermal camera | Fuse rise, FET temperatures | 6 channels |
| DMM, 4-wire | Shorts check, shunt check | 0.1 mΩ resolution |

Cables: 2.5 mm² from supplies and load to the M4 lugs, each run under 1 m.

## 2. Before power: shorts check (B0)

Unpowered board, DMM between the lugs and test pads. Record each value.

| Between | Expect | Fail if |
|---|---|---|
| J1 (VIN A+) and J2 (GND) | Open after the electrolytic settles | under 1 kΩ |
| J3 (VIN B+) and J4 (GND) | Same | under 1 kΩ |
| J5 (12V_SOM) and J6 (GND) | The FB divider and the U7 input, tens of kΩ | under 1 kΩ |
| TP for VIN_OR and GND | The UVLO divider (348 k + 86.6 k) | under 10 kΩ |
| BANK (C84 +) and GND | R80 100 kΩ bleeder in parallel with the R90/R91 and R72/R73 dividers | under 10 kΩ |
| 3V3_SYS and GND | Pull-ups and loads only | under 100 Ω |

Also check: polarity of C30–C32, C54, C55 and C80–C84 against the silk; orientation of D1, D2, D5–D7; the fuse body is on F1 and F2, not swapped with another 2-pad part.

C41 (10 µF, the LM5177 VCC capacitor) is the only part on the bottom side and is fitted by hand (docs/02b-power-test-board.md sec. 10). Check that it is fitted before B1. Without it the VCC regulator relies on C42 alone, 11 mm away, which is below the 10 µF minimum effective capacitance (LM5177 datasheet p. 7, C(VCC)).

## 3. First power (B1 to B3)

Do these in order. Stop at the first failure and record it.

| Step | Set-up | Pass | Source of the limit |
|---|---|---|---|
| B1 | Input A at 12 V, limit 0.2 A, no load. Input B off | Input current settles under 0.2 A; no part above 40 °C on the camera after 1 min | [CONFIRM] bench limit |
| B2 | Raise input A slowly from 0 to 12 V, watch VIN_OR | LM5177 starts between 7.51 and 8.51 V; 12V_SOM rises | UVLO on, docs/02-power-front-end.md sec. 2 table |
| B3 | Read 12V_SOM and 3V3_SYS at no load | 12V_SOM 12.0 V ±3 %; 3V3_SYS 3.3 V ±3 % | [CONFIRM] bench limit covering 1 % dividers and reference tolerance |
| B3a | Read U3 VCC at C41 pad 1 (bottom side), no load | 4.75 to 5.25 V | LM5177 datasheet p. 8, VCC regulation |
| B4 | PG_12V high, then the LM5156 charges the bank | BANK reaches 46.3 V; charge time about 1.3 s; BANK_OK goes high | Stage 2 sec. 5 (46.3 V, 1.3 s at 5 W) |
| B5 | Lower input A slowly | LM5177 stops between 5.87 and 6.17 V; PWR_FAIL_L falls at 8.50–8.67 V | Stage 2 sec. 2 table |
| B6 | Input B alone, then both inputs, then remove each in turn | 12V_SOM stays up throughout; the OR-ing hands over with no dip below 11.4 V | [CONFIRM] bench limit, 5 % of 12 V |
| B7 | Reverse input A (−36 V), current limit 1 A | No input current above leakage; board undamaged | DEV-01, Stage 2 sec. 3 |

## 4. Load and thermal (B8 to B10)

| Step | Set-up | Pass | Source |
|---|---|---|---|
| B8 | 9 V, 24 V and 36 V input; load 0 to 60 W in 10 W steps | 12V_SOM within ±3 % at every point; record input power | 60 W budget, D7 |
| B9 | 9 V input, 60 W, 30 min at room temperature | Efficiency at least 92 % (Stage 2 predicts 93.9 %); FET case temperatures recorded | Stage 2 loss table (9 V row) |
| B9a | Same, scope on U3 VCC at C41 (short ground spring, 200 MHz) | VCC stays inside 3.6 to 5.3 V including switching spikes | LM5177 datasheet p. 7, recommended V(VCC); checks the TB-3 VCC loop through the pin 31 via |
| B10 | Same as B9 | Every FET's case-temperature rise, added to +85 °C, gives Tj at or below 125 °C using the datasheet RθJC | Derating policy, Stage 2 sec. 6 |

B10 is where the copper areas measured at TB-3 (docs/02b-power-test-board.md sec. 10) are checked against the 6 cm² per FET that Stage 2 assumed.

## 5. Fuse temperature rise (D15)

The Eaton CP6125L20A rating holds only on Eaton's land condition (100 µm copper, section 8.1 of the Eaton specification). This board has 70 µm. The test gives us evidence; it does not rate the fuse.

| Step | Set-up | Record |
|---|---|---|
| F-1 | Thermocouple on the F1 body, one on the board 10 mm away. Input A only, 9 V, 60 W load (about 7.8 A, Stage 2) | Body rise above board after 30 min |
| F-2 | Bench supply straight across F1 (lug J1 to a test lead on the F1 output side), 20 A, 15 min | Body rise; fuse must not open |
| F-3 | Repeat F-1 at −40 °C in the chamber | Rise and the cold-start behaviour |

Pass for the test board: F1 does not open in F-1 to F-3, and the body temperature in F-1 extrapolated to +85 °C ambient stays inside Eaton's derating figure [CONFIRM O32: public Eaton datasheet]. The main board still needs a fuse rated on 70 µm copper (O20).

## 6. T1 to T5

### T1 surge and input faults

| Case | Set-up | Pass | Source |
|---|---|---|---|
| T1-a | ±0.5 kV, 2 Ω, line to line on input A at 9, 24 and 36 V, 60 W load, 5 pulses each polarity | No damage; VIN_OR peak at or below 43 V; 12V_SOM stays within ±10 % | Stage 2 sec. 3 (43 V); the ±10 % is [CONFIRM O9: criterion B or A, cert lab] |
| T1-b | Same on input B | Same | Same |
| T1-c | Input at 40 V (over the 39 V cut-off) | DG_A pulls low and the second FET opens; VIN_OR held below 43 V | Stage 2 sec. 3 |
| T1-d | Repeat T1-a at +85 °C | Same; Q1/Q2 do not fail (Stage 2 estimate 121 °C peak Tj) | Stage 2 sec. 3 table |

### T2 hold-up

| Case | Set-up | Pass | Source |
|---|---|---|---|
| T2-a | 24 V input, 24 W load on 12V_SOM (the shed load, Stage 2 sec. 5), bank full; cut both inputs | 12V_SOM stays in regulation at least 100 ms after PWR_FAIL_L falls | Stage 2 sec. 5 (100 ms required; 193 ms nominal predicted) |
| T2-b | Same at −40 °C after a 2 h soak | At least 100 ms (Stage 2 worst case 108 ms with −30 % cold capacitance) | Stage 2 sec. 5 |
| T2-c | Same at +85 °C | At least 100 ms | Stage 2 sec. 5 |

Record the bank voltage at the end of hold-up. The measured cold time replaces the −30 % assumption in Stage 2.

### T3 loop stability

Inject across R100 (LM5177) and R101 (LM5156) at 20 mV to 50 mV.

| Loop | Points | Pass | Source |
|---|---|---|---|
| LM5177 | 9, 24, 36 V in; 6, 30, 60 W | Phase margin at least 45°, gain margin at least 10 dB | [CONFIRM] design target, mine; not a datasheet number |
| LM5156 | 9 and 36 V in (via 12V_SOM); empty and full bank | Same | Same |
| Both | At −40 °C and +85 °C, the worst point found at 25 °C | Same | Same |

Also: a 6 W to 60 W load step at 1 A/µs on 12V_SOM, with deviation and settling recorded. Bench limit ±5 % [CONFIRM].

### T4 switch-over gap

One capture with PF_SNS, PWR_FAIL_L, DUMP_EN, G_DMP and VIN_OR, triggered on PWR_FAIL_L falling, 9 V input, 60 W shed to 24 W.

| Measure | Pass | Source |
|---|---|---|
| Time from PWR_FAIL_L low to the dump switch conducting | At or below 100 µs (Stage 2 estimate 78 µs) | Stage 2 sec. 5 |
| VIN_OR minimum in the gap | Above 6.17 V (UVLO off maximum); Stage 2 predicts 6.66 V | Stage 2 sec. 5 |
| Same at −40 °C | Same | Stage 2 sec. 5 (bench check at −40 °C) |

If the margin is under 0.5 V in any case, the main board needs more VIN_OR bulk or a faster dump path before Stage 4 closes.

### T5 footprints and assembly

| Check | Pass |
|---|---|
| X-ray of U1, U2, U3, U5, U6, U7 thermal pads | Voiding under 30 % of the pad area [CONFIRM] (IPC-7093 class guidance; not in the repo) |
| Visual on every Stage 3 footprint | Fillets on all terminations; no bridging on the 0.5 mm pitch parts |
| FET and fuse pad fit | Body centred on the land within half a pad width |

## 7. Order of tests and records

1. B0 to B10 at room temperature.
2. F-1 and F-2.
3. T3 at room temperature, then T4, then T2-a.
4. Chamber: T2-b, T3 cold, T4 cold, F-3, then T2-c and T3 hot.
5. T1 last (it can damage the board): at the cert lab or with our generator.
6. T5 on a second board, cut for cross-section if X-ray shows voids over the limit.

Record each step in `docs/evidence/power-tb/bringup/` as a CSV of the readings plus scope captures named by step (for example `T2-b-holdup-minus40.png`). A step with no record is not done.

## 8. Board count

Order five assembled boards: two for the bring-up and chamber, one for the surge test, one for T5 cross-section, and one spare.

## 9. Limits marked [CONFIRM] in this plan

| Limit | Why it is not from a datasheet | Who answers |
|---|---|---|
| B1 0.2 A no-load input | Bench safety limit | Me (after B1 on board 1) |
| B3, B8 ±3 % on 12V_SOM and 3V3_SYS | Covers 1 % dividers; reference tolerances not yet tabulated | Me (from the LM5177 and TPS62132 reference specifications) |
| B6 and T3 load step ±5 % | Bench target | Me |
| T1 ±10 % during surge | Performance criterion A or B depends on the product standard | Cert lab (O9) |
| T3 45° phase and 10 dB gain margin | Common design target | Me |
| F-1 to F-3 pass figure | Needs the public Eaton derating curve | Me, from the Eaton datasheet (O32) |
| T5 30 % voiding | IPC-7093 is not in the repo | Me, or the assembler's standard |

---

Qynetic Labs Private Limited · qyneticlabs.com · Confidential
