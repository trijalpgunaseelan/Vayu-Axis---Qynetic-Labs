#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Generate the Vayu Axis Rev A0 main-board schematic (Stage 4), KiCad 9 hierarchical project.

Writes hardware/kicad/vayu-axis/ (root sheet, one sub-sheet per block, project, library tables) and
docs/evidence/stage4/ (netlist, checks). Run inside the kicad/kicad:9.0.9 container (needs /usr/share/kicad):
    python3 tools/kicad/gen_axis_sch.py
Method: tools/kicad/schlib.py (copied from the Vayu Ultra builder). Every pin is given a net in the sheet scripts, so the
netlist is defined by the scripts and checked here without reading the drawing. Nets used on more than one sheet are
global labels; all others are local labels.

Checks (each prints `<status> <subsystem> <message>`):
  1. every symbol pin has a net or an explicit NC (schlib raises otherwise)
  2. every local net has at least two pins
  3. every footprint named resolves to a file, and symbol pins equal footprint pads (listed exceptions only)
  4. parts without a footprint are exactly the Stage 3 to-do list
  5. no IC has two of its signal pins on one net unless listed as intended
"""
import json
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schlib                                                   # noqa: E402
from schlib import Sheet, dump, collect_pins, lib_symbol, KICAD_FP_DIR, q  # noqa: E402
import axis_common                                               # noqa: E402

_n = [0]


def _uid():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"qyneticlabs.com/vayu-axis/main/{_n[0]}"))


schlib.uid = _uid

import axis_s_power, axis_s_som                                 # noqa: E402

# ---- automatic placement: drawn connectivity must equal the scripted netlist, so no two parts may touch.
# Sheet.add is wrapped: when a sheet has `auto` set, the requested x, y are ignored and parts are packed in rows,
# each given a box from its pin extent plus room for the longest net label on each side.
_orig_add = Sheet.add
CH = 1.0          # label character width allowance, mm (labels are 1.0 mm text)


def _extent(sym):
    if isinstance(sym, tuple):
        pins = collect_pins(sym[1])
    else:
        pins = lib_symbol(sym)[1]
    pins = [p for p in pins if p["unit"] in (0, 1)] or [dict(x=0, y=0, ang=0)]
    xs = [p["x"] for p in pins]
    ys = [-p["y"] for p in pins]
    return min(xs), max(xs), min(ys), max(ys), pins


def _auto_add(self, ref, sym, x, y, nets, *a, **kw):
    st = getattr(self, "auto", None)
    if st is None:
        return _orig_add(self, ref, sym, x, y, nets, *a, **kw)
    x0, x1, y0, y1, pins = _extent(sym)
    lab = max([len(str(n)) for n in nets.values()] + [4]) * CH + 6
    w = (x1 - x0) + 2 * lab + 6
    h = (y1 - y0) + 12
    if st["x"] + w > st["xmax"]:
        st["x"], st["y"], st["row"] = st["x0"], st["y"] + st["row"] + 6, 0
    px = st["x"] + lab - x0 + 3
    py = st["y"] - y0 + 6
    st["x"] += w
    st["row"] = max(st["row"], h)
    st["ymax"] = max(st.get("ymax", 0), st["y"] + st["row"])
    return _orig_add(self, ref, sym, px, py, nets, *a, **kw)


Sheet.add = _auto_add


def auto(s, x0=20, y0=20, xmax=1150):
    s.auto = {"x0": x0, "x": x0, "y": y0, "row": 0, "xmax": xmax}
try:
    import axis_s_io                                             # noqa: E402
except ImportError:
    axis_s_io = None

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "hardware" / "kicad" / "vayu-axis"
LIB = ROOT / "hardware" / "kicad" / "lib"
EVD = ROOT / "docs" / "evidence" / "stage4"
DATE = "2026-12-16"
PROJECT = "vayu-axis"

SHEETS = [("01-power-input", "Power input, OR-ing, buck-boost, hold-up", axis_s_power.sheet_power),
          ("02-pol-rails", "Point-of-load rails and eFuses", axis_s_power.sheet_pol),
          ("03-som", "FET3588J-C SoM, boot and service", axis_s_som.sheet_som)]
if axis_s_io:
    SHEETS += axis_s_io.SHEETS

# pads with no symbol pin, by design
NOPIN = {"LM74800-Q1": {"13"}}
# nets where two pins of one IC are meant to share a net (supply pins, ties named in the sheet scripts)
SAME_IC_OK = re.compile(r"^(GND\w*|FGND\w*|NC|12V_SOM|5V\w*|3V3\w*|1V8\w*|2V5\w*|1V0\w*|VIN\w*|VS_\w|VCC_\w+|BANK|"
                        r"ISO\w*|VISO\w*|SW\w*|DO_LP|DO\d_T|DO_DIAG_EN|SE050_VCC|AI_SDA|HDMI_DDC_REF|VRECT_\w+|MID_\w|VBUS\w*|PG_\w+|RS485_\d_DE|.*_RE_DE|PU_\w+|FF_\w+|VDD\w*|CSA\w*|CSB\w*|PF_SNS)$")


def build(globals_):
    sheets = []
    axis_common.STAGE3_TODO.clear()
    _n[0] = 0
    for fname, title, fn in SHEETS:
        s = Sheet(f"Vayu Axis: {title}", globals_, paper="A0", project=PROJECT)
        if fname != "01-power-input":
            auto(s)
        fn(s)
        sheets.append((fname, title, s))
    return sheets


def fp_file(fp):
    lib, name = fp.split(":")
    if lib == "VayuAxis":
        return LIB / "vayu-axis.pretty" / f"{name}.kicad_mod"
    return KICAD_FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod"


def pads_of(path):
    return {m for m in re.findall(r'\(pad "([^"]*)"', path.read_text()) if m}


def sym_pins(s, libid):
    return {p["num"] for p in collect_pins(s.lib[libid]) if p["unit"] in (0, 1)}


def main():
    # pass 1: find nets used on more than one sheet
    first = build(set())
    where = {}
    for fname, _, s in first:
        for net in s.netlist():
            where.setdefault(net, set()).add(fname)
    globals_ = {n for n, f in where.items() if len(f) > 1}
    OUT.mkdir(parents=True, exist_ok=True)
    EVD.mkdir(parents=True, exist_ok=True)
    fails = 0
    # pass 2: build again with globals and hierarchical instance paths set
    _n[0] = 0
    axis_common.STAGE3_TODO.clear()
    final = []
    paths = {}
    root_uuid = _uid()
    blk_ids = [_uid() for _ in SHEETS]
    for (fname, title, fn), blk in zip(SHEETS, blk_ids):
        s = Sheet(f"Vayu Axis: {title}", globals_, paper="A0", project=PROJECT)
        s.inst_path = f"/{root_uuid}/{blk}"
        if fname != "01-power-input":
            auto(s)
        fn(s)
        if getattr(s, "auto", None) and s.auto.get("ymax", 0) > 820:
            print(f"warning  sch       {fname}: parts extend to y = {s.auto['ymax']:.0f} mm, beyond the A0 frame")
        final.append((fname, title, s, blk))
    comments = ("Vayu Axis Rev A0 main board", "Qynetic Labs Private Limited · qyneticlabs.com", "Confidential",
                "Generated by tools/kicad/gen_axis_sch.py: edit the scripts, not the sheets")
    for page, (fname, title, s, blk) in enumerate(final, start=2):
        txt = s.render("A0", DATE, comments)
        txt = txt.replace('  (sheet_instances (path "/" (page "1")))\n', "")
        (OUT / f"{fname}.kicad_sch").write_text(txt)
    root = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0")\n  (uuid {root_uuid})\n  (paper "A3")\n',
            f'  (title_block (title "Vayu Axis Rev A0 main board") (date "{DATE}") (rev "A0") (company "Qynetic Labs Private Limited")'
            + "".join(f' (comment {i + 1} {q(c)})' for i, c in enumerate(comments)) + ")\n", "  (lib_symbols)\n"]
    for page, (fname, title, s, blk) in enumerate(final, start=2):
        col, row = (page - 2) % 4, (page - 2) // 4
        x, y = 30 + col * 95, 40 + row * 60
        root.append(f'  (sheet (at {x} {y}) (size 80 40) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
                    f'    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {blk})\n'
                    f'    (property "Sheetname" {q(fname)} (at {x} {y - 0.7} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
                    f'    (property "Sheetfile" {q(fname + ".kicad_sch")} (at {x} {y + 40.6} 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
                    f'    (instances (project {q(PROJECT)} (path "/{root_uuid}" (page "{page}"))))\n  )\n')
        root.append(f'  (text {q(title)} (exclude_from_sim no) (at {x + 2} {y + 20} 0) (effects (font (size 2 2)) (justify left)) (uuid {_uid()}))\n')
    root.append(f'  (sheet_instances (path "/" (page "1")))\n)\n')
    (OUT / f"{PROJECT}.kicad_sch").write_text("".join(root))
    pro = {"meta": {"filename": f"{PROJECT}.kicad_pro", "version": 1}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[root_uuid, "Root"]] + [[blk, fname] for fname, _, _, blk in final], "erc": {"rule_severities": {}}}
    (OUT / f"{PROJECT}.kicad_pro").write_text(json.dumps(pro, indent=2))
    # project-local symbols (SoM connectors, placeholders, stock-footprint variants): written from the sheet scripts
    main = {}
    for _, _, s, _ in final:
        for libid, node in s.lib.items():
            if libid.startswith("VayuAxisMain:"):
                n = schlib.parse(dump(node))[0]
                n[1] = q(libid.split(":", 1)[1])
                main[libid] = n
    (OUT / "vayu-axis-main.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n'
        + "".join("  " + dump(n, 1) + "\n" for _, n in sorted(main.items())) + ")\n")
    tbl = "(sym_lib_table\n  (version 7)\n"
    stock = sorted({lid.split(":")[0] for _, _, s, _ in final for lid in s.lib} - {"VayuAxis", "VayuAxisMain"})
    for n in stock:
        tbl += f'  (lib (name "{n}") (type "KiCad") (uri "${{KICAD9_SYMBOL_DIR}}/{n}.kicad_sym") (options "") (descr ""))\n'
    tbl += '  (lib (name "VayuAxis") (type "KiCad") (uri "${KIPRJMOD}/../lib/vayu-axis.kicad_sym") (options "") (descr "Stage 3"))\n'
    tbl += '  (lib (name "VayuAxisMain") (type "KiCad") (uri "${KIPRJMOD}/vayu-axis-main.kicad_sym") (options "") (descr "Stage 4 project symbols"))\n)\n'
    (OUT / "sym-lib-table").write_text(tbl)
    ft = "(fp_lib_table\n  (version 7)\n"
    libs = sorted({p["fp"].split(":")[0] for _, _, s, _ in final for p in s.parts if p["fp"] and not p["fp"].startswith("VayuAxis:")})
    for n in libs:
        ft += f'  (lib (name "{n}") (type "KiCad") (uri "${{KICAD9_FOOTPRINT_DIR}}/{n}.pretty") (options "") (descr ""))\n'
    ft += '  (lib (name "VayuAxis") (type "KiCad") (uri "${KIPRJMOD}/../lib/vayu-axis.pretty") (options "") (descr "Stage 3"))\n)\n'
    (OUT / "fp-lib-table").write_text(ft)

    # ---- checks
    allparts = [(fname, s, p) for fname, _, s, _ in final for p in s.parts if not p["ref"].startswith("#")]
    refs = [p["ref"] for _, _, p in allparts]
    dup = sorted({r for r in refs if refs.count(r) > 1})
    if dup:
        fails += 1
        print(f"failed   sch       duplicate references: {dup}")
    nets = {}
    for fname, s, p in allparts + [(f, s, p) for f, _, s, _ in final for p in s.parts if p["ref"].startswith("#")]:
        for pin, n in p["nets"].items():
            if n != "NC":
                nets.setdefault(n, []).append(f'{p["ref"]}.{pin}')
    single = sorted(n for n, pins in nets.items() if len(pins) < 2)
    if single:
        fails += 1
        print(f"failed   sch       nets with one pin ({len(single)}): {', '.join(single)}")
    else:
        print(f"passed   sch       every net has two or more pins ({len(nets)} nets)")
    missing, mism = [], []
    for fname, s, p in allparts:
        if not p["fp"]:
            continue
        f = fp_file(p["fp"])
        if not f.exists():
            missing.append(f'{p["ref"]} {p["fp"]}')
            continue
        pins, pads = sym_pins(s, p["libid"]), pads_of(f)
        extra = pads - pins - NOPIN.get(p["libid"].split(":")[1], set())
        if pins - pads or extra:
            mism.append(f'{p["ref"]} ({p["libid"]} / {p["fp"]}): pins without pad {sorted(pins - pads)}, pads without pin {sorted(extra)}')
    if missing:
        fails += 1
        print(f"failed   sch       footprints not found ({len(missing)}): {'; '.join(missing)}")
    else:
        print("passed   sch       every footprint named resolves to a file")
    if mism:
        fails += 1
        print(f"failed   sch       pin/pad mismatch ({len(mism)}): " + " | ".join(mism))
    else:
        print("passed   sch       symbol pins equal footprint pads on every part with a footprint (exception: LM74800 pad 13)")
    nofp = sorted(p["ref"] for _, _, p in allparts if not p["fp"] and p.get("dnp") is not True)
    todo = set(axis_common.STAGE3_TODO)
    untracked = [r for r in nofp if r not in todo]
    if untracked:
        fails += 1
        print(f"failed   sch       parts without footprint and not on the Stage 3 list: {untracked}")
    else:
        print(f"warning  sch       {len(nofp)} parts wait for a Stage 3 footprint (all listed): {', '.join(nofp)}")
    shorts = []
    for n, pins in nets.items():
        if SAME_IC_OK.match(n):
            continue
        rs = [x.split(".")[0] for x in pins]
        d = {r for r in rs if rs.count(r) > 1 and re.match(r"^U\d", r)}
        if d:
            shorts.append(f"{n}: {sorted(d)}")
    if shorts:
        print(f"warning  sch       same-IC pins sharing a net (review each): {'; '.join(shorts)}")
    else:
        print("passed   sch       no IC has two signal pins on one net")
    import check_domains                                          # noqa: E402
    fails += 1 if check_domains.check([p for _, _, p in allparts]) else 0
    import check_isolation                                        # noqa: E402
    fails += 1 if check_isolation.check([p for _, _, p in allparts]) else 0
    lines = [f"{n}: {' '.join(sorted(pins))}" for n, pins in sorted(nets.items())]
    (EVD / "netlist.txt").write_text("\n".join(lines) + "\n")
    bom = ["ref\tvalue\tfootprint\tmpn\tdnp\tsheet"] + [
        f'{p["ref"]}\t{p["value"]}\t{p["fp"]}\t{p["mpn"]}\t{"DNP" if p["dnp"] else ""}\t{fname}' for fname, _, p in
        sorted(allparts, key=lambda t: (re.sub(r"\d", "", t[2]["ref"]), int(re.sub(r"\D", "", t[2]["ref"]) or 0)))]
    (EVD / "bom-draft.tsv").write_text("\n".join(bom) + "\n")
    (EVD / "stage3-todo.tsv").write_text("ref\tpart\tneeded\n" + "".join(
        f"{r}\t{m}\t{n}\n" for r, (m, n) in sorted(axis_common.STAGE3_TODO.items())))
    print(f"passed   sch       {len(final)} sheets, {len(allparts)} parts, {len(globals_)} global nets written to {OUT.relative_to(ROOT)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
