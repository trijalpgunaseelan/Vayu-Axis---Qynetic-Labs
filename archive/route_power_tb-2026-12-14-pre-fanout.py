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
CLASSES = [("Default", 0.25, 0.22), ("HV", 0.30, 0.22), ("GATE", 0.30, 0.22), ("POWER", 0.40, 0.22)]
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


def add_vias(b, net, poly, pitch, keep, avoid_polys=()):
    """Same-net through vias on a grid inside `poly` (local mm), clear of pads, other-net copper and `avoid_polys`."""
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
            x += pitch
        y += pitch
    return n


# FET gate pads boxed in by the power pours: each gets a fixed via beside it so the drive can run on B.Cu
GATE_PADS = [("Q1", "4"), ("Q2", "4"), ("Q3", "4"), ("Q4", "4"), ("Q10", "4"), ("Q11", "4"), ("Q12", "4"),
             ("Q13", "4"), ("Q20", "4"), ("Q30", "4"), ("Q31", "4")]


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

    def seg_hits_pad(x0, y0, x1, y1, own, clr):
        for k in range(11):
            t = k / 10
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for r in pads:
                if (r[0], r[1]) != own and r[2] != "GND" and rect_dist(px, py, r) < clr:
                    return True
        return False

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
            opolys = [poly for n, poly in allpolys if n != pnet]
            bb = p.GetBoundingBox()
            x0, y0, x1, y1 = bb.GetLeft() / MM - OX, bb.GetTop() / MM - OY, bb.GetRight() / MM - OX, bb.GetBottom() / MM - OY
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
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
                    if seg_hits_pad(ax, ay, bx, by, (ref, p.GetNumber()), 0.20 + w / 2):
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
            cands = []
            for d in (0.75, 1.0, 1.4, 1.9, 2.4, 3.0, 3.6, 4.2, 5.0, 6.0):
                for k in range(32):
                    a = away + ((k + 1) // 2) * (math.pi / 16) * (1 if k % 2 else -1)
                    ex = cx + math.cos(a) * (hw + d)
                    ey = cy + math.sin(a) * (hh + d)
                    cands.append((ex, ey))
            done = False
            for ex, ey in cands:
                if not (1.5 < ex < 163.5 and 1.5 < ey < 110.5):
                    continue
                if any(in_poly(ex, ey, o) or any(seg_dist(ex, ey, *o[i], *o[(i + 1) % len(o)]) < 0.9 for i in range(len(o)))
                       for o in opolys):
                    continue
                if any(rect_dist(ex, ey, r) < 0.3 + 0.3 for r in pads if (r[0], r[1]) != (ref, p.GetNumber())):
                    continue
                if any(math.hypot(ex - vx, ey - vy) < 0.95 for vx, vy in vias):
                    continue
                if any(seg_dist(ex, ey, *sg) < 0.3 + 0.2 + 0.3 for sg in segs):
                    continue
                wf = min(0.4, x1 - x0, y1 - y0)       # no wider than the pin, so it can leave a 0.5 mm pitch row
                if seg_hits_pad(cx, cy, ex, ey, (ref, p.GetNumber()), 0.2 + wf / 2 - 1e-6):
                    continue
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(vec(cx, cy))
                t.SetEnd(vec(ex, ey))
                t.SetWidth(int(wf * MM))
                t.SetLayer(pcbnew.F_Cu)
                t.SetNet(b.FindNet(pnet))
                b.Add(t)
                segs.append((cx, cy, ex, ey))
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
    say("info", (f"GND fan-out: {n_ep} vias in exposed pads, {n_fan} pads fanned out" if only is None
                 else f"gate fan-out: {n_fan} of {len(only)} gate pads given a via")
        + (f"; no spot for {' '.join(failed)}" if failed else ""))
    return failed


def fill(b):
    import pcbnew
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def prep():
    import pcbnew
    write_classes()
    # start from the TB-2 placement, regenerated, so the routed board always matches the placement script
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "gen_power_tb_pcb.py")], check=True)
    b = pcbnew.LoadBoard(str(PCB))
    for net, layer, prio, poly in tb_layout.PRE_ROUTE:
        add_zone(b, net, layer, prio, poly, thermal=(layer != "F.Cu" and net == "GND"))
    # vias from each F.Cu pour to the plane of the same net: VIN_OR, 12V_SOM and BANK to In2, GND to In1
    planes = {n for n, lay, _, _ in tb_layout.PRE_ROUTE if lay in ("In1.Cu", "In2.Cu")}
    keep, total = [], 0
    for net, layer, _, poly in tb_layout.PRE_ROUTE:
        if layer == "F.Cu" and net in planes:
            total += add_vias(b, net, poly, 2.5, keep)
    say("info", f"{total} plane vias placed in the F.Cu power pours")
    fanout_gnd(b)
    fanout_gnd(b, GATE_PADS)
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
            fills.setdefault(z.GetNetname(), []).append(f"(plane {z.GetNetname()} (polygon F.Cu 0  {xy}))")
    for net in fills:
        t3, k = re.subn(r'\(plane ' + re.escape(net) + r' \(polygon F\.Cu[^)]*\)\)\s*', '', t3)
        assert k >= 1, f"F.Cu plane for {net} not found in the DSN"
    blks = "".join("    " + x + "\n" for v in fills.values() for x in v)
    t3, k = re.subn(r'(\n    \(boundary\n.*?\n    \)\n)', lambda m: m.group(1) + blks, t3, count=1, flags=re.S)
    assert k == 1, "boundary not found in the DSN"
    say("info", f"{sum(len(v) for v in fills.values())} filled pour outlines written for {len(fills)} nets")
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
    assert pcbnew.ImportSpecctraSES(b, str(WORK / "tb.ses")), "SES import failed"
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
    # drop stitching vias that landed where neither outer GND pour reached (they would only touch In1)
    gz = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
    dropped = 0
    for v in list(b.GetTracks()):
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND":
            p = v.GetPosition()
            if not any(z.GetFilledPolysList(z.GetLayer()).Contains(pcbnew.VECTOR2I(p.x, p.y)) for z in gz):
                b.Remove(v)
                dropped += 1
    fill(b)
    pcbnew.SaveBoard(str(PCB), b)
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
