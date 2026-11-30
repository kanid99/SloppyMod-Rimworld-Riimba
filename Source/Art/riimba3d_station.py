#!/usr/bin/env python3
"""Models and renders the Riimba control station, and its docking overhang mask.

    python3.11 Source/Art/riimba3d_station.py      # from the repo root; needs bpy

The station is 3x2 cells. Its three docking bays are the front row - the row it faces - and
the machine's top reaches forward over the inner part of that row: that reach is the
overhang a docking drone backs under. RiimbaSpots.BayCells and verify_bays.py hold the art to
exactly that layout, for every rotation.

Modelled once, facing north (+Y up the sprite), then turned on its own Z for the east and
south views under a sun that does not move. Turning the model rather than the image is what
keeps the light falling from the top of the screen in every view: the south view's bays are
in the station's own shade, as they would be.

West is not rendered. Graphic_Multi mirrors east for it, which moves the bays to the left
edge - where west's FacingCell puts them.

The overhang mask (RiimbaStationLip_*) is not rendered separately. It is cut out of the
finished station render, the overhang's rows only, so its pixels are the station's pixels
exactly and the seam where it is drawn over a docked drone cannot show.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from PIL import Image  # noqa: E402

import riimba3d_common as c  # noqa: E402

CELL = 192
LONG, SHORT = 3, 2

# How far the overhang reaches forward over the bay row, in cells, measured from the seam
# between the bay row and the body row. A drone parked on a bay centre is tucked a little over
# two fifths under it; verify_bays.py composites the real drone sprite to check that.
LIP_DEPTH = 0.45

M = 0.03          # margin inside the footprint, so neighbouring buildings never fuse
TOP = 0.55        # the machine's height
BAYS_X = (-1.0, 0.0, 1.0)

OUT_DIR = os.path.join("Textures", "Things", "Building", "Riimba")


def build():
    mats = {
        "case": c.material("Case", c.CASE, roughness=0.62),
        "case_lit": c.material("CaseLit", c.CASE_LIT, roughness=0.55),
        "case_dark": c.material("CaseDark", c.CASE_DARK, roughness=0.7),
        "floor": c.material("BayFloor", c.BAY_FLOOR, roughness=0.85),
        # Self-lit, so the contacts keep their colour in the body's own shadow - which in the
        # south view falls right across the bays - and verify_bays.py can find them there.
        "contact": c.material("Contact", (20, 18, 10), roughness=0.4, specular=0.1,
                              emission=c.CONTACT, emission_strength=1.0),
        "teal": c.material("Teal", c.TEAL, roughness=0.2, emission=c.TEAL,
                           emission_strength=2.2),
        "glass": c.material("Glass", (30, 70, 76), roughness=0.08, specular=0.6,
                            emission=c.TEAL, emission_strength=0.9),
        "vent": c.material("Vent", (36, 36, 38), roughness=0.9),
        "marking": c.material("Marking", (150, 150, 146), roughness=0.6),
    }
    parts = []

    # The body, carrying the overhang. Seen from straight above a block that reaches over
    # the bays is indistinguishable from a cantilever, and it keeps the top one surface.
    front = LIP_DEPTH
    parts.append(c.box("Body", -1.5 + M, -1 + M, 0.0, 1.5 - M, front, TOP, mats["case"], 0.10))

    # A raised top cap inset from the edge: the bevel round it is what catches the light.
    # Three crowned panels across the top, one per bay: a gentle rise in each, so the light
    # from the north grades across them as it does across a vanilla machine's lid.
    for i, (px0, px1) in enumerate(((-1.5 + M + 0.07, -0.51), (-0.49, 0.49), (0.51, 1.5 - M - 0.07))):
        parts.append(c.crowned_slab(f"Cap{i}", px0, -1 + M + 0.07, px1, front - 0.07, TOP - 0.02,
                                    TOP + 0.03, 0.05, mats["case_lit"]))

    # The gaps between the panels are the seams, and the ink lines along them are what tell a
    # machine from a block. No bolts or rivets - at RimWorld's zoom they come out as specks.


    # The bay row floor in front of the overhang, and the walls between bays.
    parts.append(c.box("Floor", -1.5 + M, front - 0.02, 0.0, 1.5 - M, 1 - M, 0.05,
                       mats["floor"], 0.015))
    for x in (-1.5 + M + 0.035, -0.5, 0.5, 1.5 - M - 0.035):
        parts.append(c.box(f"Wall{x:+.2f}", x - 0.035, front - 0.02, 0.0, x + 0.035, 1 - M,
                           0.24, mats["case"], 0.02))

    for i, bx in enumerate(BAYS_X):
        # Charging contacts, just in front of the overhang where a docked drone's own
        # contacts would meet them, and visible from above.
        for side in (-1, 1):
            parts.append(c.box(f"Contact{i}{side}", bx + side * 0.075 - 0.03, 0.52,
                               0.04, bx + side * 0.075 + 0.03, 0.62, 0.075,
                               mats["contact"], 0.008))
        # A painted chevron on the floor pointing out of the bay: the way the drone leaves.
        parts.append(c.prism(f"Chevron{i}", [(bx - 0.12, 0.74), (bx, 0.84), (bx + 0.12, 0.74),
                                             (bx + 0.12, 0.80), (bx, 0.90), (bx - 0.12, 0.80)],
                             0.05, 0.056, mats["marking"]))
        # The bay's pilot lamp, on the overhang's top near its front edge.
        parts.append(c.sphere(f"Lamp{i}", bx, front - 0.13, TOP + 0.045, 0.035, mats["teal"],
                              scale=(1, 1, 0.6)))

    # The subcore's window in the middle of the body, recessed in a dark frame.
    parts.append(c.box("WindowFrame", -0.42, -0.66, TOP, 0.42, -0.30, TOP + 0.10,
                       mats["case_dark"], 0.02))
    parts.append(c.box("Window", -0.36, -0.61, TOP + 0.06, 0.36, -0.35, TOP + 0.105,
                       mats["glass"], 0.01))
    for x in (-0.12, 0.12):
        parts.append(c.box(f"WindowBar{x:+.2f}", x - 0.01, -0.61, TOP + 0.06, x + 0.01, -0.35,
                           TOP + 0.11, mats["case_dark"]))

    # Vent grilles either side of the window.
    for vx in (-1.0, 1.0):
        for k in range(5):
            y = -0.66 + k * 0.085
            # Standing proud of the lid's crown, which peaks about TOP + 0.08.
            parts.append(c.box(f"Vent{vx:+.0f}{k}", vx - 0.26, y, TOP + 0.03, vx + 0.26,
                               y + 0.035, TOP + 0.10, mats["vent"], 0.008))

    return parts


def views():
    """(name, model rotation in degrees about Z, canvas cells wide, cells tall)."""
    return [("north", 0.0, LONG, SHORT), ("east", -90.0, SHORT, LONG),
            ("south", 180.0, LONG, SHORT)]


def lip_band(name, width_px, height_px):
    """The overhang's rows (or columns) in the finished texture, as a pixel box."""
    lip_px = CELL * LIP_DEPTH
    if name == "north":
        return (0, CELL - lip_px, width_px, CELL)
    if name == "south":
        return (0, CELL, width_px, CELL + lip_px)
    return (CELL, 0, CELL + lip_px, height_px)  # east: bays in the right-hand column


def main():
    tmp = c.scratch_dir()
    os.makedirs(OUT_DIR, exist_ok=True)

    for name, angle, w_cells, h_cells in views():
        c.reset_scene()
        root = bpy.data.objects.new("Root", None)
        bpy.context.scene.collection.objects.link(root)
        for part in build():
            part.parent = root
        root.rotation_euler = (0.0, 0.0, math.radians(angle))

        c.add_sun()
        c.add_camera(w_cells, h_cells, w_cells * CELL, h_cells * CELL)
        c.enable_ink(CELL)

        raw = c.render(os.path.join(tmp, f"station_{name}.png"))
        size = (w_cells * CELL, h_cells * CELL)
        station = c.finish(raw, size, outline_px=5)
        station.save(os.path.join(OUT_DIR, f"RiimbaStation_{name}.png"))
        print(f"wrote RiimbaStation_{name}.png")

        # The overhang: the station's own pixels, inside the overhang's band only.
        band = tuple(int(round(v)) for v in lip_band(name, *size))
        lip = Image.new("RGBA", size, (0, 0, 0, 0))
        lip.paste(station.crop(band), band[:2])
        lip.save(os.path.join(OUT_DIR, f"RiimbaStationLip_{name}.png"))
        print(f"wrote RiimbaStationLip_{name}.png")


if __name__ == "__main__":
    main()
