#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""TB-3 routing checks for the Vayu Axis power test board, run after route_power_tb.py.

1. Pour coverage: every high-current pad in tb_layout.POUR_PADS sits inside the filled copper of a zone of its own
   net (F.Cu for SMD pads; any copper layer for through-hole pads). A miss means that current would run in a track.
2. Copper areas: filled zone area per net and layer, in cm2, for the power nets. Stage 2 (02-power-front-end.md
   sec. 6) assumes about 6 cm2 of 2 oz copper on each FET; the areas here are what the FET pads connect to.
3. Plane vias: count of vias per power net (current into the inner planes).
4. Track widths: narrowest track per net class.
Run inside the kicad/kicad:9.0.9 container. Exit 1 if a coverage check fails.
"""
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tb_layout  # noqa: E402

PCB = Path(__file__).resolve().parents[2] / "hardware/kicad/vayu-axis-power-tb/vayu-axis-power-tb.kicad_pcb"
MM = 1_000_000


def main():
    b = pcbnew.LoadBoard(str(PCB))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    zones = defaultdict(list)
    for z in b.Zones():
        for lay in z.GetLayerSet().CuStack():
            zones[z.GetNetname()].append((lay, z.GetFilledPolysList(lay)))
    fails = 0
    for net, pads in tb_layout.POUR_PADS.items():
        for ref_pad in pads:
            ref, num = ref_pad.split(".")
            p = next((q for q in fps[ref].Pads() if q.GetNumber() == num), None)
            if p is None:
                print(f"failed   tbroute   coverage {ref_pad}: no such pad")
                fails += 1
                continue
            if p.GetNetname() != net:
                print(f"failed   tbroute   coverage {ref_pad}: pad net {p.GetNetname()}, expected {net}")
                fails += 1
                continue
            c = p.GetPosition()
            tht = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            ok = any(poly.Contains(c) for lay, poly in zones[net] if tht or lay == pcbnew.F_Cu)
            if not ok:
                print(f"failed   tbroute   coverage {ref_pad} ({net}) is not inside a filled pour of its net")
                fails += 1
    n = sum(len(v) for v in tb_layout.POUR_PADS.values())
    print(f"{'passed' if not fails else 'failed':<8} tbroute   pour coverage {n - fails} of {n} high-current pads")

    # pour integrity: every F.Cu power pour must fill as one piece. A signal track routed across a pour cuts it,
    # and the current then has to find another way (TB-3 found three such cuts before the router saw pours as copper)
    split = 0
    for z in b.Zones():
        if z.GetNetname() == "GND" or not z.IsOnLayer(pcbnew.F_Cu):
            continue
        n = z.GetFilledPolysList(pcbnew.F_Cu).OutlineCount()
        if n != 1:
            bb = z.GetBoundingBox()
            print(f"failed   tbroute   pour {z.GetNetname()} at ({bb.GetLeft() / MM - 100:.1f}, {bb.GetTop() / MM - 100:.1f}) "
                  f"fills as {n} pieces")
            split += 1
    npour = sum(1 for z in b.Zones() if z.GetNetname() != "GND" and z.IsOnLayer(pcbnew.F_Cu))
    print(f"{'passed' if not split else 'failed':<8} tbroute   pour integrity: {npour - split} of {npour} F.Cu power pours fill as one piece")
    fails += split

    area = defaultdict(float)
    for z in b.Zones():
        for lay in z.GetLayerSet().CuStack():
            area[(z.GetNetname(), b.GetLayerName(lay))] += z.GetFilledPolysList(lay).Area() / (MM * MM) / 100.0
    print("info     tbroute   filled copper area, cm2 (net, layer)")
    for (net, lay), a in sorted(area.items()):
        print(f"           {net:12} {lay:7} {a:7.2f}")

    vias, widths = defaultdict(int), defaultdict(lambda: 99.0)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            vias[t.GetNetname()] += 1
        else:
            nc = t.GetNetClassName()
            widths[nc] = min(widths[nc], t.GetWidth() / MM)
    print("info     tbroute   vias per net: " + ", ".join(f"{k} {v}" for k, v in sorted(vias.items(), key=lambda kv: -kv[1])[:12]))
    print("info     tbroute   narrowest track per net class, mm: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(widths.items())))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
