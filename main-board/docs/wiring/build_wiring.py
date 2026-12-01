#!/usr/bin/env python3
"""Builds wiring.html and wiring-table.md for the SIMB3 main board V6.0.   Run:  python3 build_wiring.py

EDIT THE TABLES BELOW, then run this again. Nothing else needs changing.
Each wire row is:
  key, signal, from (connector, pin), to (connector, pin), WIRE COLOUR NAME, drawing colour, gauge, note, source
WIRE COLOUR NAME = None means "not established": the wire is drawn with a dashed core, its label carries a blank to
write the colour in, and the sheet shows a TO CONFIRM banner. Put the real insulation colour name there (for example
'RED') and set the drawing colour to match, and the dashes, blanks and banner go away.
"""
import html, os

# ============================ 1. UMBILICAL CABLE: CHANGE THE COLOURS HERE ============================
# ONE cable runs between the hull and the head: Tensility 30-00531 (DigiKey 839-30-00531-ND), ten 24 AWG conductors:
# black, white, red, yellow, blue, green, orange, purple, gray, brown (Tensility drawing 30-00531 rev A1).
# It carries SIX wires: the main battery pair and the controller board's 12 V, ground, A and B.
# Assignment decided 2026-11-18 (Cameron left the choice to us; it replaces the four-wire assignment of 2026-11-17).
# Red and black are the battery because that is what a tired person assumes is the main supply.
# No earlier drawing assigned wire colours for this cable. To change the assignment, change it HERE and run this file.
CABLE = dict(part='Tensility 30-00531 (DigiKey 839-30-00531-ND)',
             gauge='24 AWG',
             strip=None,     # strip length at the screw terminals, e.g. '0.2 in (5 mm)'   (None = to confirm)
             length=None)    # cut length, e.g. '80 in'
SPARES = ['WHITE', 'YELLOW', 'PURPLE', 'GRAY']     # not connected at either end
SPARE_RULE = 'cut back flush with the jacket and covered with heat-shrink, at BOTH ends'
UMBILICAL = [
 # key     signal                hull end                         head end (main board)           COLOUR   drawn as   gauge  note, sources
 ('m+',   'MAIN + (battery, 9 to 18 V)', ('Battery connector (2-way Molex receptacle on the umbilical)', 'cavity AWAY from the latch'), ('J101 MAIN', '+ (pin 1)'), 'RED', '#d32f2f', '24 AWG',
  '18 V maximum. Connect the pack end last.', 'N1 B1 H1 T1'),
 ('m-',   'MAIN - (battery minus)',      ('Battery connector (2-way Molex receptacle on the umbilical)', 'cavity NEXT TO the latch (house convention)'), ('J101 MAIN', '- (pin 2)'), 'BLACK', '#111111', '24 AWG',
  'Battery minus. Board ground at the head.', 'N1 B1 T1'),
 ('u12',  'Controller 12V (switched)',   ('Controller J1 MAIN', '1'), ('J9 CONTROLLER', '12V (pin 1)'), 'ORANGE', '#ef6c00', '24 AWG',
  'Power DOWN from the main board to the controller.', 'N1 B1 C1 U1 T1'),
 ('ugnd', 'Controller GND',              ('Controller J1 MAIN', '2'), ('J9 CONTROLLER', 'GND (pin 2)'), 'BROWN', '#795548', '24 AWG',
  'The controller board\'s ONLY ground. No separate tie to battery minus in the hull.', 'N1 B1 C1 U1 T1'),
 ('ub',   'B (RS-485)',                  ('Controller J1 MAIN', '3'), ('J9 CONTROLLER', 'B (pin 3)'),   'BLUE', '#1565c0', '24 AWG',
  'Data UP. B to B, straight through.', 'N1 B1 C1 U1 T1'),
 ('ua',   'A (RS-485)',                  ('Controller J1 MAIN', '4'), ('J9 CONTROLLER', 'A (pin 4)'),   'GREEN', '#2e7d32', '24 AWG',
  'Data UP. A to A, straight through.', 'N1 B1 C1 U1 T1'),
]
# ============================ 2. THE OTHER HARNESSES ============================
POWER = [
 ('b+', 'BKUP +  (9 V)',       ('9 V lithium backup battery', '+'), ('J102 BKUP', '+ (pin 1)'), None, '#d32f2f', None,
  '', 'N1 B1 H1'),
 ('b-', 'BKUP -',              ('9 V lithium backup battery', '-'), ('J102 BKUP', '- (pin 2)'), None, '#111111', None,
  'Board ground.', 'N1 B1'),
 ('s1', 'SWITCH (either wire)', ('Panel switch', 'tab 1, 0.110 in'), ('J110 SWITCH', 'pin 1'), None, '#6a1b9a', None,
  'No polarity. In series with the whole board supply.', 'N1 B1 S1'),
 ('s2', 'SWITCH (either wire)', ('Panel switch', 'tab 2, 0.110 in'), ('J110 SWITCH', 'pin 2'), None, '#6a1b9a', None,
  'No polarity.', 'N1 B1 S1'),
]
SENSORS = [
 ('xv', 'V+ (5 V)',          ('Maxbotix MB7374', 'V+ (pin 6)'),  ('J104 MAXBOTIX', 'V+ (pin 1)'),  None, '#d32f2f', None,
  '5 V by default (jumper MAXB 5V/3V3).', 'N1 B1 D1 S2'),
 ('xt', 'TX (serial out)',   ('Maxbotix MB7374', 'Pin 5'),       ('J104 MAXBOTIX', 'TX (pin 2)'),  None, '#f9a825', None,
  'Sensor serial output to the board.', 'N1 B1 D1 S2'),
 ('xp', 'P4 (start/stop)',   ('Maxbotix MB7374', 'Pin 4'),       ('J104 MAXBOTIX', 'P4 (pin 3)'),  None, '#6a1b9a', None,
  'Reserved. Goes nowhere on the board. Sensor ranges on its own with pin 4 open.', 'N1 B1 D1 S2'),
 ('xg', 'GND',               ('Maxbotix MB7374', 'GND (pin 7)'), ('J104 MAXBOTIX', 'GND (pin 4)'), None, '#111111', None,
  '', 'N1 B1 D1 S2'),
 ('l+', 'LED +',             ('Both blue LEDs', 'anode (+)'),    ('J105 LED', '+ (pin 1)'),        None, '#d32f2f', None,
  '5 V through 47 ohm on the board. No resistor in the cable.', 'N1 B1 S3'),
 ('l-', 'LED -  (SWITCHED, NOT GROUND)', ('Both blue LEDs', 'cathode (-)'), ('J105 LED', '- (pin 2)'), None, '#1565c0', None,
  'Switched by the board. Never join it to ground or to another cable.', 'N1 B1 S3'),
 ('t3', '3V3 (string power)', ('Top temperature string', 'power'), ('J17 TOP STRING', '3V3 (pin 1)'), None, '#d32f2f', None,
  'Switched 3.3 V.', 'N1 B1 S4'),
 ('ta', 'A, or one-wire DATA', ('Top temperature string', 'A, or DATA'), ('J17 TOP STRING', 'A (pin 2)'), None, '#2e7d32', None,
  'One-wire data (as delivered) or RS-485 A: chosen by solder jumper OW/485.', 'N1 B1 S4'),
 ('tb', 'B (RS-485 only)',    ('Top temperature string', 'B'),    ('J17 TOP STRING', 'B (pin 3)'),  None, '#1565c0', None,
  'Leave EMPTY for a one-wire string.', 'N1 B1 S4'),
 ('tg', 'GND',                ('Top temperature string', 'ground'), ('J17 TOP STRING', 'GND (pin 4)'), None, '#111111', None,
  '', 'N1 B1 S4'),
 ('p0', 'Pyranometer 1 +',    ('Incident (up-looking) pyranometer', '+'), ('J1 PYRANOMETER', 'A0 (pin 4)'), None, '#d32f2f', None,
  'Pairing A0/A1 is from the legacy firmware: confirm for V6.0.', 'N1 B1 F1'),
 ('p1', 'Pyranometer 1 -',    ('Incident (up-looking) pyranometer', '-'), ('J1 PYRANOMETER', 'A1 (pin 3)'), None, '#111111', None,
  '', 'N1 B1 F1'),
 ('p2', 'Pyranometer 2 +',    ('Reflected (down-looking) pyranometer', '+'), ('J1 PYRANOMETER', 'A2 (pin 2)'), None, '#d32f2f', None,
  'Pairing A2/A3 is from the legacy firmware: confirm for V6.0.', 'N1 B1 F1'),
 ('p3', 'Pyranometer 2 -',    ('Reflected (down-looking) pyranometer', '-'), ('J1 PYRANOMETER', 'A3 (pin 1)'), None, '#111111', None,
  '', 'N1 B1 F1'),
]
RF = [
 ('r1', 'RF: Iridium + GPS antenna', ('Antenna', 'coax, SMA plug'), ('J12 SAT/GPS ANT', 'SMA'), 'coax', '#8d6e63', 'n/a (coax)',
  'One antenna serves the modem and the GPS through the on-board switch.', 'N1 B1'),
 ('r2', 'RF: Iridium modem',  ('Iridium 9603N', 'its own U.FL socket'), ('J14 ANT ALT', 'U.FL'), 'U.FL jumper', '#8d6e63', 'n/a (coax)',
  'Short U.FL to U.FL jumper. Without it the modem has no antenna.', 'N1 B1'),
]
BENCH = [
 ('q1', 'GND',   ('Qwiic device', 'GND'),   ('J111 QWIIC I2C', 'pin 1'), 'BLACK (standard Qwiic cable)',  '#111111', 'ready-made', 'Check your cable.', 'N1 B1 S5'),
 ('q2', '3.3 V (switched)', ('Qwiic device', '3V3'), ('J111 QWIIC I2C', 'pin 2'), 'RED (standard Qwiic cable)', '#d32f2f', 'ready-made', 'Live only while firmware has the switched 3.3 V rail on.', 'N1 B1 S5'),
 ('q3', 'SDA',   ('Qwiic device', 'SDA'),   ('J111 QWIIC I2C', 'pin 3'), 'BLUE (standard Qwiic cable)',   '#1565c0', 'ready-made', '', 'N1 B1 S5'),
 ('q4', 'SCL',   ('Qwiic device', 'SCL'),   ('J111 QWIIC I2C', 'pin 4'), 'YELLOW (standard Qwiic cable)', '#f9a825', 'ready-made', '', 'N1 B1 S5'),
 ('c1', 'Console TX (board talks)',   ('USB-serial adapter, 3.3 V', 'RX'), ('TP103, back of board', 'pad "TX GPIO43"'), None, '#f9a825', 'clip or probe', 'Only needed if USB fails.', 'N1 B1 S6'),
 ('c2', 'Console RX (board listens)', ('USB-serial adapter, 3.3 V', 'TX'), ('TP104, back of board', 'pad "RX GPIO44"'), None, '#2e7d32', 'clip or probe', 'Only needed if USB fails.', 'N1 B1 S6'),
 ('c3', 'GND',                        ('USB-serial adapter, 3.3 V', 'GND'), ('any GND screw or mounting hole', 'GND'), None, '#111111', 'clip or probe', 'Mounting holes are ground.', 'N1 S6'),
]
SOURCES = [
 ('N1', 'Main board netlist', 'docs/schematic-netlist.txt (authoritative for net on each pin)'),
 ('B1', 'Main board file', 'simb3-main-board-pcb-v6.0.kicad_pcb: pad positions give the pin order along each block, the silkscreen text beside each pin, and (from the 3D model) which side each block opens'),
 ('C1', 'Controller board file', '../simb3-spark-aux-board-v0/simb3-spark-aux-board-v0.kicad_pcb: J1 pads 1 /power/VIN_RAW, 2 GND, 3 /RS485_B, 4 /RS485_A; silkscreen "J1 MAIN  1 12V  2 GND  3 B  4 A". Connector part and mate from its docs/parts.md and docs/bom.md'),
 ('U1', 'Existing umbilical drawing', 'simb3-embedded-code/docs/controller-v0/umbilical-wiring.svg and bench-checklist.md (same four signals on the same four pins, wired to main board V5.1)'),
 ('T1', 'Cable drawing', 'Tensility drawing 30-00531 rev A1 (DigiKey 839-30-00531-ND): 10 conductors, 24 AWG (11 x 0.16 mm tinned copper), 95 ohm/km maximum, insulation 1.2 mm, jacket 6.5 mm black PVC, UL 2464 300 V 80 C, cold bend tested at -10 C; conductor colours black, white, red, yellow, blue, green, orange, purple, gray, brown. The colour-to-signal assignment is a decision made 2026-11-18, not something the drawing gives'),
 ('M1', 'Molex product page', 'https://www.molex.com/en-us/products/part-detail/39000046 (looked up by the coordinator 2026-11-18, not opened by this script\'s author): Mini-Fit Jr female crimp terminal 39-00-0046, 22 to 28 AWG, insulation 0.90 to 1.80 mm; 39-00-0047 is the same terminal in other packaging'),
 ('K1', 'LCSC listing', 'https://www.lcsc.com/product-detail/C474920.html (looked up by the coordinator 2026-11-18): Cixi Kefa KF128-2.54, wire range 18 to 26 AWG, 8 A, 130 V, -40 to +105 C. Strip length not established'),
 ('H1', 'Firmware hand-off', 'docs/firmware-handoff.md (supplies: main 18 V maximum, 9 V lithium backup)'),
 ('S1', 'Schematic notes 6.6', 'docs/schematic-notes.md section 6.6, panel switch; START-HERE.md (0.110 in tabs)'),
 ('S2', 'Schematic notes 6.5', 'docs/schematic-notes.md section 6.5, Maxbotix terminal'),
 ('S3', 'Schematic notes 6.8', 'docs/schematic-notes.md section 6.8, blue LED driver'),
 ('S4', 'Schematic notes, deviation 16', 'docs/schematic-notes.md (J17 pin 1 = +3.3V SW, 2 = data or A, 3 = B, 4 = GND) and the JP3 pads in the netlist and board file'),
 ('S5', 'Schematic notes 6.9', 'docs/schematic-notes.md section 6.9, Qwiic connector (cable colours are the published Qwiic convention, not checked against a cable)'),
 ('S6', 'Schematic notes 6.10', 'docs/schematic-notes.md section 6.10, test pads'),
 ('D1', 'Maxbotix datasheet', 'docs/datasheets/MaxBotix-HRXL-MaxSonar-WRS-MB7374.pdf pages 2 and 3 (pad order Pin 1 to Pin 5, V+, GND; pin functions)'),
 ('F1', 'Legacy firmware', 'simb3-embedded-code/src/mainboard/legacy/production/mainboard/simb3-mainboard.cpp (incident = readADC_Differential_0_1, reflected = readADC_Differential_2_3)'),
]
HARNESSES = [('Umbilical (sheets B and B2)', UMBILICAL), ('Power (sheet C)', POWER), ('Head sensors (sheet D)', SENSORS),
             ('Antennas and modem (sheet E)', RF), ('Bench (sheet F)', BENCH)]
W = {r[0]: r for rows in (UMBILICAL, POWER, SENSORS, RF, BENCH) for r in rows}
DATE = '2026-11-18'

# ============================ drawing helpers ============================
E = html.escape
BLUE = '#2f4fc4'          # board colour
def T(x, y, s, size=16, w='normal', a='start', fill='#111', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" text-anchor="{a}" fill="{fill}" {extra}>{E(str(s))}</text>'
def wrap(s, width, size):
    out = []; line = ''
    for word in s.split():
        if len(line) + len(word) + 1 > width / (size * 0.54) and line: out.append(line); line = word
        else: line = (line + ' ' + word).strip()
    if line: out.append(line)
    return out
def para(x, y, width, s, size=15, w='normal', fill='#111', lead=1.26):
    """wrapped text; returns (svg, next y)"""
    o = []
    for ln in wrap(s, width, size): o.append(T(x, y, ln, size, w, fill=fill)); y += size * lead
    return ''.join(o), y
def box(x, y, w, h, fill='#fff', stroke='#111', sw=2, rx=8, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def confirmed(key): return W[key][4] is not None
def wire(d, key, width=7):
    """a wire along path d. Dark outline so pale colours print; dashed white core while the colour is not established"""
    col = W[key][5]
    o = f'<path d="{d}" fill="none" stroke="#111" stroke-width="{width+3}" stroke-linecap="round" stroke-linejoin="round"/>'
    o += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
    if not confirmed(key): o += f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{width*0.3:.1f}" stroke-dasharray="9 8"/>'
    return o
def pill(cx, cy, s, size=15, w='bold', pad=7, fill='#fff'):
    wd = len(s) * size * 0.56 + 2 * pad
    return (f'<rect x="{cx-wd/2:.1f}" y="{cy-size*0.78:.1f}" width="{wd:.1f}" height="{size*1.56:.1f}" rx="5" fill="{fill}" stroke="#111" stroke-width="1.5"/>'
            + T(cx, cy + size * 0.36, s, size, w, 'middle'))
def wlabel(cx, cy, key, name=None, size=14, short=False):
    """label on a wire: SIGNAL, then the insulation colour NAME, or a blank to write the colour in"""
    c = W[key][4]
    c = c if c else ('______' if short else 'colour: _______')
    return pill(cx, cy, f'{name or W[key][1]} · {c}', size)
def kf(x, y, labels, opening, title, pitch=46, bw=60, silk=17):
    """KF128 screw terminal block as it sits on the board (top view), pins in a column. opening = 'L' or 'R' (wire side).
    Pin labels are printed on the board on the side away from the opening. Returns (svg, [wire entry points])"""
    n = len(labels); h = n * pitch; o = ''; pts = []
    px = x - 22 if opening == 'L' else x - 78
    o += f'<rect x="{px}" y="{y-40}" width="{bw+100}" height="{h+54}" rx="6" fill="{BLUE}"/>'
    o += T(px + (bw + 100) / 2, y - 16, title, silk, 'bold', 'middle', '#fff')
    o += f'<rect x="{x}" y="{y}" width="{bw}" height="{h}" fill="#58a55c" stroke="#111" stroke-width="2"/>'
    for i, lab in enumerate(labels):
        cy = y + pitch * (i + 0.5)
        if i: o += f'<line x1="{x}" y1="{y+pitch*i}" x2="{x+bw}" y2="{y+pitch*i}" stroke="#111" stroke-width="1.5"/>'
        sx = x + bw * (0.62 if opening == 'L' else 0.38)
        o += f'<circle cx="{sx}" cy="{cy}" r="{pitch*0.27:.1f}" fill="#cfd4d8" stroke="#111" stroke-width="1.5"/>'
        o += f'<line x1="{sx-pitch*0.19:.1f}" y1="{cy-pitch*0.19:.1f}" x2="{sx+pitch*0.19:.1f}" y2="{cy+pitch*0.19:.1f}" stroke="#111" stroke-width="2.5"/>'
        ex = x if opening == 'L' else x + bw
        o += f'<rect x="{ex-7}" y="{cy-9}" width="14" height="18" fill="#222"/>'
        pts.append((ex, cy))
        lx = x + bw + 10 if opening == 'L' else x - 10
        o += T(lx, cy + (silk + 3) * 0.36, lab, silk + 3, 'bold', 'start' if opening == 'L' else 'end', '#fff')
    return o, pts
def confirm(x, y, w, h, items, size=14, title='TO CONFIRM WITH CAMERON'):
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff8e1" stroke="#111" stroke-width="3" stroke-dasharray="10 6"/>'
    o += f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="8" fill="#111"/>' + T(x + w / 2, y + 19, title, 15, 'bold', 'middle', '#fff')
    yy = y + 45
    for it in items:
        o += f'<rect x="{x+10}" y="{yy-11}" width="11" height="11" fill="#fff" stroke="#111" stroke-width="1.5"/>'
        s, yy = para(x + 28, yy, w - 36, it, size); o += s; yy += 3
    return o
def steps(x, y, w, items, size=15, title=None, gap=6, start=1):
    o = ''
    if title: o += T(x, y, title, 17, 'bold'); y += 27
    for i, it in enumerate(items, start):
        o += f'<circle cx="{x+11}" cy="{y-5}" r="11" fill="#111"/>' + T(x + 11, y, i, 14, 'bold', 'middle', '#fff')
        s, y = para(x + 30, y, w - 30, it, size); o += s; y += gap
    return o, y
def notes(x, y, w, items, size=15, title=None, bullet='•'):
    o = ''
    if title: o += T(x, y, title, 17, 'bold'); y += 24
    for it in items:
        o += T(x, y, bullet, size, 'bold'); s, y = para(x + 16, y, w - 16, it, size); o += s; y += 4
    return o, y
class Crop:
    """a window onto one of the board renders. box = board area in KiCad mm (x0, y0, x1, y1)"""
    def __init__(self, side, mmbox, X, Y, Wd):
        self.side = side; x0, y0, x1, y1 = mmbox
        a = self.px(x0, y0); b = self.px(x1, y1)
        self.L = min(a[0], b[0]); self.Tp = min(a[1], b[1]); self.pw = abs(a[0] - b[0]); self.ph = abs(a[1] - b[1])
        self.X, self.Y, self.Wd = X, Y, Wd; self.s = Wd / self.pw; self.H = self.ph * self.s
    def px(self, x, y):      # mm to render pixels (fitted on the mounting holes H1 and H3; 10.5 px per mm)
        return ((641 + (x - 129) * 10.5) if self.side == 'top' else (1350 - (x - 129) * 10.5), 262 + (y - 105.7) * 10.5)
    def pt(self, x, y):
        p = self.px(x, y); return self.X + (p[0] - self.L) * self.s, self.Y + (p[1] - self.Tp) * self.s
    def svg(self):
        f = 'routed-top.png' if self.side == 'top' else 'routed-bottom.png'
        return (f'<svg x="{self.X}" y="{self.Y}" width="{self.Wd}" height="{self.H:.1f}" viewBox="{self.L:.1f} {self.Tp:.1f} {self.pw:.1f} {self.ph:.1f}" preserveAspectRatio="none">'
                f'<image href="../renders/{f}" x="0" y="0" width="1992" height="1288"/></svg>'
                f'<rect x="{self.X}" y="{self.Y}" width="{self.Wd}" height="{self.H:.1f}" fill="none" stroke="#111" stroke-width="2"/>')
    def mark(self, mmbox, sw=4):
        a = self.pt(mmbox[0], mmbox[1]); b = self.pt(mmbox[2], mmbox[3])
        x, y = min(a[0], b[0]), min(a[1], b[1])
        return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{abs(a[0]-b[0]):.1f}" height="{abs(a[1]-b[1]):.1f}" rx="4" fill="none" stroke="#fff" stroke-width="{sw+3}"/>'
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{abs(a[0]-b[0]):.1f}" height="{abs(a[1]-b[1]):.1f}" rx="4" fill="none" stroke="#e60000" stroke-width="{sw}"/>')
def leader(x0, y0, x1, y1):
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#fff" stroke-width="6"/>'
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="#111" stroke-width="2.5"/>'
            f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="6" fill="#e60000" stroke="#fff" stroke-width="2"/>')
def callout(x, y, w, h, name, what, ax, ay, side, ref='', big=False, size=13.8, head=BLUE):
    """named box with a leader to a point. side = which edge of the box the leader leaves from: L, R, T or B"""
    ex = {'L': x, 'R': x + w}.get(side, x + w / 2); ey = {'T': y, 'B': y + h}.get(side, y + h / 2)
    s = leader(ex, ey, ax, ay) + box(x, y, w, h, '#fff', '#111', 3 if big else 2)
    s += f'<rect x="{x}" y="{y}" width="{w}" height="25" rx="8" fill="{head}"/>' + T(x + 9, y + 18.5, name, 16.5, 'bold', fill='#fff')
    s += T(x + w - 8, y + 18, ref, 12.5, a='end', fill='#fff')
    t, _ = para(x + 9, y + 42, w - 14, what, size, 'bold' if big else 'normal'); return s + t
def locator(X, Y, Wd, boxes, caption='WHERE ON THE BOARD'):
    c = Crop('top', (101, 100, 224.5, 184), X, Y + 18, Wd)
    return T(X, Y + 12, caption, 13, 'bold') + c.svg() + ''.join(c.mark(b) for b in boxes) + \
        T(X + 3, Y + 18 + c.H + 14, 'tube end', 12, fill='#333') + T(X + Wd - 3, Y + 18 + c.H + 14, 'front edge', 12, a='end', fill='#333')
BENCH = False     # True: bench sheets, the hook-up drawing only (no procedures, checks or to-confirm boxes)
def sheet(L, title, sub, body, banner=None):
    o = f'<section class="sheet"><svg viewBox="0 0 1100 850" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif">'
    o += '<rect width="1100" height="850" fill="#fff"/>'
    o += f'<rect x="30" y="26" width="58" height="58" rx="8" fill="#111"/>' + T(59, 70 if len(L) == 1 else 66, L, 44 if len(L) == 1 else 32, 'bold', 'middle', '#fff')
    o += T(102, 54, title, min(30, 760 / (len(title) * 0.66)), 'bold') + T(102, 78, sub, 15, fill='#333')
    o += T(1070, 46, 'SIMB3 MAIN BOARD V6.0', 15, 'bold', 'end') + T(1070, 66, f'Bench sheet {L}' if BENCH else f'Wiring, sheet {L}', 14, a='end', fill='#333')
    o += '<line x1="30" y1="92" x2="1070" y2="92" stroke="#111" stroke-width="2"/>'
    if banner:
        o += '<rect x="30" y="99" width="1040" height="34" fill="#ffd600" stroke="#111" stroke-width="3"/>'
        o += '<path d="M30,99 l34,0 l-34,34 z M1070,99 l-34,0 l34,34 z" fill="#111"/>'
        o += T(550, 123, banner, 19, 'bold', 'middle')
    o += body
    o += '<line x1="30" y1="812" x2="1070" y2="812" stroke="#111" stroke-width="1"/>'
    o += T(30, 826, 'Dashed core and a blank on a wire = its colour is not established yet: write it in. Line colours show the SIGNAL, not the insulation, unless the label names a colour.', 11.8, fill='#333')
    if not BENCH: o += T(30, 841, 'The board has not been built yet: check everything against the real board.', 11.8, 'bold', fill='#333')
    o += T(1070, 841, f'docs/wiring · {DATE}', 11.8, a='end', fill='#333')
    return o + '</svg></section>'

# ============================ sheet A: overview ============================
def sheet_a():
    c = Crop('top', (101.5, 100, 224, 184), 252, 104, 596); o = c.svg()
    o += pill(322, 120, 'TUBE END (tongue)', 12.5) + pill(798, 120, 'FRONT EDGE', 12.5)
    Lc = [('IRIDIUM 9603N', 'The Iridium modem, on two 5.5 mm standoffs. Sheet E.', (146, 118), 'A2'),
          ('ADD-ON', 'Nothing. Empty header, kept for a future modem.', (127.8, 124), 'J106'),
          ('TOP STRING', 'Top temperature string, 4 wires. Sheet D.', (130.8, 144.4), 'J17'),
          ('PYRANOMETER', 'Two pyranometers, 2 wires each. Sheet D.', (130.8, 155.6), 'J1'),
          ('ANT ALT', 'U.FL jumper from the modem. Sheet E.', (135.9, 165.7), 'J14'),
          ('SAT/GPS ANT', 'SMA: the antenna cable. Sheet E.', (133.7, 173.3), 'J12')]
    y = 104
    for n, wh, an, ref in Lc: o += callout(22, y, 214, 64, n, wh, *c.pt(*an), 'R', ref); y += 70
    Rc = [('USB', 'USB-C: flash and bench power. Sheet F.', (201.6, 121.6), 'J103'),
          ('RESET  /  BOOT', 'Buttons. RESET is nearer the board corner. Sheet F.', (208.3, 121.2), ''),
          ('MAXBOTIX', 'Snow sounder: V+, TX, P4, GND. Sheet D.', (196.75, 134.7), 'J104'),
          ('LED', 'Two blue LEDs in parallel: + and -. Sheet D.', (197, 143.75), 'J105'),
          ('SWITCH', 'Panel power switch, 2 wires. Sheet C.', (197, 149.75), 'J110'),
          ('QWIIC I2C', 'Add-on I2C device, ready-made cable. Sheet F.', (219, 157), 'J111')]
    y = 104
    for n, wh, an, ref in Rc: o += callout(864, y, 214, 64, n, wh, *c.pt(*an), 'L', ref); y += 70
    yb = 548
    o += callout(110, yb, 290, 84, 'CONTROLLER', 'The UMBILICAL: ORANGE 12V, BROWN GND, BLUE B, GREEN A. Sheet B.', *c.pt(148.15, 147.6), 'T', 'J9', True, 14.5)
    o += callout(414, yb, 200, 84, 'BKUP', '9 V backup battery, + and -. Sheet C.', *c.pt(148.3, 162.4), 'T', 'J102')
    o += callout(628, yb, 200, 84, 'MAIN', 'Main battery, through the same umbilical: RED +, BLACK -. Sheet B.', *c.pt(148.3, 156.3), 'T', 'J101')
    o += box(22, 646, 400, 160, '#f4f6f8')
    s, _ = notes(34, 669, 345, ['Wires for TOP STRING, PYRANOMETER, CONTROLLER, MAIN and BKUP come up through the window in the board and enter from the window side.',
                                'MAXBOTIX, LED, SWITCH: open toward the front edge.',
                                'MAIN, BKUP and SWITCH look identical: read the name.'], 13.2, 'WHICH WAY THE SCREW BLOCKS OPEN')
    o += s
    o += box(434, 646, 300, 160, '#f4f6f8')
    s, _ = notes(446, 669, 280, ['Console pads "TX GPIO43" and "RX GPIO44". Sheet F.', '"BUZZER", under the tongue.', '"GPS BACKUP +": coin-cell holder.'], 13.4, 'ON THE BACK OF THE BOARD')
    o += s
    o += confirm(746, 646, 332, 160, ['Which way each block opens is taken from the 3D model. A single-row block can be soldered either way round: look at the real board.',
                                      'Names in blue bars are the silkscreen text in the board file.'], 13, 'CHECK ON THE REAL BOARD')
    return sheet('A', 'OVERVIEW: WHAT PLUGS IN WHERE', 'Top of the board. Every name in a blue bar is printed on the board exactly like that.', o)

# ============================ sheets B and B2: the umbilical ============================
# Result of tracing the signals through both netlists (see wiring-table.md, "Umbilical verification").
# (wire key, signal, hull end, head end, result)
VERIFY = [
 ('m+',   'battery +',  '2-way Molex, cavity AWAY from latch (convention, meter it)', 'MAIN "+" = J101 pin 1, net MAIN_IN+ (battery input)',     'HEAD END VERIFIED'),
 ('m-',   'battery -',  '2-way Molex, cavity NEXT TO latch (convention)', 'MAIN "-" = J101 pin 2, net GND (board ground)',           'HEAD END VERIFIED'),
 ('u12',  'ctrl +12 V', 'J1 pin 1 = power IN, through reverse-polarity FET Q1',    'CONTROLLER "12V" = J9 pin 1, 12 V regulator out (EN_12V)', 'VERIFIED'),
 ('ugnd', 'ctrl GND',   'J1 pin 2 = GND',                                          'CONTROLLER "GND" = J9 pin 2, net GND (board ground)',     'VERIFIED'),
 ('ua',   'A',          'J1 pin 4 "A" = driver NON-INVERTING out (U3 pin 9, Y)',   'CONTROLLER "A" = J9 pin 4, receiver NON-INVERTING in (U3 pin 12)', 'VERIFIED: A to A'),
 ('ub',   'B',          'J1 pin 3 "B" = driver INVERTING out (U3 pin 10, Z)',      'CONTROLLER "B" = J9 pin 3, receiver INVERTING in (U3 pin 11)',     'VERIFIED: B to B'),
]
STRIP = (('m+', 'BATTERY +'), ('m-', 'BATTERY −'), ('u12', 'CONTROLLER +12 V'), ('ugnd', 'CONTROLLER GROUND'), ('ua', 'A'), ('ub', 'B'))
def colour_strip():
    """the assignment in words, large: two rows of three"""
    o = '<rect x="30" y="99" width="1040" height="60" fill="#f4f6f8" stroke="#111" stroke-width="2.5"/>'
    for k, (key, nm) in enumerate(STRIP):
        x = 44 + (k % 3) * 344; y = 105 + (k // 3) * 27
        o += f'<rect x="{x}" y="{y}" width="40" height="20" fill="{W[key][5]}" stroke="#111" stroke-width="2"/>' + T(x + 50, y + 16.5, f'{W[key][4]} = {nm}', 17, 'bold')
    return o
def sheet_b():
    C = {k: W[k][4] for k in ('m+', 'm-', 'u12', 'ugnd', 'ua', 'ub')}
    o = colour_strip()
    if not BENCH: o += T(550, 174, 'Red and black are the battery: that is what a tired hand assumes is the main supply, and it is the higher-energy pair.', 12.6, 'bold', 'middle')
    # ---- hull end: battery pack, then the controller plug
    o += T(40, 196, 'HULL END', 18, 'bold') + T(150, 194, 'Battery connector: 2-way Molex receptacle on the umbilical, plugs onto the pack.', 12.4, 'bold')
    o += T(150, 209, 'WIRE side, latch UP. BLACK next to the latch.' if BENCH else 'WIRE side, latch UP. BLACK next to the latch (house rule). Confirm on the pack: check 4.', 12.2, 'bold', fill='#b00020')
    o += '<rect x="60" y="206" width="36" height="12" rx="3" fill="#9aa0a6" stroke="#111" stroke-width="2"/>'
    o += '<rect x="46" y="218" width="64" height="74" rx="6" fill="#c9ccd1" stroke="#111" stroke-width="2.5"/>'
    for cy_, lab in ((224, '\u2212'), (258, '+')):
        o += f'<rect x="52" y="{cy_}" width="52" height="28" rx="5" fill="#fff" stroke="#111" stroke-width="2"/>' + T(78, cy_ + 21, lab, 20, 'bold', 'middle', '#111')
    o += T(40, 305, 'Mini-Fit Jr 2-way, housing 39-01-2020. BLACK at the latch, RED away from it.', 11.2, fill='#333')
    o += T(40, 320, 'Controller board plug J1 MAIN', 13, 'bold') + T(40, 333, 'Molex 39-01-2040. WIRE side, latch UP', 12, 'bold', fill='#b00020')
    px, py, cs = 52, 366, 72
    o += f'<rect x="{px+cs-36}" y="{py-28}" width="72" height="28" rx="4" fill="#9aa0a6" stroke="#111" stroke-width="2"/>' + T(px + cs, py - 11, 'LATCH', 12.5, 'bold', 'middle')
    o += f'<rect x="{px-12}" y="{py-6}" width="{2*cs+24}" height="{2*cs+18}" rx="8" fill="#c9ccd1" stroke="#111" stroke-width="2.5"/>'
    cav = [('4', 0, 0, 'ua', 'A'), ('3', 1, 0, 'ub', 'B'), ('2', 0, 1, 'ugnd', 'GND'), ('1', 1, 1, 'u12', '12V')]
    lane = {'m-': 238, 'm+': 274, 'ua': 358, 'ub': 396, 'ugnd': 448, 'u12': 486}; jx0, jx1 = 520, 640
    jin = ['m-', 'm+', 'ua', 'ub', 'ugnd', 'u12']; jout = ['u12', 'ugnd', 'ub', 'ua', 'm+', 'm-']; jy0 = 334
    wires = ''
    for key in ('m+', 'm-'):
        ly = lane[key]; yj = jy0 + 12 * jin.index(key)
        wires += wire(f'M104,{272 if key == "m+" else 238} L206,{272 if key == "m+" else 238} C226,{272 if key == "m+" else 238} 222,{ly} 246,{ly} L480,{ly} C504,{ly} 500,{yj} {jx0+6},{yj}', key)
    for num, cx, cy, key, nm in cav:
        x = px + cx * cs + 4; y = py + cy * cs + 4
        o += f'<rect x="{x}" y="{y}" width="{cs-8}" height="{cs-8}" rx="6" fill="#fff" stroke="#111" stroke-width="{4.5 if num=="1" else 2}"/>'
        o += T(x + 6, y + 59, num, 23, 'bold') + T(x + 27, y + 59, nm, 15, 'bold') + T(x + 4, y + 37, C[key], 10, 'bold')
        dx, dy = x + 55, y + (13 if cx == 0 else 31); ly = lane[key]; yj = jy0 + 12 * jin.index(key)
        wires += wire(f'M{dx},{dy} L{px+2*cs+14},{dy} C{px+2*cs+40},{dy} {px+2*cs+40},{ly} {px+2*cs+66},{ly} L480,{ly} C504,{ly} 500,{yj} {jx0+6},{yj}', key)
        wires += f'<circle cx="{dx}" cy="{dy}" r="6.5" fill="#111"/>'
    o += wires
    left = {'m+': 'BATTERY +', 'm-': 'BATTERY −', 'ua': '4  A', 'ub': '3  B', 'ugnd': '2  GND', 'u12': '1  12V'}
    for key in jin: o += wlabel(386, lane[key], key, left[key], 13.5)
    tx = px + cs + cs / 2
    o += f'<path d="M{tx-52},{py+2*cs+14} l-9,13 l18,0 z" fill="#b00020"/>' + T(tx - 39, py + 2 * cs + 27, 'PIN 1 = 12V', 12.5, 'bold', 'start', '#b00020')
    # ---- head end: CONTROLLER block with MAIN directly below it, as on the board
    b1, p1 = kf(925, 240, ['12V', 'GND', 'B', 'A'], 'L', 'CONTROLLER', pitch=38)
    b2, p2 = kf(925, 446, ['+', '-'], 'L', 'MAIN', pitch=38, silk=19)
    pts = p1 + p2
    for k, key in enumerate(jout):
        ex, ey = pts[k]; yj = jy0 + 12 * k          # the jacket hides the change of order
        o += wire(f'M{jx1-6},{yj} C{676},{yj} {664},{ey} {702},{ey} L{ex},{ey}', key)
    o += b1 + b2
    right = {'u12': '12V', 'ugnd': 'GND', 'ub': 'B', 'ua': 'A', 'm+': 'MAIN +', 'm-': 'MAIN −'}
    for k, key in enumerate(jout): o += wlabel(808, pts[k][1], key, right[key], 13.5)
    o += f'<rect x="{jx0}" y="{jy0-20}" width="{jx1-jx0}" height="100" rx="14" fill="#3a3a3a" stroke="#111" stroke-width="2"/>'
    o += T(580, jy0 + 16, 'ONE', 14, 'bold', 'middle', '#fff') + T(580, jy0 + 35, 'UMBILICAL', 15.5, 'bold', 'middle', '#fff') + T(580, jy0 + 54, 'CABLE', 15.5, 'bold', 'middle', '#fff')
    o += T(580, 436, 'Straight through:', 13, 'bold', 'middle') + T(580, 452, 'A to A, B to B.', 13, 'bold', 'middle')
    o += T(580, 476, 'Six wires used.', 11, a='middle') + T(580, 490, f"Spares: {SPARES[0]},", 11, 'bold', 'middle') + T(580, 504, f"{', '.join(SPARES[1:3])},", 11, 'bold', 'middle') + T(580, 518, f"{SPARES[3]}: cut back.", 11, 'bold', 'middle')
    o += T(690, 196, 'HEAD END: MAIN BOARD', 18, 'bold') + T(690, 212, 'Blocks as they sit on the board,', 12.5) + T(690, 226, 'MAIN directly below CONTROLLER.', 12.5)
    o += T(690, 240, 'Wires enter from the window side.', 12.5)
    if BENCH:
        rows = [('m-', 'battery \u2212', '2-way Molex, next to the latch', 'MAIN  \u2212'), ('m+', 'battery +', '2-way Molex, away from the latch', 'MAIN  +'),
                ('u12', 'controller 12 V', '4-way Molex, pin 1', 'CONTROLLER  12V'), ('ugnd', 'controller ground', '4-way Molex, pin 2', 'CONTROLLER  GND'),
                ('ub', 'B', '4-way Molex, pin 3', 'CONTROLLER  B'), ('ua', 'A', '4-way Molex, pin 4', 'CONTROLLER  A')]
        o += box(30, 548, 1040, 254, '#f4f6f8')
        for x, h in ((96, 'WIRE'), (270, 'SIGNAL'), (500, 'HULL END'), (830, 'HEAD END, screw marked')): o += T(x, 574, h, 14, 'bold', fill='#333')
        o += '<line x1="42" y1="583" x2="1058" y2="583" stroke="#111" stroke-width="1.5"/>'
        for i, (key, sig, hull, head) in enumerate(rows):
            y = 610 + i * 35
            o += f'<rect x="44" y="{y-18}" width="40" height="22" fill="{W[key][5]}" stroke="#111" stroke-width="2"/>'
            o += T(96, y, W[key][4], 19, 'bold') + T(270, y, sig, 18) + T(500, y, hull, 18) + T(830, y, head, 19, 'bold')
        return sheet('B', 'UMBILICAL: HULL TO HEAD', 'One cable, six wires: the battery pair, and the controller board\'s 12 V, ground, A and B.', o)
    # ---- the plain rules
    o += box(30, 542, 1040, 74, '#fde7e9', '#b00020', 2.5)
    o += T(42, 558, f"TWO GROUNDS: {C['m-']} = battery minus (MAIN −). {C['ugnd']} = controller ground (CONTROLLER GND). Both end on board ground at the head: that is correct.", 12.3, 'bold', fill='#b00020')
    o += T(42, 575, f"TWO SUPPLIES: {C['m+']} = battery + (MAIN +). {C['u12']} = controller 12 V (CONTROLLER 12V). Never {C['m+']} on CONTROLLER. Never swap a supply with a ground.", 12.3, 'bold', fill='#b00020')
    o += T(42, 592, f"IN THE HULL: the controller board gets NO separate wire to battery minus. {C['ugnd']} is its only ground.", 12.3, 'bold', fill='#b00020')
    o += T(42, 609, 'TWO MOLEX PLUGS IN THE HULL: the 2-way goes ONLY onto the battery pack, the 4-way ONLY onto the controller board. Never force a plug.', 12.3, 'bold', fill='#b00020')
    o += box(30, 624, 512, 182, '#f4f6f8') + T(42, 643, 'DO IT IN THIS ORDER', 16.5, 'bold')
    st = ['POWER OFF. Pack unplugged. Controller USB unplugged.',
          'Both ends: cut the four spares flush, heat-shrink over them.',
          f"Hull, 4-way plug: {C['u12']} 1, {C['ugnd']} 2, {C['ub']} 3, {C['ua']} 4. Tug each.",
          f"Hull, 2-way: check 4 FIRST. {C['m-']} goes at the latch.",
          'Meter checks 1 and 2 (sheet B2).',
          f"Head, CONTROLLER: {C['ugnd']} GND, {C['ub']} B, {C['ua']} A, {C['u12']} 12V.",
          f"Head, MAIN: {C['m-']} to −, {C['m+']} to +. Check 3.",
          'Hull: 2-way onto the pack, check 5. Then the 4-way onto the controller.']
    s1, _ = steps(42, 666, 238, st[:4], 11.9, gap=4); s2, _ = steps(292, 666, 238, st[4:], 11.9, gap=4, start=5)
    o += s1 + s2
    o += box(552, 624, 276, 182, '#f4f6f8') + T(564, 643, 'CABLE AND CRIMPS', 16.5, 'bold')
    yy = 659
    for txt, wt in ((f"{CABLE['part']}: 10 conductors, {CABLE['gauge']}.", 'bold'),
                    ('Crimp sockets, both plugs: Molex 39-00-0046 (reel) or 39-00-0047 (loose), 22 to 28 AWG, insulation 0.9 to 1.8 mm. Mini-Fit crimp tool.', 'bold'),
                    ('Screw blocks take 18 to 26 AWG: 24 AWG goes straight in, ferrule optional. No bare copper showing.', 'normal'),
                    (f"Strip at screws: {CABLE['strip'] or '______'}    Cut length: {CABLE['length'] or '______'}", 'bold')):
        t, yy = para(564, yy, 272, txt, 11.1, wt, lead=1.2); o += t; yy += 2.5
    o += confirm(838, 624, 232, 182, ['Pack follows the black-at-latch rule: meter it (check 4).', 'Plug pin 1: check the moulded numbers.',
                                      'Strip length and cut length.'], 11.8)
    return sheet('B', 'UMBILICAL: THE ONE CABLE, HULL TO HEAD', 'Six wires: the main battery pair, and the controller board\'s 12 V, ground, A and B. Checks are on sheet B2.', o)

def sheet_b2():
    C = {k: W[k][4] for k in ('m+', 'm-', 'u12', 'ugnd', 'ua', 'ub')}
    o = colour_strip()
    chk = [('1', 'Every wire, end to end. Cable loose, meter on beep.',
            f"Plug cavity 1 to {C['u12']}, 2 to {C['ugnd']}, 3 to {C['ub']}, 4 to {C['ua']}. {C['m+']} end to end. {C['m-']} end to end.", 'BEEP, all six'),
           ('2', 'No shorts. Cable loose, meter on beep.',
            f"{C['m+']} to {C['m-']}. {C['m+']} to {C['u12']}. {C['u12']} to {C['ugnd']}. Then every other pair of the six wires.", 'SILENT, all 15 pairs'),
           ('3', 'Landed on the board. Pack NOT connected, plug loose.',
            'MAIN + to MAIN −. CONTROLLER 12V to GND. MAIN + to CONTROLLER 12V: no steady beep (a brief blip is the capacitors).', 'MAIN − to CONTROLLER GND: BEEP (same ground, correct)'),
           ('4', 'BEFORE crimping the 2-way. Meter on DC volts.',
            f"{C['m-']} goes next to the latch, {C['m+']} in the other cavity. On the pack's own connector, + must be the contact AWAY from the latch. If not, stop.", 'Pack reads +9 to +18 V'),
           ('5', '2-way mated to the pack, panel switch OFF. DC volts.',
            f"Red probe on the far end of {C['m+']} (MAIN +), black on {C['m-']} (MAIN −). A minus sign = reversed: unplug the pack. Then CONTROLLER 12V to GND.", '+9 to +18 V, no minus sign.   0 V at CONTROLLER'),
           ('6', 'Then plug in the controller.',
            f"12 V appears on {C['u12']} only when firmware turns it on. A controller on USB with main 12 V off puts 4.65 V on {C['u12']}: unplug the plug first.", '')]
    for k, (n, a_, b_, c_) in enumerate(chk):
        x = 30 + (k % 2) * 525; y = 168 + (k // 2) * 102
        o += box(x, y, 515, 94, '#fff', '#111', 2, 6)
        o += f'<circle cx="{x+20}" cy="{y+19}" r="12" fill="#111"/>' + T(x + 20, y + 24.5, n, 15, 'bold', 'middle', '#fff') + T(x + 40, y + 24, a_, 14.6, 'bold')
        t, y2 = para(x + 12, y + 45, 496, b_, 12.6); o += t
        if c_: o += T(x + 12, y + 84, '→ ' + c_, 13.2, 'bold', fill='#b00020')
    # traced table
    ty = 478
    o += box(30, ty, 1040, 122, '#eef7ee', '#111', 2, 6) + f'<rect x="30" y="{ty}" width="1040" height="19" rx="6" fill="#1b5e20"/>'
    o += T(40, ty + 14, 'TRACED THROUGH BOTH NETLISTS, PIN BY PIN', 12.6, 'bold', fill='#fff')
    o += T(1060, ty + 14, 'A and B letters agree on both boards. Data flows controller to main only (main board is receive-only).', 11.2, 'bold', 'end', '#fff')
    cols = (40, 112, 196, 532, 930)
    for x, h in zip(cols, ('WIRE', 'SIGNAL', 'HULL END', 'HEAD END (main board V6.0)', 'RESULT')): o += T(x, ty + 33, h, 11, 'bold', fill='#333')
    for k, (key, sig, ce, me, res) in enumerate(VERIFY):
        yy = ty + 48 + k * 13.6
        for x, v in zip(cols, (W[key][4], sig, ce, me, res)): o += T(x, yy, v, 11.4, 'bold' if x in (40, 930) else 'normal')
    o += box(30, 608, 515, 198, '#f4f6f8')
    s, _ = notes(42, 630, 496, [
        f"{C['u12']} and {C['ugnd']} swapped: the controller\'s series FET should keep it off (by design, never tested). The data lines are not protected. Do not power on.",
        f"{C['m+']} on CONTROLLER 12V: battery voltage, up to 18 V, on the 12 V line. The controller limit is 16 V. Checks 3 and 5 catch it.",
        f"{C['m+']} and {C['m-']} swapped: the main board has a series diode in the battery input, but treat it as a fault: check 5 shows a minus sign."], 12.4, 'IF WIRES ARE SWAPPED')
    o += s
    o += box(555, 608, 515, 198, '#f4f6f8')
    s, _ = notes(567, 630, 496, [
        'Each conductor is 24 AWG, 95 ohm per km: a pair is 0.19 ohm per metre, there and back.',
        f"Battery pair ({C['m+']}, {C['m-']}): at a 1 A peak, about 0.19 V lost per metre of cable.",
        f"Controller pair ({C['u12']}, {C['ugnd']}): tens of milliamps, drop negligible.",
        'If the cable is long, the battery pair is the one to double up onto spares. Decided for now: no doubling.',
        'The cable\'s cold-bend test is at -10 C only (Tensility drawing).', 'No fuse in the battery wires (decided).'], 12.2, 'VOLTAGE DROP, AND THE SPARES')
    o += s
    return sheet('B2', 'UMBILICAL: CHECKS BEFORE POWER', 'Do these with the meter, in order, while following the steps on sheet B.', o)

# ============================ sheet C: power ============================
def sheet_c():
    o = ''; unconf = any(not confirmed(r[0]) for r in POWER)
    def batt(x, y, w, h, name, sub):
        s = box(x, y, w, h, '#fff4d6', '#111', 2.5)
        s += T(x + 14, y + 28, name, 17, 'bold') + T(x + 14, y + 47, sub, 13.5)
        s += T(x + w - 26, y + 70, '+', 50, 'bold', 'middle', '#d32f2f') + T(x + w - 26, y + 128, '−', 50, 'bold', 'middle')
        return s
    for yb, name, sub, title, kp, km in ((144, 'MAIN PACK', 'in the hull: sheet B', 'MAIN', 'm+', 'm-'), (334, '9 V BACKUP', 'lithium 9 V', 'BKUP', 'b+', 'b-')):
        blk, pts = kf(430, yb + 34, ['+', '-'], 'L', title, pitch=62, silk=24)
        o += batt(40, yb, 170, 150, name, sub)
        yp, ym = yb + 54, yb + 112
        o += wire(f'M212,{yp} C300,{yp} 330,{pts[0][1]} 380,{pts[0][1]} L{pts[0][0]},{pts[0][1]}', kp, 8)
        o += wire(f'M212,{ym} C300,{ym} 330,{pts[1][1]} 380,{pts[1][1]} L{pts[1][0]},{pts[1][1]}', km, 8)
        o += blk + wlabel(296, yp - 26, kp, '+', 13.5, True) + wlabel(296, ym + 30, km, '−', 13.5, True)
        o += T(590, pts[0][1] + 22, '+', 64, 'bold', 'start', '#d32f2f') + T(590, pts[1][1] + 22, '−', 64, 'bold')
    o += T(40, 522, 'On the board, top to bottom: MAIN +, MAIN -, BKUP +, BKUP -.', 13.2, 'bold') + T(40, 539, 'These two blocks open toward the window (tube end).', 13.2)
    # switch
    blk, p3 = kf(740, 358, ['', ''], 'R', 'SWITCH', pitch=54, silk=22)
    sx, sy = 940, 326
    o += box(sx, sy, 120, 156, '#e0e0e0', '#111', 2.5) + T(sx + 60, sy + 26, 'PANEL', 15, 'bold', 'middle') + T(sx + 60, sy + 44, 'SWITCH', 15, 'bold', 'middle')
    o += f'<circle cx="{sx+60}" cy="{sy+100}" r="28" fill="#fff" stroke="#111" stroke-width="2.5"/>' + T(sx + 60, sy + 105, 'ON/OFF', 12.5, 'bold', 'middle')
    for k, key in enumerate(('s1', 's2')):
        ty = p3[k][1]
        o += f'<rect x="{sx-28}" y="{ty-8}" width="28" height="16" fill="#cfd4d8" stroke="#111" stroke-width="1.5"/>'
        o += wire(f'M{p3[k][0]},{ty} L{sx-28},{ty}', key, 8)
    o += blk + wlabel(858, p3[0][1] - 26, 's1', 'wire', 13, True) + wlabel(858, p3[1][1] + 26, 's2', 'wire', 13, True)
    o += T(sx + 60, sy + 148, '0.110 in tabs', 11.5, a='middle')
    o += T(662, 308, 'NO POLARITY', 17, 'bold') + T(790, 308, 'either wire, either screw', 13.5)
    o += T(662, 502, 'Switch tabs are 0.110 in quick-disconnects: crimp flags, or solder.', 13.2)
    o += T(662, 519, 'Block opens toward the front edge. Bench with no switch:', 13.2) + T(662, 536, 'bridge solder jumper "SW BYPASS".', 13.2)
    o += locator(662, 138, 170, [(144, 152.5, 152, 166), (193, 146, 201, 153.5)])
    o += T(848, 172, 'MAIN and BKUP:', 13, 'bold') + T(848, 189, 'by the window, below CONTROLLER.', 13) + T(848, 216, 'SWITCH:', 13, 'bold') + T(848, 233, 'front edge, below LED.', 13)
    if BENCH:
        return sheet('C', 'POWER: MAIN BATTERY, 9 V BACKUP, PANEL SWITCH', 'Three identical 2-way screw blocks: read the name printed beside each. MAIN: RED to +, BLACK to -.', f'<g transform="translate(0,70)">{o}</g>')
    o += box(30, 548, 1040, 34, '#fde7e9', '#b00020', 2.5)
    o += T(550, 570, 'NEVER put a battery on SWITCH. MAIN, BKUP and SWITCH are three identical blocks: read the name printed beside the block.', 14, 'bold', 'middle', '#b00020')
    # lower
    o += box(30, 592, 390, 214, '#f4f6f8')
    s, _ = steps(42, 614, 372, ['Panel switch OFF. Wire the switch to SWITCH first.',
                                'Before a battery goes on: meter on DC volts across its two wires. Note which wire is +.',
                                'Land BKUP: its + wire to the screw marked +, then its - wire.',
                                f"Land MAIN: {W['m-'][4]} to -, {W['m+'][4]} to +. Pack end last (sheet B).",
                                'Meter checks. Only then switch ON.'], 13.2, 'DO IT IN THIS ORDER')
    o += s
    o += box(432, 592, 340, 214, '#f4f6f8')
    s, _ = notes(444, 614, 322, ['Red probe on MAIN +, black on MAIN -: reads +9 to +18 V. A minus sign means it is backwards.',
                                 'Red on BKUP +, black on BKUP -: about +9 V.',
                                 'Batteries off: continuity across the two SWITCH screws beeps with the switch ON, silent with it OFF.',
                                 'MAIN - to BKUP -: beeps (both are board ground).'], 13, 'METER CHECKS BEFORE SWITCH-ON')
    o += s
    o += confirm(784, 592, 286, 214, ['9 V backup lead colours (not in any file).', 'Wire gauge and strip length. The switch carries up to about 2 A.',
                                      'Main pack connector: confirm black-at-latch with a meter (sheet B).', 'Quick-disconnect part for the switch tabs.'], 12.8)
    return sheet('C', 'POWER: MAIN BATTERY, 9 V BACKUP, PANEL SWITCH', 'Three identical 2-way screw blocks. MAIN is fed by the umbilical (sheet B): RED to +, BLACK to -.', o,
                 'BKUP and SWITCH wire colours to confirm   ·   MAIN is RED + and BLACK -, from the umbilical' if unconf else None)

# ============================ sheet D: sensors in the head ============================
def sheet_d():
    o = ''
    def frame(x, y, w, h, title, sub):
        return box(x, y, w, h, '#fff', '#111', 2) + f'<rect x="{x}" y="{y}" width="{w}" height="28" rx="8" fill="#111"/>' + T(x + 12, y + 20, title, 17, 'bold', fill='#fff') + T(x + w - 12, y + 20, sub, 12.6, a='end', fill='#fff')
    # ---- 1 Maxbotix
    X, Y = 30, 100; o += frame(X, Y, 516, 292, 'MAXBOTIX', 'snow sounder MB7374 · block opens toward the front edge')
    blk, pts = kf(X + 96, Y + 76, ['GND', 'P4', 'TX', 'V+'], 'R', 'MAXBOTIX', pitch=40)
    sx = X + 424; sy = Y + 38; ph = 28
    o += f'<rect x="{sx-8}" y="{sy-4}" width="76" height="{7*ph+8}" rx="6" fill="#263238" stroke="#111" stroke-width="2"/>'
    pads = ['Pin 1', 'Pin 2', 'Pin 3', 'Pin 4', 'Pin 5', 'V+', 'GND']; padpt = {}
    for i, nm in enumerate(pads):
        cy = sy + ph * (i + 0.5)
        o += f'<circle cx="{sx+6}" cy="{cy}" r="8" fill="#ffd54f" stroke="#111" stroke-width="1.5"/>' + T(sx + 20, cy + 5, nm, 13.5, 'bold', fill='#fff')
        padpt[nm] = (sx - 2, cy)
    for i in range(3): o += T(sx - 14, sy + ph * (i + 0.5) + 5, 'empty', 12.5, a='end', fill='#333')
    o += T(sx + 30, sy + 7 * ph + 22, 'Back of the sensor:', 12.5, a='middle') + T(sx + 30, sy + 7 * ph + 38, '7 pads in a row', 12.5, 'bold', 'middle')
    for key, tl, pad in (('xg', 0, 'GND'), ('xp', 1, 'Pin 4'), ('xt', 2, 'Pin 5'), ('xv', 3, 'V+')):
        ex, ey = pts[tl]; tx, ty = padpt[pad]
        o += wire(f'M{ex},{ey} L{X+296},{ey} C{X+350},{ey} {X+340},{ty} {X+392},{ty} L{tx},{ty}', key, 6)
    o += blk
    for key, tl, nm in (('xg', 0, 'GND'), ('xp', 1, 'P4'), ('xt', 2, 'TX'), ('xv', 3, 'V+')): o += wlabel(X + 228, pts[tl][1], key, nm, 12.5, True)
    s, _ = notes(X + 12, Y + 267, 370, ['P4 is spare: not connected on the board. Optional.', 'Supply jumper "MAXB 5V/3V3" is 5 V as delivered.'], 12.8); o += s
    # ---- 2 LEDs
    X, Y = 554, 100; o += frame(X, Y, 516, 292, 'LED', 'two blue LEDs in parallel · block opens toward the front edge')
    blk, pts = kf(X + 96, Y + 92, ['-', '+'], 'R', 'LED', pitch=52, silk=20)
    ex = pts[0][0]; ym, yp = pts[0][1], pts[1][1]; rt, rb = Y + 60, Y + 200; jx = X + 300
    o += wire(f'M{ex},{ym} L{jx},{ym} L{jx},{rt} L{X+432},{rt}', 'l-', 6) + wire(f'M{ex},{yp} L{jx},{yp} L{jx},{rb} L{X+432},{rb}', 'l+', 6)
    for i, lx in enumerate((X + 346, X + 432)):
        cy = (rt + rb) / 2
        o += wire(f'M{lx},{rt} L{lx},{cy-20}', 'l-', 6) + wire(f'M{lx},{cy+20} L{lx},{rb}', 'l+', 6)
        o += f'<path d="M{lx-22},{cy+20} L{lx+22},{cy+20} L{lx},{cy-20} z" fill="#42a5f5" stroke="#111" stroke-width="2.5"/><line x1="{lx-22}" y1="{cy-20}" x2="{lx+22}" y2="{cy-20}" stroke="#111" stroke-width="4.5"/>'
        o += T(lx + 28, cy + 5, f'LED {i+1}', 13, 'bold')
        o += f'<circle cx="{lx}" cy="{rt}" r="6" fill="#111"/><circle cx="{lx}" cy="{rb}" r="6" fill="#111"/>'
    o += T(X + 389, rt - 12, 'cathodes (−)', 12.5, 'bold', 'middle') + T(X + 389, rb + 21, 'anodes (+)', 12.5, 'bold', 'middle')
    o += blk + wlabel(X + 226, ym, 'l-', 'LED −', 12.5, True) + wlabel(X + 226, yp, 'l+', 'LED +', 12.5, True)
    o += box(X + 12, Y + 226, 492, 60, '#fde7e9', '#b00020', 2.5)
    s, _ = para(X + 22, Y + 243, 476, 'LED - is SWITCHED by the board. It is NOT ground: never join it to GND or to another cable. No resistor in the cable (47 ohm is on the board).', 12.6, 'bold', '#b00020'); o += s
    # ---- 3 top string
    X, Y = 30, 400; o += frame(X, Y, 516, 300, 'TOP STRING', 'top temperature string · block opens toward the window')
    blk, pts = kf(X + 96, Y + 74, ['GND', 'B', 'A', '3V3'], 'R', 'TOP STRING', pitch=40)
    names = {'tg': ('GND', 'ground'), 'tb': ('B', 'B (RS-485 only)'), 'ta': ('A', 'DATA (one-wire), or A'), 't3': ('3V3', 'string power')}
    for k, key in enumerate(('tg', 'tb', 'ta', 't3')): o += wire(f'M{pts[k][0]},{pts[k][1]} L{X+316},{pts[k][1]}', key, 6)
    o += blk
    for k, key in enumerate(('tg', 'tb', 'ta', 't3')):
        o += wlabel(X + 232, pts[k][1], key, names[key][0], 12.5, True) + T(X + 330, pts[k][1] + 5, names[key][1], 13.5, 'bold')
    s, _ = notes(X + 12, Y + 262, 496, ['ONE-WIRE string (as delivered): 3V3, A and GND. Leave B EMPTY.',
                                        'RS-485 string: re-solder jumper "OW/485" first, then use all four.'], 12.8); o += s
    # ---- 4 pyranometers
    X, Y = 554, 400; o += frame(X, Y, 516, 300, 'PYRANOMETER', 'two sensors, two wires each · block opens toward the window')
    blk, pts = kf(X + 96, Y + 74, ['A0', 'A1', 'A2', 'A3'], 'R', 'PYRANOMETER', pitch=40, silk=15)
    for k, key in enumerate(('p0', 'p1', 'p2', 'p3')): o += wire(f'M{pts[k][0]},{pts[k][1]} L{X+336},{pts[k][1]}', key, 6)
    o += blk
    for k, key in enumerate(('p0', 'p1', 'p2', 'p3')): o += wlabel(X + 240, pts[k][1], key, ['+', '−', '+', '−'][k], 12.5, True)
    for i, nm in enumerate(('INCIDENT', 'REFLECTED')):
        yy = pts[2 * i][1] - 15
        o += box(X + 336, yy, 166, 70, '#e8f0fb', '#111', 2) + T(X + 419, yy + 26, nm, 14.5, 'bold', 'middle') + T(X + 419, yy + 44, 'looks ' + ('UP' if i == 0 else 'DOWN'), 13, a='middle') + T(X + 419, yy + 61, f'pyranometer {i+1}', 12.5, a='middle')
    s, _ = notes(X + 12, Y + 262, 496, ['A0/A1 = incident and A2/A3 = reflected comes from the OLD firmware.', 'No ground or shield screw on this block.'], 12.8); o += s
    if BENCH:
        return sheet('D', 'SENSORS IN THE HEAD', 'Maxbotix, blue LEDs, top temperature string, pyranometers. Blocks drawn as they sit on the board, from above.', f'<g transform="translate(0,50)">{o}</g>')
    o += confirm(30, 708, 516, 98, ['Every wire colour and gauge on this sheet.', 'The labels printed on the real Maxbotix pads. Is P4 wired at all?',
                                    'How the two LEDs are joined: a splice, or two wires under each screw.'], 12.2)
    o += confirm(554, 708, 516, 98, ['Top string: one-wire or RS-485. The "OW/485" silkscreen reads the opposite way to its pads (see wiring-table.md).',
                                     'Pyranometer pairing for V6.0 firmware, and where the shield goes.'], 12.2)
    return sheet('D', 'SENSORS IN THE HEAD', 'Maxbotix, blue LEDs, top temperature string, pyranometers. Blocks drawn as they sit on the board, from above.', o, None)

# ============================ sheet E: antennas and modem ============================
def sheet_e():
    o = ''
    c = Crop('top', (120, 100, 172, 180), 30, 146, 290); o += c.svg()
    o += T(30, 138, 'TUBE-END HALF OF THE BOARD, FROM ABOVE', 13.5, 'bold')
    o += T(30, 116, 'No wires to cut on this sheet: one coax cable, one small jumper, two standoffs.', 15, 'bold')
    o += callout(356, 146, 330, 96, 'IRIDIUM 9603N', 'The modem. Presses onto the 20-pin socket under one edge; two standoffs hold the other edge.', *c.pt(150, 121), 'L', 'A2', size=14)
    ax, ay = c.pt(137.31, 135.31); bx, by = c.pt(162.31, 135.31)
    o += leader(356, 296, ax, ay)
    o += callout(356, 254, 330, 84, 'STANDOFFS: 5.5 mm, two', '', bx, by, 'L', '', head='#111')
    t, _ = para(366, 297, 316, 'NOT the 6 mm ones from the old board: they hold the modem 0.5 mm short of seated.', 14, 'bold', '#b00020'); o += t
    o += callout(356, 350, 330, 112, 'ANT ALT', 'U.FL socket. A short U.FL-to-U.FL jumper goes from here to the U.FL socket on the modem itself. Without it the modem has no antenna.', *c.pt(135.9, 165.75), 'L', 'J14', size=14)
    o += callout(356, 474, 330, 96, 'SAT/GPS ANT', 'SMA socket. The antenna cable screws on here. One antenna serves the modem and the GPS.', *c.pt(133.7, 173.3), 'L', 'J12', size=14)
    X, Y = 760, 146
    o += T(X, Y - 8, 'HOW THE RADIO SIGNAL GETS AROUND', 13.5, 'bold')
    def node(x, y, w, h, a, b='', fill='#e8f0fb'):
        return box(x, y, w, h, fill, '#111', 2) + T(x + w / 2, y + (h / 2 + 5 if not b else h / 2 - 3), a, 14.5, 'bold', 'middle') + (T(x + w / 2, y + h / 2 + 15, b, 12.5, a='middle') if b else '')
    o += wire(f'M{X+135},{Y+50} L{X+135},{Y+96}', 'r1', 7) + wire(f'M{X+135},{Y+140} L{X+135},{Y+176}', 'r1', 7)
    o += wire(f'M{X+90},{Y+226} L{X+60},{Y+226} L{X+60},{Y+262}', 'r2', 7) + wire(f'M{X+60},{Y+310} L{X+60},{Y+366}', 'r2', 7)
    o += wire(f'M{X+180},{Y+226} L{X+222},{Y+226} L{X+222},{Y+262}', 'r1', 4)
    o += node(X + 50, Y + 4, 170, 46, 'ANTENNA', 'outside the head', '#fff4d6')
    o += node(X + 40, Y + 96, 190, 46, 'SAT/GPS ANT', 'SMA on the board', '#dfe6ff')
    o += node(X + 60, Y + 176, 150, 50, 'switch', 'on the board', '#eee')
    o += node(X, Y + 262, 124, 48, 'ANT ALT', 'U.FL on the board', '#dfe6ff')
    o += node(X + 160, Y + 262, 124, 48, 'GPS', 'on the board', '#eee')
    o += node(X, Y + 366, 150, 48, 'IRIDIUM 9603N', 'its own U.FL')
    o += pill(X + 135, Y + 73, 'coax, SMA plug', 12.5) + pill(X + 76, Y + 338, 'U.FL jumper', 12.5)
    X, Y = 800, 610
    o += T(X, Y - 12, 'SIDE VIEW (not to scale)', 13.5, 'bold')
    o += f'<rect x="{X}" y="{Y+74}" width="270" height="14" fill="{BLUE}" stroke="#111" stroke-width="1.5"/>' + T(X + 64, Y + 104, 'main board', 12.5, a='middle')
    o += f'<rect x="{X+30}" y="{Y+20}" width="200" height="22" fill="#b0b4b8" stroke="#111" stroke-width="1.5"/>' + T(X + 130, Y + 14, 'IRIDIUM 9603N', 13, 'bold', 'middle')
    o += f'<rect x="{X+42}" y="{Y+42}" width="44" height="32" fill="#444" stroke="#111"/>' + T(X + 64, Y + 62, 'socket', 10.5, a='middle', fill='#fff')
    for sx in (X + 150, X + 204): o += f'<rect x="{sx}" y="{Y+42}" width="14" height="32" fill="#ffd54f" stroke="#111" stroke-width="1.5"/>'
    o += T(X + 184, Y + 104, 'two standoffs', 12.5, a='middle')
    o += f'<line x1="{X+244}" y1="{Y+42}" x2="{X+244}" y2="{Y+74}" stroke="#b00020" stroke-width="2.5"/>' + T(X + 250, Y + 63, '5.5', 13.5, 'bold', fill='#b00020')
    o += T(30, 146 + c.H + 16, 'The cables come up through the window in the board.', 12.5, fill='#333')
    o += box(30, 622, 410, 184, '#f4f6f8')
    s, _ = steps(42, 645, 392, ['Fit the two 5.5 mm standoffs to the board.', 'Line the modem up on the socket, press it home, fasten it to the standoffs.',
                                'Snap the U.FL jumper on at ANT ALT and on the modem: straight down, never sideways.',
                                'Screw the antenna cable onto SAT/GPS ANT, finger tight.'], 13.8, 'DO IT IN THIS ORDER')
    o += s
    o += confirm(452, 592, 330, 214, ['Standoff height 5.5 mm was read from a poor copy of Samtec\'s table. Check the SS4/ST4 mated-height drawing before buying.',
                                      'Standoff thread and screws.', 'U.FL jumper part number and length.', 'Antenna and antenna cable part numbers.',
                                      'Do not transmit with no antenna connected.'], 12.6)
    return sheet('E', 'ANTENNAS AND MODEM', 'SMA to the antenna, U.FL jumper from the Iridium 9603N to ANT ALT, 5.5 mm standoffs.', o)

# ============================ sheet F: bench set ============================
def sheet_f():
    o = ''
    c = Crop('top', (188, 110, 224, 160), 30, 146, 290); o += T(30, 138, 'FRONT CORNER, FROM ABOVE', 13.5, 'bold') + c.svg()
    o += T(30, 116, 'Nothing on this sheet goes in the buoy: it is what you need on the bench.', 15, 'bold')
    o += callout(350, 146, 270, 78, 'RESET', 'Restarts the board. The button nearer the corner of the board.', *c.pt(208.3, 117.4), 'L', 'SW101')
    o += callout(350, 234, 270, 78, 'USB', 'USB-C, stands straight up. Flashing, console, bench power.', *c.pt(201.6, 121.6), 'L', 'J103')
    o += callout(350, 322, 270, 78, 'BOOT', 'Hold it while tapping RESET to force download mode.', *c.pt(208.3, 124.9), 'L', 'SW102')
    o += callout(350, 440, 270, 96, 'QWIIC I2C', 'Add-on I2C device on a ready-made 4-wire Qwiic cable (JST SH, 1 mm). Keyed: goes in one way.', *c.pt(219, 157), 'L', 'J111')
    o += T(30, 146 + c.H + 16, 'RESET is above BOOT in this view. USB is to their left.', 12.5, fill='#333')
    cb = Crop('bottom', (170, 108, 220, 146), 650, 146, 420); o += T(650, 138, 'BACK OF THE BOARD (flipped over left to right)', 13.5, 'bold') + cb.svg()
    yb = 146 + cb.H + 16
    o += callout(650, yb, 204, 92, 'RX GPIO44', 'Board LISTENS here. Goes to the adapter\'s TX. 3.3 V logic.', *cb.pt(206.75, 130.75), 'T', 'TP104')
    o += callout(866, yb, 204, 92, 'TX GPIO43', 'Board TALKS here. Goes to the adapter\'s RX. 3.3 V logic.', *cb.pt(185, 129.25), 'T', 'TP103')
    o += T(650, yb + 112, 'Adapter ground: any GND screw, or a mounting hole.', 12.8, 'bold')
    o += T(650, yb + 129, 'Console pads are only needed if USB will not flash the board.', 12.8)
    X, Y = 650, yb + 142
    o += box(X, Y, 420, 146, '#fff', '#111', 2) + f'<rect x="{X}" y="{Y}" width="420" height="26" rx="8" fill="#111"/>' + T(X + 12, Y + 19, 'QWIIC I2C: pin order as it sits on the board, from above', 14.5, 'bold', fill='#fff')
    o += f'<rect x="{X+16}" y="{Y+34}" width="92" height="104" rx="5" fill="{BLUE}"/>'
    o += f'<rect x="{X+54}" y="{Y+38}" width="46" height="96" fill="#f5f5f0" stroke="#111" stroke-width="2"/>'
    q = [('q4', 'SCL', '4'), ('q3', 'SDA', '3'), ('q2', '3V3', '2'), ('q1', 'GND', '1')]
    for i, (key, nm, pin) in enumerate(q):
        cy = Y + 50 + i * 24
        o += f'<rect x="{X+60}" y="{cy-6}" width="34" height="12" fill="#cfd4d8" stroke="#111"/>' + T(X + 46, cy + 5, pin, 13, 'bold', 'end', '#fff')
        o += wire(f'M{X+100},{cy} L{X+190},{cy}', key, 5)
        o += T(X + 202, cy + 5, f'pin {pin} · {nm} · {W[key][4].split(" (")[0]} wire', 13.5, 'bold')
    o += T(X + 202, Y + 140, 'Standard Qwiic colours: check yours.', 11.8, fill='#333')
    o += box(30, 584, 606, 222, '#f4f6f8')
    s, _ = steps(42, 607, 280, ['Plug USB-C into USB. A serial port should appear.', 'No port, or upload fails: hold BOOT, tap RESET, release BOOT, upload again, tap RESET.',
                                'USB still dead: use the console pads on the back.'], 13.6, 'FLASHING')
    o += s
    s, _ = notes(340, 607, 288, ['Cut solder jumper "WDT" (beside USB) on bench boards, or the watchdog resets a blank board about once an hour.',
                                 'No panel switch on the bench: bridge "SW BYPASS".',
                                 'Test the Iridium from a battery or bench supply, not USB alone.',
                                 'Qwiic has power only while firmware has the switched 3.3 V rail on.'], 13, 'BENCH NOTES')
    o += s
    return sheet('F', 'BENCH SET: USB, BUTTONS, CONSOLE, QWIIC', 'For flashing and testing on the bench.', o)

CSS = """
@page { size: 11in 8.5in; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #777; }
.sheet { width: 11in; height: 8.5in; margin: 0.25in auto; background: #fff; box-shadow: 0 2px 12px rgba(0,0,0,.5); page-break-after: always; break-after: page; overflow: hidden; }
.sheet svg { width: 100%; height: 100%; display: block; }
@media print { html, body { background: #fff; } .sheet { margin: 0; box-shadow: none; } .sheet:last-child { page-break-after: auto; break-after: auto; }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
"""
def build_html():
    body = ''.join(f() for f in (sheet_a, sheet_b, sheet_b2, sheet_c, sheet_d, sheet_e, sheet_f))
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n<title>SIMB3 main board V6.0 wiring</title>\n'
            '<!-- GENERATED by build_wiring.py: do not edit by hand. Change the tables at the top of build_wiring.py and run it again. -->\n'
            f'<style>{CSS}</style></head><body>\n{body}\n</body></html>\n')
def build_bench():
    global BENCH
    BENCH = True
    try: body = ''.join(f() for f in (sheet_b, sheet_c, sheet_d))
    finally: BENCH = False
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n<title>SIMB3 main board V6.0 bench wiring</title>\n'
            '<!-- GENERATED by build_wiring.py: do not edit by hand. -->\n'
            f'<style>{CSS}</style></head><body>\n{body}\n</body></html>\n')
def build_md():
    o = ['# SIMB3 main board V6.0: wiring table', '',
         f'Generated by `build_wiring.py` on {DATE}; the same tables draw `wiring.html`. One row per wire. Read it aloud against the harness, one row at a time.',
         '', '**The board has not been built yet.** Pin names in the "to" column are the silkscreen text beside each screw, with the pad number in brackets.',
         '', '"TO CONFIRM" in the colour or gauge column means no file gives it: it is not a guess waiting to be trusted.', '']
    for name, rows in HARNESSES:
        o += [f'## {name}', '']
        if rows is POWER: o += ['MAIN + and MAIN - are in the umbilical table above: RED to MAIN +, BLACK to MAIN -.', '']
        if rows is UMBILICAL:
            o += [f"Cable part: **{CABLE['part'] or 'TO CONFIRM (not found in any file)'}**. Gauge: **{CABLE['gauge'] or 'TO CONFIRM'}**. "
                  f"Strip length at the screw block: **{CABLE['strip'] or 'TO CONFIRM'}**. Cut length: **{CABLE['length'] or 'TO CONFIRM'}**.", '']
        o += ['| Harness | From connector | From pin | To connector | To pin | Signal | Wire colour | Gauge | Notes | Source |', '|---|---|---|---|---|---|---|---|---|---|']
        for key, sig, fr, to, col, _, gauge, note, src in rows:
            o.append(f"| {name.split(' (')[0]} | {fr[0]} | {fr[1]} | {to[0]} | {to[1]} | {sig} | {col or 'TO CONFIRM'} | {gauge or 'TO CONFIRM'} | {note} | {src.replace(' ', ', ')} |")
        o.append('')
    o += ['## Physical order of the pins on each block', '',
          'Seen from above with the sensor tongue on the left and the front edge on the right (same as `../renders/routed-top.png`). From pad positions in the board file.', '',
          '| Block (silkscreen name) | Ref | Top to bottom | Wire side (from the 3D model: check on the real board) |', '|---|---|---|---|',
          '| TOP STRING | J17 | GND, B, A, 3V3 | right, into the window |', '| PYRANOMETER | J1 | A0, A1, A2, A3 | right, into the window |',
          '| CONTROLLER | J9 | 12V, GND, B, A | left, into the window |', '| MAIN | J101 | +, - | left, into the window |', '| BKUP | J102 | +, - | left, into the window |',
          '| MAXBOTIX | J104 | GND, P4, TX, V+ | right, front edge |', '| LED | J105 | -, + | right, front edge |', '| SWITCH | J110 | (two screws, no polarity) | right, front edge |',
          '| QWIIC I2C | J111 | SCL, SDA, 3V3, GND (pins 4, 3, 2, 1) | right, front edge |', '',
          '## Umbilical verification: traced through both netlists', '',
          'Controller board netlist: exported with kicad-cli from `../simb3-spark-aux-board-v0/` (the fabricated controller board; the folder `temp-string-controller-pcb-v0` holds an empty KiCad project) and compared with the pads in its board file. Main board: `docs/schematic-netlist.txt` and the board file.', '',
          '| Wire | Signal | Hull end | Hull-end circuit | Head end (main board) | Head-end circuit | Result |', '|---|---|---|---|---|---|---|',
          '| RED | Main battery + | 2-way Molex receptacle onto the pack: not on a netlist; cavity found by meter | the pack | J101 MAIN pin 1 "+", net /Power input and monitor/MAIN_IN+ | series diode D101 into the diode-OR, then panel switch and regulators | HEAD END VERIFIED; pack end cannot be |',
          '| BLACK | Main battery - | 2-way Molex receptacle onto the pack: not on a netlist | the pack | J101 MAIN pin 2 "-", net GND | board ground | HEAD END VERIFIED; pack end cannot be |',
          '| ORANGE | Controller +12 V | controller J1 pin 1, net /power/VIN_RAW | Q1 AO3401A drain (reverse-polarity FET), then +12V rail and buck U1 TPS562201. The LOAD | J9 CONTROLLER pin 1 "12V", net +12V | L103 from U103 TPS62933 buck, enabled by EN_12V. The SOURCE | VERIFIED |',
          '| BROWN | Controller ground | controller J1 pin 2, net GND | controller board ground | J9 CONTROLLER pin 2 "GND", net GND | board ground (same net as MAIN -) | VERIFIED: common ground |',
          '| GREEN | A | controller J1 pin 4, net /RS485_A | U3 MAX3491 pin 9, Y = driver non-inverting output | J9 CONTROLLER pin 4 "A", net /Controller port/A | U3 MAX3491 pin 12, A = receiver non-inverting input | VERIFIED: non-inverting to non-inverting; silkscreen A to A |',
          '| BLUE | B | controller J1 pin 3, net /RS485_B | U3 MAX3491 pin 10, Z = driver inverting output | J9 CONTROLLER pin 3 "B", net /Controller port/B | U3 MAX3491 pin 11, B = receiver inverting input | VERIFIED: inverting to inverting; silkscreen B to B |', '',
          '- **Two grounds, one net at the head:** BLACK (battery minus) and BROWN (controller ground) both land on board ground on the main board. That is correct. In the hull the controller board must NOT also get a separate wire to battery minus (the warning in `umbilical-wiring.svg`): BROWN is its only ground.',
          '- **Never RED on CONTROLLER:** that would put battery voltage (up to 18 V) on the 12 V line; the controller\'s limit is 16 V.',
          '- **Letters do not mislead:** A on the controller goes to A on the main board, B to B.',
          '- **Direction:** controller to main only. Controller U3 has DE and /RE tied to +3.3V (driver always on, receiver off, RO not connected). Main board U3 has DE and DI tied to GND and Y, Z not connected (receive-only); its /RE is driven from EN_12V through U5, so it listens only while the 12 V is on.',
          '- **Pin functions:** both boards fit the Tudi MAX3491ESD (LCSC C53286104). The pin numbers come from the two netlists; the controller project\'s `docs/parts.md` records the Tudi pin table as 2 RO, 3 /RE, 4 DE, 5 DI, 6-7 GND, 9 Y, 10 Z, 11 B, 12 A, 13-14 VCC. That A and Y are non-inverting and B and Z inverting is the Maxim MAX3491 definition; **the datasheet PDF itself could not be opened in this session (download timed out) and no copy is in the project folders.** Both ends use the same part, so Y to A and Z to B is the chip\'s own straight connection.',
          '- **Supply:** the main board is the only 12 V source on this cable, the controller the load. Controller input: buck TPS562201 (its parts.md: 17 V recommended maximum, 16 V design limit; bench checklist: never above 16 V). Reverse-polarity protection on the controller: P-channel FET Q1 AO3401A in the + line, gate to ground through 10k, 10 V Zener gate to source.',
          '- **If ORANGE (12V) and BROWN (GND) are swapped at either end** (the cable is straight, so either end is the same fault): by design Q1 stays off and the controller does not power. The data lines are NOT covered by Q1: the controller\'s ground then sits at +12 V, and its PSM712 clamp ties A and B to that through the diodes, so current flows into the main board\'s 510 ohm bias resistors and clamp. Whether that is harmless was not analysed and nothing has been tested. Treat it as a fault that must not reach power-on: meter check 1 catches it.',
          '- **Line conditions:** controller: 120 ohm (R13) across A and B at the driver, PSM712 clamp (D3). Main board: 510 ohm (R52) from A up to the 3.3 V bias enable (on with EN_12V), 510 ohm (R53) from B to ground, PSM712 clamp (D7), no termination resistor. Idle state is defined: with the cable in and the controller driver off, A - B = 3.3 V x 120 / (510 + 120 + 510) = about +0.35 V (receiver threshold is 0.2 V), which reads as the idle (mark) level; with nothing plugged in it is the full 3.3 V. With the controller powered its driver is always on and holds the line. The only termination is at the driving end, not at the receiver.',
          '- **Against the previous arrangement:** main board V5.1 J9 (Molex 26013115, netlist exported from `../simb3-main-board-pcb-v5.1/`) is pin 1 +12V, pin 2 GND, pin 3 /Airmar/B to U3 pin 11, pin 4 /Airmar/A to U3 pin 12: the same four signals on the same pin numbers and the same receiver pins as V6.0 J9, and the same controller pins as `umbilical-wiring.svg`. The bench checklist says that link had not yet run on hardware when it was written, so it is a matching design, not a proven one.', '',
          '## Spare conductors', '',
          f"The cable has ten conductors. Six are used. The other four ({', '.join(SPARES)}) are {SPARE_RULE}. Each conductor is 24 AWG, 95 ohm/km (Tensility drawing), so a pair is about 0.19 ohm per metre there and back. "
          'Battery pair (RED, BLACK): at a 1 A peak that is roughly 0.19 V lost per metre of cable. Controller pair (ORANGE, BROWN): tens of milliamps, negligible. '
          'So if the cable is long, the battery pair is the one to double up onto spares. Decided for now: no doubling, which also keeps one conductor per crimp and per screw.', '',
          '## Battery connector at the hull end', '',
          'Cameron, 2026-11-18: "a female 2-position Molex to plug into the male Molex on the battery". No fuse (decided). Family is Mini-Fit Jr (confirmed by Cameron 2026-11-18), receptacle housing 39-01-2020. House convention (Cameron, 2026-11-18): the black wire, battery minus, goes in the cavity next to the latch.', '',
          '**The cavity rule is a convention, not something traced on a netlist.** Other evidence: main board V5.1 battery header J8 (Mini-Fit Jr 2-way, netlist exported from `../simb3-main-board-pcb-v5.1/`) is pin 1 = GND, pin 2 = +18 V battery, and the 2023 harness drawing (`V4_MAIN_SINGLE_HARNESS.pdf`, "TO BATTERY") labels its two cavities 18V and BATT GND without saying which face is drawn or where the latch is. Neither says how the connector on today\'s pack is wired. So: crimp BLACK next to the latch and RED away from it, check with the meter that the pack\'s own connector agrees BEFORE crimping (check 4), and confirm with check 5.', '',
          'Two Molex plugs now sit at the hull end (2-way for the pack, 4-way for the controller board). Nothing found shows they cannot be cross-plugged, so the rule on the sheet is: 2-way only onto the pack, 4-way only onto the controller board, never force a plug.', '',
          '## Controller plug (Molex Mini-Fit Jr, housing 39-01-2040)', '',
          'Seen from the wire side with the latch up: top row 4 (A, GREEN), 3 (B, BLUE); bottom row 2 (GND, BROWN), 1 (12V, ORANGE), pin 1 bottom right. Worked out from the pad positions of the board header '
          '(Molex 26013115) and the latch position in its 3D model. **Check against the numbers moulded on the housing.**', '',
          '## Not wires, but part of the job', '',
          '| Item | Where | Note | Source |', '|---|---|---|---|',
          '| Solder jumper OW/485 (JP3) | near BKUP BYPASS | As delivered: one-wire (centre pad bridged to the pad nearer the front edge). For RS-485 cut that bridge and join the centre to the other pad. The silkscreen text reads "OW/485" left to right but the pads are 485, centre, OW left to right. | N1, B1 |',
          '| Solder jumper MAXB 5V/3V3 (JP105) | front edge | As delivered: 5 V to the Maxbotix. | N1, S2 |',
          '| Solder jumper SW BYPASS (JP110) | beside SWITCH | Open as delivered. Bridge it to run with no panel switch. | N1, S1 |',
          '| Solder jumper WDT (JP104) | beside USB | Cut on bench boards. | START-HERE.md |',
          '| Crimp sockets for both umbilical plugs | hull end | Molex 39-00-0046 (reel) or 39-00-0047 (loose): Mini-Fit Jr female, 22 to 28 AWG, insulation 0.90 to 1.80 mm. Fits the 24 AWG, 1.2 mm cable. The commoner 39-00-0038/0039 (18 to 24 AWG, thicker insulation) is the wrong one. Needs the matching Mini-Fit crimp tool. | M1 |',
          '| Screw blocks KF128-2.54 | CONTROLLER, MAIN and the rest | Wire range 18 to 26 AWG, 8 A: 24 AWG stranded goes straight in, ferrule optional. Strip length not established: strip only as much as the block swallows, no bare copper showing. | K1 |',
          '| Modem standoffs | under the Iridium 9603N | 5.5 mm, two. Confirm the height on Samtec\'s drawing. | START-HERE.md |', '',
          '## Sources', '', '| Code | Source | What it was used for |', '|---|---|---|']
    o += [f'| {a} | {b} | {c} |' for a, b, c in SOURCES]
    o += ['', '## To confirm with Cameron', '',
          '1. Umbilical: strip length at the screw blocks and cut length.',
          '2. Umbilical battery connector: that the pack in hand follows the black-at-latch convention. Meter it before crimping.',
          '3. Controller plug pin 1 position: derived from the board file and 3D model, not from a Molex drawing. Check the numbers moulded on the housing.',
          '4. Wire gauge, strip length and wire colours for every harness other than the umbilical.',
          '5. Which way each screw block opens: taken from the 3D model. A single-row block can be soldered either way round.',
          '6. 9 V backup lead colours, quick-disconnect part for the switch.',
          '7. Maxbotix: confirm the pad labels printed on the real sensor (datasheet order: Pin 1 to Pin 5, V+, GND). Whether P4 is wired at all.',
          '8. Blue LEDs: how the two are joined (splice in the cable, or two wires under each screw) and their lead colours.',
          '9. Top string: wire colours; one-wire or RS-485. The OW/485 silkscreen reads the opposite way to its pads.',
          '10. Pyranometers: A0/A1 incident and A2/A3 reflected comes from the legacy firmware, not from V6.0 firmware. Wire colours. Where the shield goes (the block has no ground screw).',
          '11. Modem standoffs: 5.5 mm height, thread, screws. U.FL jumper part and length. Antenna cable.',
          '12. Qwiic cable colours are the published convention, not checked against a cable.', '']
    return '\n'.join(o)
if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(here, 'wiring.html'), 'w').write(build_html())
    open(os.path.join(here, 'wiring-table.md'), 'w').write(build_md())
    open(os.path.join(here, 'wiring-bench.html'), 'w').write(build_bench())
    print('wrote wiring.html and wiring-table.md')
