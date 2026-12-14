#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Power test board placement report: straight-line span of the gate-drive, sense and switch nets, hot-loop
distances, and which side of each SON-8 FET faces where. Run in kicad/kicad:9.0.9 after gen_power_tb_pcb.py."""
import pcbnew,math,itertools
MM=1e6
b = pcbnew.LoadBoard('hardware/kicad/vayu-axis-power-tb/vayu-axis-power-tb.kicad_pcb')
def pads(net): return [(p.GetParentFootprint().GetReference()+'.'+p.GetNumber(),p.GetPosition()) for p in b.GetPads() if p.GetNetname().lstrip('/')==net]
for n in ['HO1','LO1','HO2','LO2','HB1','HB2','CSA','CSB','FB_BB','GATE_CH','G_DMP','HG_A','DG_A','HG_B','DG_B','SW_3V3']:
    P=pads(n); d=max(math.dist((a[1].x,a[1].y),(c[1].x,c[1].y)) for a,c in itertools.combinations(P,2))/MM if len(P)>1 else 0
    print(f"{n:8s} span {d:5.1f} mm  {' '.join(x for x,_ in P)}")
def c(r): p=b.FindFootprintByReference(r).GetPosition(); return p.x/MM,p.y/MM
print('buck hot loop C33..C36 to Q10/Q11 centre:', round(math.dist(c('C35'),c('Q10')),1), round(math.dist(c('C35'),c('Q11')),1))
print('boost hot loop C50..C53 to Q12/Q13 centre:', round(math.dist(c('C51'),c('Q12')),1), round(math.dist(c('C52'),c('Q13')),1))
for r in ['Q1','Q2','Q3','Q4','Q10','Q11','Q12','Q13','Q20','Q30','Q31']:
    f=b.FindFootprintByReference(r); c=f.GetPosition()
    side=lambda n: [p for p in f.Pads() if p.GetNumber()==n][0].GetPosition()
    dp=[p.GetPosition() for p in f.Pads() if p.GetNumber() in ('5','6','7','8')]
    d=pcbnew.VECTOR2I(sum(p.x for p in dp)//len(dp), sum(p.y for p in dp)//len(dp)); s=side('2'); g=side('4')
    dirn=lambda p: ('left' if p.x<c.x-MM else 'right' if p.x>c.x+MM else '')+('up' if p.y<c.y-MM else 'down' if p.y>c.y+MM else '')
    print(r, 'drain', dirn(d), [p.GetNetname() for p in f.Pads() if p.GetNumber()=='5'][0], '| source', dirn(s), [p.GetNetname() for p in f.Pads() if p.GetNumber()=='2'][0], '| gate', dirn(g))
