#!/usr/bin/env python3
"""
Mini Spark: a small, friendly pole-top sensor head in the SIMB3 Spark family.

Parametric build123d model. Every key dimension is a named parameter below;
change one and re-run:

    python mini_spark.py            # build, check, export STL / STEP / 3MF
    python render_previews.py       # PNG previews into renders/iterNN/

Coordinates (mm): the pole axis is the Z axis, +Y points to the face (the
"nose" with the eye and the sounder). The underside of the floor is a plane
through the origin tilted FLOOR_TILT_DEG about X: it rises toward the nose
(z = y * tan(tilt)), so the sounder, square to the floor, leans its beam
forward, away from the pole. Walls, pole socket and the Heltec stay square
to the world.

Printed parts (two)
  body  white : teardrop shell, slanted floor with the sounder seat, pole
                socket, battery tray, IMU pocket, Heltec cradle, eye, mic
  cap   blue  : lid, 4 x #8-32 screws into heat-set inserts in the body
(optional) sounder_nut : printed 3/4"-14 NPS jam nut if no steel locknut is at hand
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

from build123d import (
    Axis, Box, Compound, Cone, Cylinder, Face, Location, Plane, Polygon, Pos, Rot,
    RegularPolygon, Solid, Sphere, export_step, export_stl, extrude, loft, Circle, Align,
)

HERE = os.path.dirname(os.path.abspath(__file__))
IN = 25.4

# ---------------------------------------------------------------------------
# PARAMETERS
# ---------------------------------------------------------------------------
# Pole: 2" Schedule 40 PVC by default.  3/4" Sch40: POLE_OD = 26.7, POLE_ID = 20.9
#                                       1"   Sch40: POLE_OD = 33.4, POLE_ID = 26.6
POLE_OD = 60.3            # 2.375"
POLE_ID = 52.5            # ~2.067" nominal
SOCKET_CLEAR_R = 0.3      # radial clearance on the pole (PVC OD varies: measure yours)
SOCKET_DEPTH = 26.0       # pole engagement below the stop (blind bore, the pole stops on its ceiling)
SOCKET_WALL = 4.5
SET_SCREW_UP = 12.0       # set screws this far below the pole stop

# Head plan: a teardrop (hull of two circles), like the full Spark's body.
R_REAR = 40.0             # rear lobe radius, centred on the pole axis
R_NOSE = 27.0             # nose radius
NOSE_Y = 62.0             # nose centre = sounder axis, ahead of the pole axis
WALL = 2.4
FLOOR = 4.0               # floor thickness (square to the slanted floor)
FLOOR_TILT_DEG = 6.0      # the Spark's slanted bottom; floor rises toward the nose
BODY_H = 60.0             # rim height above z = 0 (the floor at the pole axis)
FLANGE_OUT = 4.0          # flange ring sticks out this far, follows the slanted floor
FLANGE_H = 10.0           # flange ring height (top 4 mm is a 45 deg chamfer)

CAP_H = 12.0
CAP_OVERHANG = 0.8        # cap lip proud of the body, like the Spark's cap
CAP_TOP = 3.0
CAP_SOFT_R = 8.0          # rounded shoulder on the cap: arc from vertical to 45 deg ...
CAP_TOP_INSET = 4.0       # ... then 45 deg to the flat top (prints upside down without support)
SPIGOT_DEPTH = 5.0
SPIGOT_T = 1.8
FIT = 0.25                # clearance on sliding fits

# Face: plain white, one 10 mm LED eye and a small smile of mic holes
EYE_Z = 46.0              # 10 mm LED centre height
LED_HOLE = 10.5           # 10.0 mm LED + 0.25 radial
LED_FLANGE_D = 11.6       # counterbore for the 11 mm LED flange
BEZEL_D = 16.0            # thin white ring around the eye
BEZEL_PROUD = 0.8
FACE_BOSS_Y = NOSE_Y + R_NOSE - 10.0   # inside face of the eye/mic boss

# Microphone (INMP441, 14 mm round, port on the bottom face)
MIC_Z = 31.0
MIC_D = 14.0
MIC_POCKET_D = 14.5
MIC_POCKET_DEPTH = 2.0
SMILE_R = 6.0             # grille holes on a small smile arc
SMILE_HOLE = 1.5
SMILE_N = 5

# MaxSonar MB7374 (datasheet + vendor STEP)
SONAR_THREAD_OD = 26.2
SONAR_THREAD_LEN = 14.4   # thread end to the shoulder
SONAR_HORN_D = 43.8
SONAR_PCB_LEN = 5.8
SONAR_SHOULDER_TO_MOUTH = 51.07
SHOULDER_AF = 34.8        # octagonal shoulder ("housing nut") above the horn, across flats
BEAM_HALF_ANGLE = 15.0    # beam cone used for the pole check (info only at this tilt)
BEAM_MARGIN = 10.0        # side-lobe margin, reported
# Sounder seat in the slanted floor, Spark-style: keyed octagon pocket + roof + jam nut inside
SHOULDER_POCKET = 3.0     # shoulder sits this deep in the floor (octagon: keys the sensor)
SEAT_ROOF = 4.0           # pocket ceiling to the nut face
SEAT_BOSS_D = 46.0        # raised seat inside the head (floor + boss = pocket + roof)
SONAR_HOLE = 27.0         # plain clearance hole for the 26.2 thread (0.4 radial)
# optional printed jam nut (a steel 3/4" conduit locknut is the first choice)
NUT_AF = 38.4
NUT_H = 7.0
NUT_THREAD_CLEAR = 0.4    # radial, printed thread to the sensor thread
TPI = 14

# Heltec WiFi LoRa 32 V4 (Heltec STEP V4.3.1)
HEL_L, HEL_W, HEL_T = 51.7, 25.4, 1.56
HEL_Y = 24.0              # board centre Y
HEL_Z = 36.0              # underside of the PCB
HEL_HOLE_D = 2.8          # its mounting holes (STEP); a #4 screw (2.84 major) does not pass
HEL_EDGE_CLEAR = 0.25     # board edge to its locating walls
DUPONT = 20.0             # space kept for female jumper housings + bend
CLAMP_DY = 6.5            # two #4-40 clamp screws at the antenna end, +- this from the centre line

# Adafruit LSM6DSOX (4438): 25.4 x 17.78, 2.5 mm holes at (2.54,15.24),(22.86,15.24)
LSM_L, LSM_W = 25.4, 17.78
LSM_C = (0.0, 22.0)       # recessed in the floor over the socket (long axis along X)
LSM_POCKET_DEPTH = 5.0
LSM_CLEAR = 0.25

# Battery: flat LiPo lying on the floor in the rear lobe, under the Heltec.
# 503450 = 5 x 34 x 50, 603048 = 6 x 30 x 48, 103450 = 10 x 34 x 50
BATT_L, BATT_W, BATT_T = 50.0, 34.0, 10.0   # tray sized for the biggest (L along X, W along Y)
BATT_C = (0.0, -10.0)
BATT_CLEAR = 0.5          # per side
TRAY_RIB_H = 4.0
STRAP_SLOT = (3.0, 12.0)  # zip-tie / velcro slot through the strap posts (height, width)

# Hardware: #8-32 and #4-40 heat-set inserts (printed hole = insert OD)
INSERT8_HOLE_D = 0.25 * IN        # 6.35
INSERT8_DEPTH = 0.30 * IN         # 7.62
INSERT8_BOSS_D = INSERT8_HOLE_D + 4.0
SCREW8_CLEAR = 4.8               # #8 free fit (0.19"); 4.5 was too snug for a print
SCREW8_HEAD_D = 8.8               # counterbore: fits #8 pan (0.32") or socket (0.27") heads
INSERT4_HOLE_D = 3.99             # 0.157"
INSERT4_DEPTH = 0.25 * IN         # 6.35
INSERT4_BOSS_D = INSERT4_HOLE_D + 4.0
SCREW4_MAJOR = 2.84
SCREW4_HEAD_D = 5.6               # #4 pan head ~0.219"

# Cap screws: (x, y, wall direction in deg for the 45 deg corbel under each boss)
CAP_SCREWS = [(-15.0, -28.0, 242.0), (15.0, -28.0, 298.0), (-20.0, 58.0, 180.0), (20.0, 58.0, 0.0)]
CAP_BOSS_H = 14.0

SMA_POS = (27.0, 6.0)     # SMA bulkhead hole in the cap for the LoRa antenna
SMA_HOLE = 6.6

TILT = math.radians(FLOOR_TILT_DEG)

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


# ---------------------------------------------------------------------------
# frames: the slanted floor and the sounder
# ---------------------------------------------------------------------------

def floor_z(y):
    """z of the underside of the floor at a given y (plane through the origin)"""
    return y * math.tan(TILT)


def floor_frame() -> Location:
    """local frame of the floor: local z = 0 is the underside, +Z its normal (leans back)"""
    return Location((0, 0, 0)) * Rot(FLOOR_TILT_DEG, 0, 0)


def above(off=0.0):
    """everything above the plane offset `off` from the floor underside (square to it)"""
    return floor_frame() * (Pos(0, 0, off) * Box(1200, 1200, 600, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def sonar_axis():
    """where the sensor axis crosses the underside of the floor"""
    return (0.0, NOSE_Y)


def sonar_frame() -> Location:
    """sounder frame: origin on the floor underside at the nose, +Z square to the floor
    (up into the head); the horn points down -Z, i.e. FLOOR_TILT_DEG forward of vertical"""
    return Location((0.0, NOSE_Y, floor_z(NOSE_Y))) * Rot(FLOOR_TILT_DEG, 0, 0)


def sonar_matrix():
    import numpy as _np
    c, s_ = math.cos(TILT), math.sin(TILT)
    m = _np.eye(4)
    m[:3, :3] = [[1, 0, 0], [0, c, -s_], [0, s_, c]]
    m[:3, 3] = [0.0, NOSE_Y, floor_z(NOSE_Y)]
    return m


def lcyl(r, s0, s1):
    """cylinder on a local Z axis between heights s0 and s1"""
    return Pos(0, 0, s0) * Cylinder(r, s1 - s0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def lbox(x0, x1, y0, y1, z0, z1):
    return box(x0, x1, y0, y1, z0, z1)


def xz_profile(pts, y0, y1):
    """extrude an (x, z) polygon along Y from y0 to y1"""
    face = Plane.XZ.offset(-y1) * Polygon(*pts, align=None)
    return extrude(face, y1 - y0)


def socket_dims():
    sid = POLE_OD + 2 * SOCKET_CLEAR_R
    sod = sid + 2 * SOCKET_WALL
    z_stop = floor_z(-sid / 2) - 3.0          # flat stop for the pole, >= 3 mm under the floor
    z_bot = z_stop - SOCKET_DEPTH
    return sid, sod, z_stop, z_bot


def heltec_edges():
    bx0 = HEL_CX() - HEL_L / 2                 # USB edge
    bx1 = HEL_CX() + HEL_L / 2                 # antenna edge
    return bx0, bx1, HEL_Y - HEL_W / 2, HEL_Y + HEL_W / 2


def clamp_positions():
    """#4-40 clamp screws just past the antenna end: the shank touches the board edge
    clearance, the pan head overlaps the board by ~1.1 mm (nothing on top there)"""
    _, bx1, _, _ = heltec_edges()
    xc = bx1 + HEL_EDGE_CLEAR + SCREW4_MAJOR / 2
    return [(xc, HEL_Y - CLAMP_DY), (xc, HEL_Y + CLAMP_DY)]


def corbel_boss(x, y, ang, z_top, h, r):
    """vertical boss hanging from the rim, carried on a 45 deg corbel toward the wall
    (direction `ang`), so it prints without support"""
    zb = z_top - h
    boss = cyl(r, h, x, y, zb)
    wedge = xz_profile([(-r, 0.0), (r + 20.0, -(2 * r + 20.0)), (r + 20.0, 0.0)], -r, r)
    return boss + Pos(x, y, zb) * Rot(0, 0, ang) * wedge


def batt_box_local(clear=0.0):
    bx, by = BATT_C
    return (bx - BATT_L / 2 - clear, bx + BATT_L / 2 + clear, by - BATT_W / 2 - clear, by + BATT_W / 2 + clear)


def lsm_holes_local():
    lx, ly = LSM_C
    return [(lx - LSM_L / 2 + 2.54, ly - LSM_W / 2 + 15.24), (lx - LSM_L / 2 + 22.86, ly - LSM_W / 2 + 15.24)]


# ---------------------------------------------------------------------------
# printed parts
# ---------------------------------------------------------------------------

def make_body():
    FF = floor_frame()
    inside = prism(-0.01, -60, BODY_H)
    # shell: vertical walls standing on the slanted floor, flange ring following the floor
    body = prism(0, -30, BODY_H) & above(0)
    flange = prism(FLANGE_OUT, 0.8, FLANGE_H - FLANGE_OUT) + plan_loft(
        FLANGE_OUT, FLANGE_H - FLANGE_OUT, 0, FLANGE_H) + plan_loft(FLANGE_OUT - 0.8, 0, FLANGE_OUT, 0.8)
    body += FF * flange
    body -= prism(-WALL, -30, BODY_H + 1) & above(FLOOR)

    # pole socket: vertical blind bore under the floor, the pole stops on its flat ceiling
    sid, sod, z_stop, z_bot = socket_dims()
    tube = cyl(sod / 2, 40 - z_bot, 0, 0, z_bot) - above(FLOOR)
    body += tube
    body -= cyl(sid / 2, z_stop - z_bot + 1, 0, 0, z_bot - 1)
    zs = z_stop - SET_SCREW_UP
    r_out = sid / 2 + INSERT8_DEPTH + 1.5
    for ang in (180, 270):   # left and rear
        pad = box(sod / 2 - 1.5, r_out, -INSERT8_BOSS_D / 2, INSERT8_BOSS_D / 2, z_bot, zs + INSERT8_BOSS_D / 2)
        insert = Pos(r_out - INSERT8_DEPTH, 0, zs) * Rot(0, 90, 0) * Cylinder(
            INSERT8_HOLE_D / 2, INSERT8_DEPTH + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
        clear = Pos(sid / 2 - 1, 0, zs) * Rot(0, 90, 0) * Cylinder(
            SCREW8_CLEAR / 2, r_out - sid / 2 + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        body += Rot(0, 0, ang) * pad
        body -= Rot(0, 0, ang) * (insert + clear)

    # sounder seat, square to the floor: keyed octagon pocket underneath, roof, nut face inside
    SF = sonar_frame()
    seat_top = SHOULDER_POCKET + SEAT_ROOF
    body += (SF * lcyl(SEAT_BOSS_D / 2, FLOOR - 0.5, seat_top)) & prism(-WALL + 0.01, -30, BODY_H)
    octo = RegularPolygon((SHOULDER_AF / 2 + 0.3) / math.cos(math.pi / 8), 8, rotation=22.5)
    body -= SF * (Pos(0, 0, -1) * extrude(octo, SHOULDER_POCKET + 1))
    body -= SF * lcyl(SONAR_HOLE / 2, -5, 40)

    # battery tray on the floor (the cell follows the 6 deg slope): end ribs + two strap posts
    x0, x1, y0, y1 = batt_box_local(BATT_CLEAR)
    t = 1.6
    tray = (lbox(-15, 15, y0 - t, y0, FLOOR - 0.5, FLOOR + TRAY_RIB_H)          # rear rib
            + lbox(-15, 15, y1, y1 + t, FLOOR - 0.5, FLOOR + TRAY_RIB_H))        # front rib
    post_h = FLOOR + BATT_T + STRAP_SLOT[0] + 3.0
    by = BATT_C[1]
    for s in (-1, 1):
        xa, xb = (x1, x1 + 3.5) if s > 0 else (x0 - 3.5, x0)
        post = lbox(xa, xb, by - STRAP_SLOT[1] / 2 - 2.5, by + STRAP_SLOT[1] / 2 + 2.5, FLOOR - 0.5, post_h)
        post -= lbox(xa - 1, xb + 1, by - STRAP_SLOT[1] / 2, by + STRAP_SLOT[1] / 2,
                     FLOOR + BATT_T + 0.3, FLOOR + BATT_T + 0.3 + STRAP_SLOT[0])
        tray += post
    body += (FF * tray) & inside

    # IMU pocket recessed in the floor right over the socket (stiff path to the pole)
    lx, ly = LSM_C
    c = LSM_CLEAR
    pocket = lbox(lx - LSM_L / 2 - c, lx + LSM_L / 2 + c, ly - LSM_W / 2 - c, ly + LSM_W / 2 + c,
                  FLOOR - LSM_POCKET_DEPTH, FLOOR + 1)
    for hx, hy in lsm_holes_local():
        pocket += Pos(hx, hy, FLOOR - LSM_POCKET_DEPTH - 5) * Cylinder(1.1, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    body -= FF * pocket

    # Heltec cradle: rests on the clear strips at its short ends (its underside is crowded
    # around the 2.8 mm holes), located by corner walls, lips at the USB end, and held by
    # two #4-40 pan-head screws into inserts just past the antenna end.
    bx0, bx1, y0, y1 = heltec_edges()
    g = HEL_EDGE_CLEAR
    top = HEL_Z + HEL_T + 1.6
    keep = above(1.0) & prism(-0.5, -30, BODY_H)
    xe = bx1 + g + SCREW4_MAJOR / 2 + INSERT4_BOSS_D / 2 + 0.5
    body += box(bx1 - 2.9, xe, y0 - g - 2.0, y1 + g + 2.0, -30, HEL_Z) & keep
    body += (box(bx1 - 2.9, bx1 + g + 0.01, y0 - g - 2.0, y0 - g, HEL_Z - 1, top)
             + box(bx1 - 2.9, bx1 + g + 0.01, y1 + g, y1 + g + 2.0, HEL_Z - 1, top)) & keep
    for (x, y) in clamp_positions():
        body -= cyl(INSERT4_HOLE_D / 2, INSERT4_DEPTH, x, y, HEL_Z - INSERT4_DEPTH)
        body -= cyl(SCREW4_MAJOR / 2 + 0.3, 6.0, x, y, HEL_Z - INSERT4_DEPTH - 6.0)
    body += box(bx0 - 3.0, bx0 + 1.0, y0 - g - 2.0, y1 + g + 2.0, -30, HEL_Z) & keep
    for ya, yb in ((y0, y0 + 4.1), (y1 - 4.1, y1)):
        body += box(bx0 - 0.5, bx0 + 2.0, ya, yb, -30, HEL_Z) & keep
    lip_z0 = HEL_Z + HEL_T + 0.15
    body += (box(bx0 - 3.0, bx0 + 2.0, y0 - g - 2.0, y0 - g, HEL_Z - 1, top)
             + box(bx0 - 3.0, bx0 + 2.0, y1 + g, y1 + g + 2.0, HEL_Z - 1, top)
             + box(bx0 - 3.0, bx0 + 0.6, y0 - g - 0.1, y0 + 0.6, lip_z0, lip_z0 + 1.2)        # lips over the
             + box(bx0 - 3.0, bx0 + 0.6, y1 - 0.6, y1 + g + 0.1, lip_z0, lip_z0 + 1.2)) & keep  # USB-end corners
    # USB-C access slot through the left wall
    usb_z = HEL_Z + HEL_T + 1.6
    body -= box(-R_REAR - 5, bx0 + 0.5, HEL_Y - 7.0, HEL_Y + 7.0, usb_z - 4.3, usb_z + 4.3)

    # cap screw bosses: #8-32 inserts, hanging from the rim on 45 deg corbels
    for (x, y, ang) in CAP_SCREWS:
        body += corbel_boss(x, y, ang, BODY_H, CAP_BOSS_H, INSERT8_BOSS_D / 2) & inside
        body -= cyl(INSERT8_HOLE_D / 2, INSERT8_DEPTH, x, y, BODY_H - INSERT8_DEPTH)
        body -= cyl(SCREW8_CLEAR / 2, CAP_BOSS_H + 4, x, y, BODY_H - CAP_BOSS_H - 4)

    # face boss (eye + mic), 45 deg underside
    fy = FACE_BOSS_Y
    ftop = min(EYE_Z + 11, BODY_H - SPIGOT_DEPTH - 1)
    fbot = MIC_Z - 9
    face_boss = yz_profile([(fy, ftop), (fy, fbot), (fy + 9, fbot - 9),
                            (NOSE_Y + R_NOSE + 2, fbot - 9), (NOSE_Y + R_NOSE + 2, ftop)], -11, 11)
    body += face_boss & inside
    front = NOSE_Y + R_NOSE
    body += ycyl(BEZEL_D / 2, front - 6, front + BEZEL_PROUD, 0, EYE_Z)
    body -= ycyl(LED_HOLE / 2, fy - 5, front + 5, 0, EYE_Z)
    body -= ycyl(LED_FLANGE_D / 2, fy - 5, led_seat_y(), 0, EYE_Z)
    body -= ycyl(MIC_POCKET_D / 2, fy - 5, fy + MIC_POCKET_DEPTH, 0, MIC_Z)
    body -= box(-6.0, 6.0, fy + MIC_POCKET_DEPTH - 0.01, front - 2.5, MIC_Z - 3.0, MIC_Z + 3.0)
    for hx, hz in smile_points():
        body -= ycyl(SMILE_HOLE / 2, fy, front + 3, hx, hz)
    return body


def HEL_CX():
    """X of the Heltec centre: USB edge 1.2 mm from the left wall."""
    w = min(half_width(HEL_Y - HEL_W / 2, -WALL), half_width(HEL_Y + HEL_W / 2, -WALL))
    return -w + 1.2 + HEL_L / 2


def smile_points():
    pts = []
    for i in range(SMILE_N):
        a = math.radians(215 + 110 * i / (SMILE_N - 1))
        pts.append((SMILE_R * math.cos(a), MIC_Z + SMILE_R * math.sin(a) + 3.5))
    return pts


def make_cap():
    z0, z1 = BODY_H, BODY_H + CAP_H
    o = CAP_OVERHANG
    cap = soft_solid(o, z0, z1)
    cav = soft_solid(o, z0 - 1, z1 - CAP_TOP, extra=WALL)
    cap -= cav
    # spigot ring locating inside the body rim
    sp = prism(-WALL - FIT, z0 - SPIGOT_DEPTH, z0 + 0.5) - prism(-WALL - FIT - SPIGOT_T, z0 - SPIGOT_DEPTH - 1, z0 + 1)
    for (x, y, _a) in CAP_SCREWS:
        sp -= cyl(INSERT8_BOSS_D / 2 + 0.6, 20, x, y, z0 - 10)
    # ledge joining the spigot to the cap wall, with a 45 deg fillet so it prints upside down
    si = -WALL - FIT - SPIGOT_T
    ring = prism(o - 0.5, z0, z0 + 1.5 + 3.0) - (prism(si, z0 - 1, z0 + 1.5)
                                                  + plan_loft(si, z0 + 1.5, si + 3.0, z0 + 4.5)
                                                  + prism(si + 3.0, z0 + 4.4, z1))
    cap += sp + (ring & prism(o, z0, z1))
    # screw posts down to the rim, counterbored from the top
    for (x, y, _a) in CAP_SCREWS:
        cap += cyl(INSERT8_BOSS_D / 2, CAP_H - 0.5, x, y, z0) & soft_solid(o - 0.3, z0, z1)
        cap -= cyl(SCREW8_CLEAR / 2, CAP_H + 2, x, y, z0 - 1)
        cap -= cyl(SCREW8_HEAD_D / 2, 10, x, y, z1 - 2.5)
    # SMA bulkhead hole (LoRa antenna)
    cap -= cyl(SMA_HOLE / 2, CAP_H + 2, SMA_POS[0], SMA_POS[1], z0)
    return cap


def make_sounder_nut():
    """optional printed 3/4"-14 NPS jam nut (a steel 3/4" conduit locknut is better);
    12-sided for a spanner or fingers. Placed on the seat inside the head."""
    from bd_warehouse.thread import Thread
    p = 25.4 / TPI
    root_r = SONAR_THREAD_OD / 2 + NUT_THREAD_CLEAR
    sensor_minor_r = SONAR_THREAD_OD / 2 - 0.64 * p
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
    return nut


# ---------------------------------------------------------------------------
# purchased components (simple solids for fit checks and previews)
# ---------------------------------------------------------------------------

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
    """fallback block model in the sounder frame (shoulder face at SHOULDER_POCKET, horn down)"""
    F = sonar_frame()
    sh = SHOULDER_POCKET
    shoulder = Pos(0, 0, sh - 7.0) * extrude(RegularPolygon(SHOULDER_AF / 2 / math.cos(math.pi / 8), 8, rotation=22.5), 7.0)
    thread = lcyl(SONAR_THREAD_OD / 2, sh, sh + SONAR_THREAD_LEN)
    pcb = Pos(0, 0, sh + SONAR_THREAD_LEN + SONAR_PCB_LEN / 2) * Box(12, 1.6, SONAR_PCB_LEN)
    horn_len = SONAR_SHOULDER_TO_MOUTH - 7.0
    horn = Pos(0, 0, sh - 7.0 - horn_len) * Cone(SONAR_HORN_D / 2, 33.0 / 2, horn_len,
                                                 align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [F * x for x in (shoulder, thread, pcb, horn)]


def sonar_mouth_local():
    return SHOULDER_POCKET - SONAR_SHOULDER_TO_MOUTH


def comp_sonar_beam(half_angle=None, length=400.0, margin=0.0):
    """beam cone from the horn mouth along the sensor axis; `margin` widens it"""
    half_angle = BEAM_HALF_ANGLE if half_angle is None else half_angle
    s0 = sonar_mouth_local()
    r0 = SONAR_HORN_D / 2 - 2 + margin
    r1 = r0 + length * math.tan(math.radians(half_angle))
    return sonar_frame() * (Pos(0, 0, s0 - length) * Cone(r1, r0, length, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def beam_meets_pole(margin=0.0):
    """depth below the horn mouth (vertical, mm) where the beam's near edge reaches the pole"""
    a = math.radians(BEAM_HALF_ANGLE)
    d = (math.sin(TILT), -math.cos(TILT))              # axis (y, z), pointing down/forward
    perp = (math.cos(TILT), math.sin(TILT))            # toward +y, square to the axis
    s0 = sonar_mouth_local()
    my, mz = NOSE_Y - s0 * math.sin(TILT), floor_z(NOSE_Y) + s0 * math.cos(TILT)
    r0 = SONAR_HORN_D / 2 - 2 + margin
    for i in range(0, 40000):
        h = i * 0.1
        r = r0 + h * math.tan(a)
        y = my + h * d[0] - r * perp[0]
        z = mz + h * d[1] - r * perp[1]
        if y <= POLE_OD / 2:
            return mz - z, h
    return None, None


def comp_jam_nut():
    """3/4" conduit locknut (or the printed nut) on the seat inside the head"""
    ring = lcyl(19.0, 0, 5.0) - lcyl(SONAR_THREAD_OD / 2 + 0.2, -1, 6)
    return [sonar_frame() * (Pos(0, 0, SHOULDER_POCKET + SEAT_ROOF) * ring)]


def comp_lsm():
    lx, ly = LSM_C
    z0 = FLOOR - LSM_POCKET_DEPTH
    pcb = box(lx - LSM_L / 2, lx + LSM_L / 2, ly - LSM_W / 2, ly + LSM_W / 2, z0, z0 + 1.6)
    qt = [box(lx + s * (LSM_L / 2 - 3) - 3, lx + s * (LSM_L / 2 - 3) + 3, ly - 3, ly + 3, z0 + 1.6, z0 + 4.6) for s in (-1, 1)]
    return [floor_frame() * b for b in [pcb] + qt]


def comp_battery():
    x0, x1, y0, y1 = batt_box_local(0.0)
    return [floor_frame() * box(x0, x1, y0, y1, FLOOR, FLOOR + BATT_T)]


def comp_pole(length=120.0):
    _, _, z_top, _ = socket_dims()
    return [cyl(POLE_OD / 2, length, 0, 0, z_top - length) - cyl(POLE_ID / 2, length + 2, 0, 0, z_top - length - 1)]


def comp_clamps():
    out = []
    for (x, y) in clamp_positions():
        out.append(cyl(SCREW4_MAJOR / 2, 6.35, x, y, HEL_Z + HEL_T - 6.35 + 0.0))
        out.append(cyl(SCREW4_HEAD_D / 2, 2.0, x, y, HEL_Z + HEL_T))
    return out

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
    # file: horn +Z, shoulder face z=0. Ours: horn down the sensor axis, shoulder face at SHOULDER_POCKET
    return m.apply_transform(sonar_matrix() @ T(0, 0, SHOULDER_POCKET, rx=180))


@dataclass
class Model:
    parts: dict          # name -> build123d Solid (assembled position)
    meshes: dict         # name -> trimesh (printed parts, assembled position)
    comps: dict          # name -> trimesh (components, assembled position)


def build(with_vendor=True) -> Model:
    parts = {
        "body": make_body(),
        "cap": make_cap(),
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
        "jam_nut": tm(comp_jam_nut()),
        "clamp_screws": tm(comp_clamps()),
    }
    return Model(parts, meshes, comps)


def vol(s):
    try:
        return s.volume
    except Exception:
        return 0.0


EXPECTED_CONTACT = {
    ("maxsonar", "body"): "sensor shoulder seated in its octagon pocket",
    ("heltec", "body"): "board resting on its end pads / under the USB-end lips",
    ("pole", "body"): "pole seated in the socket",
    ("sma", "cap"): "bulkhead nut clamps the cap",
    ("jam_nut", "body"): "nut face on the seat",
    ("clamp_screws", "body"): "screws in their inserts",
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
    for m_ in (0.0, BEAM_MARGIN):
        dz, h = beam_meets_pole(m_)
        tag = f"{BEAM_HALF_ANGLE:.0f} deg beam" + (f" + {m_:.0f} mm side-lobe margin" if m_ else "")
        if dz is None:
            lines.append(f"  info  {tag}: clears the pole")
        else:
            lines.append(f"  info  {tag} reaches the pole {dz:.0f} mm below the horn mouth "
                         f"(sensor {FLOOR_TILT_DEG:.0f} deg off vertical, as on the full Spark)")
    lines += designed_fits()
    return bad, lines


def designed_fits():
    """the radial clearances the model is drawn with (what the slicer/printer has to hold)"""
    t = 0.2
    fits = [
        ("PVC pole in socket", SOCKET_CLEAR_R),
        ("Heltec board edge to cradle walls", HEL_EDGE_CLEAR),
        ("#4 clamp shank to board edge", HEL_EDGE_CLEAR),
        ("LED body in its hole", (LED_HOLE - 10.0) / 2),
        ("LED flange in its counterbore", (LED_FLANGE_D - 11.0) / 2),
        ("LiPo in its tray (per side)", BATT_CLEAR),
        ("MaxSonar thread in seat hole", (SONAR_HOLE - SONAR_THREAD_OD) / 2),
        ("MaxSonar octagon in its pocket", 0.3),
        ("printed nut thread on sensor (optional)", NUT_THREAD_CLEAR),
        ("cap spigot in body rim", FIT),
        ("mic board in pocket", (MIC_POCKET_D - MIC_D) / 2),
        ("IMU board in pocket", LSM_CLEAR),
        (f"#8 screw in {SCREW8_CLEAR} mm clearance hole", (SCREW8_CLEAR - 0.164 * IN) / 2),
        ("#4 screw through Heltec hole (not used)", (HEL_HOLE_D - SCREW4_MAJOR) / 2),
    ]
    out = ["  designed radial clearances:"]
    for n, c in fits:
        flag = "LOW " if c < t and "(" not in n else "    "
        out.append(f"    {flag}{n:42s} {c:5.2f} mm")
    return out


def bbox(shape):
    b = shape.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


# print orientation
PRINT_ORIENT = {
    "body": (Rot(0, 0, 0), "upright, standing on the pole socket; tree supports under the floor"),
    "cap": (Rot(180, 0, 0), "upside down, top on the bed, no supports"),
}


def to_bed(shape, rot):
    s = rot * shape
    b = s.bounding_box()
    return Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * s


PLATE_LAYOUT = {  # (x, y) centre on the H2C plate (~320 x 320)
    "body": (85, 165),
    "cap": (225, 165),
}
FILAMENT = {"body": ("white", "#EEF1F4"), "cap": ("blue", "#2453D6")}


def export_all(model: Model, outdir=HERE):
    stl_dir = os.path.join(outdir, "stl")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    bed = {n: to_bed(model.parts[n], PRINT_ORIENT[n][0]) for n in ("body", "cap")}
    for f in os.listdir(stl_dir):                    # drop parts from earlier iterations
        if f.endswith(".stl"):
            os.remove(os.path.join(stl_dir, f))
    for n, s in bed.items():
        export_stl(s, os.path.join(stl_dir, f"mini_spark_{n}.stl"), tolerance=0.02, angular_tolerance=0.15)
    # optional printed jam nut (not on the plate; a steel 3/4" conduit locknut is preferred)
    export_stl(make_sounder_nut(), os.path.join(stl_dir, "optional_sounder_jam_nut.stl"), tolerance=0.02,
               angular_tolerance=0.15)
    # assembled meshes for checks / renders
    for n, m in model.meshes.items():
        m.export(os.path.join(BUILD, f"asm_{n}.stl"))
    for n, m in model.comps.items():
        m.export(os.path.join(BUILD, f"comp_{n}.stl"))
    # assembly STEP: printed parts + simple component bodies + the vendor STEPs placed
    asm = (list(model.parts.values()) + comp_lsm() + comp_mic() + comp_led() + comp_battery() + comp_pole()
           + comp_sma() + comp_jam_nut() + comp_clamps())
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
            asm.append(sonar_frame() * Pos(0, 0, SHOULDER_POCKET) * Rot(180, 0, 0) * import_step(vs))
    except Exception as e:  # pragma: no cover
        print("vendor STEP not added to assembly:", e)
    export_step(Compound(asm), os.path.join(BUILD, "mini_spark_assembly_full.step"))
    write_3mf(bed, os.path.join(outdir, "mini_spark_plate.3mf"))
    return bed


def write_3mf(bed, path):
    """Plain 3MF (core spec): the body and the cap laid out on one plate in print
    orientation. Colours are stored as base materials (display only)."""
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

    for n in ("body", "cap"):
        x, y = PLATE_LAYOUT[n]
        objs.append(mesh_xml(oid, f"mini_spark_{n} ({FILAMENT[n][0]})", bed[n], mat_index[FILAMENT[n]]))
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
