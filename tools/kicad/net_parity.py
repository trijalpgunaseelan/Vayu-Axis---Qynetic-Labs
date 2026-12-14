#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Schematic parity: the netlist the generator intended against the netlist KiCad exports from the drawn sheet.

Usage: python3 tools/kicad/net_parity.py <intended.txt> <kicad.net>
intended.txt: lines 'NET: REF.PIN REF.PIN ...' (written by gen_power_sch.py / gen_power_tb.py).
Every net must have the same set of pins in both; KiCad's auto-named nets are matched by their pin sets.
Unconnected-pin nets that KiCad lists for no-connect pins, and PWR_FLAG symbols (#FLG), are ignored. Exit 0 only on a full match.
"""
import re
import sys
from pathlib import Path


def intended(path):
    out = {}
    for ln in Path(path).read_text().splitlines():
        if ":" in ln:
            n, pins = ln.split(":", 1)
            out[n.strip()] = frozenset(x for x in pins.split() if not x.startswith("#"))   # KiCad omits PWR_FLAG
    return out


def kicad(path):
    t = Path(path).read_text()
    out = {}
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)\)\s*(?=\(net \(code|\)\s*\)\s*$)', t, re.S):
        name, body = m.group(1), m.group(2)
        pins = frozenset(f"{r}.{p}" for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body))
        if name.startswith("unconnected-("):
            continue
        out[name.lstrip("/")] = pins
    return out


def main():
    a, b = intended(sys.argv[1]), kicad(sys.argv[2])
    b_by_pins = {v: k for k, v in b.items()}
    bad = []
    for n, pins in a.items():
        if b.get(n) == pins or pins in b_by_pins:
            continue
        bad.append(f"{n}: intended {sorted(pins)} kicad {sorted(b.get(n, []))}")
    a_sets = set(a.values())
    extra = [k for k, v in b.items() if v not in a_sets]
    if bad or extra:
        for x in bad:
            print(f"failed   parity    {x}")
        for k in extra:
            print(f"failed   parity    KiCad net not intended: {k} {sorted(b[k])}")
        print(f"failed   parity    {len(bad) + len(extra)} mismatches")
        sys.exit(1)
    print(f"passed   parity    {len(a)} nets, {sum(len(v) for v in a.values())} pin connections match KiCad's netlist exactly")


if __name__ == "__main__":
    main()
