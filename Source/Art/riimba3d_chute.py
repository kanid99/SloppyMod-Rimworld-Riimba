#!/usr/bin/env python3
"""Models and renders the trash chute's linked atlas and its menu icon.

    python3.11 Source/Art/riimba3d_chute.py      # from the repo root; needs bpy

A linked graphic is sixteen tiles in a 4x4 grid, one per combination of neighbours, picked
by bitmask (up 1, right 2, down 4, left 8). riimba_chute.py documents the layout - tile i
from column i % 4 and row i // 4 counted from the bottom, and only the middle three quarters
of each tile sampled - and holds the check that every tile has an arm exactly where its
bitmask says. Each tile here is its own render of the same duct model with the arms its
bitmask names, framed so the sampled middle is exactly one cell and the arms run on through
the bleed to the tile edge, where the neighbouring cell's arm meets them.

The tiles are lit by the fixed sun like every building: a chute is drawn upright in every
cell, so light baked from the top of the screen stays at the top of the screen.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402

import riimba3d_common as c  # noqa: E402
from riimba_chute import ATLAS, DOWN, LEFT, PAD, RIGHT, TILE, UP, tile_origin, verify_atlas  # noqa: E402

OUT_DIR = os.path.join("Mods", "TrashChute", "Textures", "Things", "Building", "Riimba", "Chute")

SPAN = TILE / (TILE - 2 * PAD)       # cells covered by one tile, bleed included: 4/3
HALF = 0.17                          # half the duct's width, in cells
H = 0.15                             # the duct's height


def materials():
    return {
        "duct": c.material("Duct", c.CASE, roughness=0.55),
        "duct_lit": c.material("DuctLit", c.CASE_LIT, roughness=0.5),
        "band": c.material("Band", c.CASE_DARK, roughness=0.7),
        "hub": c.material("Hub", c.CASE_LIT, roughness=0.5),
        "bolt": c.material("Bolt", c.CONTACT, roughness=0.35, metallic=0.6),
    }


def build(mask, m):
    reach = SPAN / 2 + 0.05          # past the tile edge, so the arm is cut by the frame
    arms = {UP: (-HALF, 0, HALF, reach), DOWN: (-HALF, -reach, HALF, 0),
            RIGHT: (0, -HALF, reach, HALF), LEFT: (-reach, -HALF, 0, HALF)}
    for bit, (x0, y0, x1, y1) in arms.items():
        if mask & bit:
            # Rounded nearly to a tube, so the light grades across the duct's width.
            c.box(f"Arm{bit}", x0, y0, 0, x1, y1, H, m["duct"], 0.072)
            # A clamp band round each arm near the hub, for the sense of a jointed duct.
            if bit in (UP, DOWN):
                y = 0.30 if bit == UP else -0.30
                c.box(f"Clamp{bit}", -HALF - 0.012, y - 0.03, 0, HALF + 0.012, y + 0.03,
                      H + 0.012, m["band"], 0.01)
            else:
                x = 0.30 if bit == RIGHT else -0.30
                c.box(f"Clamp{bit}", x - 0.03, -HALF - 0.012, 0, x + 0.03, HALF + 0.012,
                      H + 0.012, m["band"], 0.01)

    # The junction box every tile has, so a bend or a tee reads as a fitting.
    s = HALF + 0.05
    c.crowned_slab("Hub", -s, -s, s, s, 0, H + 0.04, 0.025, m["hub"], edge=0.03)
    c.cylinder("Bolt", 0, -0.02, H + 0.04, H + 0.075, 0.035, m["bolt"], 24, bevel_width=0.01)


def render_tile(mask, size, tmp, name):
    c.reset_scene()
    build(mask, materials())
    c.add_sun()
    c.add_camera(SPAN, SPAN, size, size)
    c.enable_ink(size / SPAN)
    raw = c.render(os.path.join(tmp, f"{name}.png"))
    return c.finish(raw, (size, size), outline_px=3)


def main():
    tmp = c.scratch_dir()
    os.makedirs(OUT_DIR, exist_ok=True)

    atlas = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
    for mask in range(16):
        tile = render_tile(mask, TILE, tmp, f"chute_tile_{mask}")
        atlas.alpha_composite(tile, tile_origin(mask))

    failures = verify_atlas(atlas)
    if failures:
        print("atlas does not match RimWorld's link bitmask layout:")
        for failure in failures:
            print(f"  {failure}")
        return 1

    atlas.save(os.path.join(OUT_DIR, "RiimbaTrashChute_Atlas.png"))
    print("wrote RiimbaTrashChute_Atlas.png (all 16 tiles link exactly where their bitmask says)")

    icon = render_tile(LEFT | RIGHT, TILE, tmp, "chute_icon")
    icon.save(os.path.join(OUT_DIR, "RiimbaTrashChute_MenuIcon.png"))
    print("wrote RiimbaTrashChute_MenuIcon.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
