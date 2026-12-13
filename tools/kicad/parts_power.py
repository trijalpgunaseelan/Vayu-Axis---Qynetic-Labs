# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Custom symbols for the Vayu Axis power front end.

Each pin table is transcribed from the vendor datasheet table named beside it (PDFs in
hardware/datasheets/). Footprints are assigned in Stage 3 from the vendor package drawings;
until then the Footprint field carries the package name only.
Pin types: supply inputs power_in, internal regulator outputs power_out, open-drain open_collector.
Analog outputs that the datasheet allows to be tied to a rail when unused (LM5177 IMONOUT, TPS48110 IMON)
are typed passive so that the tie does not read as an output driving a supply.
"""
from schlib import custom_symbol

I, O, B, P, PW, PO, OC, NCx = "input", "output", "bidirectional", "passive", "power_in", "power_out", "open_collector", "no_connect"

# TI LM74800-Q1, SNOSD95C Table 6-1, DRR WSON-12. Thermal pad RTN: leave floating (Table 6-1), no pin.
LM74800 = ("VayuAxis:LM74800-Q1", custom_symbol("LM74800-Q1", "U", [
    ("10", "VS", PW), ("11", "CAP", P), ("6", "EN/UVLO", I), ("3", "VSNS", I), ("4", "SW", P), ("5", "OV", I), ("7", "GND", PW)], [
    ("1", "DGATE", O), ("2", "A", I), ("12", "C", I), ("8", "HGATE", O), ("9", "OUT", I)],
    "", "hardware/datasheets/ti/LM7480-Q1.pdf"))

# TI LM5177, SNVSBU4F Table 4-1, DCP HTSSOP-38. PowerPAD = AGND (Table 4-1) as pin 39.
LM5177 = ("VayuAxis:LM5177", custom_symbol("LM5177", "U", [
    ("3", "VIN", PW), ("1", "BIAS", PW), ("4", "EN/UVLO", I), ("12", "MODE", I), ("11", "SYNC", I), ("10", "DTRK", I),
    ("13", "CFG", P), ("15", "RT", P), ("14", "SLOPE", P), ("16", "SS/ATRK", P), ("18", "COMP", O), ("19", "FB", I),
    ("20", "VOUT", I), ("23", "ISNSP", I), ("22", "ISNSN", I), ("6", "IMONOUT", P), ("7", "nFLT", OC),
    ("31", "VCC", PO), ("17", "AGND", PW), ("30", "PGND", PW), ("39", "PAD", PW)], [
    ("35", "HB1", P), ("34", "HO1", O), ("36", "SW1", P), ("32", "LO1", O), ("37", "CSA", I), ("38", "CSB", I),
    ("26", "HB2", P), ("27", "HO2", O), ("25", "SW2", P), ("29", "LO2", O), ("8", "HO1_LL", O), ("9", "HO2_LL", O),
    ("2", "NC", NCx), ("5", "NC", NCx), ("21", "NC", NCx), ("24", "NC", NCx), ("28", "NC", NCx), ("33", "NC", NCx)],
    "", "hardware/datasheets/ti/LM5177.pdf", body_w=25.4))

# TI LM5156, SNVSBI6 Table 7-1, DSS WSON-12. Exposed pad = GND as pin 13.
LM5156 = ("VayuAxis:LM5156", custom_symbol("LM5156", "U", [
    ("1", "BIAS", PW), ("12", "UVLO/SYNC/EN", I), ("7", "DITHOFF", I), ("8", "FB", I), ("9", "SS", P),
    ("10", "RT", P), ("6", "COMP", O), ("4", "GND", PW), ("13", "PAD", PW)], [
    ("2", "VCC", PO), ("3", "GATE", O), ("5", "CS", I), ("11", "PGOOD", OC)],
    "", "hardware/datasheets/ti/LM5156.pdf"))

# TI TPS48110-Q1, SLUSEE5E Table 5-1, DGX VSSOP-19 (pin 16 absent; pin 11 N.C.)
TPS48110 = ("VayuAxis:TPS48110-Q1", custom_symbol("TPS48110-Q1", "U", [
    ("20", "VS", PW), ("1", "EN/UVLO", I), ("2", "OV", I), ("3", "INP", I), ("18", "CS+", I), ("17", "CS-", I),
    ("19", "ISCP", I), ("8", "IWRN", I), ("9", "TMR", P), ("10", "DIODE", P), ("6", "GND", PW)], [
    ("12", "BST", P), ("15", "PU", O), ("14", "PD", O), ("13", "SRC", P), ("7", "IMON", P),
    ("4", "FLT_T", OC), ("5", "FLT_I", OC), ("11", "N.C.", NCx)],
    "", "hardware/datasheets/ti/TPS4811-Q1.pdf"))

# TI TPS3700, SBVS210 Pin Functions, DDC SOT-23-6
TPS3700 = ("VayuAxis:TPS3700", custom_symbol("TPS3700", "U", [
    ("5", "VDD", PW), ("3", "INA+", I), ("4", "INB-", I), ("2", "GND", PW)], [
    ("1", "OUTA", OC), ("6", "OUTB", OC)],
    "", "hardware/datasheets/ti/TPS3700.pdf", body_w=15.24))

# N-channel MOSFET in 5 x 6 mm SON-8: S 1-3, G 4, D 5-8.
#   TI CSD19532Q5B SLPS414B pin diagram (S 1,2,3; G 4; D 5-8); Infineon BSC070N10LS5 Rev 2.0 (pin 1-3 S, 4 G, 5-8 D)
NMOS_SON8 = ("VayuAxis:NMOS_SON8", custom_symbol("NMOS_SON8", "Q", [
    ("4", "G", I), ("1", "S", P), ("2", "S", P), ("3", "S", P)], [
    ("5", "D", P), ("6", "D", P), ("7", "D", P), ("8", "D", P)],
    "", "", body_w=12.7))
