# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Power test board copper plan, shared by gen_power_tb_pcb.py (placement keeps small parts out of the pours)
and route_power_tb.py (makes the zones). Coordinates in mm from the board's top-left corner.

High-current paths are copper pours on F.Cu, drawn per net so that gate pins stay outside them (a gate pad inside
another net's pour could not be reached). Each SMD hot loop closes across its FET pair:
  buck  input ceramics C33-C36: VIN_OR pad up into the Q10 drain pour, GND pad down into the Q11 source pour
  boost output ceramics C50-C53: 12V_SOM pad up into the Q12 drain pour, GND pad down into the Q13 source pour
In1 is a solid GND plane. In2 carries VIN_OR, 12V_SOM and BANK planes with GND elsewhere. B.Cu is the routing
layer and gets a GND pour after routing; F.Cu gets a GND pour in all remaining space after routing.
"""


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _inputs():
    z = []
    for dy, k in ((0, "A"), (35, "B")):
        z += [
            (f"/VIN_{k}_T", "F.Cu", 3, [(3.0, 8.5 + dy), (20.7, 8.5 + dy), (20.7, 15.6 + dy), (16.6, 15.6 + dy),
                                         (16.6, 19.4 + dy), (3.0, 19.4 + dy)]),            # lug to fuse, clear of the TVS
            (f"/VIN_{k}_F", "F.Cu", 4, rect(21.0, 8.6 + dy, 37.0, 16.6 + dy)),         # fuse, HGATE FET drain
            (f"/VIN_{k}_F", "F.Cu", 5, rect(17.0, 16.0 + dy, 23.2, 23.0 + dy)),        # TVS
            # source to source, stepped so both gate pads stay outside
            (f"/MID_{k}", "F.Cu", 4, [(37.6, 10.85 + dy), (43.0, 10.85 + dy), (43.0, 8.6 + dy), (48.4, 8.6 + dy),
                                       (48.4, 13.25 + dy), (43.0, 13.25 + dy), (43.0, 15.4 + dy), (37.6, 15.4 + dy)]),
        ]
    return z


# (net, layer, priority, polygon)
PRE_ROUTE = _inputs() + [
    ("VIN_OR", "F.Cu", 4, rect(49.6, 8.6, 75.2, 15.9)),          # Q2 drain to C30
    ("VIN_OR", "F.Cu", 4, rect(49.6, 43.0, 75.2, 50.4)),         # Q4 drain to C32
    ("VIN_OR", "F.Cu", 4, rect(74.6, 3.0, 95.0, 12.9)),          # C33-C36 top pads, Q10 drain
    ("GND", "F.Cu", 4, rect(76.0, 14.2, 92.2, 19.75)),           # C33-C36 bottom pads, Q11 source (LO1 pad below)
    ("/SW1", "F.Cu", 4, rect(95.9, 7.8, 99.0, 15.6)),            # Q10 source (HO1 pad above); overlaps the pour below
    ("/SW1", "F.Cu", 4, rect(93.0, 15.0, 104.6, 21.0)),          # Q11 drain to R50 pin 1
    ("/LX1", "F.Cu", 4, rect(100.4, 7.6, 112.2, 11.95)),         # R50 pin 4 to L1
    ("/LX1", "F.Cu", 4, rect(107.6, 7.6, 112.2, 18.6)),          # the whole of L1 pin 1, clear of the R50 tap vias
    ("/SW2", "F.Cu", 4, rect(114.5, 5.5, 122.0, 10.35)),         # L1 to Q12 source (HO2 pad below)
    ("/SW2", "F.Cu", 4, rect(114.5, 15.9, 125.0, 21.0)),         # L1 to Q13 drain
    ("/SW2", "F.Cu", 4, rect(114.5, 5.5, 118.2, 21.0)),          # the whole of L1 pin 2, joins both SW2 pours
    ("12V_SOM", "F.Cu", 4, rect(123.0, 3.0, 150.5, 13.6)),       # Q12 drain, C50-C53 top pads, C54
    ("12V_SOM", "F.Cu", 4, rect(143.5, 13.0, 148.6, 23.5)),      # down to C55 pin 1
    ("GND", "F.Cu", 4, [(125.8, 17.3), (128.2, 17.3), (128.2, 14.5), (141.3, 14.5), (141.3, 21.5), (125.8, 21.5)]),
    # dump switch: common source, BANK side down to C83, VIN_OR side
    ("/SRC_DMP", "F.Cu", 4, [(91.4, 71.5), (95.0, 71.5), (95.0, 75.25), (93.3, 75.25), (93.3, 81.6), (95.0, 81.6),
                             (95.0, 85.25), (91.4, 85.25)]),
    ("/BANK", "F.Cu", 4, rect(96.6, 70.6, 104.6, 78.0)),      # overlaps the strip below by 0.6 mm
    ("/BANK", "F.Cu", 4, rect(101.2, 77.4, 104.6, 103.0)),
    ("/BANK", "F.Cu", 4, rect(98.4, 98.6, 104.6, 103.4)),
    ("VIN_OR", "F.Cu", 4, rect(96.5, 80.9, 100.8, 89.2)),     # Q31 drain; strip below it for the plane vias
    # planes
    ("GND", "In1.Cu", 1, rect(0.5, 0.5, 164.5, 111.5)),
    ("VIN_OR", "In2.Cu", 3, rect(43.0, 2.0, 102.0, 88.6)),     # from x 43: under the U1/U2 VIN_OR pins
    ("12V_SOM", "In2.Cu", 3, rect(102.5, 2.0, 164.5, 68.0)),
    ("/BANK", "In2.Cu", 3, rect(36.0, 89.0, 141.0, 111.5)),
    ("GND", "In2.Cu", 1, rect(0.5, 0.5, 164.5, 111.5)),
]

POST_ROUTE = [
    ("GND", "F.Cu", 0, rect(0.5, 0.5, 164.5, 111.5)),
    ("GND", "B.Cu", 0, rect(0.5, 0.5, 164.5, 111.5)),
]

# nets that must reach every one of their pads listed here through a pour (checked after the fill)
POUR_PADS = {
    "/VIN_A_T": ["J1.1", "F1.1"], "/VIN_B_T": ["J3.1", "F2.1"],
    "/VIN_A_F": ["F1.2", "D1.1", "Q1.5"], "/VIN_B_F": ["F2.2", "D2.1", "Q3.5"],
    "/MID_A": ["Q1.1", "Q2.1"], "/MID_B": ["Q3.1", "Q4.1"],
    "VIN_OR": ["Q2.5", "Q4.5", "C30.1", "C32.1", "C33.1", "C34.1", "C35.1", "C36.1", "Q10.5", "Q31.5"],
    "/SW1": ["Q10.1", "Q11.5", "R50.1"], "/LX1": ["R50.4", "L1.1"], "/SW2": ["L1.2", "Q12.1", "Q13.5"],
    "12V_SOM": ["Q12.5", "C50.1", "C51.1", "C52.1", "C53.1", "C54.1", "C55.1", "J5.1"],
    "GND": ["C33.2", "C34.2", "C35.2", "C36.2", "Q11.1", "Q13.1", "C50.2", "C51.2", "C52.2", "C53.2", "J2.1", "J4.1", "J6.1"],
    "/SRC_DMP": ["Q30.1", "Q31.1"], "/BANK": ["Q30.5", "C80.1", "C81.1", "C82.1", "C83.1", "C84.1"],
}


def keepouts():
    """Bounding boxes of the F.Cu pre-route pours: greedy placement keeps small parts out of them."""
    out = []
    for net, layer, _, poly in PRE_ROUTE:
        if layer == "F.Cu":
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            out.append((min(xs), min(ys), max(xs), max(ys)))
    return out
