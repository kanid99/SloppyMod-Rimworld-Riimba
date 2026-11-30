#!/usr/bin/env python3
"""Models and renders the station's three add-ons, and the trash chute outlet.

    python3.11 Source/Art/riimba3d_facilities.py      # from the repo root; needs bpy

All single-cell machines in the station's own materials, so the set reads as one product
line: warm grey casing, dark recesses, gold where power or waste goes in, teal only where
something is live.

    fast-charge pad   a low plate with contact rails, the thing a drone would park on
    signal relay      a mast with a dish and crossbar, seen from above
    waste hopper      an open-topped bin with sloping walls into its mouth
    chute outlet      the end of a trash chute, a squat bin with a gold-rimmed mouth
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import riimba3d_common as c  # noqa: E402

CELL = 192
M = 0.075         # margin inside the cell, so neighbouring buildings never fuse

BUILDING_DIR = os.path.join("Textures", "Things", "Building", "Riimba")
CHUTE_DIR = os.path.join("Mods", "TrashChute", "Textures", "Things", "Building", "Riimba", "Chute")


def materials():
    return {
        "case": c.material("Case", c.CASE, roughness=0.62),
        "case_lit": c.material("CaseLit", c.CASE_LIT, roughness=0.55),
        "case_dark": c.material("CaseDark", c.CASE_DARK, roughness=0.7),
        "floor": c.material("Floor", c.BAY_FLOOR, roughness=0.85),
        "contact": c.material("Contact", (20, 18, 10), roughness=0.4, specular=0.1,
                              emission=c.CONTACT, emission_strength=1.0),
        "gold": c.material("Gold", c.CONTACT, roughness=0.35, metallic=0.7),
        "teal": c.material("Teal", c.TEAL, roughness=0.2, emission=c.TEAL,
                           emission_strength=2.4),
        "void": c.material("Void", (14, 15, 17), roughness=1.0),
    }


def fast_charge_pad(m):
    h = 0.12
    parts = [c.crowned_slab("Plate", -0.5 + M, -0.5 + M, 0.5 - M, 0.5 - M, 0, h, 0.025, m["case"],
                            edge=0.04)]
    # Above the plate's crown, which peaks at h + 0.025.
    parts.append(c.box("Deck", -0.33, -0.36, h - 0.02, 0.33, 0.30, h + 0.04, m["floor"], 0.02))
    for x in (-0.17, 0.17):
        parts.append(c.box(f"Rail{x:+.2f}", x - 0.035, -0.30, h, x + 0.035, 0.24, h + 0.065,
                           m["contact"], 0.01))
    # The live element: a raised lightning bolt between the rails.
    bolt = [(0.04, 0.20), (-0.09, -0.01), (-0.01, -0.01), (-0.05, -0.22), (0.09, 0.03),
            (0.01, 0.03)]
    parts.append(c.prism("Bolt", bolt, h, h + 0.07, m["teal"]))
    # A power stub on the back edge, where the cable would come in.
    parts.append(c.box("PowerBox", -0.12, 0.32, h - 0.02, 0.12, 0.42, h + 0.08, m["case_lit"],
                       0.02))
    return parts


def signal_relay(m):
    parts = [c.cylinder("Base", 0, 0, 0, 0.10, 0.36, m["case"], 64, bevel_width=0.035)]
    parts.append(c.cylinder("Collar", 0, 0, 0.10, 0.16, 0.22, m["case_dark"], 48,
                            bevel_width=0.02))
    parts.append(c.cylinder("Mast", 0, 0, 0.16, 0.80, 0.06, m["case_lit"], 32))
    # The crossbar with an emitter at each end, and the dish above it.
    parts.append(c.box("Crossbar", -0.34, -0.03, 0.62, 0.34, 0.03, 0.68, m["case"], 0.015))
    for x in (-0.34, 0.34):
        parts.append(c.sphere(f"Emitter{x:+.1f}", x, 0, 0.65, 0.045, m["teal"]))
    dish = c.sphere("Dish", 0, 0, 0.84, 0.20, m["case_lit"], scale=(1, 1, 0.28))
    parts.append(dish)
    parts.append(c.sphere("Beacon", 0, 0, 0.91, 0.05, m["teal"]))
    # A ring of status lights round the base: the relay is on and broadcasting.
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        parts.append(c.sphere(f"Led{k}", math.sin(a) * 0.29, math.cos(a) * 0.29, 0.10, 0.022,
                              m["teal"], scale=(1, 1, 0.6)))
    return parts


def _bin(m, prefix, h, mouth, rim_mat, rim_front_only):
    """A square bin with sloped inner walls down to a dark mouth."""
    import bmesh
    import bpy

    w = 0.5 - M
    wall = 0.075
    # Hollow: four walls round the funnel. A solid body would put a flat lid over it.
    parts = [
        c.box(f"{prefix}WallN", -w, w - wall, 0, w, w, h, m["case"], 0.03),
        c.box(f"{prefix}WallS", -w, -w, 0, w, -w + wall, h, m["case"], 0.03),
        c.box(f"{prefix}WallE", w - wall, -w, 0, w, w, h, m["case"], 0.03),
        c.box(f"{prefix}WallW", -w, -w, 0, -w + wall, w, h, m["case"], 0.03),
    ]

    # The funnel: an inverted frustum from the rim down to the mouth, dark inside.
    mesh = bpy.data.meshes.new(f"{prefix}Funnel")
    bm = bmesh.new()
    top_r, bot_r = w - wall + 0.005, mouth
    top = [bm.verts.new((x * top_r, y * top_r, h + 0.002)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bot = [bm.verts.new((x * bot_r, y * bot_r, h * 0.35)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bm.faces.new(bot)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    funnel = bpy.data.objects.new(f"{prefix}Funnel", mesh)
    bpy.context.scene.collection.objects.link(funnel)
    c.assign(funnel, m["case_dark"])
    parts.append(funnel)
    parts.append(c.box(f"{prefix}Mouth", -mouth, -mouth, h * 0.35 - 0.01, mouth, mouth,
                       h * 0.35 + 0.004, m["void"]))

    # The rim: a gold lip, round the whole mouth or along the front edge only.
    t = 0.035
    if rim_front_only:
        parts.append(c.box(f"{prefix}Lip", -w + 0.06, -w + 0.02, h - 0.01, w - 0.06,
                           -w + 0.02 + t + 0.02, h + 0.03, rim_mat, 0.012))
    else:
        r = top_r + 0.005
        for name, box in (("N", (-r, r - t, r, r)), ("S", (-r, -r, r, -r + t)),
                          ("E", (r - t, -r, r, r)), ("W", (-r, -r, -r + t, r))):
            parts.append(c.box(f"{prefix}Rim{name}", box[0], box[1], h - 0.01, box[2], box[3],
                               h + 0.025, rim_mat, 0.01))
    return parts


def waste_hopper(m):
    return _bin(m, "Hopper", 0.42, 0.13, m["gold"], rim_front_only=True)


def chute_outlet(m):
    parts = _bin(m, "Outlet", 0.30, 0.16, m["gold"], rim_front_only=False)
    # Where the chute joins: a short duct stub on the back edge.
    parts.append(c.box("Stub", -0.10, 0.36, 0.06, 0.10, 0.5 - M + 0.02, 0.22, m["case_lit"], 0.03))
    return parts


def main():
    tmp = c.scratch_dir()
    jobs = [
        ("RiimbaFastChargePad", fast_charge_pad, BUILDING_DIR),
        ("RiimbaSignalRelay", signal_relay, BUILDING_DIR),
        ("RiimbaWasteHopper", waste_hopper, BUILDING_DIR),
        ("RiimbaChuteOutlet", chute_outlet, CHUTE_DIR),
    ]
    for name, builder, out_dir in jobs:
        os.makedirs(out_dir, exist_ok=True)
        c.reset_scene()
        builder(materials())
        c.add_sun()
        c.add_camera(1.0, 1.0, CELL, CELL)
        c.enable_ink(CELL)
        raw = c.render(os.path.join(tmp, f"{name}.png"))
        c.finish(raw, (CELL, CELL), outline_px=5).save(os.path.join(out_dir, f"{name}.png"))
        print(f"wrote {name}.png")


if __name__ == "__main__":
    main()
