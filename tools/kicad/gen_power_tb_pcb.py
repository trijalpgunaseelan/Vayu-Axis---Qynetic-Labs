#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Generate the Vayu Axis power test board PCB (KiCad 9), TB-2: stack-up, outline, rules and placement. No routing.

Input: docs/evidence/power-tb/tb-kicad-netlist.net (KiCad's own export of the TB-1 schematic), so every footprint,
pad net and symbol link on the board comes from the drawn sheet.
Placement: power parts at fixed positions (PLACE, in mm from the board's top-left corner); every other part is put
by a greedy search at the free spot nearest the pads it connects to (or the part named in NEAR), with SPACE mm
between courtyards. Output: hardware/kicad/vayu-axis-power-tb/vayu-axis-power-tb.kicad_pcb.
Run inside the kicad/kicad:9.0.9 container (needs the pcbnew Python module). Spec: docs/02b-power-test-board.md sec. 8.
"""
import math
import re
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tb_layout  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PRJ = ROOT / "hardware" / "kicad" / "vayu-axis-power-tb"
NET = ROOT / "docs" / "evidence" / "power-tb" / "tb-kicad-netlist.net"
LIBS = {"VayuAxis": ROOT / "hardware/kicad/lib/vayu-axis.pretty", "VayuAxisTB": PRJ / "vayu-axis-tb.pretty"}
MM = 1_000_000
OX, OY = 100.0, 100.0          # board top-left on the KiCad page
W, H = 165.0, 112.0            # board size, mm
SPACE = 1.2                    # mm between courtyards for greedy-placed parts
RING = 2.0                     # mm kept free round the fine-pitch ICs, for pin escape routing (TB-3)
RING_ICS = ("U1", "U2", "U3", "U5", "U6", "U7")
EDGE = 1.0                     # mm from the board edge to any courtyard

# ------------------------------------------------------------ stack-up (O31 decision 14 December 2026: 2 oz outer)
# 4 layers, 1.6 mm. Outer 2 oz (70 um finished), inner 1 oz (35 um). Dielectrics are JLC-class FR4 values
# [CONFIRM against the JLC stack-up offered at order for 2 oz outer copper].
STACK = [("F.Cu", 0.070), ("prepreg", 0.2104), ("In1.Cu", 0.035), ("core", 0.965), ("In2.Cu", 0.035),
         ("prepreg", 0.2104), ("B.Cu", 0.070)]

# ------------------------------------------------------------ fixed placement: ref -> (x, y, rotation deg)
# SON-8 FETs: source/gate pins on one long side, drain pad on the other. Each FET is turned so its drain faces the
# capacitor or fuse it connects to and each half-bridge shares its switch node on one side: the hot loops (LM5177
# sec. 10.1.1) close across the FET pair. U3 at 90 degrees puts its driver pins (25-38) towards the FETs.
PLACE = {
    # input A (top) and input B (below), power flows left to right
    "J1": (8, 14, 0), "J2": (8, 27, 0), "F1": (22, 12, 0), "D1": (22, 20, 0), "Q1": (36, 12, 180), "Q2": (50, 12, 0),
    "U1": (43, 22, 0),
    "J3": (8, 49, 0), "J4": (8, 62, 0), "F2": (22, 47, 0), "D2": (22, 55, 0), "Q3": (36, 47, 180), "Q4": (50, 47, 0),
    "U2": (43, 57, 0),
    # VIN_OR bulk: hybrids, then the ceramics upright between the buck FETs: VIN_OR pad up (to the Q10 drain
    # pour), GND pad down (to the Q11 source pour). Output ceramics the same beside the boost FETs.
    "C30": (69, 10, 90), "C31": (69, 25, 90), "C32": (69, 40, 90),
    "C33": (77.6, 13.5, 270), "C34": (81.0, 13.5, 270), "C35": (84.4, 13.5, 270), "C36": (87.8, 13.5, 270),
    # LM5177 buck-boost: VIN_OR -> Q10/Q11 -> R50 -> L1 -> Q12/Q13 -> 12V_SOM; U3 under the stage, gate loops about 15 mm
    "Q10": (94, 9, 180), "Q11": (94, 18.5, 0), "R50": (102.5, 13.5, 90), "L1": (113, 13.5, 0), "Q12": (124, 9, 0),
    "Q13": (124, 18.5, 180), "U3": (109, 29, 90),   # 5 mm below the SW1/SW2 pours so the top pin row can fan out (TB-3)
    "C50": (129.4, 13.75, 270), "C51": (132.8, 13.75, 270), "C52": (136.2, 13.75, 270), "C53": (139.6, 13.75, 270),
    "C54": (149, 8, 0), "C55": (149, 22, 0),
    "J5": (157, 42, 0), "J6": (157, 55, 0),
    # hold-up bank, 5 x 16 mm along the bottom edge
    "C80": (46, 101, 0), "C81": (64, 101, 0), "C82": (82, 101, 0), "C83": (100, 101, 0), "C84": (118, 101, 0),
    # SEPIC charger
    "L2": (146, 82, 0), "Q20": (133, 74, 0), "D7": (134, 89, 90), "R75": (133, 66, 0), "U6": (122, 78, 0), "C76": (146, 72, 0),
    # dump switch and power-fail monitor
    "U5": (85, 72, 0), "Q30": (97, 74, 0), "Q31": (97, 84, 0), "U4": (62, 72, 0), "D5": (60, 22, 90), "D6": (60, 57, 90),
    # 3V3_SYS buck
    "U7": (20, 88, 0), "L3": (29, 88, 0),
    # mounting
    "H1": (4.5, 4.5, 0), "H2": (W - 4.5, 4.5, 0), "H3": (4.5, H - 4.5, 0), "H4": (W - 4.5, H - 4.5, 0),
}
# parts on B.Cu: (x, y) of the centre, mounted upright with pad 1 at the bottom (larger y).
# C41 is the LM5177 VCC capacitor. The datasheet asks for the shortest VCC loop (sec. 10.1.2, p. 49) and the top
# side round pins 30/31 is taken by C46, C47 and the gate-drive vias, so C41 sits on B.Cu right over the pin 31
# via (TB-3, 14 December 2026): pin 31, 2.2 mm of track, the via, C41, then GND.
BACK = {"C41": (108.3, 21.3)}
# greedy-placed parts whose nets are all large: place next to this part instead
NEAR = {"C61": "U4", "C70": "U6", "C100": "U7", "C101": "U7", "C103": "L3", "R80": "C84", "C92": "Q30", "R62": "U4",
        "R63": "U4", "R74": "U6", "C40": "U3", "TP7": "R100", "TP8": "R100", "TP14": "R101", "TP15": "R101",
        "TP1": "F1", "TP2": "F2", "TP9": "R50", "TP10": "L1", "TP24": "J2", "TP25": "U3", "TP26": "U6", "TP27": "J6", "TP3": "C33", "TP22": "L3", "C1": "F1", "C2": "F2"}
BIG = 10                       # nets with more pads than this are ignored when finding a part's target


def stackup_sexpr():
    L = ['    (stackup', '      (layer "F.SilkS" (type "Top Silk Screen"))', '      (layer "F.Paste" (type "Top Solder Paste"))',
         '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))']
    d = 0
    for name, th in STACK:
        if name.endswith(".Cu"):
            L.append(f'      (layer "{name}" (type "copper") (thickness {th}))')
        else:
            d += 1
            L.append(f'      (layer "dielectric {d}" (type "{name}") (thickness {th}) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))')
    L += ['      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))', '      (layer "B.Paste" (type "Bottom Solder Paste"))',
          '      (layer "B.SilkS" (type "Bottom Silk Screen"))', '      (copper_finish "ENIG")', '      (dielectric_constraints no)', '    )']
    return "\n".join(L) + "\n"


def read_netlist():
    t = NET.read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)(.*?)\(tstamps "([^"]+)"\)\)', t, re.S):
        comps[m.group(1)] = dict(value=m.group(2), fp=m.group(3), uuid=m.group(5))
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\(net \(code|\Z)', t, re.S):
        name = m.group(1)                       # keep KiCad's "/" on local nets: parity compares names
        for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            nets.setdefault(r, {})[p] = name
    root = re.search(r'\(sheetpath \(names "/"\) \(tstamps "(/[^"]*)"\)', t).group(1)
    return comps, nets, root


def load_fp(fp):
    lib, name = fp.split(":")
    path = LIBS.get(lib, Path(f"/usr/share/kicad/footprints/{lib}.pretty"))
    f = pcbnew.FootprintLoad(str(path), name)
    assert f, fp
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def crt(f):
    """Courtyard bbox (front or back) in mm: x0, y0, x1, y1."""
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = f.GetCourtyard(lay)
        if c.OutlineCount():
            b = c.BBox()
            return b.GetLeft() / MM, b.GetTop() / MM, b.GetRight() / MM, b.GetBottom() / MM
    b = f.GetBoundingBox(False)
    return b.GetLeft() / MM, b.GetTop() / MM, b.GetRight() / MM, b.GetBottom() / MM


def put(f, x, y, rot):
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(int((OX + x) * MM), int((OY + y) * MM)))


def overlaps(r, rects, space):
    return any(r[0] < q[2] + space and q[0] < r[2] + space and r[1] < q[3] + space and q[1] < r[3] + space for q in rects)


def inside(r):
    return r[0] >= OX + EDGE and r[1] >= OY + EDGE and r[2] <= OX + W - EDGE and r[3] <= OY + H - EDGE


def place_refs(b, fps):
    """Put each reference label on silk next to its part, clear of every pad, every other courtyard and every
    label already placed and every other part's silk outline; if no spot is clear, move the label to F.Fab (assembly drawing). Returns refs moved to Fab."""
    def bb(item, grow=0.0):
        r = item.GetBoundingBox()
        return (r.GetLeft() / MM - grow, r.GetTop() / MM - grow, r.GetRight() / MM + grow, r.GetBottom() / MM + grow)
    pads = [bb(p, 0.15) for f in fps.values() for p in f.Pads()]
    courts = {ref: crt(f) for ref, f in fps.items()}
    silk = {ref: [bb(g, 0.1) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS] for ref, f in fps.items()}
    labels, fab = [], []
    for ref, f in sorted(fps.items(), key=lambda kv: -((courts[kv[0]][2] - courts[kv[0]][0]) * (courts[kv[0]][3] - courts[kv[0]][1]))):
        fld = f.Reference()
        small = (courts[ref][2] - courts[ref][0]) < 5
        sz = 0.8 if small else 1.0
        fld.SetTextSize(pcbnew.VECTOR2I(int(sz * MM), int(sz * MM)))
        fld.SetTextThickness(int(0.15 * MM))
        fld.SetTextAngleDegrees(0)
        fld.SetLayer(pcbnew.F_SilkS)
        x0, y0, x1, y1 = courts[ref]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        fld.SetPosition(pcbnew.VECTOR2I(int(cx * MM), int(cy * MM)))
        lb = bb(fld)
        w, h = lb[2] - lb[0], lb[3] - lb[1]
        cands = []
        for d in (0.05, 1.0, 2.0):            # mm beyond the courtyard
            cands += [(cx, y0 - h / 2 - d), (cx, y1 + h / 2 + d), (x0 - w / 2 - d, cy), (x1 + w / 2 + d, cy),
                      (x0 - w / 2 - d, y0 - h / 2 - d), (x1 + w / 2 + d, y0 - h / 2 - d),
                      (x0 - w / 2 - d, y1 + h / 2 + d), (x1 + w / 2 + d, y1 + h / 2 + d)]
        others = [g for k, gs in silk.items() if k != ref for g in gs]
        done = False
        for x, y in cands:
            fld.SetPosition(pcbnew.VECTOR2I(int(x * MM), int(y * MM)))
            r = bb(fld, 0.1)
            if inside(r) and not overlaps(r, pads, 0) and not overlaps(r, others, 0) and not overlaps(r, labels, 0):
                labels.append(r)
                done = True
                break
        if not done:
            fld.SetLayer(pcbnew.F_Fab)
            fld.SetPosition(pcbnew.VECTOR2I(int(cx * MM), int(cy * MM)))
            fab.append(ref)
    return fab


def main():
    comps, pinnets, root = read_netlist()
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(int(1.6 * MM))
    # minimum rules (also in vayu-axis-power-tb.kicad_dru, with sources)
    ds.m_MinClearance = int(0.2 * MM)
    ds.m_TrackMinWidth = int(0.2 * MM)
    ds.m_ViasMinSize = int(0.6 * MM)
    ds.m_MinThroughDrill = int(0.3 * MM)
    ds.m_HoleToHoleMin = int(0.5 * MM)
    ds.m_CopperEdgeClearance = int(0.5 * MM)

    # outline
    pts = [(0, 0), (W, 0), (W, H), (0, H)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(int(0.1 * MM))
        s.SetStart(pcbnew.VECTOR2I(int((OX + x0) * MM), int((OY + y0) * MM)))
        s.SetEnd(pcbnew.VECTOR2I(int((OX + x1) * MM), int((OY + y1) * MM)))
        b.Add(s)

    netinfo = {}

    def net(n):
        if n not in netinfo:
            ni = pcbnew.NETINFO_ITEM(b, n)
            b.Add(ni)
            netinfo[n] = ni
        return netinfo[n]

    fps = {}
    for ref, c in comps.items():
        f = load_fp(c["fp"])
        f.SetReference(ref)
        f.SetValue(c["value"])
        f.SetPath(pcbnew.KIID_PATH(root + c["uuid"]))
        for p in f.Pads():
            n = pinnets.get(ref, {}).get(p.GetNumber())
            if n:
                p.SetNet(net(n))
        b.Add(f)
        fps[ref] = f

    rects, placed = [], set()
    # greedy-placed parts stay out of the F.Cu power pours (tb_layout.PRE_ROUTE)
    keep = [(OX + a, OY + c, OX + d, OY + e) for a, c, d, e in tb_layout.keepouts()]
    for ref, (x, y, rot) in PLACE.items():
        f = fps[ref]
        put(f, x, y, rot)
        r = crt(f)
        if not inside(r):
            print(f"failed   tbpcb     {ref} courtyard outside the board edge allowance")
        if overlaps(r, rects, 0.0):
            print(f"failed   tbpcb     {ref} fixed position overlaps another courtyard")
        rects.append(r)
        placed.add(ref)

    for ref, (x, y) in BACK.items():
        f = fps[ref]
        put(f, x, y, 90)
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if f.FindPadByNumber("1").GetPosition().y < f.FindPadByNumber("2").GetPosition().y:
            f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)
        assert f.GetLayer() == pcbnew.B_Cu and f.FindPadByNumber("1").GetPosition().y > f.GetPosition().y
        placed.add(ref)
    print(f"info     tbpcb     on B.Cu: {', '.join(BACK)}")

    netsize = {}
    for ref, pn in pinnets.items():
        for n in pn.values():
            netsize[n] = netsize.get(n, 0) + 1

    def target(ref):
        if ref in NEAR:
            p = fps[NEAR[ref]].GetPosition()
            return p.x / MM - OX, p.y / MM - OY
        xs = []
        for n in set(pinnets.get(ref, {}).values()):
            if n == "GND" or netsize[n] > BIG:
                continue
            for r2 in placed:
                if r2 in BACK:                      # B.Cu parts do not pull the top-side placement
                    continue
                for p in fps[r2].Pads():
                    if p.GetNetname() == n:
                        xs.append((p.GetPosition().x / MM - OX, p.GetPosition().y / MM - OY))
        if not xs:
            return None
        return sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)

    icr = [crt(fps[u]) for u in RING_ICS if u in fps and u in placed]
    order = [r for r in comps if r not in placed]
    # parts with placed neighbours first, test pads last
    pending = sorted(order, key=lambda r: (r.startswith("TP"), r))
    tries = 0
    while pending:
        tries += 1
        progress = False
        for ref in list(pending):
            tg = target(ref)
            if tg is None:
                continue
            f = fps[ref]
            best = None
            for k in range(0, 3000):             # spiral of candidate positions, 0.5 mm step, out to 27 mm
                rad = 0.5 * math.sqrt(k)
                ang = k * 2.39996
                x, y = tg[0] + rad * math.cos(ang), tg[1] + rad * math.sin(ang)
                for rot in (0, 90):
                    put(f, x, y, rot)
                    r = crt(f)
                    if inside(r) and not overlaps(r, rects, SPACE) and not overlaps(r, keep, 0.3) \
                            and not overlaps(r, icr, RING):
                        best = (x, y, rot, r)
                        break
                if best:
                    break
            if not best:
                continue
            put(f, best[0], best[1], best[2])
            rects.append(best[3])
            placed.add(ref)
            pending.remove(ref)
            progress = True
        if not progress:
            break
    if pending:
        print(f"failed   tbpcb     no free spot found for: {' '.join(pending)}")

    fab = place_refs(b, {r: f for r, f in fps.items() if r not in BACK})   # B.Cu parts keep their own B.Silk labels
    if fab:
        print(f"warning  tbpcb     {len(fab)} reference labels had no clear silk spot and are on F.Fab only: {' '.join(sorted(fab))}")

    out = PRJ / "vayu-axis-power-tb.kicad_pcb"
    pcbnew.SaveBoard(str(out), b)
    # the stack-up is not exposed to Python in KiCad 9.0.9: write the (stackup) block into the saved file
    txt = out.read_text()
    assert "(stackup" not in txt
    out.write_text(txt.replace("(setup", "(setup\n" + stackup_sexpr(), 1))
    print(f"passed   tbpcb     {len(placed)} of {len(comps)} footprints placed on {W:.0f} x {H:.0f} mm, 4 layers, written to "
          f"{out.relative_to(ROOT)}")
    sys.exit(1 if pending else 0)


if __name__ == "__main__":
    main()
