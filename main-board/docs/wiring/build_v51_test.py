#!/usr/bin/env python3
"""Bench sheet: controller board V0 to main board V5.1, by wire colour.

Same colours as the V6.0 umbilical (build_wiring.py). Pin numbers are from
the two boards' netlists, as drawn in simb3-spark docs/controller-v0/
umbilical-wiring.png. Writes wiring-v51-test.html next to this file.
"""
import os
import build_wiring as bw
from build_wiring import T, box, wire, wlabel, W

bw.BENCH = True


def plug(px, py, side):
    """4-way Mini-Fit Jr plug, wire side, latch up. side 'L': wires leave to the right. Returns svg, {key: (x, y)}"""
    cs = 72
    o = f'<rect x="{px+cs-36}" y="{py-28}" width="72" height="28" rx="4" fill="#9aa0a6" stroke="#111" stroke-width="2"/>' + T(px + cs, py - 11, 'LATCH', 12.5, 'bold', 'middle')
    o += f'<rect x="{px-12}" y="{py-6}" width="{2*cs+24}" height="{2*cs+18}" rx="8" fill="#c9ccd1" stroke="#111" stroke-width="2.5"/>'
    pts = {}
    for num, cx, cy, key, nm in (('4', 0, 0, 'ua', 'A'), ('3', 1, 0, 'ub', 'B'), ('2', 0, 1, 'ugnd', 'GND'), ('1', 1, 1, 'u12', '12V')):
        x = px + cx * cs + 4; y = py + cy * cs + 4
        o += f'<rect x="{x}" y="{y}" width="{cs-8}" height="{cs-8}" rx="6" fill="#fff" stroke="#111" stroke-width="{4.5 if num == "1" else 2}"/>'
        o += T(x + 6, y + 59, num, 23, 'bold') + T(x + 27, y + 59, nm, 15, 'bold')
        o += T(x + 4, y + 37, W[key][4], 10, 'bold') if side == 'L' else T(x + cs - 12, y + 37, W[key][4], 10, 'bold', 'end')
        if side == 'L': pts[key] = (x + 55, y + (13 if cx == 0 else 31))
        else:           pts[key] = (x + 9, y + (13 if cx == 1 else 31))
    return o, pts


def sheet():
    o = bw.colour_strip()
    lane = {'ua': 262, 'ub': 304, 'ugnd': 356, 'u12': 398}
    # controller end
    o += T(40, 196, 'CONTROLLER BOARD V0', 18, 'bold') + T(40, 213, 'Main-board connector J1', 13, 'bold') + T(40, 228, 'Molex 39-01-2040. WIRE side, latch UP', 12, 'bold', fill='#b00020')
    lp, lpt = plug(52, 268, 'L'); rp, rpt = plug(892, 268, 'R')
    o += T(1060, 196, 'MAIN BOARD V5.1', 18, 'bold', 'end') + T(1060, 213, 'AIRMAR connector J9', 13, 'bold', 'end') + T(1060, 228, 'Same plug. WIRE side, latch UP', 12, 'bold', 'end', '#b00020')
    wires = ''
    for key in ('ua', 'ub', 'ugnd', 'u12'):
        (x0, y0), (x1, y1), ly = lpt[key], rpt[key], lane[key]
        wires += wire(f'M{x0},{y0} L210,{y0} C240,{y0} 240,{ly} 270,{ly} L830,{ly} C860,{ly} 860,{y1} 884,{y1} L{x1},{y1}', key)
        wires += f'<circle cx="{x0}" cy="{y0}" r="6.5" fill="#111"/><circle cx="{x1}" cy="{y1}" r="6.5" fill="#111"/>'
    o += lp + rp + wires
    names = {'ua': '4  A', 'ub': '3  B', 'ugnd': '2  GND', 'u12': '1  12V'}
    for key in lane: o += wlabel(550, lane[key], key, names[key], 14)
    o += T(550, 440, 'Straight through: pin 1 to pin 1. A to A, B to B.', 13.5, 'bold', 'middle')
    o += T(550, 458, '12 V comes FROM the main board. Data goes TO the main board.', 12.5, a='middle')
    # battery to the main board
    by = 478
    o += box(40, by, 170, 86, '#fff4d6', '#111', 2.5) + T(54, by + 26, 'BATTERY PACK', 16, 'bold') + T(54, by + 44, '18 V nominal', 13)
    o += T(190, by + 38, '+', 34, 'bold', 'middle', '#d32f2f') + T(190, by + 74, '−', 34, 'bold', 'middle')
    o += box(820, by, 240, 86, '#e8f0fb', '#111', 2.5) + T(1046, by + 34, 'MAIN BOARD V5.1', 14, 'bold', 'end') + T(1046, by + 52, 'BATTERY', 12.5, 'bold', 'end') + T(1046, by + 68, 'connector J8', 12.5, a='end')
    o += T(834, by + 33, 'pin 2  +', 15, 'bold') + T(834, by + 71, 'pin 1  GND', 15, 'bold')
    o += wire(f'M212,{by+28} L820,{by+28}', 'm+') + wire(f'M212,{by+66} L820,{by+66}', 'm-')
    o += wlabel(516, by + 28, 'm+', 'BATTERY +', 14) + wlabel(516, by + 66, 'm-', 'BATTERY −', 14)
    o += T(550, by + 104, 'The battery goes ONLY to the main board. Never onto the 4-pin plugs: the controller board is limited to 16 V.', 12.8, 'bold', 'middle', '#b00020')
    o += T(550, by + 121, 'J8 (battery) and J10 (power switch) on the main board are identical 2-pin connectors: read the label.', 12.5, a='middle')
    # table
    rows = [('u12', 'controller 12 V', 'J1 pin 1', 'J9 AIRMAR pin 1'), ('ugnd', 'controller ground', 'J1 pin 2', 'J9 AIRMAR pin 2'),
            ('ub', 'B', 'J1 pin 3', 'J9 AIRMAR pin 3'), ('ua', 'A', 'J1 pin 4', 'J9 AIRMAR pin 4'),
            ('m+', 'battery +', 'not connected', 'J8 BATTERY pin 2'), ('m-', 'battery −', 'not connected', 'J8 BATTERY pin 1')]
    ty = 612
    o += box(30, ty, 1040, 194, '#f4f6f8')
    for x, h in ((96, 'WIRE'), (270, 'SIGNAL'), (520, 'CONTROLLER BOARD'), (800, 'MAIN BOARD V5.1')): o += T(x, ty + 22, h, 13, 'bold', fill='#333')
    o += f'<line x1="42" y1="{ty+30}" x2="1058" y2="{ty+30}" stroke="#111" stroke-width="1.5"/>'
    for i, (key, sig, a, b) in enumerate(rows):
        y = ty + 54 + i * 27
        o += f'<rect x="44" y="{y-16}" width="40" height="20" fill="{W[key][5]}" stroke="#111" stroke-width="2"/>'
        o += T(96, y, W[key][4], 17, 'bold') + T(270, y, sig, 16) + T(520, y, a, 16, fill='#111' if a != 'not connected' else '#777') + T(800, y, b, 17, 'bold')
    out = bw.sheet('V5', 'CONTROLLER BOARD TO MAIN BOARD V5.1', 'Test hook-up: the main board powers the controller board and listens to it. Same colours as the V6.0 umbilical.', o)
    out = out.replace('SIMB3 MAIN BOARD V6.0', 'CONTROLLER V0 + MAIN V5.1')
    return out.replace('Dashed core and a blank on a wire = its colour is not established yet: write it in. Line colours show the SIGNAL, not the insulation, unless the label names a colour.',
                       'Pin numbers from the two boards\' netlists. Colours follow the V6.0 umbilical: Tensility 30-00531.')


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    html = ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n<title>SIMB3 controller board to main board V5.1</title>\n'
            f'<style>{bw.CSS}</style></head><body>\n{sheet()}\n</body></html>\n')
    open(os.path.join(here, 'wiring-v51-test.html'), 'w').write(html)
    print('wrote wiring-v51-test.html')
