#!/usr/bin/env python3
"""
Render PNG previews of the mini Spark into renders/iterNN/ (never overwrites;
each run makes the next folder) and update renders/LATEST.txt.

    python render_previews.py "what changed in this iteration"
"""
import os
import sys
import time

import numpy as np
import pyvista as pv

import mini_spark as ms
from build123d import Box, Pos, Compound

pv.OFF_SCREEN = True
HERE = ms.HERE
RENDERS = os.path.join(HERE, "renders")

PART_COL = {"body": "#E9EEF3", "visor": "#17191F", "cap": "#2453D6", "collar": "#2453D6", "sounder_nut": "#7D858F", "sounder_pod": "#2453D6"}
COMP_COL = {"heltec": "#2E8B57", "maxsonar": "#9AA4AF", "lsm6dsox": "#8E44AD", "inmp441": "#D9412B",
            "led10": "#35A7FF", "battery": "#F39C12", "pole": "#D5D9DE", "sma": "#C9A227"}


def to_pv(m):
    if m is None:
        return None
    if not isinstance(m, pv.PolyData):
        m = pv.wrap(m)
    return m


def comp_shape(solids):
    return ms.trimesh.util.concatenate([ms.tess(s, 0.05, 0.3) for s in solids])


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def cut(mesh, axis, at=0.0, keep="neg", color="#888888"):
    """Section: keep the half on the `keep` side of the plane; cut faces (caps) get a
    darker, warmer shade so they read as cut material. Returns a PolyData with RGB cell colours."""
    m = to_pv(mesh)
    ax = {"x": 0, "y": 1}[axis]
    normal = [0.0, 0.0, 0.0]
    normal[ax] = -1.0 if keep == "neg" else 1.0      # both clips below keep the side the normal points to
    origin = [0.0, 0.0, 0.0]
    origin[ax] = at
    base = _hex(color)
    capc = np.clip(base * 0.55 + np.array([120, 40, 20]) * 0.45, 0, 255)
    try:
        c = m.clip_closed_surface(normal=normal, origin=origin, tolerance=1e-6)
        if c.n_cells == 0:
            raise ValueError
        centers = c.cell_centers().points[:, ax]
        nrm = c.compute_normals(cell_normals=True, point_normals=False)["Normals"][:, ax]
        on = (np.abs(centers - at) < 1e-3) & (np.abs(nrm) > 0.99)
    except Exception:
        c = m.clip(normal=normal, origin=origin, invert=False)
        if c.n_cells == 0:
            return None
        c = c.extract_surface()
        on = np.zeros(c.n_cells, bool)
    rgb = np.tile(base, (c.n_cells, 1))
    rgb[on] = capc
    c.cell_data["rgb"] = rgb.astype(np.uint8)
    return c


def add_cut(p, mesh, opacity=1.0):
    if mesh is None or mesh.n_points == 0:
        return
    p.add_mesh(mesh, scalars="rgb", rgb=True, smooth_shading=False, opacity=opacity,
               specular=0.15, show_scalar_bar=False)


def plotter(size=(1400, 1050)):
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background("#F4F6F9", top="#DCE4EE")
    p.enable_anti_aliasing("ssaa")
    p.add_light(pv.Light(position=(300, 400, 500), intensity=0.6))
    return p


def add(p, mesh, color, opacity=1.0, edges=False):
    if mesh is None or mesh.n_points == 0:
        return
    p.add_mesh(mesh, color=color, smooth_shading=True, split_sharp_edges=True, opacity=opacity,
               specular=0.25, specular_power=20, show_edges=edges)


def label(p, text):
    p.add_text(text, position="upper_left", font_size=11, color="#222233")


def next_iter():
    os.makedirs(RENDERS, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(RENDERS, f"iter{n:02d}")):
        n += 1
    d = os.path.join(RENDERS, f"iter{n:02d}")
    os.makedirs(d)
    return d


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    note = args[0] if args else ""
    t0 = time.time()
    model = ms.build()
    if "--no-check" not in sys.argv:
        bad, lines = ms.check(model)
    else:
        bad, lines = -1, ["(fit check skipped)"]
    if "--draft" in sys.argv:      # test renders outside renders/ (no iteration number used)
        out = os.environ.get("MINI_SPARK_DRAFT", "/tmp/mini-spark-draft")
        os.makedirs(out, exist_ok=True)
    else:
        out = next_iter()
    name = os.path.basename(out)

    parts = {k: to_pv(v) for k, v in model.meshes.items()}
    comps = {k: to_pv(v) for k, v in model.comps.items()}
    pole_short = to_pv(comp_shape(ms.comp_pole(70)))

    # 1. iso exterior (front 3/4)
    p = plotter()
    for k, m in parts.items():
        add(p, m, PART_COL[k])
    add(p, comps["maxsonar"], COMP_COL["maxsonar"])
    add(p, comps["led10"], COMP_COL["led10"])
    add(p, comps["sma"], COMP_COL["sma"])
    add(p, pole_short, COMP_COL["pole"])
    p.camera_position = [(260, 330, 150), (0, 30, 0), (0, 0, 1)]
    p.camera.zoom(1.25)
    label(p, f"mini Spark {name}: front 3/4 (pole {ms.POLE_OD:.1f} mm)")
    p.screenshot(os.path.join(out, "01_iso_front.png"))
    p.close()

    # 1b. rear 3/4 (USB side)
    p = plotter()
    for k, m in parts.items():
        add(p, m, PART_COL[k])
    add(p, comps["maxsonar"], COMP_COL["maxsonar"])
    add(p, comps["sma"], COMP_COL["sma"])
    add(p, pole_short, COMP_COL["pole"])
    p.camera_position = [(-300, -200, 120), (0, 30, 0), (0, 0, 1)]
    p.camera.zoom(1.25)
    label(p, f"{name}: rear 3/4 (USB-C on the left side)")
    p.screenshot(os.path.join(out, "02_iso_rear.png"))
    p.close()

    # 2. front
    p = plotter((1000, 1100))
    for k, m in parts.items():
        add(p, m, PART_COL[k])
    add(p, comps["maxsonar"], COMP_COL["maxsonar"])
    add(p, comps["led10"], COMP_COL["led10"])
    add(p, comps["sma"], COMP_COL["sma"])
    add(p, pole_short, COMP_COL["pole"])
    p.camera_position = [(0, 600, 10), (0, 0, 0), (0, 0, 1)]
    p.enable_parallel_projection()
    p.camera.zoom(1.5)
    label(p, f"{name}: front")
    p.screenshot(os.path.join(out, "03_front.png"))
    p.close()

    beam = ms.tess(ms.comp_sonar_beam(length=160), 0.2, 0.3)

    # 3. section X = 0, looking from +X at the cut face (front of the head to the right)
    p = plotter((1500, 1250))
    for k, v in model.meshes.items():
        add_cut(p, cut(v, "x", 0.0, "neg", PART_COL[k]))
    for k, v in model.comps.items():
        if k == "pole":
            continue
        add_cut(p, cut(v, "x", 0.0, "neg", COMP_COL[k]))
    add_cut(p, cut(comp_shape(ms.comp_pole(110)), "x", 0.0, "neg", COMP_COL["pole"]), 0.7)
    for s_ in ms.comp_heltec_wiring():
        add(p, to_pv(ms.tess(s_)), "#FFD54F", 0.22)
    add(p, cut(beam, "x", 0.0, "neg", "#5DADE2"), "#5DADE2", 0.18)
    p.camera_position = [(800, 25, -20), (0, 25, -20), (0, 0, 1)]
    p.enable_parallel_projection()
    p.camera.zoom(1.25)
    label(p, f"{name}: section X=0, front (face) to the right. Cut faces shaded dark.\n"
             "green Heltec (cut across), orange LiPo in its sleeve, grey MaxSonar + nut, purple IMU,\n"
             "red mic, blue LED; yellow ghost = jumper keep-out; pale blue = 15 deg sonar beam")
    p.screenshot(os.path.join(out, "04_section_x0.png"))
    p.close()

    # 4. section through the Heltec (Y = HEL_Y), looking from the front at the cut
    p = plotter((1500, 1150))
    for k, v in model.meshes.items():
        add_cut(p, cut(v, "y", ms.HEL_Y, "neg", PART_COL[k]))
    for k, v in model.comps.items():
        if k == "pole":
            continue
        add_cut(p, cut(v, "y", ms.HEL_Y, "neg", COMP_COL[k]))
    add_cut(p, cut(comp_shape(ms.comp_pole(110)), "y", ms.HEL_Y, "neg", COMP_COL["pole"]), 0.7)
    for s_ in ms.comp_heltec_wiring():
        add(p, cut(ms.tess(s_), "y", ms.HEL_Y, "neg", "#FFD54F"), "#FFD54F", 0.22)
    p.camera_position = [(0, 800, -10), (0, 0, -10), (0, 0, 1)]
    p.enable_parallel_projection()
    p.camera.zoom(1.35)
    label(p, f"{name}: section Y={ms.HEL_Y:.0f} through the Heltec, seen from the front.\n"
             "(view from the front, so the head's left side is on the right): USB-C faces its slot in the side wall; LiPo sleeve below, inside the pipe")
    p.screenshot(os.path.join(out, "05_section_heltec.png"))
    p.close()

    # 5. exploded (vertical stack, components as coloured bodies)
    p = plotter((1300, 1600))
    dz = {"cap": 125, "body": 0, "visor": 0, "collar": -85, "sounder_nut": 0, "sounder_pod": -45}
    dxy = {"sounder_nut": (0, 40, -25)}
    dzc = {"heltec": 70, "lsm6dsox": -40, "battery": -175, "maxsonar": -105, "inmp441": 0, "led10": 0,
           "sma": 140, "pole": -250}
    for k, m in parts.items():
        off = dxy.get(k, (0, 0, dz[k]))
        add(p, m.translate(off, inplace=False), PART_COL[k])
    for k, m in comps.items():
        if k == "pole":
            m = to_pv(comp_shape(ms.comp_pole(50)))
        add(p, m.translate((0, 0, dzc[k]), inplace=False), COMP_COL[k], 0.6 if k == "pole" else 1.0)
    p.view_vector((1.0, 1.25, 0.32), viewup=(0, 0, 1))
    p.reset_camera()
    p.camera.zoom(1.15)
    label(p, f"{name}: exploded. cap / Heltec (green) / body+visor / jam nut / IMU (purple) / collar /\n"
             "MaxSonar (grey) / LiPo (orange, lives in the collar sleeve) / pole")
    p.screenshot(os.path.join(out, "06_exploded.png"))
    p.close()

    # 6. underside
    p = plotter()
    for k, m in parts.items():
        add(p, m, PART_COL[k])
    add(p, comps["maxsonar"], COMP_COL["maxsonar"])
    p.camera_position = [(200, 260, -260), (0, 30, -20), (0, 0, 1)]
    p.camera.zoom(1.2)
    label(p, f"{name}: underside (socket, sounder)")
    p.screenshot(os.path.join(out, "07_underside.png"))
    p.close()

    with open(os.path.join(out, "fit_check.txt"), "w") as f:
        f.write(f"{name}  clashes: {bad}\n"
                "interference = overlapping volume (manifold3d booleans on the meshes).\n"
                "closest surface ~0.00 is a designed face-to-face seat (board on its pads, sensor\n"
                "shoulder on its pocket ceiling, pole end on the plate, LED flange on its seat);\n"
                "the radial fits are listed under 'designed radial clearances' (LOW = under 0.2 mm).\n"
                + "\n".join(lines) + "\n")
    fc = "not run" if bad < 0 else ("all clear" if bad == 0 else f"{bad} clash(es), see fit_check.txt")
    if "--draft" in sys.argv:
        print(out); print("\n".join(lines)); return
    with open(os.path.join(RENDERS, "LATEST.txt"), "w") as f:
        f.write(f"{name}\n{note}\nfit check: {fc}\n")
    print(out, f"{time.time() - t0:.0f}s", "clashes:", bad)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
