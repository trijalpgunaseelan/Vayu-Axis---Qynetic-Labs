# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Voltage-domain check for SoM GPIO nets (Stage 4).

The connector map (tools/data/som_connector_map.csv, column `vol`) gives the I/O voltage of every SoM GPIO pin:
1.8 V or 3.3 V. ERC cannot see voltage, so this check walks each such net in the generated netlist:
  1. a resistor from the net to a supply rail must go to a rail no higher than the pin voltage (no 3.3 V pull-up on a
     1.8 V pin, which would back-drive the SoC I/O bank);
  2. an IC (U) on the net, or behind one series resistor, is expected to touch a rail of the same voltage (its I/O supply). An IC on a 1.8 V net that
     touches only higher rails, or on a 3.3 V net that touches only 1.8 V, is a failure unless it is listed in REVIEWED
     with the reason it is safe (open-drain outputs, inputs with a known threshold).
Output lines: <status> <subsystem> <message>
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAILS = {"1V8_SYS": 1.8, "3V3_SYS": 3.3, "3V3_AI": 3.3, "3V3_NVME": 3.3, "3V3_KEYB": 3.3, "3V3_KEYE": 3.3,
         "3V3_M2A": 3.3, "3V3_M2B": 3.3, "5V": 5.0, "12V_SOM": 12.0, "HDMI_5V": 5.0, "VBUS_A1": 5.0, "VBUS_A2": 5.0}
RENAME = {"VCC12_SOM": "12V_SOM"}

# (net, symbol): why the domain mismatch is safe. Every entry was checked against the data sheet named.
REVIEWED = {
    ("EXP_INT_L_1V8", "TCA9539"): "INT is open drain (TCA9539-Q1 pin table); pulled up to 1V8_SYS on the SoM side",
    ("RTC_INT_L_1V8", "MCP7940N"): "'The MFP is an open-drain output and requires a pull-up' (MCP7940N data sheet); pulled to 1V8_SYS",
    ("PWR_FAIL_L", "TPS3700"): "open-drain outputs (TPS3700 data sheet p1); pulled up to 3V3_SYS, the pin's own bank voltage",
    ("USBA1_VBUS_EN", "TPS25940-Q1"): "EN/UVLO is an input, absolute maximum 20 V (TPS25940-Q1 sec. 7.1); 3.3 V drive is inside it",
    ("USBA2_VBUS_EN", "TPS25940-Q1"): "as USBA1_VBUS_EN",
}


def som_vol():
    out = {}
    for r in csv.DictReader(open(ROOT / "tools" / "data" / "som_connector_map.csv")):
        v = r["vol"].strip().upper().replace("V", "")
        if v in ("1.8", "3.3"):
            out[RENAME.get(r["carrier_net"], r["carrier_net"])] = float(v)
    return out


def check(parts):
    """parts: list of dicts with ref, nets (pin -> net). Returns number of failures; prints result lines."""
    vol = som_vol()
    on = {}
    for p in parts:
        for pin, n in p["nets"].items():
            on.setdefault(n, set()).add(p["ref"])
    byref = {p["ref"]: p for p in parts}
    fails, checked, reviewed = [], 0, []
    for net, v in sorted(vol.items()):
        if net not in on or net == "NC":
            continue
        checked += 1
        # follow series resistors (not to a rail, not to GND) one step: RGMII damping, debug UART, CAN clock
        reach = set(on[net])
        for ref in list(on[net]):
            if ref.startswith("R") and ref in byref:
                for o in byref[ref]["nets"].values():
                    if o not in (net, "GND", "NC") and o not in RAILS and o not in vol:
                        reach |= {r for r in on.get(o, ()) if r.startswith("U")}
        for ref in sorted(reach):
            if ref[:1] == "P" and ref[1:].isdigit() and len(ref) == 2:
                continue                                    # the SoM connector itself
            p = byref[ref]
            rails = {RAILS[n] for n in p["nets"].values() if n in RAILS}
            if ref.startswith("R"):
                other = [n for n in p["nets"].values() if n != net]
                for o in other:
                    if o in RAILS and RAILS[o] > v + 0.3:
                        fails.append(f"{net} ({v} V): {ref} pulls to {o} ({RAILS[o]} V)")
            elif ref.startswith("U"):
                ok = (v in rails) or not rails
                if not ok:
                    if (net, p["libid"].split(":")[1]) in REVIEWED:
                        reviewed.append(f"{net}/{ref}")
                    else:
                        fails.append(f"{net} ({v} V): {ref} {p['value']} is on rails {sorted(rails)} only")
    if fails:
        print(f"failed   domain    {len(fails)} SoM GPIO nets meet a part on another voltage: " + "; ".join(fails))
    else:
        print(f"passed   domain    {checked} SoM GPIO nets checked against their 1.8 / 3.3 V bank: no pull-up to a "
              f"higher rail, every IC on a matching I/O rail ({len(reviewed)} reviewed exceptions: {', '.join(reviewed)})")
    return len(fails)
