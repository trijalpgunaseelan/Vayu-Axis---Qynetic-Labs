#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Axis Rev A0 power budget at -40, +25 and +85 degC, plus hold-up energy.

Every load carries a source tag:
  [FL]  Forlinx OK3588-C User's Hardware Manual V1.6, sec 2.3.2 and sec 5 (measured at room temperature)
  [HL]  Hailo-8 M.2 Key M ET datasheet Rev 2.5 (max 8.25 W), read via search: CONFIRM with the PDF
  [USB] USB 3.x default port current 900 mA
  [ALW] engineering allowance (no datasheet yet): replace in Stage 2/4 with the datasheet or a measurement
Efficiencies are [ALW] until Stage 2 picks the converters.
"""
TEMPS = (-40, 25, 85)

# name, rail, watts at 25 C, temperature multipliers {-40, 85}, source, shed on power fail?
LOADS = [
    ("SoM (RK3588J, 16 GB, eMMC)", "12V", 12.0, {-40: 1.00, 85: 1.25}, "[FL] 9.00 W peak measured; 12 W spec allowance; +25 % leakage at +85 C [ALW]", False),
    ("M.2 AI: Hailo-8", "3V3_M2", 8.25, {-40: 1.0, 85: 1.0}, "[HL] max at full utilisation", True),
    ("M.2 NVMe 2242 industrial SSD", "3V3_M2", 5.0, {-40: 1.0, 85: 1.0}, "[ALW] 1.5 A at 3.3 V: CONFIRM SSD datasheet", False),
    ("M.2 Key-B 4G/5G (average)", "3V3_M2", 5.0, {-40: 1.1, 85: 1.0}, "[ALW] peaks to ~8 W carried by local bulk caps: CONFIRM module", True),
    ("M.2 Key-E Wi-Fi (option)", "3V3_M2", 3.0, {-40: 1.0, 85: 1.0}, "[ALW]", True),
    ("USB-A x2 at 0.9 A", "5V", 9.0, {-40: 1.0, 85: 1.0}, "[USB]", True),
    ("HDMI +5 V", "5V", 0.28, {-40: 1.0, 85: 1.0}, "[ALW] 55 mA HDMI source supply", True),
    ("2x RTL8211FI PHY", "3V3_SYS", 1.0, {-40: 1.0, 85: 1.1}, "[ALW] CONFIRM RTL8211FI datasheet", False),
    ("PCIe clock generator", "3V3_SYS", 0.4, {-40: 1.0, 85: 1.0}, "[ALW]", False),
    ("4x SPI CAN FD controllers", "3V3_SYS", 0.4, {-40: 1.0, 85: 1.0}, "[ALW]", False),
    ("TPM, SE050, RTC, expanders, watchdog, UART expander", "3V3_SYS", 0.5, {-40: 1.0, 85: 1.0}, "[ALW]", False),
    ("Isolated I/O logic sides (CAN, RS485, DI, DO, AI)", "3V3_SYS", 0.6, {-40: 1.0, 85: 1.0}, "[ALW]", False),
    ("Isolated field supplies (2 CAN + 2 RS485 + RS232 + AI groups)", "5V", 4.5, {-40: 1.0, 85: 1.0}, "[ALW] 2.7 W out at ~60 % isolated DC/DC efficiency", False),
]
# rail -> (efficiency, upstream rail)
EFF = {"3V3_M2": (0.90, "12V"), "3V3_SYS": (0.88, "12V"), "5V": (0.92, "12V"), "12V": (None, "VIN")}
EFF_12V = {-40: 0.89, 25: 0.90, 85: 0.88}   # wide-input buck-boost, [ALW]
DESIGN_W = 40.0                               # spec Rev A0: design for 40 W
VIN_MIN, VIN_MAX = 9.0, 36.0

def budget(t, shed=False):
    rails = {r: 0.0 for r in EFF}
    for name, rail, w, k, src, sheddable in LOADS:
        if shed and sheddable:
            continue
        rails[rail] += w * (k.get(t, 1.0))
    loads_12v = rails["12V"]
    for r in ("3V3_M2", "3V3_SYS", "5V"):
        loads_12v += rails[r] / EFF[r][0]
    pin = loads_12v / EFF_12V[t]
    return rails, loads_12v, pin

print("Vayu Axis Rev A0 power budget (tools/power_budget.py)\n")
print(f"{'Load':58s} {'Rail':8s} {'W@25C':>6s}  Source")
for name, rail, w, k, src, s in LOADS:
    print(f"{name:58s} {rail:8s} {w:6.2f}  {src}{'  (shed on PWR_FAIL)' if s else ''}")
print()
print(f"{'Case':28s} {'3V3_M2':>7s} {'3V3_SYS':>8s} {'5V':>6s} {'12V out':>8s} {'P_in':>6s} {'I_in@9V':>8s} {'I_in@36V':>9s}")
worst = 0
for t in TEMPS:
    rails, p12, pin = budget(t)
    worst = max(worst, pin)
    print(f"{'all loads max, ' + str(t) + ' C':28s} {rails['3V3_M2']:7.1f} {rails['3V3_SYS']:8.1f} {rails['5V']:6.1f} {p12:8.1f} {pin:6.1f} {pin/VIN_MIN:8.2f} {pin/VIN_MAX:9.2f}")
for t in TEMPS:
    rails, p12, pin = budget(t, shed=True)
    print(f"{'after load shed, ' + str(t) + ' C':28s} {rails['3V3_M2']:7.1f} {rails['3V3_SYS']:8.1f} {rails['5V']:6.1f} {p12:8.1f} {pin:6.1f} {pin/VIN_MIN:8.2f} {pin/VIN_MAX:9.2f}")

# rail currents for converter sizing at worst temperature
rails, p12, pin = budget(85)
print("\nRail currents at +85 C, all loads: " + ", ".join(
    f"{r} {rails[r] / v:.2f} A" for r, v in (("3V3_M2", 3.3), ("3V3_SYS", 3.3), ("5V", 5.0))) + f", 12V {p12 / 12:.2f} A")

# hold-up: 100 ms after PWR_FAIL with the shed loads off
T_HOLD = 0.100
_, _, p_shed = budget(85, shed=True)
e_need = p_shed * T_HOLD
print(f"\nHold-up: {p_shed:.1f} W input after shedding x {T_HOLD*1000:.0f} ms = {e_need:.2f} J at the buck-boost input")
for v_store, v_uvlo, label in ((9.0, 6.0, "bulk caps at 9 V input (min)"), (24.0, 6.0, "bulk caps at 24 V input (nominal)"),
                               (33.0, 7.0, "dedicated bank charged to 33 V")):
    c = 2 * e_need / (v_store**2 - v_uvlo**2)
    c_cold = c / 0.7   # [ALW] electrolytic capacitance down ~30 % at -40 C: CONFIRM capacitor datasheet
    print(f"  {label:36s}: C >= {c*1e3:6.1f} mF at 25 C, {c_cold*1e3:6.1f} mF allowing for -40 C")

print()
status = "passed " if worst <= DESIGN_W else "warning"
print(f"{status}  budget    worst-case input {worst:.1f} W vs {DESIGN_W:.0f} W design point in spec Rev A0")
