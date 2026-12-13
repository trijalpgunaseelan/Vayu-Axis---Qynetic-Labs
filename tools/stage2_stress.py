#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Axis Rev A0, Stage 2: power front end stress, surge, loss, hold-up and derating check.

Every rating below carries a citation: datasheet file under hardware/datasheets/ plus the
table or figure. A rating with no primary source is marked CONFIRM and its checks are
reported as 'warning ... pending datasheet', never as passed.

Derating policy (docs/02-power-front-end.md, section 7):
  steady state  applied voltage <= 80 % of the recommended-operating maximum (or the
                absolute maximum where the datasheet gives no operating maximum);
                applied current <= 70 % of the rating at +85 C ambient.
  transient     surge and dump voltages <= 80 % of the absolute maximum;
                pulse current <= 70 % of the datasheet pulse rating, derated to +85 C
                where the datasheet gives a derating curve, plus a junction-temperature
                check from the transient thermal impedance.
  temperature   estimated junction temperature <= 125 C at +85 C ambient.
Exit code 1 if any check fails.
"""
import math
import sys

T_AMB = 85.0
VIN_CASES = (9.0, 24.0, 36.0)

# ----------------------------------------------------------------- loads (Stage 1 budget, D7)
P_IN_MAX = 64.8          # W at the buck-boost input, +85 C, all loads (tools/power_budget.py, Stage 1 evidence)
P_12V_MAX = 60.0         # W, D7: 60 W electrical design point at 12V_SOM
P_CHARGER = 5.0          # W, hold-up bank charger input power limit (this design, section 5)
P_HOLD_12V = 15.0 + 5.0 / 0.90 + 3.0 / 0.88   # W at 12V_SOM after hardware load shed: SoM 15 W, NVMe 5 W, 3V3_SYS 3.0 W
EFF_HOLD = 0.88          # LM5177 efficiency assumed at 6-12 V input [ALW, replaced by bench data in Stage 10]
T_HOLD = 0.100           # s, spec Rev A0

# ----------------------------------------------------------------- ratings with sources
DS = "hardware/datasheets/"
R = {
    # ST SMC50J48CA, DS13845 Rev 1, Table 1, Table 2, Figure 3
    "TVS.VRM": (48.0, DS + "st/SMC50J.pdf Table 2: SMC50J48CA VRM 48 V"),
    "TVS.VBRmax": (58.8, DS + "st/SMC50J.pdf Table 2: SMC50J48CA VBR max 58.8 V at 1 mA (min 53.2 V)"),
    "TVS.RD820": (0.0928, DS + "st/SMC50J.pdf Table 2: SMC50J48CA RD 8/20 us 92.8 mOhm max"),
    "TVS.IPP820": (444.0, DS + "st/SMC50J.pdf Table 2: SMC50J48CA IPP 8/20 us 444 A"),
    "TVS.aT": (10.3e-4, DS + "st/SMC50J.pdf Table 2: SMC50J48CA alpha T 10.3e-4 /C"),
    "TVS.Pderate85": (3600.0 / 5000.0, DS + "st/SMC50J.pdf Figure 3: VBR >= 36 V curve, 5000 W at 25 C to 1500 W at 175 C, linear: 3600 W at 85 C"),
    # TI LM7480-Q1 (LM74800-Q1), SNOSD95C
    "LM7480.A_op": (65.0, DS + "ti/LM7480-Q1.pdf 7.3: A to GND max 65 V"),
    "LM7480.A_abs": (70.0, DS + "ti/LM7480-Q1.pdf 7.1: A, VS, C, OUT to GND max 70 V"),
    "LM7480.A_neg": (-60.0, DS + "ti/LM7480-Q1.pdf 7.3: A to GND min -60 V"),
    "LM7480.CA_abs": (85.0, DS + "ti/LM7480-Q1.pdf 7.1: C to A max 85 V"),
    "LM7480.VS_op": (65.0, DS + "ti/LM7480-Q1.pdf 7.3: VS to GND max 65 V"),
    "LM7480.IQ": (495e-6, DS + "ti/LM7480-Q1.pdf 7.5: I(Q) 495 uA max at 24 V"),
    "LM7480.VOVR": ((1.195, 1.231, 1.267), DS + "ti/LM7480-Q1.pdf 7.5: V(OVR) 1.195/1.231/1.267 V"),
    "LM7480.tOV": (5.4e-6, DS + "ti/LM7480-Q1.pdf 7.6: tOVP_OFF(deg)_HGATE 5.4 us max (LM74800-Q1)"),
    "LM7480.Vgate": (13.0, DS + "ti/LM7480-Q1.pdf 7.5: V(DGATE)-V(A) 13 V max"),
    "LM7480.RthJA": (60.9, DS + "ti/LM7480-Q1.pdf 7.4: RthJA 60.9 C/W"),
    # TI CSD19532Q5B, SLPS414B
    "Q19532.VDS": (100.0, DS + "ti/CSD19532Q5B.pdf Absolute Maximum Ratings: VDS 100 V"),
    "Q19532.VGS": (20.0, DS + "ti/CSD19532Q5B.pdf Absolute Maximum Ratings: VGS +/-20 V"),
    "Q19532.IDM": (400.0, DS + "ti/CSD19532Q5B.pdf Absolute Maximum Ratings: IDM 400 A, pulse <= 100 us, duty <= 1 %"),
    "Q19532.ID85": (100.0 * 0.92, DS + "ti/CSD19532Q5B.pdf Figure 12: package-limited 100 A to TC ~70 C, ~92 A at TC 85 C (read from curve)"),
    "Q19532.RDS": (4.9e-3, DS + "ti/CSD19532Q5B.pdf Electrical Characteristics: RDS(on) 4.9 mOhm max at VGS 10 V, 17 A"),
    "Q19532.kT": (1.75, DS + "ti/CSD19532Q5B.pdf Figure 8: normalised RDS(on) 1.75 at TC 125 C"),
    "Q19532.RthJA": (50.0, DS + "ti/CSD19532Q5B.pdf Thermal Information: RthJA 50 C/W max on 1 in2 2 oz Cu"),
    "Q19532.RthJC": (0.8, DS + "ti/CSD19532Q5B.pdf Thermal Information: RthJC 0.8 C/W max"),
    "Q19532.Zth50us": (0.025, DS + "ti/CSD19532Q5B.pdf Figure 1: single-pulse normalised ZthJC ~0.025 at 50 us (read from curve)"),
    "Q19532.Tj": (150.0, DS + "ti/CSD19532Q5B.pdf Absolute Maximum Ratings: TJ -55 to 150 C"),
    # Infineon BSC070N10LS5, Rev 2.0
    "Q070.VDS": (100.0, DS + "infineon/BSC070N10LS5.pdf Table 2: VDS 100 V"),
    "Q070.RDS45": (8.5e-3, DS + "infineon/BSC070N10LS5.pdf Table 4: RDS(on) 8.5 mOhm max at VGS 4.5 V"),
    "Q070.ID100": (61.0, DS + "infineon/BSC070N10LS5.pdf Table 2: ID 61 A at TC 100 C"),
    "Q070.IDpulse": (318.0, DS + "infineon/BSC070N10LS5.pdf Table 2: ID,pulse 318 A"),
    "Q070.Qg45": (20e-9, DS + "infineon/BSC070N10LS5.pdf Table 6: Qg 20 nC max, VGS 0-4.5 V"),
    "Q070.RthJA": (50.0, DS + "infineon/BSC070N10LS5.pdf Table 3: RthJA 50 C/W (6 cm2 cooling area)"),
    # TI LM5177, SNVSBU4F
    "LM5177.VIN_op": (60.0, DS + "ti/LM5177.pdf 5.3: V(VIN) 60 V max"),
    "LM5177.VIN_abs": (85.0, DS + "ti/LM5177.pdf 5.1: VIN to AGND 85 V"),
    "LM5177.SW_abs": (85.0, DS + "ti/LM5177.pdf 5.1: SW1, SW2 to AGND 85 V"),
    "LM5177.BIAS_abs": (50.0, DS + "ti/LM5177.pdf 5.1: BIAS to AGND 50 V"),
    "LM5177.Qg_max": (42e-9, DS + "ti/LM5177.pdf 5.3: max gate charge per driver 42 nC at 600 kHz"),
    "LM5177.Vcs": ((38.5e-3, 50e-3, 58.5e-3), DS + "ti/LM5177.pdf 5.5: positive peak current limit 38.5/50/58.5 mV"),
    "LM5177.UVLO": ((1.22, 1.25, 1.28, 1.17, 1.20, 1.23, 4e-6, 5e-6, 6e-6), DS + "ti/LM5177.pdf 5.5: VT+(UVLO), VT-(UVLO), IUVLO"),
    "LM5177.Tj": (125.0, DS + "ti/LM5177.pdf 5.3: TJ -40 to 125 C"),
    "LM5177.RthJA": (33.6, DS + "ti/LM5177.pdf 5.4: RthJA 33.6 C/W"),
    # Coilcraft XAL1010-103ME, Document 804
    "L1.Isat": (17.5, DS + "coilcraft/XAL1010.pdf table: XAL1010-103ME Isat 17.5 A"),
    "L1.Irms20": (11.5, DS + "coilcraft/XAL1010.pdf table: Irms 11.5 A for 20 C rise"),
    "L1.DCR": (14.75e-3, DS + "coilcraft/XAL1010.pdf table: DCR 14.75 mOhm max"),
    "L1.Tamb": (125.0, DS + "coilcraft/XAL1010.pdf: ambient -40 to +125 C with 40 C rise Irms"),
    # TI TPS48110-Q1, SLUSEE5E
    "TPS4811.VS_op": (80.0, DS + "ti/TPS4811-Q1.pdf 1 Features: 3.5 V to 80 V input range"),
    "TPS4811.VS_abs": (100.0, DS + "ti/TPS4811-Q1.pdf 6.1: VS, CS+, CS- to GND 100 V"),
    "TPS4811.tINP": (2e-6, DS + "ti/TPS4811-Q1.pdf 6.6: tPU(INP_H) 2 us max"),
    "TPS4811.INP_abs": (20.0, DS + "ti/TPS4811-Q1.pdf 6.1: INP to GND 20 V"),
    # TI TPS3700, SBVS210
    "TPS3700.VDD_op": (18.0, DS + "ti/TPS3700.pdf 1 Features: VDD 1.8 V to 18 V"),
    "TPS3700.IN_abs": (7.0, DS + "ti/TPS3700.pdf Absolute Maximum Ratings: INA+, INB- 7 V"),
    "TPS3700.VITP": ((0.396, 0.400, 0.404), DS + "ti/TPS3700.pdf Electrical Characteristics: VITP 396/400/404 mV"),
    "TPS3700.VHYS": (5.5e-3, DS + "ti/TPS3700.pdf Features: hysteresis 5.5 mV typ"),
    "TPS3700.tPHL": (18e-6, DS + "ti/TPS3700.pdf Timing: tPHL 18 us typ"),
    # TI LM5156, SNVSBI6
    "LM5156.BIAS_op": (60.0, DS + "ti/LM5156.pdf 7.3: VBIAS 2.97 to 60 V"),
    "LM5156.Vcl": ((0.093, 0.100, 0.107), DS + "ti/LM5156.pdf 7.5: VCLTH 93/100/107 mV"),
    "LM5156.VREF": (1.0, DS + "ti/LM5156.pdf 7.5: VREF 0.99/1.00/1.01 V"),
    "LM5156.DMAX100k": (0.90, DS + "ti/LM5156.pdf 7.5: DMAX2 90 % min at RT 220 k (100 kHz)"),
    # ST STPS3H100U, STPS1H100A
    "D3H100.VRRM": (100.0, DS + "st/STPS3H100.pdf Table: VRRM 100 V"),
    "D3H100.IF": (3.0, DS + "st/STPS3H100.pdf Table: IF(AV) 3 A"),
    "D1H100.VRRM": (100.0, DS + "st/STPS1H100.pdf Table: VRRM 100 V"),
    "D1H100.IF": (1.0, DS + "st/STPS1H100.pdf Table: IF(AV) 1 A"),
    # Coilcraft MSD1278-223ML, Document 552
    "L2.Isat": (5.2, DS + "coilcraft/MSD1278.pdf table: MSD1278-473ML Isat 5.2 A"),
    "L2.Irms": (1.45, DS + "coilcraft/MSD1278.pdf table: MSD1278-473ML Irms both windings 1.45 A"),
    "L2.Tamb": (85.0, DS + "coilcraft/MSD1278.pdf: ambient -40 to +85 C with Irms current"),
    # No primary source fetched yet (vendor sites refuse automated download): CONFIRM
    "F.In": (None, "CONFIRM: Littelfuse 456 series 20 A 125 V DC (0456020.ER) datasheet; temperature rerating curve"),
    "CBULK.V": (None, "CONFIRM: 63 V aluminium-polymer hybrid, 100 uF, -55 to 125 C (Panasonic EEH-ZA1J101P class) datasheet"),
    "CBANK.V": (None, "CONFIRM: 63 V aluminium electrolytic 1000 uF, -40 to 105 C or better, low-temperature ESR and capacitance"),
    "C100V.X7R": (None, "CONFIRM: 100 V X7R 1210 2.2 uF (Murata GRM32 class) DC-bias curve"),
}


def r(key):
    return R[key][0]


checks = []   # (status, part, parameter, applied, rating, limit, kind, note)


DEVIATIONS = {
    # id: (part, parameter, accepted date or None). Not yet accepted -> 'warning';
    # accepted in writing at a gate -> 'passed' with the deviation id in the note.
    "DEV-01": ("U1-U2 LM74800-Q1", "C to A, reversed input -36 V vs other input +36 V", "2026-12-13"),
}


def chk(part, param, applied, key, limit, kind, unit, rating=None, note=""):
    rating = r(key) if rating is None else rating
    src = R[key][1]
    if rating is None:
        checks.append(("warning", part, param, applied, None, limit, kind, unit, src))
        return
    ratio = abs(applied) / abs(rating)
    status = "passed " if ratio <= limit else "failed "
    dev = [(k, v[2]) for k, v in DEVIATIONS.items() if v[:2] == (part, param)]
    if status.startswith("failed") and dev and ratio <= 1.0:
        if dev[0][1]:
            status = "passed "
            note = f"{dev[0][0]}: accepted {dev[0][1]}, fault case only, below absolute maximum. " + note
        else:
            status = "warning"
            note = f"{dev[0][0]}: below absolute maximum, above derating; fault case only, needs approval. " + note
    checks.append((status, part, param, applied, rating, limit, kind, unit, f"{ratio*100:.0f} % (limit {limit*100:.0f} %) {note}".strip()))


out = []
p = out.append

# ----------------------------------------------------------------- 1. set points
vov = r("LM7480.VOVR")
R_OVT, R_OVB = 1.0e6, 32.4e3
VOV = [v * (1 + R_OVT / R_OVB) for v in vov]
VS_R = 1.0e3
uv = r("LM5177.UVLO")
R_UVT, R_UVB = 348e3, 86.6e3
k_uv = 1 + R_UVT / R_UVB
V_ON = [uv[0] * k_uv + R_UVT * uv[6], uv[1] * k_uv + R_UVT * uv[7], uv[2] * k_uv + R_UVT * uv[8]]
V_OFF = [uv[3] * k_uv, uv[4] * k_uv, uv[5] * k_uv]
FSW = 300e3
R_RT = (1 / FSW - 20e-9) * 30.3e9
L1 = 10e-6
R_CS = 4e-3
R_SLOPE = L1 / R_CS * 50e6
R_FBT, R_FBB = 71.5e3, 6.49e3
VOUT = 1.0 * (1 + R_FBT / R_FBB)
vitp = r("TPS3700.VITP")
R_PFT, R_PFB = 200e3, 10.0e3
VF_OR = 0.30   # STPS1H100A forward drop at ~40 uA sense current, upper bound [ALW: datasheet curve starts at higher current]
V_PF = [(v - r("TPS3700.VHYS")) * (1 + R_PFT / R_PFB) + VF_OR for v in vitp]
V_BANK = 46.3
R_BKT, R_BKB = 453e3, 10.0e3      # LM5156 FB divider, VREF 1.0 V -> 46.3 V

p("Vayu Axis Rev A0, Stage 2 power front end (tools/stage2_stress.py)\n")
p("1. Set points")
p(f"  Input OV cut-off (LM74800-Q1, R {R_OVT/1e3:.0f} k / {R_OVB/1e3:.1f} k): {VOV[0]:.1f} / {VOV[1]:.1f} / {VOV[2]:.1f} V min/typ/max (above 36 V max input)")
p(f"  LM5177 UVLO (R {R_UVT/1e3:.0f} k / {R_UVB/1e3:.1f} k): on {V_ON[0]:.2f}/{V_ON[1]:.2f}/{V_ON[2]:.2f} V, off {V_OFF[0]:.2f}/{V_OFF[1]:.2f}/{V_OFF[2]:.2f} V")
p(f"  LM5177 RT for {FSW/1e3:.0f} kHz: {R_RT/1e3:.1f} k -> 100 k; RSLOPE = {R_SLOPE/1e3:.0f} k -> 124 k; Rcs/L = {R_CS/L1:.0f} Hz (100-8000 Hz window); VOUT = {VOUT:.2f} V")
p(f"  PWR_FAIL threshold (TPS3700, R {R_PFT/1e3:.0f} k / {R_PFB/1e3:.1f} k + diode OR): {V_PF[0]:.2f} / {V_PF[1]:.2f} / {V_PF[2]:.2f} V input")
p("")

# ----------------------------------------------------------------- 2. steady state at 9 / 24 / 36 V
p("2. Steady-state operating points at +85 C (60 W at 12V_SOM, 64.8 W budget input + 5 W charger)")
rds_hot_19532 = r("Q19532.RDS") * r("Q19532.kT")
rds_hot_070 = r("Q070.RDS45") * 1.6   # [ALW] Infineon Figure 'RDS(on) vs Tj' ~1.6 at 125 C: CONFIRM read from curve
loss = {}
for vin in VIN_CASES:
    pin = P_IN_MAX + P_CHARGER
    iin = pin / vin
    p_or = 2 * iin**2 * rds_hot_19532                        # Q1 + Q2 of the conducting input
    # LM5177 4-switch: inductor current = input current in boost, output current in buck
    iout = P_12V_MAX / VOUT
    if vin < VOUT:
        il = P_12V_MAX / (0.92 * vin)
        d = 1 - vin / VOUT
        dil = vin * d / (L1 * FSW)
        p_sw = 0.5 * VOUT * il * 20e-9 * FSW                    # boost leg switching, 20 ns edges [ALW]
    else:
        il = iout
        d = VOUT / vin
        dil = VOUT * (1 - d) / (L1 * FSW)
        p_sw = 0.5 * vin * il * 20e-9 * FSW
    p_cond = il**2 * (2 * rds_hot_070 + r("L1.DCR") + R_CS)
    p_gate = 2 * r("Q070.Qg45") * 5.0 * FSW
    p_conv = p_cond + p_sw + p_gate
    ipk = il + dil / 2
    loss[vin] = (p_or, p_conv)
    p(f"  VIN {vin:4.1f} V: Iin {iin:5.2f} A, OR path {p_or:4.2f} W; LM5177 IL {il:5.2f} A, ripple {dil:4.2f} A pp, peak {ipk:5.2f} A, "
      f"loss {p_conv:4.2f} W (cond {p_cond:.2f}, sw {p_sw:.2f}, gate {p_gate:.2f})")
    chk("Q1-Q4 CSD19532Q5B", f"ID at {vin:.0f} V", iin, "Q19532.ID85", 0.70, "steady", "A")
    chk("Q10-Q13 BSC070N10LS5", f"ID at {vin:.0f} V", il, "Q070.ID100", 0.70, "steady", "A", note="(61 A rating is at TC 100 C)")
    chk("L1 XAL1010-103ME", f"Irms at {vin:.0f} V", il, "L1.Irms20", 0.70, "steady", "A")
    chk("L1 XAL1010-103ME", f"peak vs Isat at {vin:.0f} V", ipk, "L1.Isat", 0.70, "steady", "A")
    chk("R_CS 4 mOhm", f"peak vs current limit min at {vin:.0f} V", ipk, "LM5177.Vcs", 1 / 1.2, "steady", "A",
        rating=r("LM5177.Vcs")[0] / R_CS, note="(20 % headroom rule, LM5177 8.2.2.4)")
icl_max = r("LM5177.Vcs")[2] / R_CS
p(f"  LM5177 peak current limit with 4 mOhm: {r('LM5177.Vcs')[0]/R_CS:.1f} / {r('LM5177.Vcs')[1]/R_CS:.1f} / {icl_max:.1f} A min/typ/max")
chk("L1 XAL1010-103ME", "current limit max vs Isat", icl_max, "L1.Isat", 1.00, "limit", "A", note="(must stay below Isat)")
chk("LM5177", "gate charge per driver", r("Q070.Qg45"), "LM5177.Qg_max", 0.80, "steady", "C")
p("")

# voltage checks (steady): max continuous input 36 V, bank 46 V (+2 % regulation) on VIN_OR during dump
V_BANK_MAX = V_BANK * 1.02
for part, key, v in (("U1-U2 LM74800-Q1", "LM7480.A_op", 36.0), ("U1-U2 LM74800-Q1", "LM7480.VS_op", 36.0),
                     ("U1-U2 LM74800-Q1", "LM7480.A_op", V_BANK_MAX),
                     ("U3 LM5177", "LM5177.VIN_op", 36.0), ("U3 LM5177", "LM5177.VIN_op", V_BANK_MAX),
                     ("Q1-Q4 CSD19532Q5B", "Q19532.VDS", 36.0 + 36.0), ("Q1-Q4 CSD19532Q5B", "Q19532.VDS", V_BANK_MAX),
                     ("Q10-Q13 BSC070N10LS5", "Q070.VDS", V_BANK_MAX), ("D1-D2 SMC50J48CA", "TVS.VRM", 36.0),
                     ("U5 TPS48110-Q1", "TPS4811.VS_op", V_BANK_MAX), ("U4 TPS3700", "TPS3700.VDD_op", VOUT * 1.05),
                     ("U6 LM5156", "LM5156.BIAS_op", VOUT * 1.05), ("D7 STPS3H100U", "D3H100.VRRM", VOUT * 1.05 + V_BANK_MAX),
                     ("Q20 BSC070N10LS5", "Q070.VDS", VOUT * 1.05 + V_BANK_MAX), ("D5-D6 STPS1H100A", "D1H100.VRRM", 72.0),
                     ("U3 LM5177", "LM5177.BIAS_abs", VOUT * 1.05)):
    label = {36.0: "36 V max input", 72.0: "36 V input against -36 V reversed input", V_BANK_MAX: "46.9 V bank dump"}.get(v, f"{v:.1f} V")
    chk(part, key.split(".")[1] + " (" + label + ")", v, key, 0.80, "steady", "V")
chk("U1-U2 LM74800-Q1", "C to A, reversed input -36 V vs other input +36 V", 72.0, "LM7480.CA_abs", 0.80, "steady", "V")
chk("U1-U2 LM74800-Q1", "A at reversed input", -36.0, "LM7480.A_neg", 0.80, "steady", "V")
chk("U1-U2 LM74800-Q1", "DGATE drive vs MOSFET VGS", r("LM7480.Vgate"), "Q19532.VGS", 0.80, "steady", "V")
chk("D1-D2 SMC50J48CA", "reversed input -36 V (bidirectional, VRM)", 36.0, "TVS.VRM", 0.80, "steady", "V")
for key in ("F.In", "CBULK.V", "CBANK.V", "C100V.X7R"):
    chk({"F.In": "F1-F2 fuse", "CBULK.V": "C VIN_OR bulk", "CBANK.V": "C hold-up bank", "C100V.X7R": "C VIN_OR ceramics"}[key],
        "rating", 0.0, key, 0.80, "steady", "-")

# ----------------------------------------------------------------- 3. surge simulation
p("3. Surge IEC 61000-4-5, 1.2/50 us open circuit, 2 Ohm line to line (DC power port), +85 C")
p("   Model: CWG open-circuit wave (IEC 61000-4-5 Annex A constants) behind 2 Ohm, no coupling capacitor (worst case);")
p("   TVS = VBRmax(85 C) + RD(8/20) x I; path Q1+Q2 hot RDS + 10 mOhm ESR into VIN_OR bulk; 64.8 W constant-power load;")
p("   HGATE opens 5.4 us + 1 us after the input passes the OV threshold max.")


def surge(vp, vin0, c, esr=0.010, dt=2e-9, tend=200e-6):
    a, t1, t2 = 1.037, 0.4074e-6, 68.22e-6
    vbr = r("TVS.VBRmax") * (1 + r("TVS.aT") * (T_AMB - 25))
    rd = r("TVS.RD820")
    rp = 2 * rds_hot_19532 + esr
    vc, t, trip, on = vin0, 0.0, None, True
    ifet_pk = vc_pk = it_pk = vn_pk = 0.0
    e_fet = 0.0
    while t < tend:
        voc = vin0 + a * vp * (1 - math.exp(-t / t1)) * math.exp(-t / t2)
        g = 0.5 + (1 / rp if on else 0)
        num = voc / 2 + (vc / rp if on else 0)
        vn = num / g
        it = 0.0
        if vn > vbr:
            vn = (num + vbr / rd) / (g + 1 / rd)
            it = (vn - vbr) / rd
        ifet = (vn - vc) / rp if on else 0.0
        if trip is None and vn > VOV[2]:
            trip = t
        if trip is not None and t > trip + r("LM7480.tOV") + 1e-6:
            on = False
        vc += (ifet - P_IN_MAX / max(vc, 1.0)) * dt / c
        e_fet += ifet**2 * rds_hot_19532 * dt
        ifet_pk, vc_pk, it_pk, vn_pk = max(ifet_pk, ifet), max(vc_pk, vc), max(it_pk, it), max(vn_pk, vn)
        t += dt
    return ifet_pk, vc_pk, it_pk, vn_pk, e_fet


C_NOM = 3 * 100e-6 + 4 * 2.2e-6 * 0.4        # 3x 100 uF hybrid + 4x 2.2 uF X7R at ~40 % after DC bias [ALW]
C_WORST = C_NOM * 0.8 * 0.85                  # -20 % tolerance, -15 % at -40 C [ALW: CONFIRM capacitor datasheets]
tvs_ipp85 = r("TVS.IPP820") * r("TVS.Pderate85")
worst = dict(ifet=0, vc=0, it=0, vn=0, e=0)
for vp, label in ((500, "0.5 kV"), (1000, "1 kV (information)")):
    for c, cl in ((C_NOM, "nominal"), (C_WORST, "worst")):
        for v0 in VIN_CASES:
            ifet, vc, it, vn, e = surge(vp, v0, c)
            p(f"  {label:18s} C {c*1e6:5.0f} uF ({cl:7s}) VIN {v0:4.1f} V: Ifet pk {ifet:6.1f} A, VIN_OR pk {vc:5.1f} V, "
              f"I_TVS pk {it:6.1f} A, V_clamp pk {vn:5.1f} V, E(Q) {e*1e3:5.1f} mJ")
            if vp == 500:
                worst = dict(ifet=max(worst["ifet"], ifet), vc=max(worst["vc"], vc), it=max(worst["it"], it),
                             vn=max(worst["vn"], vn), e=max(worst["e"], e))
            elif c == C_NOM and v0 == 36.0:
                p(f"    -> 1 kV TVS current {it:.0f} A vs {tvs_ipp85:.0f} A rated at +85 C: {it/tvs_ipp85*100:.0f} %. 1 kV line to line is NOT met by the on-board TVS.")
p(f"  TVS 8/20 rating at +85 C: {r('TVS.IPP820'):.0f} A x {r('TVS.Pderate85'):.2f} = {tvs_ipp85:.0f} A")
chk("D1-D2 SMC50J48CA", "8/20 pulse current at 0.5 kV", worst["it"], "TVS.IPP820", 0.70, "transient", "A", rating=tvs_ipp85, note="(derated to +85 C, Figure 3)")
chk("Q1-Q4 CSD19532Q5B", "surge pulse current", worst["ifet"], "Q19532.IDM", 0.70, "transient", "A")
chk("Q1-Q4 CSD19532Q5B", "VDS at clamp (Q1 off, VIN_OR at 9 V)", worst["vn"] - 9.0, "Q19532.VDS", 0.80, "transient", "V")
p_pulse = worst["ifet"]**2 * rds_hot_19532
dtj = p_pulse * r("Q19532.Zth50us") * r("Q19532.RthJC")
tj_fet_ss = T_AMB + (loss[9.0][0] / 2) * r("Q19532.RthJA")
p(f"  Q1/Q2 surge: {p_pulse:.0f} W peak, ZthJC(50 us) x RthJC = {r('Q19532.Zth50us')*r('Q19532.RthJC')*1e3:.0f} mK/W -> dTj {dtj:.1f} K on top of {tj_fet_ss:.0f} C steady state")
chk("Q1-Q4 CSD19532Q5B", "Tj during surge at 9 V full load", tj_fet_ss + dtj, "Q19532.Tj", 125.0 / 150.0, "transient", "C")
for part, key in (("U1-U2 LM74800-Q1", "LM7480.A_abs"), ("U3 LM5177", "LM5177.VIN_abs"), ("Q10-Q13 BSC070N10LS5", "Q070.VDS")):
    chk(part, "VIN_OR peak during 0.5 kV surge", worst["vc"], key, 0.80, "transient", "V")
vs_peak = 36.0 + (worst["vn"] - 36.0) * (1 - math.exp(-60e-6 / (VS_R * 1e-6)))
chk("U1-U2 LM74800-Q1", "VS behind 1 k / 1 uF during surge", vs_peak, "LM7480.A_abs", 0.80, "transient", "V")
chk("U4 TPS3700", "INA+/INB- at clamp voltage", worst["vn"] * R_PFB / (R_PFT + R_PFB), "TPS3700.IN_abs", 0.80, "transient", "V")
p("")

# ----------------------------------------------------------------- 4. EFT and ESD notes
p("4. EFT IEC 61000-4-4 (2 kV, 5/50 ns, 5 kHz/100 kHz): energy per pulse < 4 mJ into 50 Ohm; absorbed by the 100 nF")
p("   100 V X7R across each input at the terminal plus the TVS; no separate check. ESD at the terminal: TVS.")
p("")

# ----------------------------------------------------------------- 5. hold-up
p("5. Hold-up (spec Rev A0: ~100 ms)")
p_hold_in = P_HOLD_12V / EFF_HOLD
e_hold = p_hold_in * T_HOLD
v_end = V_OFF[2] + 0.5                       # UVLO off max + ESR drop allowance at -40 C [ALW]
c_need = 2 * e_hold / (V_BANK**2 - v_end**2)
c_need_worst = c_need / (0.8 * 0.7)          # -20 % tolerance, -30 % at -40 C [ALW: CONFIRM bank capacitor datasheet]
C_BANK = 5 * 1000e-6
p(f"  Load after hardware shed: {P_HOLD_12V:.1f} W at 12V_SOM -> {p_hold_in:.1f} W input; {T_HOLD*1e3:.0f} ms -> {e_hold:.2f} J")
p(f"  Bank {V_BANK:.0f} V down to {v_end:.2f} V (UVLO off max + 0.5 V): C >= {c_need*1e3:.2f} mF nominal, {c_need_worst*1e3:.2f} mF with tolerance and -40 C")
t_hold_nom = 0.5 * C_BANK * (V_BANK**2 - v_end**2) / p_hold_in
t_hold_worst = t_hold_nom * 0.8 * 0.7
p(f"  Fitted 5 x 1000 uF 63 V: {t_hold_nom*1e3:.0f} ms nominal, {t_hold_worst*1e3:.0f} ms at -20 % and -40 C")
status = "passed " if t_hold_worst >= T_HOLD else "warning"
checks.append((status, "C hold-up bank", "hold-up at worst capacitance", t_hold_worst * 1e3, 100.0, 1.0, "function", "ms",
               "capacitance loss at -40 C is an allowance until the capacitor datasheet is in (CONFIRM)"))
# gap between PWR_FAIL and the dump switch closing
t_gap = r("TPS3700.tPHL") * 2 + r("TPS4811.tINP") + 40e-6   # 2x typ detection, driver delay, gate slew to Vth with 22 nF [ALW]
e_gap = P_IN_MAX * 20e-6 + p_hold_in * (t_gap - 20e-6)        # full load until the hardware shed acts (20 us), then shed load
c_or = C_WORST
v_pf_min = V_PF[0]
v_after = math.sqrt(max(v_pf_min**2 - 2 * e_gap / c_or, 0))
p(f"  Switch-over gap: {t_gap*1e6:.0f} us ({e_gap*1e3:.2f} mJ) carried by VIN_OR bulk {c_or*1e6:.0f} uF (worst): {v_pf_min:.2f} V -> {v_after:.2f} V")
status = "passed " if v_after > V_OFF[2] + 0.3 else "failed "
checks.append((status, "VIN_OR bulk", "switch-over gap stays above LM5177 UVLO off max + 0.3 V", v_after, V_OFF[2] + 0.3, 1.0, "function", "V", ""))
# SEPIC charger: LM5156 at 100 kHz (RT 220 k), MSD1278-473 coupled, Rcs 50 mOhm
F_CH, L_CH, R_CHCS = 100e3, 47e-6, 0.050
v_bank_set = r("LM5156.VREF") * (1 + R_BKT / R_BKB)
d_ch = (v_bank_set + 0.6) / (VOUT + v_bank_set + 0.6)
i_ch_in = P_CHARGER / VOUT
dil_ch = VOUT * d_ch / (2 * L_CH * F_CH)
i_sw_pk = i_ch_in + P_CHARGER * 0.85 / v_bank_set + dil_ch
i_cl = [v / R_CHCS for v in r("LM5156.Vcl")]
p(f"  Charger LM5156 SEPIC: bank set point {v_bank_set:.1f} V, D {d_ch:.3f}, winding ripple {dil_ch:.2f} A pp, switch peak {i_sw_pk:.2f} A, "
  f"current limit {i_cl[0]:.2f}/{i_cl[2]:.2f} A")
chk("U6 LM5156", "duty cycle vs DMAX min at 100 kHz", d_ch, "LM5156.DMAX100k", 0.90, "steady", "-")
chk("L2 MSD1278-473ML", "current limit max vs Isat", i_cl[2], "L2.Isat", 0.70, "steady", "A")
chk("L2 MSD1278-473ML", "Irms (both windings) at 5 W", i_ch_in, "L2.Irms", 0.70, "steady", "A")
chk("D7 STPS3H100U", "IF(AV) at current limit", i_cl[2] * (1 - d_ch), "D3H100.IF", 0.70, "steady", "A")
chk("U6 LM5156", "bank set point vs LM5177 VIN_op", v_bank_set * 1.02, "LM5177.VIN_op", 0.80, "steady", "V")
q_charge = C_BANK * V_BANK
p(f"  Bank charge from 12V_SOM via LM5156 SEPIC at {P_CHARGER:.0f} W input: {0.5*C_BANK*V_BANK**2/(P_CHARGER*0.85):.1f} s energy-limited (+ current-limited start), bank ready before QyneticOS boot")
p("")

# ----------------------------------------------------------------- 6. losses and junction temperatures
p("6. Loss and thermal estimate at +85 C ambient (board-level RthJA from datasheets; enclosure model in Stage 5/9)")
for vin in VIN_CASES:
    p_or, p_conv = loss[vin]
    p(f"  VIN {vin:4.1f} V: OR path {p_or:4.2f} W + LM5177 stage {p_conv:4.2f} W + LM7480/control ~0.10 W = {p_or+p_conv+0.1:4.2f} W "
      f"-> efficiency input to 12V_SOM {P_12V_MAX/(P_12V_MAX+p_or+p_conv+0.1)*100:.1f} %")
p_or9, p_conv9 = loss[9.0]
il9 = P_12V_MAX / (0.92 * 9.0)
p_fet_hs = il9**2 * rds_hot_070        # buck high-side always on in boost mode
tj_070 = T_AMB + p_fet_hs * r("Q070.RthJA")
p(f"  Hottest switch at 9 V: buck high side {p_fet_hs:.2f} W -> Tj {tj_070:.0f} C; Q1/Q2 {p_or9/2:.2f} W each -> Tj {tj_fet_ss:.0f} C")
checks.append(("passed " if tj_070 <= 125 else "failed ", "Q10 BSC070N10LS5", "Tj at 9 V full load", tj_070, 125.0, 1.0, "temperature", "C", "RthJA 50 C/W, 6 cm2 copper"))
checks.append(("passed " if tj_fet_ss <= 125 else "failed ", "Q1-Q4 CSD19532Q5B", "Tj at 9 V full load", tj_fet_ss, 125.0, 1.0, "temperature", "C", "RthJA 50 C/W, 1 in2 2 oz"))
p("")

# ----------------------------------------------------------------- 7. report
p("7. Derating checks")
n_fail = n_warn = n_pass = 0
for st, part, param, applied, rating, limit, kind, unit, note in checks:
    if st.startswith("failed"):
        n_fail += 1
    elif st.startswith("warning"):
        n_warn += 1
    else:
        n_pass += 1
    if rating is None:
        p(f"{st}  derating  {part}: {param}: pending datasheet ({note})")
    else:
        p(f"{st}  derating  {part}: {param} [{kind}]: {applied:.4g} {unit} vs {rating:.4g} {unit}: {note}")
p("")
n_dev = sum(1 for c in checks if c[0].startswith("warning") and "DEV-" in c[8])
n_acc = sum(1 for c in checks if c[0].startswith("passed") and "DEV-" in c[8])
p(f"{'failed ' if n_fail else ('warning' if n_warn else 'passed ')}  stage2    {n_pass} passed ({n_acc} by accepted deviation), {n_fail} failed, {n_warn - n_dev} pending datasheet (CONFIRM), {n_dev} deviation awaiting approval")
print("\n".join(out))
sys.exit(1 if n_fail else 0)
