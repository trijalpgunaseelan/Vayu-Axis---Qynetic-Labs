#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Route the Vayu Axis power test board (TB-3).

Steps, each run by `route_power_tb.py all` on the host (needs Docker with kicad/kicad:9.0.9 and Java 17 or later):
  prep    (in the container) placement (gen_power_tb_pcb.py), net classes into the .kicad_pro, F.Cu power pours and the In1/In2 planes from
          tb_layout.PRE_ROUTE, same-net vias from each F.Cu pour to its plane, zone fill, Specctra DSN export
          (In1 and In2 marked as planes so the router keeps off them)
  route   (on the host) Freerouting 1.9.0 under xvfb-run, DSN in, SES out
  finish  (in the container) SES import, F.Cu and B.Cu GND pours, GND stitching vias, zone fill, save
The Freerouting 1.9.0 jar is not in the repository: pass its path with FREEROUTING_JAR (needs xvfb-run).
Spec: docs/02b-power-test-board.md sec. 10.
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRJ = ROOT / "hardware" / "kicad" / "vayu-axis-power-tb"
PCB = PRJ / "vayu-axis-power-tb.kicad_pcb"
PRO = PRJ / "vayu-axis-power-tb.kicad_pro"
WORK = Path(os.environ.get("TB_ROUTE_WORK", ROOT / "build" / "power-tb-route"))
OX = OY = 100.0
MM = 1_000_000
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tb_layout  # noqa: E402

# Nets that can sit above 30 V (inputs 9-36 V, TVS clamp, 46 V bank, SEPIC switch node, gate drives above those).
HV = ["/VIN_A_T", "/VIN_B_T", "/VIN_A_F", "/VIN_B_F", "/MID_A", "/MID_B", "VIN_OR", "/VIN_F", "/VIN_SNS", "/SW1", "/LX1",
      "/HB1", "/HO1", "/CSA", "/CSB", "/CSA_F", "/CSB_F", "/HG_A", "/HG_B", "/DG_A", "/DG_B", "/CAP_A", "/CAP_B",
      "/VS_A", "/VS_B", "/BANK", "/SRC_DMP", "/G_DMP", "/G_DV", "/PU_DMP", "/BST_DMP", "/SW_CH", "/X_CH", "FB_TOP_CH"]
GATE = ["/LO1", "/HO2", "/LO2"]
POWER = ["3V3_SYS", "/SW_3V3", "12V_SOM", "GND"]

# name, track width, clearance (mm). The router uses these; the DRC limits are in the .kicad_dru.
CLASSES = [("Default", 0.25, 0.22), ("HV", 0.25, 0.22), ("GATE", 0.30, 0.22), ("POWER", 0.30, 0.22)]
# HV is 0.25 mm: its spacing is the clearance (D19), and its traces meet 0.5 mm pitch pins (U3 SW1/SW2/HB1/HB2)
# POWER is 0.30 mm, not wider: its traces meet 0.5 mm pitch pins (U7 VOS, U3 12V_SOM sense) and on this board carry
# sense and pull-up current only; the high-current paths are the pours. A 0.25 mm trace leaving a 0.3 mm pin at
# 0.5 mm pitch clears the next pin by 0.225 mm, so the router clearance is 0.22 mm (DRC rule 0.21 mm).
# HV spacing: under solder mask IPC-2221B B4 asks 0.13 mm at 31-100 V (D19), so HV keeps the 0.22 mm router clearance


def say(status, msg):
    print(f"{status:<8} tbroute   {msg}", flush=True)


def write_classes():
    d = json.loads(PRO.read_text())
    ns = d["net_settings"]
    base = ns["classes"][0]
    out = []
    for i, (name, w, c) in enumerate(CLASSES):
        k = dict(base)
        k.update(name=name, track_width=w, clearance=c, via_diameter=0.6, via_drill=0.3,
                 priority=2147483647 if name == "Default" else i)
        out.append(k)
    ns["classes"] = out
    ns["netclass_patterns"] = [{"netclass": cls, "pattern": "^" + re.escape(n) + "$"}
                               for cls, nets in (("HV", HV), ("GATE", GATE), ("POWER", POWER)) for n in nets]
    ns["netclass_assignments"] = None
    PRO.write_text(json.dumps(d, indent=2) + "\n")


def vec(x, y):
    import pcbnew
    # snapped to 1 um, the Specctra resolution, so items come back from the router at the same coordinates
    return pcbnew.VECTOR2I(int(round((OX + x) * 1000)) * 1000, int(round((OY + y) * 1000)) * 1000)


def add_zone(b, net, layer, prio, poly, thermal=False):
    import pcbnew
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(layer))
    z.SetNet(b.FindNet(net))
    z.SetAssignedPriority(prio)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in poly:
        ol.Append(vec(x, y))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(int(0.5 * MM))
    z.SetThermalReliefSpokeWidth(int(0.6 * MM))
    z.SetMinThickness(int(0.25 * MM))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(f"{net}@{layer}")
    b.Add(z)
    return z


def obstacles(b, net):
    """(x, y, radius) in local mm of every pad, track end and via not on `net`, plus all pads of `net` (no via in pad)."""
    import pcbnew
    obs = []
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            cx, cy = bb.GetCenter().x / MM - OX, bb.GetCenter().y / MM - OY
            obs.append(("rect", bb.GetLeft() / MM - OX, bb.GetTop() / MM - OY, bb.GetRight() / MM - OX,
                        bb.GetBottom() / MM - OY, 0.0 if p.GetNetname() == net else 0.0, cx, cy))
    segs = []
    for t in b.GetTracks():
        if t.GetNetname() == net:
            continue
        if t.GetClass() == "PCB_VIA":
            w = t.GetWidth(pcbnew.F_Cu) / MM / 2
            p = t.GetPosition()
            segs.append((p.x / MM - OX, p.y / MM - OY, p.x / MM - OX, p.y / MM - OY, w))
        else:
            w = t.GetWidth() / MM / 2
            s, e = t.GetStart(), t.GetEnd()
            segs.append((s.x / MM - OX, s.y / MM - OY, e.x / MM - OX, e.y / MM - OY, w))
    return obs, segs


def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def segseg_dist(a, b, c, d):
    """Distance between segments ab and cd (0 if they cross)."""
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4:
        return 0.0
    return min(seg_dist(*a, *c, *d), seg_dist(*b, *c, *d), seg_dist(*c, *a, *b), seg_dist(*d, *a, *b))


def in_poly(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def poly_inset_ok(x, y, poly, d):
    if not in_poly(x, y, poly):
        return False
    n = len(poly)
    return all(seg_dist(x, y, *poly[i], *poly[(i + 1) % n]) >= d for i in range(n))


def add_vias(b, net, poly, pitch, keep, avoid_polys=(), plane=None):
    """Same-net through vias inside `poly` (local mm), at least `pitch` apart, clear of pads, other-net copper and
    `avoid_polys`, and inside `plane` (the inner plane of the same net) when given. Candidates are searched on a
    0.5 mm grid so that small pours boxed in by pads still get vias."""
    import pcbnew
    rad, clr = 0.3, 0.35
    obs, segs = obstacles(b, net)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    n = 0
    y = min(ys) + 0.9
    while y <= max(ys) - 0.9:
        x = min(xs) + 0.9
        while x <= max(xs) - 0.9:
            ok = poly_inset_ok(x, y, poly, 0.9) and not any(in_poly(x, y, ap) for ap in avoid_polys)
            if ok and plane is not None:
                ok = poly_inset_ok(x, y, plane, 0.5)
            if ok:
                for _, x0, y0, x1, y1, _, _, _ in obs:
                    if x0 - rad - clr < x < x1 + rad + clr and y0 - rad - clr < y < y1 + rad + clr:
                        ok = False
                        break
            if ok:
                ok = all(seg_dist(x, y, *s[:4]) > s[4] + rad + 0.6 for s in segs)
            if ok:
                ok = all(math.hypot(x - kx, y - ky) >= pitch * 0.9 for kx, ky in keep)
            if ok:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(vec(x, y))
                v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
                v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
                v.SetDrill(int(0.3 * MM))
                v.SetNet(b.FindNet(net))
                b.Add(v)
                keep.append((x, y))
                segs.append((x, y, x, y, rad))
                n += 1
            x += 0.5
        y += 0.5
    return n


# FET gate pads boxed in by the power pours: each gets a fixed via beside it so the drive can run on B.Cu
GATE_PADS = [("Q1", "4"), ("Q2", "4"), ("Q3", "4"), ("Q4", "4"), ("Q10", "4"), ("Q11", "4"), ("Q12", "4"),
             ("Q13", "4"), ("Q20", "4"), ("Q30", "4"), ("Q31", "4")]


# Fine-pitch IC pins with no F.Cu escape (TB-3 routing runs, 14 December 2026): each gets a fixed via so the
# router can take it on B.Cu. U3: CSA_F/CSB_F (37, 38) cross HB1/SW1 (35, 36) on the way to C48; HO2 (27);
# 12V_SOM (1, 20), VIN_F (3), SLOPE_BB (14). U1/U2: VS pin 3 sits on the far side of the WSON from VS pin 10.
# U5 pins 12-15 face their own pour; U7 3V3_SYS (14) is boxed in by its pour. R50 Kelvin pads sit
# between the LX1 and SW1 pours. U1/U2 pins 7-12 and U3 pins 29-34 use the fixed patterns below instead.
PIN_FANOUT = ([("U3", n) for n in ("1", "3", "14", "20", "37")]
              + [(u, "3") for u in ("U1", "U2")]
              + [("U5", n) for n in ("12", "13", "14", "15")] + [("U7", "14"), ("R50", "2"), ("R50", "3")])


# LM74800 (U1, U2) pins 7-12 face the same way at 0.5 mm pitch, and a greedy fan-out boxes in two of them
# (TB-3 runs: HG pin 8 and CAP pin 11 left unrouted). They get a fixed staggered pattern instead: each pin runs
# out along its pad axis, then turns away from the row centre to a via, three above the row and three below.
# Offsets from the part centre, mm: (pin, stub end x, via y). Pad centres are at x +1.39, pins 12 to 7 at
# y -1.25 to +1.25. Vias are 0.98 mm apart or more; parallel stubs keep the 0.25 mm pin gap.
WSON_PATTERN = [("12", 2.0, -2.1), ("11", 2.9, -1.7), ("10", 3.8, -1.3),
                ("9", 3.8, 1.3), ("8", 2.9, 1.7), ("7", 2.0, 2.1)]


U3_PATTERN = [("34", [(0, 0), (0, -2.4), (0.25, -2.65), (0.25, -2.9)]),
              ("32", [(0, 0), (0, -1.6), (0.1, -1.7)]),
              ("31", [(0, 0), (0, -0.9), (0.3, -1.2), (0.3, -2.9)]),
              ("29", [(0, 0), (0, -1.7)]),
              ("27", [(0, 0), (0, -2.1), (-0.25, -2.35), (-0.25, -2.9)])]
U3_PATTERN_VIA = {n: way[-1] for n, way in U3_PATTERN}
# Short links fixed before routing: U7 SS (pin 9) straight to its capacitor C102 through the GND pour.
FIXED_LINKS = [("U7", "9", "C102", "1")]


def fanout_pattern(b):
    import pcbnew
    n = 0
    for ref in ("U1", "U2"):
        f = b.FindFootprintByReference(ref)
        assert f.GetOrientationDegrees() == 0, f"{ref}: WSON_PATTERN assumes rotation 0"
        cx, cy = f.GetPosition().x / MM - OX, f.GetPosition().y / MM - OY
        for num, ex, vy in WSON_PATTERN:
            p = f.FindPadByNumber(num)
            px, py = p.GetPosition().x / MM - OX, p.GetPosition().y / MM - OY
            assert abs(px - cx - 1.39) < 0.02, f"{ref}.{num} is not where WSON_PATTERN expects it"
            net = b.FindNet(p.GetNetname())
            path = [(px, py), (cx + ex, py), (cx + ex, cy + vy)]
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(vec(ax, ay))
                t.SetEnd(vec(bx, by))
                t.SetWidth(int(0.25 * MM))
                t.SetLayer(pcbnew.F_Cu)
                t.SetNet(net)
                b.Add(t)
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(vec(cx + ex, cy + vy))
            v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
            v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
            v.SetDrill(int(0.3 * MM))
            v.SetNet(net)
            b.Add(v)
            n += 1
    # U3 (LM5177) top row: HO2 27, LO2 29, VCC_BB 31, LO1 32 and HO1 34 between HB1 35 and HB2 26, which run
    # straight up to C46 and C47. Two tiers: LO1 and LO2 end low (y -1.7), the other three pass between them and
    # end high (y -2.9), every via at least 0.645 mm from a passing track centre.
    # A greedy stub from 32 ran left over pins 33-38, and the pin 27 via blocked HB2 (TB-3 runs). Waypoints are
    # offsets from the pad centre, mm, in board axes; the last one is the via.
    f = b.FindFootprintByReference("U3")
    assert f.GetOrientationDegrees() == 90, "U3: U3_PATTERN assumes rotation 90"
    for num, way in U3_PATTERN:
        p = f.FindPadByNumber(num)
        px, py = p.GetPosition().x / MM - OX, p.GetPosition().y / MM - OY
        net = b.FindNet(p.GetNetname())
        path = [(px + dx, py + dy) for dx, dy in way]
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(vec(ax, ay))
            t.SetEnd(vec(bx, by))
            t.SetWidth(int(0.25 * MM))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(net)
            b.Add(t)
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(vec(*path[-1]))
        v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
        v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
        v.SetDrill(int(0.3 * MM))
        v.SetNet(net)
        b.Add(v)
        n += 1
    say("info", f"fixed pin patterns (LM74800 U1/U2, LM5177 U3 top row): {n} pins taken to vias")
    # C41 (LM5177 VCC capacitor, on B.Cu over the pin 31 via): via to pad 1 on B.Cu, and a GND via beside pad 2
    c41 = b.FindFootprintByReference("C41")
    p1, p2 = c41.FindPadByNumber("1"), c41.FindPadByNumber("2")
    vx, vy = U3_PATTERN_VIA["31"]
    u3p = b.FindFootprintByReference("U3").FindPadByNumber("31")
    vx, vy = u3p.GetPosition().x / MM - OX + vx, u3p.GetPosition().y / MM - OY + vy
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(vec(vx, vy))
    t.SetEnd(p1.GetPosition())
    t.SetWidth(int(0.4 * MM))
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(p1.GetNet())
    b.Add(t)
    gx, gy = p2.GetPosition().x / MM - OX, p2.GetPosition().y / MM - OY - 1.2
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(vec(gx, gy))
    v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
    v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
    v.SetDrill(int(0.3 * MM))
    v.SetNet(b.FindNet("GND"))
    b.Add(v)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(p2.GetPosition())
    t.SetEnd(vec(gx, gy))
    t.SetWidth(int(0.4 * MM))
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(b.FindNet("GND"))
    b.Add(t)
    say("info", "C41 (VCC) on B.Cu tied to the U3 pin 31 via, GND via beside its pad 2")
    for ra, na, rb, nb in FIXED_LINKS:
        pa = b.FindFootprintByReference(ra).FindPadByNumber(na)
        pb = b.FindFootprintByReference(rb).FindPadByNumber(nb)
        assert pa.GetNetname() == pb.GetNetname(), f"{ra}.{na} and {rb}.{nb} are not on one net"
        ax, ay = pa.GetPosition().x / MM - OX, pa.GetPosition().y / MM - OY
        bx, by = pb.GetPosition().x / MM - OX, pb.GetPosition().y / MM - OY
        path = [(ax, ay), (ax, by - 0.9), (bx, by - 0.9), (bx, by)]   # square into the pad, clear of its partner
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(vec(x0, y0))
            t.SetEnd(vec(x1, y1))
            t.SetWidth(int(0.25 * MM))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(b.FindNet(pa.GetNetname()))
            b.Add(t)
        say("info", f"fixed link {ra}.{na} to {rb}.{nb} ({pa.GetNetname()}) on F.Cu")


def fanout_gnd(b, only=None):
    """With only=None: give every SMD GND pad its own via to the In1 GND plane, so the router never routes GND.
    Exposed thermal pads (U parts, pad area over 1.5 mm2) get vias inside the pad on a 1.2 mm grid. Every other GND
    pad outside a GND pour gets one via 0.75-6 mm from its edge, on the side away from its part's centre, joined by a
    track 0.4 mm wide or the pin width if narrower; candidates are checked against other pads, tracks, vias and the other nets' F.Cu pours.
    With only=[(ref, pad), ...]: the same outward fan-out for those pads, on their own nets (used for the FET gates)."""
    import pcbnew
    gpolys = [poly for n, lay, _, poly in tb_layout.PRE_ROUTE if lay == "F.Cu" and n == "GND"]
    allpolys = [(n, poly) for n, lay, _, poly in tb_layout.PRE_ROUTE if lay == "F.Cu"]
    pads = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.GetNumber():                    # paste apertures inside exposed pads carry no copper net
                continue
            bb = p.GetBoundingBox()
            pads.append((f.GetReference(), p.GetNumber(), p.GetNetname(), bb.GetLeft() / MM - OX, bb.GetTop() / MM - OY,
                         bb.GetRight() / MM - OX, bb.GetBottom() / MM - OY))
    vias = [(v.GetPosition().x / MM - OX, v.GetPosition().y / MM - OY) for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
    segs = []

    def new_via(x, y, net="GND"):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(vec(x, y))
        v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
        v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
        v.SetDrill(int(0.3 * MM))
        v.SetNet(b.FindNet(net))
        b.Add(v)
        vias.append((x, y))

    def rect_dist(x, y, r):
        dx = max(r[3] - x, 0, x - r[5])
        dy = max(r[4] - y, 0, y - r[6])
        return math.hypot(dx, dy)

    # net-tie partners (R50: Kelvin taps 2 and 3 overlap current pads 1 and 4, by the footprint's
    # net_tie_pad_groups). A stub from a tap starts at the tap's end away from its partner, so it clears the partner.
    ties = {}
    for f in b.GetFootprints():
        if f.IsNetTie():
            for q in f.Pads():
                ties[(f.GetReference(), q.GetNumber())] = {(f.GetReference(), t.GetNumber()) for t in f.GetNetTiePads(q)
                                                           if t.GetNumber() != q.GetNumber()}

    def seg_hits_pad(x0, y0, x1, y1, own, clr):
        """Exact: True if segment (x0,y0)-(x1,y1) comes within clr of any pad of another net (GND pads are no
        obstacle to a GND stub)."""
        for r in pads:
            if (r[0], r[1]) == own or (only is None and r[2] == "GND"):
                continue
            if max(x0, x1) < r[3] - clr or min(x0, x1) > r[5] + clr or max(y0, y1) < r[4] - clr or min(y0, y1) > r[6] + clr:
                continue
            if rect_dist(x0, y0, r) == 0 or rect_dist(x1, y1, r) == 0:
                return True
            corners = [(r[3], r[4]), (r[5], r[4]), (r[5], r[6]), (r[3], r[6])]
            if min(segseg_dist((x0, y0), (x1, y1), corners[i], corners[(i + 1) % 4]) for i in range(4)) < clr:
                return True
        return False

    def copper_clear(path, net, w):
        """True if every segment of `path` (width w) keeps 0.22 mm from every track and via of another net."""
        for t in b.GetTracks():
            tn = t.GetNetname()
            if tn == net:
                continue
            if t.GetClass() == "PCB_VIA":
                q = t.GetPosition()
                qa = qb = (q.x / MM - OX, q.y / MM - OY)
                r = t.GetWidth(pcbnew.F_Cu) / MM / 2
            else:
                qs, qe = t.GetStart(), t.GetEnd()
                qa, qb = (qs.x / MM - OX, qs.y / MM - OY), (qe.x / MM - OX, qe.y / MM - OY)
                r = t.GetWidth() / MM / 2
            for a, c in zip(path, path[1:]):
                if segseg_dist(a, c, qa, qb) < 0.22 + w / 2 + r:
                    return False
        return True

    n_ep = n_fan = 0
    failed = []
    for f in b.GetFootprints():
        ref = f.GetReference()
        fc = f.GetPosition()
        fx, fy = fc.x / MM - OX, fc.y / MM - OY
        for p in f.Pads():
            pnet = p.GetNetname()
            if only is None and (pnet != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD):
                continue
            if only is not None and (ref, p.GetNumber()) not in only:
                continue
            pc = p.GetPosition()
            if any(t.GetClass() != "PCB_VIA" and pc in (t.GetStart(), t.GetEnd()) for t in b.GetTracks()):
                continue                             # already taken out (fanout_pattern)
            opolys = [poly for n, poly in allpolys if n != pnet]
            bb = p.GetBoundingBox()
            x0, y0, x1, y1 = bb.GetLeft() / MM - OX, bb.GetTop() / MM - OY, bb.GetRight() / MM - OX, bb.GetBottom() / MM - OY
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            partners = [r for r in pads if (r[0], r[1]) in ties.get((ref, p.GetNumber()), ())]
            # the other sense taps of the same footprint: a tap's via stays on its own side, clear of their way out
            rivals = [((r[3] + r[5]) / 2, (r[4] + r[6]) / 2) for r in pads if r[0] == ref and (r[0], r[1]) in ties
                      and (r[0], r[1]) != (ref, p.GetNumber()) and (r[0], r[1]) not in ties.get((ref, p.GetNumber()), ())
                      and (r[5] - r[3]) * (r[6] - r[4]) < 1.0]
            if partners:
                # attach 0.125 mm inside the tap edge farthest from the partner pad's centre
                px_, py_ = (partners[0][3] + partners[0][5]) / 2, (partners[0][4] + partners[0][6]) / 2
                cx, cy = max(((cx, y0 + 0.125), (cx, y1 - 0.125), (x0 + 0.125, cy), (x1 - 0.125, cy)),
                             key=lambda q: math.hypot(q[0] - px_, q[1] - py_))
            if only is None and any(in_poly(cx, cy, g) for g in gpolys):
                continue
            if only is None and ref.startswith("U") and (x1 - x0) * (y1 - y0) > 1.5:
                nx, ny = max(1, int((x1 - x0 - 0.6) / 1.2) + 1), max(1, int((y1 - y0 - 0.6) / 1.2) + 1)
                for i in range(nx):
                    for j in range(ny):
                        new_via(cx + (i - (nx - 1) / 2) * 1.2, cy + (j - (ny - 1) / 2) * 1.2)
                        n_ep += 1
                continue
            # a GND pin of an IC whose exposed pad is GND: stub straight into the exposed pad (TI layout examples)
            ep = None
            if only is None and ref.startswith("U"):
                for q in f.Pads():
                    qb = q.GetBoundingBox()
                    if q.GetNetname() == "GND" and q.GetNumber() != p.GetNumber() and qb.GetWidth() * qb.GetHeight() / MM / MM > 1.5:
                        ep = (qb.GetLeft() / MM - OX, qb.GetTop() / MM - OY, qb.GetRight() / MM - OX, qb.GetBottom() / MM - OY)
            w = min(0.25, x1 - x0, y1 - y0)

            def stub(path):
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    if seg_hits_pad(ax, ay, bx, by, (ref, p.GetNumber()), 0.22 + w / 2):
                        return False
                if not copper_clear(path, "GND", w):
                    return False
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    if (ax, ay) == (bx, by):
                        continue
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(vec(ax, ay))
                    t.SetEnd(vec(bx, by))
                    t.SetWidth(int(w * MM))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(b.FindNet("GND"))
                    b.Add(t)
                return True
            if ep:
                ex = min(max(cx, ep[0] + 0.3), ep[2] - 0.3)
                ey = min(max(cy, ep[1] + 0.3), ep[3] - 0.3)
                vertical = (y1 - y0) > (x1 - x0)          # the pin's long axis points at the package body
                corner = (cx, ey) if vertical else (ex, cy)
                if stub([(cx, cy), corner, (ex, ey)]):
                    n_fan += 1
                    continue
            # a GND pin next to another GND pin of the same part: join them across the gap
            nb = None
            for q in f.Pads():
                if q.GetNetname() == "GND" and q.GetNumber() != p.GetNumber():
                    qc = q.GetBoundingBox().GetCenter()
                    qx, qy = qc.x / MM - OX, qc.y / MM - OY
                    if (abs(qx - cx) < 1e-3 or abs(qy - cy) < 1e-3) and math.hypot(qx - cx, qy - cy) < 0.9:
                        nb = (qx, qy)
            if only is None and nb and stub([(cx, cy), nb]):
                n_fan += 1
                continue
            hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
            away = math.atan2(cy - fy, cx - fx) if (cx, cy) != (fx, fy) else 0.0
            if ref.startswith("U") and max(hw, hh) > 1.8 * min(hw, hh):
                # a pin in a row: leave along its long axis, or the stub clips the neighbouring pin
                away = (math.pi / 2 if cy > fy else -math.pi / 2) if hh > hw else (0.0 if cx > fx else math.pi)
            cands = []
            # pin fan-out vias stand at least 1.2 mm off the pin end, so the neighbouring pins can still turn
            for d in ((0.75, 1.0, 1.4, 1.9, 2.4, 3.0, 3.6, 4.2, 5.0, 6.0) if only is None else
                      (1.2, 1.6, 2.1, 2.6, 3.2, 3.8, 4.5, 5.2, 6.0)):
                for k in range(32):
                    a = away + ((k + 1) // 2) * (math.pi / 16) * (1 if k % 2 else -1)
                    ex = cx + math.cos(a) * (hw + d)
                    ey = cy + math.sin(a) * (hh + d)
                    cands.append((ex, ey))
            # pin fan-outs also try a dog-leg: out of the pad end along one axis, then to the via (R50 Kelvin pads sit
            # in a slot between two pours, and the via must land in the clear gap beyond it)
            if only is not None:
                for ux, uy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    mx, my = cx + ux * (hw + 0.45), cy + uy * (hh + 0.45)
                    for along in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0):
                        for side in (0.0, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2, 1.8, -1.8, 2.4, -2.4, 3.0, -3.0, 3.6, -3.6):
                            cands.append((mx + ux * along + uy * side, my + uy * along + ux * side, (mx, my)))
            done = False
            why = {}
            for cand in cands:
                ex, ey = cand[0], cand[1]
                mid = cand[2] if len(cand) > 2 else None
                if any(math.hypot(ex - ox, ey - oy) < math.hypot(ex - (x0 + x1) / 2, ey - (y0 + y1) / 2) + 0.4
                       for ox, oy in rivals):
                    why["side"] = why.get("side", 0) + 1
                    continue
                if not (1.5 < ex < 163.5 and 1.5 < ey < 110.5):
                    continue
                if any(in_poly(ex, ey, o) or any(seg_dist(ex, ey, *o[i], *o[(i + 1) % len(o)]) < 0.65 for i in range(len(o)))
                       for o in opolys):
                    why["pour"] = why.get("pour", 0) + 1
                    continue
                if any(rect_dist(ex, ey, r) < 0.3 + 0.3 for r in pads if (r[0], r[1]) != (ref, p.GetNumber())):
                    why["pad"] = why.get("pad", 0) + 1
                    continue
                if any(math.hypot(ex - vx, ey - vy) < 0.95 for vx, vy in vias):
                    why["via"] = why.get("via", 0) + 1
                    continue
                if any(seg_dist(ex, ey, *sg) < 0.3 + 0.2 + 0.3 for sg in segs):
                    why["track"] = why.get("track", 0) + 1
                    continue
                wf = min(0.4 if only is None else 0.25, x1 - x0, y1 - y0)   # no wider than the pin: leaves a 0.5 mm pitch row
                if min(x1 - x0, y1 - y0) < 0.5:
                    wf = min(wf, 0.25)                 # a pin in a 0.5 mm pitch row: 0.25 mm keeps 0.22 mm to its neighbours
                path = [(cx, cy), mid, (ex, ey)] if mid else [(cx, cy), (ex, ey)]
                if any(seg_hits_pad(ax, ay, bx, by, (ref, p.GetNumber()), 0.22 + wf / 2)
                       for (ax, ay), (bx, by) in zip(path, path[1:])):
                    why["stub"] = why.get("stub", 0) + 1
                    continue
                if mid and any(seg_dist(mid[0], mid[1], *sg) < 0.25 + 0.22 for sg in segs):
                    why["track"] = why.get("track", 0) + 1
                    continue
                if not copper_clear(path, pnet, wf) or \
                        not copper_clear([(ex, ey), (ex, ey)], pnet, 0.6):
                    why["copper"] = why.get("copper", 0) + 1
                    continue
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    if math.hypot(bx - ax, by - ay) < 1e-6:
                        continue
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(vec(ax, ay))
                    t.SetEnd(vec(bx, by))
                    t.SetWidth(int(wf * MM))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(b.FindNet(pnet))
                    b.Add(t)
                    segs.append((ax, ay, bx, by))
                new_via(ex, ey, pnet)
                n_fan += 1
                done = True
                break
            if not done and only is None:
                # last resort: loop round the outside of the pin row to another GND pin on the same side
                for q in f.Pads():
                    if q.GetNetname() != "GND" or q.GetNumber() == p.GetNumber():
                        continue
                    qb = q.GetBoundingBox()
                    qx0, qy0, qx1, qy1 = qb.GetLeft() / MM - OX, qb.GetTop() / MM - OY, qb.GetRight() / MM - OX, qb.GetBottom() / MM - OY
                    qx, qy = (qx0 + qx1) / 2, (qy0 + qy1) / 2
                    if (x1 - x0) > (y1 - y0) and abs(qx - cx) < 1e-3:        # horizontal pins, same column
                        ox = x0 - 0.6 if cx < fx else x1 + 0.6
                        path = [(cx, cy), (ox, cy), (ox, qy), (qx, qy)]
                    elif (y1 - y0) > (x1 - x0) and abs(qy - cy) < 1e-3:      # vertical pins, same row
                        oy = y0 - 0.6 if cy < fy else y1 + 0.6
                        path = [(cx, cy), (cx, oy), (qx, oy), (qx, qy)]
                    else:
                        continue
                    if stub(path):
                        n_fan += 1
                        done = True
                        break
            if not done:
                failed.append(f"{ref}.{p.GetNumber()}")
                if os.environ.get("TB_FANOUT_DEBUG"):
                    say("info", f"fan-out {ref}.{p.GetNumber()} rejected candidates: {why}")
    say("info", (f"GND fan-out: {n_ep} vias in exposed pads, {n_fan} pads fanned out" if only is None
                 else f"pin fan-out: {n_fan} of {len(only)} pads given a via")
        + (f"; no spot for {' '.join(failed)}" if failed else ""))
    return failed


def fill(b):
    import pcbnew
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def reset_classes():
    """Project back to the Default class only, so every prep starts from the same state (finish writes the classes)."""
    d = json.loads(PRO.read_text())
    ns = d["net_settings"]
    base = next(c for c in ns["classes"] if c["name"] == "Default")
    ns["classes"] = [base]
    ns["netclass_patterns"] = []
    ns["netclass_assignments"] = None
    PRO.write_text(json.dumps(d, indent=2) + "\n")


def prep():
    import pcbnew
    reset_classes()
    # start from the TB-2 placement, regenerated, so the routed board always matches the placement script
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "gen_power_tb_pcb.py")], check=True)
    b = pcbnew.LoadBoard(str(PCB))
    seen = {}
    for net, layer, prio, poly in tb_layout.PRE_ROUTE:
        k = seen[(net, layer)] = seen.get((net, layer), -1) + 1
        add_zone(b, net, layer, prio * 10 + k, poly, thermal=(layer != "F.Cu" and net == "GND"))
    # vias from each F.Cu pour to the plane of the same net: VIN_OR, 12V_SOM and BANK to In2, GND to In1
    planes = {n: poly for n, lay, _, poly in tb_layout.PRE_ROUTE if lay in ("In1.Cu", "In2.Cu") and n != "GND"}
    keep, total = [], 0
    for net, layer, _, poly in tb_layout.PRE_ROUTE:
        if layer == "F.Cu" and net in planes:
            got = add_vias(b, net, poly, 2.5, keep, plane=planes[net])
            total += got
            if got == 0 and any(poly_inset_ok(x, y, planes[net], 0) for x, y in poly):
                say("warning", f"no plane via fits in the {net} pour at {poly[0]}")
    say("info", f"{total} plane vias placed in the F.Cu power pours")
    fanout_pattern(b)
    fanout_gnd(b)
    fanout_gnd(b, GATE_PADS)
    fanout_gnd(b, PIN_FANOUT)
    # the router rewrites fixed tracks at its default width: record them so finish can put them back
    fixed = [dict(net=t.GetNetname(), w=t.GetWidth(), s=[t.GetStart().x, t.GetStart().y], e=[t.GetEnd().x, t.GetEnd().y])
             for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
    fvias = [dict(net=v.GetNetname(), p=[v.GetPosition().x, v.GetPosition().y]) for v in b.GetTracks()
             if v.GetClass() == "PCB_VIA"]
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "fixed_tracks.json").write_text(json.dumps({"tracks": fixed, "vias": fvias}))
    fill(b)
    pcbnew.SaveBoard(str(PCB), b)
    WORK.mkdir(parents=True, exist_ok=True)
    dsn = WORK / "tb.dsn"
    assert pcbnew.ExportSpecctraDSN(b, str(dsn)), "DSN export failed"
    t = dsn.read_text()
    # keep the router on F.Cu and B.Cu: inner layers are planes
    t2 = re.sub(r'\(layer (In[12]\.Cu)\s*\(type signal\)', r'(layer \1 (type power)', t)
    assert t2 != t, "inner layer types not found in the DSN"
    # Freerouting 1.9 treats an inner plane as an obstacle to other nets' vias, so the inner planes are left out
    # of the router's view. GND is complete through the fan-out vias and In1, so it is taken out of the network
    # and its pads, tracks and vias stay as fixed copper. VIN_OR, 12V_SOM and BANK pads off their pours are routed.
    t3, k = re.subn(r'\(plane [^\s]+ \(polygon In[12]\.Cu[^)]*\)\)\s*', '', t2)
    assert k == 5, f"expected 5 inner planes (In1 GND; In2 VIN_OR, 12V_SOM, BANK, GND) in the DSN, found {k}"
    t3, k = re.subn(r'\n\s*\(net GND\s*\(pins[^)]*\)\s*\)', '', t3)
    assert k == 1, "GND net block not found in the DSN"
    # with no GND net the router would still rebuild one from GND copper and route it: so the GND pours become
    # F.Cu keep-outs and the GND fan-out tracks and vias go in as copper with no net
    t3, k = re.subn(r'\(plane GND \(polygon F\.Cu', '(keepout (polygon F.Cu', t3)
    assert k == 2, f"expected 2 F.Cu GND pours in the DSN, found {k}"
    t3 = t3.replace("(net GND)", "")
    # the router must see the filled copper of each power pour, not its outline: the fill is pulled back 0.3 mm
    # from other nets (D19), and a route that ends on the outline inside that margin touches no copper
    fills = {}
    for z in b.Zones():
        if z.GetNetname() == "GND" or not z.IsOnLayer(pcbnew.F_Cu):
            continue
        ps = z.GetFilledPolysList(pcbnew.F_Cu)
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            pts = [o.CPoint(j) for j in range(o.PointCount())]
            pts.append(pts[0])
            xy = "  ".join(f"{p.x / 1000:.0f} {-p.y / 1000:.0f}" for p in pts)
            fills.setdefault(z.GetNetname(), []).append(xy)
    # Freerouting 1.9 lets other nets route straight through a plane on a signal layer, which cuts the pour in
    # two at the refill (TB-3 runs: G_DV across BANK, G_DMP across SRC_DMP, CSA across SW1). It does the same
    # through protected polygon wires. Pins are always obstacles to other nets, so each fill goes in as the
    # single pad of a virtual part (PZ1, PZ2, ...) on its net: other nets go round it, its own net ends on it.
    # finish takes the virtual parts out of the SES before the import.
    pads, imgs, plc, k = "", "", "", 0
    for net, xys in fills.items():
        t3, n = re.subn(r'\(plane ' + re.escape(net) + r' \(polygon F\.Cu[^)]*\)\)\s*', '', t3)
        assert n >= 1, f"F.Cu plane for {net} not found in the DSN"
        refs = []
        for xy in xys:
            k += 1
            pads += f"    (padstack POUR_{k}\n      (shape (polygon F.Cu 0  {xy}))\n      (attach off)\n    )\n"
            imgs += f"    (image POUR_{k}\n      (pin POUR_{k} 1 0 0)\n    )\n"
            plc += f"    (component POUR_{k}\n      (place PZ{k} 0 0 front 0)\n    )\n"
            refs.append(f"PZ{k}-1")
        t3, n = re.subn(r'(\n    \(net ' + re.escape(net) + r'\s*\(pins )', lambda m: m.group(1) + " ".join(refs) + " ", t3, count=1)
        assert n == 1, f"net block for {net} not found in the DSN"
    t3, n = re.subn(r'(\n  \(placement\n)', lambda m: m.group(1) + plc, t3, count=1)
    assert n == 1, "placement section not found in the DSN"
    t3, n = re.subn(r'(\n  \(library\n)', lambda m: m.group(1) + imgs + pads, t3, count=1)
    assert n == 1, "library section not found in the DSN"
    say("info", f"{sum(len(v) for v in fills.values())} filled pour outlines written as virtual pads for {len(fills)} nets")
    # net classes for the router (pcbnew's DSN export puts every net in the default class)
    m = re.search(r'\n    \(class kicad_default (.*?)\n      \(circuit.*?\n    \)\n(?=  \))', t3, re.S)
    assert m, "class block not found in the DSN"
    nets = re.findall(r'"[^"]*"|\S+', m.group(1))
    member = {n: c for c, ns in (("HV", HV), ("GATE", GATE), ("POWER", POWER)) for n in ns}
    blocks = ""
    for name, w, c in CLASSES:
        mine = [n for n in nets if n != "GND" and member.get(n.strip('"'), "Default") == name]
        blocks += (f"\n    (class {name} {' '.join(mine)}\n      (circuit\n        (use_via \"Via[0-3]_600:300_um\")\n"
                   f"      )\n      (rule\n        (width {w * 1000:.0f})\n        (clearance {c * 1000:.0f})\n      )\n    )")
    t3 = t3[:m.start()] + blocks + "\n" + t3[m.end():]
    # the router's own geometry lands up to 0.01 mm inside its clearance: give it 0.22 mm against the 0.21 mm rule
    t3, k = re.subn(r'\(width 200\)\s*\(clearance 200\)', '(width 250)\n      (clearance 220)', t3, count=1)
    assert k == 1, "structure rule not found in the DSN"
    # plane vias placed here are fixed for the router
    t2 = t3.replace("(type route))", "(type protect))")
    dsn.write_text(t2)
    say("passed", f"prep done, DSN written to {dsn}")


def route(jar, passes):
    """Freerouting 1.9.0 under a virtual display (it needs AWT). It writes the SES after its passes and the
    optimiser, then stays open, so it is stopped once the log says the SES is saved."""
    import time
    dsn, ses = WORK / "tb.dsn", WORK / "tb.ses"
    if ses.exists():
        ses.unlink()
    log = WORK / "freerouting.log"
    cmd = ["xvfb-run", "-a", "java", "-jar", jar, "-de", str(dsn), "-do", str(ses), "-mp", str(passes), "-mt", "1"]
    with open(log, "w") as fh:
        p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=WORK, start_new_session=True)
        t0 = time.time()
        while time.time() - t0 < 3000:
            time.sleep(5)
            done = ses.exists() and "Saving" in log.read_text(errors="ignore")
            if done or p.poll() is not None:
                break
        time.sleep(5)
        if p.poll() is None:
            os.killpg(p.pid, 15)
    if not ses.exists():
        say("failed", f"Freerouting wrote no SES; see {log}")
        sys.exit(1)
    msg = [l for l in log.read_text(errors="ignore").splitlines() if "Auto-routing was completed" in l]
    say("passed", f"Freerouting done ({msg[-1].split('INFO')[-1].strip() if msg else 'no timing line'}), SES at {ses}")


def finish():
    import pcbnew
    b = pcbnew.LoadBoard(str(PCB))
    # the virtual pour parts (PZ1, PZ2, ...) are not on the board: take them out of the SES before the import
    ses = (WORK / "tb.ses").read_text()
    ses, n = re.subn(r'\(component POUR_\d+\s*\(place PZ\d+[^)]*\)\s*\)\s*', '', ses)
    (WORK / "tb-import.ses").write_text(ses)
    say("info", f"{n} virtual pour parts taken out of the SES")
    assert pcbnew.ImportSpecctraSES(b, str(WORK / "tb-import.ses")), "SES import failed"
    # put back the fixed fan-out copper: GND items went to the router without a net and may not come back, and
    # the router rewrites fixed tracks at its default width (set in place: Remove() upsets the SWIG wrappers)
    rec = json.loads((WORK / "fixed_tracks.json").read_text())
    have_t, have_v = {}, set()
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            have_v.add((t.GetNetname(), t.GetPosition().x, t.GetPosition().y))
        else:
            have_t[(t.GetNetname(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)] = t
            have_t[(t.GetNetname(), t.GetEnd().x, t.GetEnd().y, t.GetStart().x, t.GetStart().y)] = t
    set_w = added_t = added_v = 0
    for f in rec["tracks"]:
        k = (f["net"], *f["s"], *f["e"])
        if k in have_t:
            have_t[k].SetWidth(f["w"])
            set_w += 1
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(*f["s"]))
        t.SetEnd(pcbnew.VECTOR2I(*f["e"]))
        t.SetWidth(f["w"])
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet(f["net"]))
        b.Add(t)
        added_t += 1
    for f in rec["vias"]:
        if (f["net"], *f["p"]) in have_v:
            continue
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(*f["p"]))
        v.SetWidth(pcbnew.F_Cu, int(0.6 * MM))
        v.SetWidth(pcbnew.B_Cu, int(0.6 * MM))
        v.SetDrill(int(0.3 * MM))
        v.SetNet(b.FindNet(f["net"]))
        b.Add(v)
        added_v += 1
    say("info", f"fixed fan-out copper: {set_w} tracks back at their widths, {added_t} tracks and {added_v} vias re-added")
    for net, layer, prio, poly in tb_layout.POST_ROUTE:
        add_zone(b, net, layer, prio, poly)
    fill(b)
    # GND stitching: a 4 mm grid wherever no other net's pour or copper is near, so F.Cu, In1 and B.Cu GND are tied
    other = [poly for net, lay, _, poly in tb_layout.PRE_ROUTE if lay == "F.Cu" and net != "GND"]
    keep = [(v.GetPosition().x / MM - OX, v.GetPosition().y / MM - OY) for v in b.GetTracks()
            if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
    n = add_vias(b, "GND", tb_layout.rect(1.5, 1.5, 163.5, 110.5), 4.0, keep, other)
    fill(b)
    # drop pin fan-out vias the router did not use (it reached the pad on F.Cu instead), with their stubs: a
    # fixed non-GND via that sits in no zone of its net and that no routed track touches is dangling copper
    fixed = {(f["net"], *f["s"], *f["e"]) for f in rec["tracks"]}
    fixed |= {(f["net"], *f["e"], *f["s"]) for f in rec["tracks"]}
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
    zones = [(z.GetNetname(), z) for z in b.Zones()]

    def touching(net, x, y):
        return [t for t in tracks if t.GetNetname() == net and any(
            abs(q.x - x) < 1000 and abs(q.y - y) < 1000 for q in (t.GetStart(), t.GetEnd()))]
    unused = []
    for f in rec["vias"]:
        net, (x, y) = f["net"], f["p"]
        if net == "GND":
            continue
        if any(zn == net and any(z.GetFilledPolysList(lay).Contains(pcbnew.VECTOR2I(x, y))
                                 for lay in z.GetLayerSet().CuStack()) for zn, z in zones):
            continue
        ts = touching(net, x, y)
        via = next((v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == net
                    and abs(v.GetPosition().x - x) < 1000 and abs(v.GetPosition().y - y) < 1000), None)
        if any(t.GetLayer() == pcbnew.B_Cu for t in ts):
            continue                                     # the router went down through it: in use
        if any((net, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) not in fixed for t in ts):
            unused.append((via, []))                     # reached on F.Cu only: the via goes, the tracks join at its centre
            continue
        chain, ends = [], [(x, y)]
        while ends:
            ex, ey = ends.pop()
            for t in touching(net, ex, ey):
                if t in chain:
                    continue
                chain.append(t)
                for q in (t.GetStart(), t.GetEnd()):
                    if (abs(q.x - ex) > 1000 or abs(q.y - ey) > 1000) and len(touching(net, q.x, q.y)) == 2:
                        ends.append((q.x, q.y))          # a dog-leg corner: follow it back to the pad
        unused.append((via, chain))
    # drop stitching vias that landed where neither outer GND pour reached (they would only touch In1)
    gz = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
    dropped = 0
    for v in list(b.GetTracks()):
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND":
            p = v.GetPosition()
            if not any(z.GetFilledPolysList(z.GetLayer()).Contains(pcbnew.VECTOR2I(p.x, p.y)) for z in gz):
                b.Remove(v)
                dropped += 1
    # removals last: pcbnew's SWIG track wrappers are not safe to iterate after Remove()
    for via, chain in unused:
        for t in chain:
            b.Remove(t)
        if via is not None:
            b.Remove(via)
    say("info", f"{len(unused)} unused pin fan-out vias removed ({sum(1 for _, c in unused if c)} with their stubs)")
    fill(b)
    pcbnew.SaveBoard(str(PCB), b)
    # net classes into the .kicad_pro only now, for KiCad and its DRC. The board build writes a fresh project
    # file, and a board loaded with classes changes both the DSN export and the SES import (TB-3 runs: the fixed
    # fan-out vias did not come back), so prep, route and the import all run without them.
    write_classes()
    say("passed", f"finish done: {n - dropped} GND stitching vias kept, {dropped} dropped, zones filled")


def host_all():
    jar = os.environ.get("FREEROUTING_JAR")
    if not jar:
        say("failed", "set FREEROUTING_JAR to the Freerouting 1.9.0 jar")
        sys.exit(2)
    D = ["docker", "run", "--rm", "-u", "root", "-v", f"{ROOT}:/work", "-w", "/work",
         "-e", "TB_ROUTE_WORK=/work/build/power-tb-route", "kicad/kicad:9.0.9", "python3", "tools/kicad/route_power_tb.py"]
    subprocess.run(D + ["prep"], check=True)
    route(jar, int(os.environ.get("FR_PASSES", "100")))
    subprocess.run(D + ["finish"], check=True)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    {"prep": prep, "finish": finish, "all": host_all,
     "route": lambda: route(os.environ["FREEROUTING_JAR"], int(os.environ.get("FR_PASSES", "100")))}[step]()
