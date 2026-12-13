#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Cross the FET3588-C B2B pin table with the RK3588 pin mux.

Inputs (both are primary sources, kept in the repo):
  tools/data/fet3588_pins.csv   Forlinx OK3588-C User's Hardware Manual V1.6, section 2.5.2
  docs/evidence/sources/rk3588-{base,extra}-pinctrl.dtsi   mainline Linux, Rockchip copyright
Output: tools/data/som_gpio_mux.csv: every SoM-exposed GPIO with all its mux functions.
"""
import csv, re, sys, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
dtsi = "".join((ROOT / "docs/evidence/sources" / n).read_text()
               for n in ("rk3588-base-pinctrl.dtsi", "rk3588-extra-pinctrl.dtsi"))

mux = collections.defaultdict(list)   # 'GPIO3_B6' -> [(func, muxval, group)]
for g, body in re.findall(r"(\w+): [\w-]+ \{\s*rockchip,pins =(.*?);", dtsi, re.S):
    for func, bank, port, val in re.findall(r"/\* (\w+) \*/\s*<(\d) RK_P([A-D]\d) (\d+)", body):
        pin = f"GPIO{bank}_{port}"
        if (func, int(val)) not in [(f, v) for f, v, _ in mux[pin]]:
            mux[pin].append((func, int(val), g))

rows = list(csv.DictReader(open(ROOT / "tools/data/fet3588_pins.csv")))
out = []
for r in rows:
    m = re.match(r"P?IO(\d)_([A-D]\d)", r["gpio"].replace("GPIO", "PIO"))
    if not m:
        continue
    pin = f"GPIO{m.group(1)}_{m.group(2)}"
    funcs = sorted(mux.get(pin, []), key=lambda x: x[1])
    out.append({"conn": r["conn"], "pin": r["pin"], "ball": r["ball"], "gpio": pin,
                "vol": r["vol"], "forlinx_default": r["default_function"],
                "functions": " ".join(f"{f}({v})" for f, v, _ in funcs)})
with open(ROOT / "tools/data/som_gpio_mux.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print(f"passed  som_mux  {len(out)} SoM GPIO pins crossed with {len(mux)} mux entries")
missing = [o["gpio"] for o in out if not o["functions"]]
print(f"{'warning' if missing else 'passed '}  som_mux  GPIOs with no mux entry: {missing or 'none'}")
