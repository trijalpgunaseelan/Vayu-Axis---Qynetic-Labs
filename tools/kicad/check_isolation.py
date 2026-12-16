# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Isolation-barrier check for the 8 isolated groups (architecture sec. 5, Stage 4).

Every part is taken to join all of its nets, except the parts that are the barrier: digital isolators, isolated
DC/DCs, transformers and the magjack. If the barrier is intact, the logic ground and each group's ground fall into
separate connected groups of nets. A resistor, capacitor, TVS or IC placed across a barrier by mistake merges them.
The check also lists the nets on each side of every barrier part, so a part whose two sides land in the same
domain is caught.
Output lines: <status> <subsystem> <message>
"""

BARRIER_SYMS = {"ISO7721", "ISO1430", "ISO7742", "ISO1640", "ISO1228", "UCC12050", "ZA9368", "RJ45_GbE_MagJack"}
GROUNDS = ["GND", "GNDISO_CANA", "GNDISO_CANB", "GNDISO_R485A", "GNDISO_R485B", "GNDISO_R232", "FGND_DI", "FGND_DO",
           "FGND_AIN"]


def check(parts):
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    barrier = []
    for p in parts:
        sym = p["libid"].split(":")[1]
        nets = [n for n in p["nets"].values() if n != "NC"]
        if sym in BARRIER_SYMS:
            barrier.append(p)
            for n in nets:
                find(n)
            continue
        for n in nets[1:]:
            union(nets[0], n)
    dom = {g: find(g) for g in GROUNDS}
    fails = []
    for i, a in enumerate(GROUNDS):
        for b in GROUNDS[i + 1:]:
            if dom[a] == dom[b]:
                fails.append(f"{a} and {b} are joined")
    # each barrier part must touch at least two domains (its two sides)
    for p in barrier:
        doms = {find(n) for n in p["nets"].values() if n != "NC"}
        grounds = {g for g in GROUNDS if dom[g] in doms}
        if len(grounds) < 2 and p["libid"].split(":")[1] != "RJ45_GbE_MagJack":
            fails.append(f"{p['ref']} {p['value']} touches one domain only ({sorted(grounds)})")
    if fails:
        print(f"failed   isolation {len(fails)} barrier faults: " + "; ".join(fails))
    else:
        print(f"passed   isolation {len(GROUNDS)} ground domains stay separate across {len(barrier)} barrier parts; "
              f"every isolator and isolated supply spans two domains")
    return len(fails)
