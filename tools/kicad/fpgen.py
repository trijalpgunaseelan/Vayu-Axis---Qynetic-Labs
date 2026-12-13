# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Footprint generator for the Vayu Axis library.

Every footprint is built from the land-pattern numbers in the manufacturer drawing named in
its `src` string (parts_lib.py). The generators only place pads; they do not invent sizes.
Coordinates: mm, KiCad convention (+x right, +y down), origin at the package centre.
"""
import math
import uuid

COURTYARD = 0.25      # IPC-7351 nominal courtyard excess
SILK_W, FAB_W, CRT_W = 0.12, 0.10, 0.05


class Pad:
    def __init__(self, num, x, y, w, h, kind="smd", shape="roundrect", drill=0.0, paste=True, layers=None, rr=0.25):
        self.num, self.x, self.y, self.w, self.h = str(num), x, y, w, h
        self.kind, self.shape, self.drill, self.paste, self.layers, self.rr = kind, shape, drill, paste, layers, rr

    def bbox(self):
        return (self.x - self.w / 2, self.y - self.h / 2, self.x + self.w / 2, self.y + self.h / 2)


def q_(s):
    return '"' + s + '"'


def _r(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"


# ------------------------------------------------------------------ pad builders
def dual(n, pitch, span, pl, pw, skip=(), rename=None):
    """Two rows. Pins 1..n/2 down the left side (pin 1 top-left), then up the right side.
    pl = pad length along x, pw = pad width along y, span = row centre-to-centre.
    skip: pin positions with no pad; rename: {position: number} for packages like SOT-23-5."""
    half = n // 2
    pads = []
    for i in range(n):
        pos = i + 1
        if pos in skip:
            continue
        if i < half:
            x, y = -span / 2, (i - (half - 1) / 2) * pitch
        else:
            j = i - half
            x, y = span / 2, ((half - 1) / 2 - j) * pitch
        num = (rename or {}).get(pos, pos)
        pads.append(Pad(num, x, y, pl, pw))
    return pads


def ep(num, w, h, x=0.0, y=0.0, paste_frac=0.7, grid=None):
    """Exposed pad: copper + mask at full size; paste as a grid of windows giving about
    `paste_frac` of the pad area (TI and IPC-7525 guidance is 50-80 % for thermal pads)."""
    pads = [Pad(num, x, y, w, h, paste=False, rr=0.0 if min(w, h) > 1.0 else 0.1)]
    if paste_frac:
        nx, ny = grid or (max(1, round(w / 1.3)), max(1, round(h / 1.3)))
        k = math.sqrt(paste_frac)
        cw, ch = w / nx, h / ny
        for ix in range(nx):
            for iy in range(ny):
                pads.append(Pad("", x - w / 2 + cw * (ix + 0.5), y - h / 2 + ch * (iy + 0.5), cw * k, ch * k,
                                layers=("F.Paste",), rr=0.1))
    return pads


def two(c2c, pl, pw):
    """Two-terminal part: pad 1 left, pad 2 right (pad 1 = cathode for diodes)."""
    return [Pad(1, -c2c / 2, 0, pl, pw, rr=0.1), Pad(2, c2c / 2, 0, pl, pw, rr=0.1)]


def rotate(pads, deg):
    a = math.radians(deg)
    c, s = round(math.cos(a), 12), round(math.sin(a), 12)
    out = []
    for p in pads:
        x, y = p.x * c - p.y * s, p.x * s + p.y * c
        w, h = (p.h, p.w) if deg % 180 == 90 else (p.w, p.h)
        out.append(Pad(p.num, x, y, w, h, p.kind, p.shape, p.drill, p.paste, p.layers, p.rr))
    return out


# ------------------------------------------------------------------ output
def footprint(name, pads, body, descr, tags="", value=None, pin1_mark=True, attr="smd", net_ties=()):
    """body = (w, h) of the package outline for the Fab layer, centred, when the drawing gives it.
    body=None: the Fab outline is the pad envelope (the drawing gives the land pattern only).
    net_ties: pad-number groups joined in copper on purpose (Kelvin sense taps), written as net_tie_pad_groups."""
    xs = [b for p in pads if p.num != "" or p.layers is None for b in (p.bbox()[0], p.bbox()[2])]
    ys = [b for p in pads if p.num != "" or p.layers is None for b in (p.bbox()[1], p.bbox()[3])]
    if body is None:
        bw, bh = 2 * max(abs(min(xs)), abs(max(xs))), 2 * max(abs(min(ys)), abs(max(ys)))
    else:
        bw, bh = body
    x0, x1 = min(min(xs), -bw / 2) - COURTYARD, max(max(xs), bw / 2) + COURTYARD
    y0, y1 = min(min(ys), -bh / 2) - COURTYARD, max(max(ys), bh / 2) + COURTYARD
    seq = iter(range(100000))
    g = lambda: f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, name + "/" + str(next(seq)))}")'  # stable between runs
    L = [f'(footprint "{name}"', '(version 20241229)', '(generator "vayu_axis_fpgen")', '(generator_version "1.0")',
         '(layer "F.Cu")', f'(descr "{descr}")', f'(tags "{tags}")',
         f'(property "Reference" "REF**" (at 0 {_r(y0 - 1.0)} 0) (layer "F.SilkS") {g()} (effects (font (size 1 1) (thickness 0.15))))',
         f'(property "Value" "{value or name}" (at 0 {_r(y1 + 1.0)} 0) (layer "F.Fab") {g()} (effects (font (size 1 1) (thickness 0.15))))',
         f'(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) {g()} (effects (font (size 1 1) (thickness 0.15))))',
         f'(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) {g()} (effects (font (size 1 1) (thickness 0.15))))',
         f'(attr {attr})']
    if net_ties:
        L.append('(net_tie_pad_groups ' + " ".join(q_(", ".join(g_)) for g_ in net_ties) + ')')
    # Fab outline with pin-1 chamfer
    c = min(1.0, 0.25 * min(bw, bh))
    pts = [(-bw / 2 + c, -bh / 2), (bw / 2, -bh / 2), (bw / 2, bh / 2), (-bw / 2, bh / 2), (-bw / 2, -bh / 2 + c)]
    L.append('(fp_poly (pts ' + " ".join(f"(xy {_r(a)} {_r(b)})" for a, b in pts) +
             f') (stroke (width {FAB_W}) (type solid)) (fill no) (layer "F.Fab") {g()})')
    L.append(f'(fp_rect (start {_r(x0)} {_r(y0)}) (end {_r(x1)} {_r(y1)}) (stroke (width {CRT_W}) (type solid)) (fill no) (layer "F.CrtYd") {g()})')
    L.append(f'(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") {g()} (effects (font (size {min(1.0, bh / 3):.2f} {min(1.0, bh / 3):.2f}) (thickness 0.1))))')
    if pin1_mark:
        p1 = [p for p in pads if p.num == "1"][0]
        # silk dot outside the pad, on the side away from the package centre
        dx = -1 if p1.x <= 0 else 1
        mx = p1.x + dx * (p1.w / 2 + 0.35) if abs(p1.x) >= abs(p1.y) else p1.x
        my = p1.y if abs(p1.x) >= abs(p1.y) else p1.y + (-1 if p1.y <= 0 else 1) * (p1.h / 2 + 0.35)
        L.append(f'(fp_circle (center {_r(mx)} {_r(my)}) (end {_r(mx + 0.1)} {_r(my)}) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS") {g()})')
    for p in pads:
        if p.layers == ("F.Paste",):
            L.append(f'(pad "" smd roundrect (at {_r(p.x)} {_r(p.y)}) (size {_r(p.w)} {_r(p.h)}) (layers "F.Paste") (roundrect_rratio {p.rr}) {g()})')
            continue
        if p.layers and p.num != "":
            lay = " ".join(f'"{x}"' for x in p.layers)
            L.append(f'(pad "{p.num}" smd rect (at {_r(p.x)} {_r(p.y)}) (size {_r(p.w)} {_r(p.h)}) (layers {lay}) {g()})')
            continue
        if p.kind == "thru":
            L.append(f'(pad "{p.num}" thru_hole {"rect" if p.num == "1" else "circle"} (at {_r(p.x)} {_r(p.y)}) (size {_r(p.w)} {_r(p.h)}) (drill {_r(p.drill)}) (layers "*.Cu" "*.Mask") {g()})')
            continue
        lay = '"F.Cu" "F.Mask"' + (' "F.Paste"' if p.paste else "")
        shape = f'roundrect (at {_r(p.x)} {_r(p.y)}) (size {_r(p.w)} {_r(p.h)}) (layers {lay}) (roundrect_rratio {p.rr})' if p.rr else \
            f'rect (at {_r(p.x)} {_r(p.y)}) (size {_r(p.w)} {_r(p.h)}) (layers {lay})'
        L.append(f'(pad "{p.num}" smd {shape} {g()})')
    L.append(")")
    return "\n  ".join(L) + "\n"
