# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""KiCad 9 schematic writer for Vayu Axis.

Method reused from the Vayu Ultra schematic builder (tools/schgen.py in that repo, unchanged there):
- library symbols are copied from the installed KiCad 9 libraries, so their pin numbers are the library's;
- custom symbols are built from datasheet pin tables (tools/kicad/parts_power.py cites each table);
- every pin gets a short wire stub and a net label or a no-connect flag, so connectivity is defined
  entirely by the `nets` dict of each part, and the netlist can be checked without reading the drawing.
"""
import math
import re
import uuid
from pathlib import Path

KICAD_SYM_DIR = Path("/usr/share/kicad/symbols")
KICAD_FP_DIR = Path("/usr/share/kicad/footprints")
GRID = 2.54


def uid():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


# ------------------------------------------------------------ s-expressions
TOKEN = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+)')


def parse(text):
    stack, cur = [], []
    for m in TOKEN.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t)
    return cur


def dump(node, ind=0):
    """Serialise preserving token order (KiCad is order-sensitive, e.g. `hide`)."""
    if not isinstance(node, list):
        return node
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(node) + ")"
    pad = "  " * (ind + 1)
    out = "(" + node[0]
    for x in node[1:]:
        out += ("\n" + pad + dump(x, ind + 1)) if isinstance(x, list) else (" " + x)
    return out + ")"


def unq(s):
    return s[1:-1] if s.startswith('"') else s


_LIB_CACHE = {}


def _lib(libname):
    if libname not in _LIB_CACHE:
        tree = parse((KICAD_SYM_DIR / f"{libname}.kicad_sym").read_text())[0]
        _LIB_CACHE[libname] = {unq(n[1]): n for n in tree if isinstance(n, list) and n[0] == "symbol"}
    return _LIB_CACHE[libname]


def _rename_units(node, old, new):
    for x in node:
        if isinstance(x, list) and x[0] == "symbol":
            nm = unq(x[1])
            if nm.startswith(old + "_"):
                x[1] = q(new + nm[len(old):])


def lib_symbol(libid):
    """Return (sexpr_node_for_lib_symbols, pins) for 'Lib:Name'."""
    libname, name = libid.split(":")
    syms = _lib(libname)
    node = [list(x) if isinstance(x, list) else x for x in syms[name]]
    node = parse(dump(syms[name]))[0]  # deep copy
    ext = next((x for x in node if isinstance(x, list) and x[0] == "extends"), None)
    if ext:
        parent = parse(dump(syms[unq(ext[1])]))[0]
        pname = unq(parent[1])
        props = {unq(x[1]): x for x in node if isinstance(x, list) and x[0] == "property"}
        new = [parent[0], q(name)]
        for x in parent[2:]:
            if isinstance(x, list) and x[0] == "property" and unq(x[1]) in props:
                new.append(props[unq(x[1])])
            else:
                new.append(x)
        _rename_units(new, pname, name)
        node = new
    node[1] = q(libid)
    return node, collect_pins(node)


def collect_pins(node):
    pins = []
    for sub in node:
        if isinstance(sub, list) and sub[0] == "symbol":
            m = re.match(r'.*_(\d+)_(\d+)$', unq(sub[1]))
            unit = int(m.group(1)) if m else 0
            for p in sub:
                if isinstance(p, list) and p[0] == "pin":
                    at = next(x for x in p if isinstance(x, list) and x[0] == "at")
                    num = unq(next(x for x in p if isinstance(x, list) and x[0] == "number")[1])
                    nm = unq(next(x for x in p if isinstance(x, list) and x[0] == "name")[1])
                    pins.append(dict(num=num, name=nm, x=float(at[1]), y=float(at[2]),
                                     ang=float(at[3]), unit=unit, etype=p[1]))
    return pins


# ------------------------------------------------------------ custom symbols
def custom_symbol(name, ref, left, right, footprint, datasheet="", body_w=20.32):
    """left/right: lists of (number, name, etype) or None for a gap."""
    rows = max(len(left), len(right))
    top = math.ceil((rows + 1) / 2) * GRID  # top edge on the 2.54 grid; pins below it on whole grid steps
    lines = []
    for side, plist in (("L", left), ("R", right)):
        for i, p in enumerate(plist):
            if p is None:
                continue
            num, nm, et = p
            y = top - (i + 1) * GRID
            if side == "L":
                x, ang = -body_w / 2 - GRID * 2, 0
            else:
                x, ang = body_w / 2 + GRID * 2, 180
            lines.append(f'(pin {et} line (at {x:.2f} {y:.2f} {ang}) (length 5.08) '
                         f'(name {q(nm)} (effects (font (size 1.27 1.27)))) '
                         f'(number {q(num)} (effects (font (size 1.27 1.27)))))')
    ytop = top
    ybot = ytop - (rows + 1) * GRID
    text = (f'(symbol {q(name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes) '
            f'(property "Reference" {q(ref)} (at 0 {ytop + 2.54:.2f} 0) (effects (font (size 1.27 1.27)))) '
            f'(property "Value" {q(name)} (at 0 {ybot - 2.54:.2f} 0) (effects (font (size 1.27 1.27)))) '
            f'(property "Footprint" {q(footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            f'(property "Datasheet" {q(datasheet)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            f'(symbol {q(name + "_0_1")} (rectangle (start {-body_w / 2:.2f} {ytop:.2f}) (end {body_w / 2:.2f} {ybot:.2f}) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol {q(name + "_1_1")} ' + " ".join(lines) + '))')
    return parse(text)[0]



# ------------------------------------------------------------ flat sheet
class Sheet:
    """One flat schematic sheet. Interface nets (named in `globals_`) become global labels."""

    def __init__(self, title, globals_=(), paper="A1", project="vayu-axis"):
        self.title, self.paper, self.project = title, paper, project
        self.globals = set(globals_) | {"GND"}
        self.lib, self.items, self.parts = {}, [], []
        self.uuid = uid()
        self.texts = []
        self.inst_path = None   # hierarchical sub-sheet: "/<root uuid>/<sheet block uuid>"; None = root sheet (unchanged)

    def add(self, ref, sym, x, y, nets, value=None, fp="", mpn="", dnp=False, extra=None, in_bom=True):
        if isinstance(sym, tuple):
            libid, node = sym
            pins = collect_pins(node)
            node = parse(dump(node))[0]
            node[1] = q(libid)
        else:
            libid = sym
            node, pins = lib_symbol(sym)
        self.lib[libid] = node
        props = {unq(p[1]): unq(p[2]) for p in node if isinstance(p, list) and p[0] == "property"}
        value = value or props.get("Value", libid.split(":")[1])
        upins = [p for p in pins if p["unit"] in (0, 1)]
        nums = {p["num"] for p in upins}
        if set(nets) - nums:
            raise ValueError(f"{ref}: pins {sorted(set(nets) - nums)} not on symbol {libid}")
        if nums - set(nets):
            raise ValueError(f"{ref}: pins {sorted(nums - set(nets))} of {libid} have no net (use 'NC')")
        self.parts.append(dict(ref=ref, libid=libid, value=value, fp=fp, mpn=mpn, nets=nets, dnp=dnp, extra=extra or {}))
        x, y = round(x / GRID) * GRID, round(y / GRID) * GRID
        pin_uuids = "".join(f'    (pin {q(p["num"])} (uuid {uid()}))\n' for p in upins)
        ex = "".join(f'    (property {q(k)} {q(v)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                     for k, v in (extra or {}).items())
        self.items.append(
            f'  (symbol (lib_id {q(libid)}) (at {x:.2f} {y:.2f} 0) (unit 1)\n'
            f'    (exclude_from_sim no) (in_bom {"yes" if in_bom else "no"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid {uid()})\n'
            f'    (property "Reference" {q(ref)} (at {x:.2f} {y - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Value" {q(value)} (at {x:.2f} {y + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" {q(fp)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'    (property "MPN" {q(mpn)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            + ex + pin_uuids +
            f'    (instances (project {q(self.project)} (path "{self.inst_path or "/" + self.uuid}" (reference {q(ref)}) (unit 1))))\n  )\n')
        for p in upins:
            px, py = x + p["x"], y - p["y"]
            a = math.radians(p["ang"] + 180)
            dx, dy = round(math.cos(a)), -round(math.sin(a))
            net = nets[p["num"]]
            if net == "NC":
                self.items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid {uid()}))\n')
                continue
            ex_, ey = px + dx * GRID, py + dy * GRID
            self.items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex_:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid {uid()}))\n')
            ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
            just = "left" if ang in (0, 90) else "right"
            if net in self.globals:
                self.items.append(f'  (global_label {q(net)} (shape passive) (at {ex_:.2f} {ey:.2f} {ang}) (fields_autoplaced yes)\n'
                                  f'    (effects (font (size 1.0 1.0)) (justify {just})) (uuid {uid()}))\n')
            else:
                self.items.append(f'  (label {q(net)} (at {ex_:.2f} {ey:.2f} {ang}) (fields_autoplaced yes)\n'
                                  f'    (effects (font (size 1.0 1.0)) (justify {just})) (uuid {uid()}))\n')

    def text(self, s, x, y, size=1.6):
        s = s.replace('"', "'").replace("\n", "\\n")
        self.texts.append(f'  (text "{s}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {uid()}))\n')

    def render(self, rev, date, comments=()):
        out = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0")\n  (uuid {self.uuid})\n  (paper {q(self.paper)})\n']
        cm = "".join(f' (comment {i + 1} {q(c)})' for i, c in enumerate(comments))
        out.append(f'  (title_block (title {q(self.title)}) (date {q(date)}) (rev {q(rev)}) (company "Qynetic Labs Private Limited"){cm})\n')
        out.append("  (lib_symbols\n" + "".join("    " + dump(n, 2) + "\n" for n in self.lib.values()) + "  )\n")
        out += self.texts
        out += self.items
        out.append(f'  (sheet_instances (path "/" (page "1")))\n)\n')
        return "".join(out)

    def netlist(self):
        nets = {}
        for p in self.parts:
            for pin, n in p["nets"].items():
                if n != "NC":
                    nets.setdefault(n, []).append(f'{p["ref"]}.{pin}')
        return nets
