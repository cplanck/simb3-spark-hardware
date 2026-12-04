#!/usr/bin/env python3
"""
Mini Spark: a small, friendly pole-top sensor head in the SIMB3 Spark family.

Parametric build123d model. Every key dimension is a named parameter below;
change one and re-run:

    python mini_spark.py            # build, check, export STL / STEP / 3MF
    python render_previews.py       # PNG previews into renders/iterNN/

Coordinates (mm): the pole axis is the Z axis, Z = 0 is the underside of the
head's floor, +Y points to the face (the "nose" with the eye and the sounder),
+X is the head's left-hand side seen from the front... i.e. the viewer's right.

Printed parts
  body        white  : teardrop shell, floor, flange ring, sounder seat, face
  visor       black  : 0.8 mm skin inlaid in the body's face (same object as
                       the body in the 3MF, second filament)
  cap         blue   : lid, 4 x M3 into heat-set inserts in the body
  collar      blue   : pole socket + mounting plate (the IMU lives here) +
                       battery sleeve that hangs down inside the pipe
  sounder_nut grey   : printed 3/4"-14 NPS jam nut for the MaxSonar
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

from build123d import (
    Axis, Box, Compound, Cone, Cylinder, Face, Location, Locations, Plane,
    Polygon, Pos, Rot, RectangleRounded, RegularPolygon, Solid, Sphere,
    Vector, Wire, export_step, export_stl, extrude, loft, make_face, Circle,
    Sketch, SlotCenterPoint, Mode, Align,
)

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# PARAMETERS
# ---------------------------------------------------------------------------
# Pole: 2" Schedule 40 PVC by default.  3/4" Sch40: POLE_OD = 26.7, POLE_ID = 20.9
#                                       1"   Sch40: POLE_OD = 33.4, POLE_ID = 26.6
POLE_OD = 60.3            # 2.375"
POLE_ID = 52.5            # ~2.067" nominal (2.047" min); only used for the battery sleeve check
SOCKET_CLEAR_R = 0.3      # radial clearance on the pole (PVC OD varies: measure yours)
SOCKET_DEPTH = 26.0       # how far the pole goes into the collar
SOCKET_WALL = 4.5
SET_SCREW_Z = -21.0       # height of the two M3 set-screw inserts in the collar

# Head plan: a teardrop (hull of two circles), like the full Spark's body.
R_REAR = 40.0             # rear lobe radius, centred on the pole axis
R_NOSE = 27.0             # nose radius
NOSE_Y = 62.0             # nose centre = sounder axis, ahead of the pole axis
WALL = 2.4
FLOOR = 4.0
BODY_H = 54.0             # floor underside to body rim
FLANGE_OUT = 4.0          # flange ring sticks out this far
FLANGE_H = 10.0           # flange ring height (top 4 mm is a 45 deg chamfer)

CAP_H = 12.0
CAP_OVERHANG = 0.8        # cap lip proud of the body, like the Spark's cap
CAP_TOP = 3.0
CAP_SOFT_R = 8.0          # rounded shoulder on the cap: arc from vertical to 45 deg ...
CAP_TOP_INSET = 4.5       # ... then 45 deg to the flat top (prints upside down without support)
SPIGOT_DEPTH = 5.0
SPIGOT_T = 1.8
FIT = 0.25                # clearance on sliding fits

# Visor (the black face panel) and the eye
VISOR_W = 42.0            # projected width
VISOR_Z0 = 15.0
VISOR_Z1 = 50.0
VISOR_R = 7.0
VISOR_DEPTH = 0.8
EYE_Z = 40.0              # 10 mm LED centre height
LED_HOLE = 10.5           # 10.0 mm LED + 0.25 radial
LED_FLANGE_D = 11.6       # counterbore for the 11 mm LED flange
BEZEL_D = 17.0
BEZEL_PROUD = 1.4
FACE_BOSS_Y = NOSE_Y + R_NOSE - 10.0   # inside face of the eye/mic boss

# Microphone (INMP441, 14 mm round, port on the bottom face)
MIC_Z = 25.0
MIC_D = 14.0
MIC_POCKET_D = 14.5
MIC_POCKET_DEPTH = 2.0
SMILE_R = 7.5             # grille holes on a smile arc
SMILE_HOLE = 1.6
SMILE_N = 7

# MaxSonar MB7374 (datasheet, "3/4 in NPS WR housing")
SONAR_THREAD_OD = 26.2
SONAR_THREAD_LEN = 14.4   # thread end to hex
SONAR_HEX_AF = 34.8
SONAR_HEX_H = 7.9
SONAR_HORN_D = 43.8
SONAR_BODY_LEN = 50.7     # hex face to horn mouth
SONAR_PCB_LEN = 5.8
BEAM_HALF_ANGLE = 15.0     # clearance cone checked below the horn mouth
SONAR_SHOULDER_TO_MOUTH = 51.07   # vendor STEP
# The sounder lives in a printed "chin pod" under the nose (the mini's version of the
# Spark's Bottom Flange seat): shoulder pocket + 4 mm roof + a sideways nut slot.
# The pod is tilted forward so the beam cone leans away from the pole.
SONAR_TILT = 18.0         # deg forward. 15 deg beam + ~3 deg: the cone's near edge diverges from the pole
POD_R = 23.0
POD_H = 24.0              # pod bottom face to the floor, measured along the sensor axis at the centre
SHOULDER_AF = 34.8        # octagonal shoulder ("housing nut") above the horn, across flats
HEX_POCKET = 3.0          # shoulder sits this deep in the pod (centres the sensor)
POD_ROOF = 4.0
SONAR_HOLE = 27.0         # plain clearance hole for the 26.2 thread (0.4 radial)
NUT_AF = 38.4             # printed nut, 12-sided so it can't turn in its pocket
NUT_POCKET_CLEAR = 0.3    # nut flats to pocket walls
NUT_H = 7.0
NUT_THREAD_CLEAR = 0.4    # radial, printed thread to the sensor thread
TPI = 14
POD_SCREWS_R = 18.5       # 3 x M3 from inside the head into inserts in the pod
BEAM_MARGIN = 10.0        # side-lobe margin added to the beam cone in the pole check

# Heltec WiFi LoRa 32 V4 (datasheet rev 1.4 drawing)
HEL_L, HEL_W, HEL_T = 51.7, 25.4, 1.56
HEL_Y = 20.0              # board centre Y
HEL_Z = 36.0              # underside of the PCB
HEL_HOLES_X = (15.48, 44.48)  # from the USB edge (Heltec V4.3.1 STEP: 2.8 mm holes)
HEL_HOLES_DY = 7.0        # +-
HEL_EDGE_CLEAR = 0.25     # board edge to its locating walls
DUPONT = 20.0             # space kept for female jumper housings + bend

# Adafruit LSM6DSOX (4438): 25.4 x 17.78, holes 2.5 at (2.54,15.24),(22.86,15.24)
LSM_L, LSM_W = 25.4, 17.78
LSM_C = (0.0, -22.0)      # centre on the collar plate (long axis along X)
LSM_POCKET_DEPTH = 5.0

# Battery: flat LiPo pouch standing in a sleeve inside the top of the pipe.
# 503450 = 5 x 34 x 50, 603048 = 6 x 30 x 48, 103450 = 10 x 34 x 50
BATT_L, BATT_W, BATT_T = 50.0, 34.0, 10.0   # bay is sized for the biggest
BATT_CLEAR = 1.0
SLEEVE_WALL = 1.6

# Collar plate
PLATE_T = 8.0
PLATE_R = 40.0
PLATE_SCREWS = [(-26.0, -26.0), (26.0, -26.0), (-30.0, 22.0), (30.0, 22.0)]

# Cap screws (M3 into heat-set inserts hanging from the body rim)
CAP_SCREWS = [(-27.0, -12.0), (27.0, -12.0), (-16.0, 73.5), (16.0, 73.5)]
INSERT_D = 4.0            # M3 heat-set insert hole (e.g. M3 x 5.7)
INSERT_L = 6.5
M3_CLEAR = 3.5
M3_HEAD_D = 6.4

SMA_POS = (27.0, 8.0)     # SMA bulkhead hole in the cap for the LoRa antenna
SMA_HOLE = 6.6

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def plan(off: float = 0.0) -> Face:
    """Teardrop plan outline offset by `off` (exact for a hull of circles)."""
    r1, r2, d = R_REAR + off, R_NOSE + off, NOSE_Y
    s = (r1 - r2) / d
    c = math.sqrt(1 - s * s)
    quad = Polygon((r1 * c, r1 * s), (r2 * c, d + r2 * s),
                   (-r2 * c, d + r2 * s), (-r1 * c, r1 * s), align=None)
    sk = Circle(r1) + Pos(0, d) * Circle(r2) + quad
    return sk.faces()[0] if len(sk.faces()) == 1 else Face.fuse(*sk.faces())


def prism(off: float, z0: float, z1: float):
    return Pos(0, 0, z0) * extrude(plan(off), z1 - z0)


def plan_loft(off0, z0, off1, z1):
    return loft([Pos(0, 0, z0) * plan(off0), Pos(0, 0, z1) * plan(off1)])


def half_width(y: float, off: float = 0.0) -> float:
    r1, r2, d = R_REAR + off, R_NOSE + off, NOSE_Y
    s = (r1 - r2) / d
    c = math.sqrt(1 - s * s)
    y1, y2 = r1 * s, d + r2 * s
    if y <= y1:
        return math.sqrt(max(r1 * r1 - y * y, 0))
    if y >= y2:
        return math.sqrt(max(r2 * r2 - (y - d) ** 2, 0))
    t = (y - y1) / (y2 - y1)
    return r1 * c + t * (r2 * c - r1 * c)


def cyl(r, h, x=0, y=0, z=0):
    return Pos(x, y, z) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def ycyl(r, y0, y1, x=0, z=0):
    """cylinder along +Y"""
    return Pos(x, y0, z) * Rot(-90, 0, 0) * Cylinder(r, y1 - y0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def xcyl(r, x0, x1, y=0, z=0):
    return Pos(x0, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def yz_profile(pts, x0, x1):
    """extrude a (y,z) polygon along X from x0 to x1"""
    face = Plane.YZ.offset(x0) * Polygon(*pts, align=None)
    return extrude(face, x1 - x0)


def hanging_boss(x, y, z_top, r=4.6, h=12.0):
    """vertical boss under the rim with a 45 deg cone underneath (prints w/o support)"""
    c = cyl(r, h, x, y, z_top - h)
    cone = Pos(x, y, z_top - h - r) * Cone(0.01, r, r, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return c + cone


# ---------------------------------------------------------------------------
# printed parts
# ---------------------------------------------------------------------------

def sonar_axis():
    """where the sensor axis crosses the underside of the floor (z = 0)"""
    return (0.0, NOSE_Y)


def pod_frame() -> Location:
    """local frame of the sounder: origin = pod bottom-face centre, local +Z points up the
    sensor axis (toward the head), tilted back by SONAR_TILT so the beam leans forward"""
    t = math.radians(SONAR_TILT)
    a = (0.0, NOSE_Y + POD_H * math.sin(t), -POD_H * math.cos(t))
    return Location(a) * Rot(SONAR_TILT, 0, 0)


def pod_matrix():
    import numpy as _np
    t = math.radians(SONAR_TILT)
    m = _np.eye(4)
    c, s_ = math.cos(t), math.sin(t)
    m[:3, :3] = [[1, 0, 0], [0, c, -s_], [0, s_, c]]
    m[:3, 3] = [0.0, NOSE_Y + POD_H * s_, -POD_H * c]
    return m


def lcyl(r, s0, s1):
    """cylinder on the sensor axis between local heights s0 and s1"""
    return Pos(0, 0, s0) * Cylinder(r, s1 - s0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def make_pod():
    F = pod_frame()
    shoulder = HEX_POCKET
    roof_top = shoulder + POD_ROOF
    pod = lcyl(POD_R, 0, POD_H + 30)
    # round pocket for the octagonal shoulder: the nut is the keyed part, so the sensor
    # can be screwed up into it by hand and still seats square in the pocket
    pod -= lcyl(SHOULDER_AF / 2 / math.cos(math.pi / 8) + 0.3, -1, shoulder)
    pod -= lcyl(SONAR_HOLE / 2, -1, POD_H + 40)                      # clearance hole
    # nut pocket from the top: drop the nut in before the pod is screwed to the head;
    # 12-sided so the nut can't turn while the sensor is screwed up into it
    nut_pocket = RegularPolygon((NUT_AF / 2 + NUT_POCKET_CLEAR) / math.cos(math.pi / 12), 12, rotation=15)
    pod -= Pos(0, 0, roof_top) * extrude(nut_pocket, POD_H + 30)
    pod = F * pod
    pod = pod & Pos(0, 0, -100) * Box(400, 400, 200)                 # flat top against the floor
    pod &= prism(FLANGE_OUT, -200, 1)                                # stay inside the flange outline
    for (x, y) in pod_screws():
        pod -= cyl(INSERT_D / 2, INSERT_L, x, y, -INSERT_L)
    return pod


def pod_screws():
    sx, sy = sonar_axis()
    return [(sx - POD_SCREWS_R, sy), (sx + POD_SCREWS_R, sy), (sx, sy - POD_SCREWS_R)]


def make_body():
    # shell
    outer = prism(0, 0, BODY_H)
    flange = prism(FLANGE_OUT, 0.8, FLANGE_H - FLANGE_OUT) + plan_loft(
        FLANGE_OUT, FLANGE_H - FLANGE_OUT, 0, FLANGE_H) + plan_loft(
        FLANGE_OUT - 0.8, 0, FLANGE_OUT, 0.8)
    body = outer + flange
    body -= prism(-WALL, FLOOR, BODY_H + 1)

    sx, sy = sonar_axis()
    # sounder: wire hole into the pod, 3 screws down into the pod's inserts
    body -= cyl(SONAR_HOLE / 2 + 1.0, 50, sx, sy, -1)
    for (x, y) in pod_screws():
        body -= cyl(M3_CLEAR / 2, 20, x, y, -1)
        body -= cyl(M3_HEAD_D / 2 + 0.2, 10, x, y, FLOOR - 1.0)

    # Heltec cradle: the board's underside is crowded around its 2.8 mm holes (0402s
    # within 1 mm, SH1.0 battery/GPS connectors at the USB end), so it sits on the two
    # clear strips at its short ends instead, located by low walls around the corners.
    bx0 = HEL_CX() - HEL_L / 2                     # USB edge
    bx1 = HEL_CX() + HEL_L / 2                     # antenna edge
    y0, y1 = HEL_Y - HEL_W / 2, HEL_Y + HEL_W / 2
    g = 0.25                                       # radial clearance to the board edge
    top = HEL_Z + HEL_T + 1.6                      # locating walls rise 1.6 mm above the PCB top
    # antenna end: pad under the last 2.9 mm (nothing on the bottom there) + end wall
    body += box(bx1 - 2.9, bx1 + g + 2.0, y0 - g - 2.0, y1 + g + 2.0, FLOOR - 0.5, HEL_Z) & prism(-0.5, 0, BODY_H)
    body += (box(bx1 + g, bx1 + g + 2.0, y0 - g - 2.0, y1 + g + 2.0, HEL_Z - 1, top)
             + box(bx1 - 2.9, bx1 + g + 2.0, y0 - g - 2.0, y0 - g, HEL_Z - 1, top)
             + box(bx1 - 2.9, bx1 + g + 2.0, y1 + g, y1 + g + 2.0, HEL_Z - 1, top)) & prism(-0.5, 0, BODY_H)
    # USB end: strip under the first 1.0 mm, plus corner pads clear of the connectors
    body += box(bx0 - 3.0, bx0 + 1.0, y0 - g - 2.0, y1 + g + 2.0, FLOOR - 0.5, HEL_Z) & prism(-0.5, 0, BODY_H)
    for ya, yb in ((y0, y0 + 4.1), (y1 - 4.1, y1)):
        body += box(bx0 - 0.5, bx0 + 2.0, ya, yb, FLOOR - 0.5, HEL_Z) & prism(-0.5, 0, BODY_H)
    body += (box(bx0 - 3.0, bx0 + 2.0, y0 - g - 2.0, y0 - g, HEL_Z - 1, top)
             + box(bx0 - 3.0, bx0 + 2.0, y1 + g, y1 + g + 2.0, HEL_Z - 1, top)) & prism(-0.5, 0, BODY_H)
    # USB-C opening in the left wall
    usb_z = HEL_Z + HEL_T + 1.6
    # USB-C access slot: 14 x 8.6 through the left wall, also clears the cradle wall
    body -= box(-R_REAR - 5, bx0 + 0.5, HEL_Y - 7.0, HEL_Y + 7.0, usb_z - 4.3, usb_z + 4.3)

    # floor openings: battery slot (over the sleeve), IMU window
    bw, bt = BATT_W + BATT_CLEAR, BATT_T + BATT_CLEAR
    body -= box(-bw / 2, bw / 2, -bt / 2, bt / 2, -1, FLOOR + 1)
    lx, ly = LSM_C
    body -= box(lx - LSM_L / 2 + 1.5, lx + LSM_L / 2 - 1.5, ly - LSM_W / 2 + 1.5, ly + LSM_W / 2 - 1.5, -1, FLOOR + 1)
    # collar plate screws: counterbored through the floor (heads inside)
    for (x, y) in PLATE_SCREWS:
        body += cyl(4.6, 3.0, x, y, FLOOR - 0.5) & prism(-0.5, 0, BODY_H)
        body -= cyl(M3_CLEAR / 2, 20, x, y, -1)
        body -= cyl(M3_HEAD_D / 2, 10, x, y, FLOOR + 1.5)

    # cap screw bosses hanging from the rim
    for (x, y) in CAP_SCREWS:
        body += cyl(4.6, BODY_H - FLOOR + 0.5, x, y, FLOOR - 0.5) & prism(-0.3, 0, BODY_H)   # full-height column
        body -= cyl(INSERT_D / 2, INSERT_L, x, y, BODY_H - INSERT_L)
        body -= cyl(M3_CLEAR / 2 - 0.2, 14, x, y, BODY_H - 14)

    # face boss (eye + mic), 45 deg underside
    fy = FACE_BOSS_Y
    top = min(EYE_Z + 11, BODY_H - SPIGOT_DEPTH - 1)
    bot = MIC_Z - 9
    face_boss = yz_profile([(fy, top), (fy, bot), (fy + 9, bot - 9),
                            (NOSE_Y + R_NOSE + 2, bot - 9), (NOSE_Y + R_NOSE + 2, top)], -11, 11)
    body += face_boss & prism(-0.01, 0, BODY_H)

    # visor recess skin (removed from body, becomes the visor part)
    skin = visor_skin()
    body -= skin
    # eye bezel ring (white, proud of the visor)
    front = NOSE_Y + R_NOSE
    bezel = ycyl(BEZEL_D / 2, NOSE_Y + R_NOSE - 6, front + BEZEL_PROUD, 0, EYE_Z)
    body += bezel
    # LED: through hole + flange counterbore from inside
    body -= ycyl(LED_HOLE / 2, fy - 5, front + 5, 0, EYE_Z)
    led_seat_y = front - 4.0           # flange seats here; ~8 mm of LED proud of the bezel
    body -= ycyl(LED_FLANGE_D / 2, fy - 5, led_seat_y, 0, EYE_Z)
    # mic: pocket, acoustic chamber, smile grille
    body -= ycyl(MIC_POCKET_D / 2, fy - 5, fy + MIC_POCKET_DEPTH, 0, MIC_Z)
    chamber = box(-7.5, 7.5, fy + MIC_POCKET_DEPTH - 0.01, front - 3.0, MIC_Z - 3.5, MIC_Z + 3.5)
    body -= chamber
    for hx, hz in smile_points():
        body -= ycyl(SMILE_HOLE / 2, fy, front + 3, hx, hz)
    return body


def HEL_CX():
    """X of the Heltec centre: USB edge 1.2 mm from the left wall."""
    y_edge = HEL_Y + HEL_W / 2
    w = min(half_width(HEL_Y - HEL_W / 2, -WALL), half_width(y_edge, -WALL))
    return -w + 1.2 + HEL_L / 2


def smile_points():
    pts = []
    for i in range(SMILE_N):
        a = math.radians(210 + 120 * i / (SMILE_N - 1))
        pts.append((SMILE_R * math.cos(a), MIC_Z + 3.0 + SMILE_R * math.sin(a) + 2.5))
    return pts


def visor_skin():
    region = Plane.XZ.offset(-(NOSE_Y)) * RectangleRounded(VISOR_W, VISOR_Z1 - VISOR_Z0, VISOR_R)
    region = Pos(0, 0, (VISOR_Z0 + VISOR_Z1) / 2) * region
    pr = extrude(region, -(R_NOSE + 10))   # Plane.XZ normal is -Y, so negative goes +Y
    shell = prism(0, VISOR_Z0 - 1, VISOR_Z1 + 1) - prism(-VISOR_DEPTH, VISOR_Z0 - 2, VISOR_Z1 + 2)
    return pr & shell


def make_visor():
    v = visor_skin()
    front = NOSE_Y + R_NOSE
    v -= ycyl(BEZEL_D / 2, NOSE_Y, front + 5, 0, EYE_Z)
    for hx, hz in smile_points():
        v -= ycyl(SMILE_HOLE / 2, NOSE_Y, front + 3, hx, hz)
    return v


def soft_profile(o_side, z_top, extra=0.0):
    """(offset, z) sections of the cap's rounded shoulder, top down to where it is vertical"""
    R, inset = CAP_SOFT_R, CAP_TOP_INSET
    a45 = math.radians(45)
    arc_h = R * math.sin(a45)
    arc_in = R * (1 - math.cos(a45))
    line_h = inset - arc_in
    secs = [(o_side - inset - extra, z_top)]
    z45 = z_top - line_h
    for deg in (45, 30, 15, 0):
        a = math.radians(deg)
        secs.append((o_side - R * (1 - math.cos(a)) - extra, z45 - (arc_h - R * math.sin(a))))
    return secs   # top first


def soft_solid(o_side, z_bot, z_top, extra=0.0):
    secs = soft_profile(o_side, z_top, extra)
    zv = secs[-1][1]
    faces = [Pos(0, 0, z) * plan(o) for o, z in reversed(secs)]
    return prism(o_side - extra, z_bot, zv) + loft(faces)


def make_cap():
    z0, z1 = BODY_H, BODY_H + CAP_H
    o = CAP_OVERHANG
    cap = soft_solid(o, z0, z1)
    cav = soft_solid(o, z0 - 1, z1 - CAP_TOP, extra=WALL)
    cap -= cav
    # spigot ring locating inside the body rim
    sp = prism(-WALL - FIT, z0 - SPIGOT_DEPTH, z0 + 0.5) - prism(-WALL - FIT - SPIGOT_T, z0 - SPIGOT_DEPTH - 1, z0 + 1)
    for (x, y) in CAP_SCREWS:
        sp -= cyl(4.6 + 0.6, 20, x, y, z0 - 10)
    # ledge joining the spigot to the cap wall, with a 45 deg fillet so it prints upside down
    si = -WALL - FIT - SPIGOT_T
    ring = prism(o - 0.5, z0, z0 + 1.5 + 3.0) - (prism(si, z0 - 1, z0 + 1.5)
                                                  + plan_loft(si, z0 + 1.5, si + 3.0, z0 + 4.5)
                                                  + prism(si + 3.0, z0 + 4.4, z1))
    for (x, y) in CAP_SCREWS:
        ring -= cyl(M3_CLEAR / 2, 20, x, y, z0 - 5)
    sp -= cyl(0.01, 0.01, 0, 0, 0)
    cap += sp + (ring & prism(o, z0, z1))
    # screw posts down to the rim, counterbored from the top
    for (x, y) in CAP_SCREWS:
        cap += cyl(4.2, CAP_H - 0.5, x, y, z0) & soft_solid(o - 0.3, z0, z1)
        cap -= cyl(M3_CLEAR / 2, CAP_H + 2, x, y, z0 - 1)
        cap -= cyl(M3_HEAD_D / 2 + 0.2, 10, x, y, z1 - 2.5)
    # SMA bulkhead hole (LoRa antenna)
    cap -= cyl(SMA_HOLE / 2, CAP_H + 2, SMA_POS[0], SMA_POS[1], z0)
    return cap


def make_collar():
    sid = POLE_OD + 2 * SOCKET_CLEAR_R
    sod = sid + 2 * SOCKET_WALL
    z_plate0 = -PLATE_T
    plate = cyl(PLATE_R, PLATE_T, 0, 0, z_plate0)
    # keep the plate inside the flange footprint and clear of the sounder hex
    plate &= prism(FLANGE_OUT - 1.0, z_plate0 - 1, 1)
    sx, sy = sonar_axis()
    plate -= pod_keepout()
    tube = cyl(sod / 2, SOCKET_DEPTH, 0, 0, z_plate0 - SOCKET_DEPTH) - cyl(sid / 2, SOCKET_DEPTH + 1, 0, 0, z_plate0 - SOCKET_DEPTH - 1)
    collar = plate + tube
    # set screws: two radial M3 inserts (rear and left) in thickened pads
    for ang in (-90, 180):
        a = math.radians(ang)
        px, py = (sod / 2) * math.cos(a), (sod / 2) * math.sin(a)
        h = -PLATE_T - (SET_SCREW_Z - 5.5)                      # rib up to the plate: prints without support
        pad = Pos(0, 0, SET_SCREW_Z - 5.5 + h / 2) * Rot(0, 0, ang) * Pos(sod / 2 + 1.0, 0, 0) * Box(5, 11, h)
        collar += pad
        collar -= Pos(0, 0, SET_SCREW_Z) * Rot(0, 0, ang) * Pos(sid / 2 - 1, 0, 0) * Rot(0, 90, 0) * Cylinder(
            INSERT_D / 2, 20, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # inserts for the plate screws (screws come down from inside the body)
    for (x, y) in PLATE_SCREWS:
        collar -= cyl(INSERT_D / 2, INSERT_L, x, y, -INSERT_L)
    # IMU pocket on top of the plate + pilot holes for 2 x M2.5 self-tappers
    lx, ly = LSM_C
    collar -= box(lx - LSM_L / 2 - 0.25, lx + LSM_L / 2 + 0.25, ly - LSM_W / 2 - 0.25, ly + LSM_W / 2 + 0.25,
                  -LSM_POCKET_DEPTH, 1)
    for hx, hy in lsm_holes():
        collar -= cyl(1.1, 6, hx, hy, -LSM_POCKET_DEPTH - 3)
    # battery sleeve hanging into the pipe, open at the top through the plate
    bw, bt = BATT_W + BATT_CLEAR, BATT_T + BATT_CLEAR
    sl_len = BATT_L + 4
    sleeve = box(-bw / 2 - SLEEVE_WALL, bw / 2 + SLEEVE_WALL, -bt / 2 - SLEEVE_WALL, bt / 2 + SLEEVE_WALL,
                 z_plate0 - sl_len, z_plate0 + 0.1)
    sleeve -= box(-bw / 2, bw / 2, -bt / 2, bt / 2, z_plate0 - sl_len + SLEEVE_WALL, 1)
    # windows in the broad faces (lighter, and lets you see/push the cell)
    for s in (-1, 1):
        sleeve -= box(-bw / 2 + 5, bw / 2 - 5, s * bt / 2 - 3 * SLEEVE_WALL if s > 0 else -bt / 2 - 3 * SLEEVE_WALL,
                      s * bt / 2 + 3 * SLEEVE_WALL if s > 0 else -bt / 2 + 0.1,
                      z_plate0 - sl_len + 8, z_plate0 - 8) if False else Box(0.01, 0.01, 0.01)
    collar += sleeve
    collar -= box(-bw / 2, bw / 2, -bt / 2, bt / 2, z_plate0 - 1, 1)
    # finger notch so a cell can be pulled out by its edge
    collar -= ycyl(7, -bt, bt, 0, 0) & box(-8, 8, -bt, bt, -8, 1)
    return collar


def pod_keepout():
    F = pod_frame()
    return (F * lcyl(POD_R + 1.0, -5, POD_H + 30)) & Pos(0, 0, -100) * Box(400, 400, 200.5)


def lsm_holes():
    lx, ly = LSM_C
    # board local: u along X (25.4), v along Y (17.78); holes at v = 15.24 -> +Y side
    return [(lx - LSM_L / 2 + 2.54, ly - LSM_W / 2 + 15.24), (lx - LSM_L / 2 + 22.86, ly - LSM_W / 2 + 15.24)]


def make_sounder_nut():
    """printed 3/4"-14 NPS jam nut, 12-sided to key in the pod slot.
    A steel 3/4" conduit locknut (or MaxBotix's own nut) is the better choice if you have one."""
    from bd_warehouse.thread import Thread
    p = 25.4 / TPI
    root_r = SONAR_THREAD_OD / 2 + NUT_THREAD_CLEAR
    sensor_minor_r = SONAR_THREAD_OD / 2 - 0.64 * p          # 60 deg thread, basic depth
    apex_r = sensor_minor_r + NUT_THREAD_CLEAR
    depth = root_r - apex_r
    apex_w = 0.3
    root_w = min(apex_w + 2 * depth * math.tan(math.radians(30)), p - 0.2)
    ring = RegularPolygon(NUT_AF / 2 / math.cos(math.pi / 12), 12, rotation=15)
    nut = extrude(ring, NUT_H) - cyl(root_r, NUT_H + 2, 0, 0, -1)
    th = Thread(apex_radius=apex_r, apex_width=apex_w, root_radius=root_r, root_width=root_w,
                pitch=p, length=NUT_H, end_finishes=("fade", "fade"))
    nut = nut + th
    nut -= Cone(root_r + 0.6, root_r - 0.4, 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z0 = HEX_POCKET + POD_ROOF
    return pod_frame() * Pos(0, 0, z0) * nut


# ---------------------------------------------------------------------------
# purchased components (simple solids for fit checks and previews)
# ---------------------------------------------------------------------------

def comp_heltec():
    cx = HEL_CX()
    z = HEL_Z
    pcb = box(cx - HEL_L / 2, cx + HEL_L / 2, HEL_Y - HEL_W / 2, HEL_Y + HEL_W / 2, z, z + HEL_T)
    top = box(cx - HEL_L / 2 + 6, cx + HEL_L / 2 - 4, HEL_Y - 9, HEL_Y + 9, z + HEL_T, z + HEL_T + 2.5)
    usb = box(cx - HEL_L / 2 - 1.0, cx - HEL_L / 2 + 6.5, HEL_Y - 4.5, HEL_Y + 4.5, z + HEL_T, z + HEL_T + 3.3)
    parts = [pcb, top, usb]
    # header pins (two rows of 18 at 2.54, rows 22.86 apart)
    for s in (-1, 1):
        yy = HEL_Y + s * 22.86 / 2
        parts.append(box(cx - 43.18 / 2 - 0.4, cx + 43.18 / 2 + 0.4, yy - 1.27, yy + 1.27, z - 8.5, z + HEL_T + 8.5))
    return parts


def comp_heltec_wiring():
    """keep-out for female jumper housings on both sides of the headers"""
    cx = HEL_CX()
    out = []
    for s in (-1, 1):
        yy = HEL_Y + s * 22.86 / 2
        out.append(box(cx - 43.18 / 2 - 1.3, cx + 43.18 / 2 + 1.3, yy - 1.3, yy + 1.3, HEL_Z - DUPONT, HEL_Z + HEL_T + DUPONT))
    return out


def comp_sonar():
    """fallback block model, in the pod frame (shoulder face at s = HEX_POCKET, horn down)"""
    F = pod_frame()
    sh = HEX_POCKET
    shoulder = Pos(0, 0, sh - 7.0) * extrude(RegularPolygon(SHOULDER_AF / 2 / math.cos(math.pi / 8), 8, rotation=22.5), 7.0)
    thread = lcyl(SONAR_THREAD_OD / 2, sh, sh + SONAR_THREAD_LEN)
    pcb = Pos(0, 0, sh + SONAR_THREAD_LEN + SONAR_PCB_LEN / 2) * Box(12, 1.6, SONAR_PCB_LEN)
    horn_len = SONAR_SHOULDER_TO_MOUTH - 7.0
    horn = Pos(0, 0, sh - 7.0 - horn_len) * Cone(SONAR_HORN_D / 2, 33.0 / 2, horn_len,
                                                 align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [F * x for x in (shoulder, thread, pcb, horn)]


def sonar_mouth_local():
    return HEX_POCKET - SONAR_SHOULDER_TO_MOUTH


def comp_sonar_beam(half_angle=None, length=400.0, margin=0.0):
    """beam cone from the horn mouth along the (tilted) sensor axis; `margin` widens it"""
    half_angle = BEAM_HALF_ANGLE if half_angle is None else half_angle
    s0 = sonar_mouth_local()
    r0 = SONAR_HORN_D / 2 - 2 + margin
    r1 = r0 + length * math.tan(math.radians(half_angle))
    return pod_frame() * (Pos(0, 0, s0 - length) * Cone(r1, r0, length, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def comp_lsm():
    lx, ly = LSM_C
    z0 = -LSM_POCKET_DEPTH
    pcb = box(lx - LSM_L / 2, lx + LSM_L / 2, ly - LSM_W / 2, ly + LSM_W / 2, z0, z0 + 1.6)
    qt = [box(lx + s * (LSM_L / 2 - 3) - 3, lx + s * (LSM_L / 2 - 3) + 3, ly - 3, ly + 3, z0 + 1.6, z0 + 4.6) for s in (-1, 1)]
    return [pcb] + qt


def comp_mic():
    fy = FACE_BOSS_Y
    disc = ycyl(MIC_D / 2, fy + MIC_POCKET_DEPTH - 1.6, fy + MIC_POCKET_DEPTH, 0, MIC_Z)
    pins = box(-4, 4, fy - 7, fy + MIC_POCKET_DEPTH - 1.6, MIC_Z - 1.3, MIC_Z + 1.3)
    return [disc, pins]


def led_seat_y():
    return NOSE_Y + R_NOSE - 4.0


def comp_led():
    seat = led_seat_y()
    flange = ycyl(5.5, seat - 1.0, seat, 0, EYE_Z)
    body = ycyl(5.0, seat, seat + 8.0, 0, EYE_Z)
    dome = Pos(0, seat + 8.0, EYE_Z) * Sphere(5.0)
    dome &= box(-6, 6, seat + 8.0, seat + 14, EYE_Z - 6, EYE_Z + 6)
    leads = box(-1.5, 1.5, seat - 26, seat - 1.0, EYE_Z - 0.5, EYE_Z + 0.5)
    return [flange, body, dome, leads]


def comp_battery():
    z_top = -PLATE_T - 1.0
    return [box(-BATT_W / 2, BATT_W / 2, -BATT_T / 2, BATT_T / 2, z_top - BATT_L, z_top)]


def comp_pole(length=120.0):
    z_top = -PLATE_T
    return [cyl(POLE_OD / 2, length, 0, 0, z_top - length) - cyl(POLE_ID / 2, length + 2, 0, 0, z_top - length - 1)]


def comp_sma():
    x, y = SMA_POS
    top = BODY_H + CAP_H
    return [cyl(3.15, 14.0, x, y, top - 3.0 - 11.0), cyl(4.6, 2.0, x, y, top)]


# ---------------------------------------------------------------------------
# meshes: printed parts tessellated once; vendor STEPs tessellated once and
# cached (vendor/cache/*.stl, file coordinates) then placed with a matrix.
# Fit checks and renders work on these meshes (fast), not on B-rep booleans.
# ---------------------------------------------------------------------------
import numpy as np
import trimesh

VENDOR = os.path.join(HERE, "vendor")
CACHE = os.path.join(VENDOR, "cache")
BUILD = os.path.join(HERE, "build")

VENDOR_FILES = {
    "heltec": "heltec-wifi-lora-32-v4.step",
    "maxsonar": "maxbotix-hrxl-maxsonar-wr-100-housing.step",
}


def tess(shape, tol=0.05, ang=0.2) -> trimesh.Trimesh:
    verts, tris = shape.tessellate(tol, ang)
    v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=float)
    return trimesh.Trimesh(v, np.array(tris, dtype=np.int64), process=True)


def vendor_mesh_file(key):
    """tessellate the vendor STEP once (per solid, so each stays closed)"""
    step = os.path.join(VENDOR, VENDOR_FILES[key])
    if not os.path.exists(step):
        return None
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, os.path.splitext(VENDOR_FILES[key])[0] + ".stl")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(step):
        from build123d import import_step
        shp = import_step(step)
        ms = [tess(s, 0.05, 0.3) for s in shp.solids()]
        trimesh.util.concatenate(ms).export(out)
    m = trimesh.load(out, process=True)
    m.merge_vertices()
    return m


def T(x=0.0, y=0.0, z=0.0, rx=0.0):
    m = trimesh.transformations.translation_matrix((x, y, z))
    if rx:
        m = m @ trimesh.transformations.rotation_matrix(math.radians(rx), (1, 0, 0))
    return m


def vendor_heltec_mesh():
    m = vendor_mesh_file("heltec")
    if m is None:
        return None
    board_cx_file = (-1.27 + 50.42) / 2          # PCB top at z=0, USB-C at -X in the file
    return m.apply_transform(T(HEL_CX() - board_cx_file, HEL_Y, HEL_Z + HEL_T))


def vendor_sonar_mesh():
    m = vendor_mesh_file("maxsonar")
    if m is None:
        return None
    # file: horn +Z, shoulder face z=0. Ours: horn down the pod axis, shoulder face at s = HEX_POCKET
    return m.apply_transform(pod_matrix() @ T(0, 0, HEX_POCKET, rx=180))


@dataclass
class Model:
    parts: dict          # name -> build123d Solid (assembled position)
    meshes: dict         # name -> trimesh (printed parts, assembled position)
    comps: dict          # name -> trimesh (components, assembled position)


def build(with_vendor=True) -> Model:
    parts = {
        "body": make_body(),
        "visor": make_visor(),
        "cap": make_cap(),
        "collar": make_collar(),
        "sounder_pod": make_pod(),
        "sounder_nut": make_sounder_nut(),
    }
    meshes = {k: tess(v, 0.03, 0.15) for k, v in parts.items()}

    def tm(solids):
        return trimesh.util.concatenate([tess(s, 0.05, 0.3) for s in solids])

    vh = vendor_heltec_mesh() if with_vendor else None
    vs = vendor_sonar_mesh() if with_vendor else None
    comps = {
        "heltec": vh if vh is not None else tm(comp_heltec()),
        "maxsonar": vs if vs is not None else tm(comp_sonar()),
        "lsm6dsox": tm(comp_lsm()),
        "inmp441": tm(comp_mic()),
        "led10": tm(comp_led()),
        "battery": tm(comp_battery()),
        "pole": tm(comp_pole()),
        "sma": tm(comp_sma()),
    }
    return Model(parts, meshes, comps)


def vol(s):
    try:
        return s.volume
    except Exception:
        return 0.0


EXPECTED_CONTACT = {
    ("maxsonar", "sounder_nut"): "thread engagement (the nut screws onto the sensor)",
    ("maxsonar", "body"): "sensor shoulder seated in its pocket / thread through the floor",
    ("heltec", "body"): "board resting on its end pads",
    ("pole", "collar"): "pole seated in the socket",
    ("sma", "cap"): "bulkhead nut clamps the cap",
}


def _manifold(mesh):
    import manifold3d as m3
    mm = m3.Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
                 tri_verts=np.asarray(mesh.faces, dtype=np.uint32))
    mm.merge()
    return m3.Manifold(mm)


def _per_body(mesh):
    """split a component mesh into closed bodies, keep the ones manifold3d accepts"""
    out = []
    for b in mesh.split(only_watertight=False):
        mf = _manifold(b)
        if mf.status().name == "NoError" and mf.volume() > 1e-3:
            out.append(mf)
    return out


def _samples(mesh, n=20000):
    pts, _ = trimesh.sample.sample_surface(mesh, n)
    return np.vstack([pts, mesh.vertices])


def check(model: Model, tol=0.5):
    """Mesh-based fit check (manifold3d booleans + sampled gaps); takes seconds.
    tol: interference volume (mm^3) below which contact is ignored (tessellation noise)."""
    from scipy.spatial import cKDTree
    lines, bad = [], 0
    parts = {k: _manifold(m) for k, m in model.meshes.items()}
    for k, mf in parts.items():
        if mf.status().name != "NoError":
            lines.append(f"  warn  printed part {k} mesh not manifold: {mf.status().name}")
    trees = {k: cKDTree(_samples(m, 150000)) for k, m in model.meshes.items()}

    def interference(bodies, pmf):
        return sum((b ^ pmf).volume() for b in bodies)

    for cn, cm in model.comps.items():
        bodies = _per_body(cm)
        pts = _samples(cm, 30000)
        for pn, pmf in parts.items():
            lo, hi = model.meshes[pn].bounds
            clo, chi = cm.bounds
            if np.any(clo > hi + 5) or np.any(chi < lo - 5):
                continue
            v = interference(bodies, pmf)
            d, _ = trees[pn].query(pts)
            gap = d.min()
            if v > tol and (cn, pn) not in EXPECTED_CONTACT:
                bad += 1
                tag = "CLASH"
            elif v > tol:
                tag = "ok   "
            elif gap < 5.0:
                tag = "clear"
            else:
                continue
            why = f"  ({EXPECTED_CONTACT[(cn, pn)]})" if (cn, pn) in EXPECTED_CONTACT else ""
            lines.append(f"  {tag} {cn:9s} x {pn:12s} interference {v:8.2f} mm^3   closest surface {gap:5.2f} mm{why}")
    names = list(parts)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = (parts[names[i]] ^ parts[names[j]]).volume()
            if v > tol:
                bad += 1
                lines.append(f"  CLASH part {names[i]} x {names[j]}: {v:.1f} mm^3")
    for nm, solids, hard in (("jumper keep-out", comp_heltec_wiring(), False),
                             (f"sonar beam {BEAM_HALF_ANGLE:.0f}deg", [comp_sonar_beam()], True)):
        km = _manifold(trimesh.util.concatenate([tess(s, 0.1, 0.3) for s in solids]))
        for pn, pmf in parts.items():
            v = (km ^ pmf).volume()
            if v > tol:
                if hard:
                    bad += 1
                    lines.append(f"  CLASH {nm} x {pn}: {v:.1f} mm^3")
                else:
                    lines.append(f"  note  {nm} x {pn}: {v:.1f} mm^3 (jumpers bend there)")
    beam = _manifold(tess(comp_sonar_beam(length=2000, margin=BEAM_MARGIN), 0.2, 0.3))
    pole = _manifold(trimesh.util.concatenate([tess(s, 0.2, 0.3) for s in comp_pole(2000)]))
    v = (beam ^ pole).volume()
    if v > tol:
        bad += 1
        lines.append(f"  CLASH {BEAM_HALF_ANGLE:.0f} deg beam + {BEAM_MARGIN:.0f} mm margin meets the pole within 2 m ({v:.0f} mm^3)")
    else:
        lines.append(f"  ok    {BEAM_HALF_ANGLE:.0f} deg beam + {BEAM_MARGIN:.0f} mm margin clears the pole over 2 m "
                     f"(sensor tilted {SONAR_TILT:.0f} deg forward)")
    lines += designed_fits()
    return bad, lines


def designed_fits():
    """the radial clearances the model is drawn with (what the slicer/printer has to hold)"""
    t = 0.2
    fits = [
        ("PVC pole in socket", SOCKET_CLEAR_R),
        ("Heltec board edge to cradle walls", HEL_EDGE_CLEAR),
        ("LED body in its hole", (LED_HOLE - 10.0) / 2),
        ("LED flange in its counterbore", (LED_FLANGE_D - 11.0) / 2),
        ("LiPo in sleeve (per side)", BATT_CLEAR / 2),
        ("MaxSonar thread in pod hole", (SONAR_HOLE - SONAR_THREAD_OD) / 2),
        ("MaxSonar shoulder corners in pocket", 0.3),
        ("printed nut thread on sensor", NUT_THREAD_CLEAR),
        ("nut in its 12-sided pocket", NUT_POCKET_CLEAR),
        ("cap spigot in body rim", FIT),
        ("mic board in pocket", (MIC_POCKET_D - MIC_D) / 2),
        ("IMU board in pocket", 0.25),
        ("M3 screws in clearance holes", (M3_CLEAR - 3.0) / 2),
    ]
    out = ["  designed radial clearances:"]
    for n, c in fits:
        out.append(f"    {'LOW ' if c < t else '    '}{n:32s} {c:4.2f} mm")
    return out


def bbox(shape):
    b = shape.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


# print orientation
PRINT_ORIENT = {
    "body": (Rot(0, 0, 0), "floor on the bed"),
    "visor": (Rot(0, 0, 0), "same object as body (2nd filament)"),
    "cap": (Rot(180, 0, 0), "upside down, top on the bed"),
    "collar": (Rot(180, 0, 0), "plate on the bed, socket up"),
    "sounder_nut": (Rot(0, 0, 0), "flat"),
    "sounder_pod": (Rot(0, 0, 0), "octagon pocket face down, sloped top up"),
}


def to_bed(shape, rot):
    s = rot * shape
    b = s.bounding_box()
    return Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * s


PLATE_LAYOUT = {  # (x, y) centre on the H2C plate (~320 x 320; all parts sit inside 15..305)
    "body": (60, 170),
    "visor": (60, 170),
    "cap": (162, 170),
    "collar": (258, 170),
    "sounder_pod": (60, 55),
    "sounder_nut": (140, 55),
}
FILAMENT = {"body": ("white", "#EEF1F4"), "visor": ("black", "#16181D"), "cap": ("blue", "#2453D6"),
            "collar": ("blue", "#2453D6"), "sounder_pod": ("blue", "#2453D6"), "sounder_nut": ("grey", "#7D858F")}


def export_all(model: Model, outdir=HERE):
    stl_dir = os.path.join(outdir, "stl")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    bed = {}
    bv = Compound([model.parts["body"], model.parts["visor"]])
    b = bv.bounding_box()
    shift = Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z)
    bed["body"] = shift * model.parts["body"]
    bed["visor"] = shift * model.parts["visor"]
    for n in ("cap", "collar", "sounder_nut", "sounder_pod"):
        shape = model.parts[n]
        if n in ("sounder_pod", "sounder_nut"):
            shape = pod_frame().inverse() * shape          # sensor axis vertical, pod bottom on the bed
        bed[n] = to_bed(shape, PRINT_ORIENT[n][0])
    for n, s in bed.items():
        export_stl(s, os.path.join(stl_dir, f"mini_spark_{n}.stl"), tolerance=0.02, angular_tolerance=0.15)
    # assembled meshes for checks / renders
    for n, m in model.meshes.items():
        m.export(os.path.join(BUILD, f"asm_{n}.stl"))
    for n, m in model.comps.items():
        m.export(os.path.join(BUILD, f"comp_{n}.stl"))
    # assembly STEP: printed parts + simple component bodies + the vendor STEPs placed
    asm = list(model.parts.values()) + comp_lsm() + comp_mic() + comp_led() + comp_battery() + comp_pole() + comp_sma()
    # light STEP (printed parts + simple component bodies) for the repo; the full one with
    # Heltec's 888-solid board model is ~80 MB, so it goes to build/ (not for git)
    export_step(Compound(asm + comp_heltec() + comp_sonar()), os.path.join(outdir, "mini_spark_assembly.step"))
    try:
        from build123d import import_step
        vh = os.path.join(VENDOR, VENDOR_FILES["heltec"])
        vs = os.path.join(VENDOR, VENDOR_FILES["maxsonar"])
        if os.path.exists(vh):
            asm.append(Pos(HEL_CX() - (-1.27 + 50.42) / 2, HEL_Y, HEL_Z + HEL_T) * import_step(vh))
        if os.path.exists(vs):
            asm.append(pod_frame() * Pos(0, 0, HEX_POCKET) * Rot(180, 0, 0) * import_step(vs))
    except Exception as e:  # pragma: no cover
        print("vendor STEP not added to assembly:", e)
    export_step(Compound(asm), os.path.join(BUILD, "mini_spark_assembly_full.step"))
    write_3mf(bed, os.path.join(outdir, "mini_spark_plate.3mf"))
    return bed


def write_3mf(bed, path):
    """Plain 3MF (core spec) with the parts laid out on one plate. The body and its visor
    inlay are one object with two parts, so a slicer keeps them registered: give the
    visor part the black filament. Colours are stored as base materials (display only)."""
    import zipfile
    from xml.sax.saxutils import escape
    cols = sorted({v for v in FILAMENT.values()})
    mat_index = {c: i for i, c in enumerate(cols)}
    objs, items, oid = [], [], 2

    def mesh_xml(obj_id, name, shape, pindex):
        m = tess(shape, 0.02, 0.15)
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        return (f'<object id="{obj_id}" name="{escape(name)}" type="model" pid="1" pindex="{pindex}">'
                f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')

    for n in ("body", "cap", "collar", "sounder_pod", "sounder_nut"):
        x, y = PLATE_LAYOUT[n]
        if n == "body":
            ida, idb = oid, oid + 1
            objs.append(mesh_xml(ida, "body (white)", bed["body"], mat_index[FILAMENT["body"]]))
            objs.append(mesh_xml(idb, "visor (black)", bed["visor"], mat_index[FILAMENT["visor"]]))
            parent = oid + 2
            objs.append(f'<object id="{parent}" name="mini_spark_body" type="model"><components>'
                        f'<component objectid="{ida}"/><component objectid="{idb}"/></components></object>')
            items.append(f'<item objectid="{parent}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
            oid += 3
        else:
            objs.append(mesh_xml(oid, f"{n} ({FILAMENT[n][0]})", bed[n], mat_index[FILAMENT[n]]))
            items.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
            oid += 1
    mats = "".join(f'<base name="{escape(c[0])}" displaycolor="{c[1]}FF"/>' for c in cols)
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Title">mini Spark sensor head</metadata>'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources>'
             f'<build>{"".join(items)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def main(do_check=True, do_export=True):
    model = build()
    for n, p in model.parts.items():
        b = bbox(p)
        print(f"{n:12s} vol {vol(p)/1000:7.1f} cm3  bbox {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:6.1f}  valid={p.is_valid}")
    if do_check:
        bad, lines = check(model)
        print(f"fit check: {bad} clash(es)")
        print("\n".join(lines))
    if do_export:
        export_all(model)
    return model


if __name__ == "__main__":
    import sys
    main(do_check="--no-check" not in sys.argv, do_export="--no-export" not in sys.argv)
