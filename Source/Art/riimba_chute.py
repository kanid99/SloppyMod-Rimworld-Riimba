#!/usr/bin/env python3
"""The trash chute's atlas layout and check, and its flat UI icons.

The duct itself - the linked atlas and the menu icon - and the chute outlet are modelled in 3D
by riimba3d_chute.py and riimba3d_facilities.py. What stays here is what is not a model: the
buried chute's menu icon (a picture of something you cannot see, so a diagram, not a render),
the drag-style icons for the build tool, and the atlas layout every chute tile must follow.

The atlas is the part that can be quietly wrong. A linked graphic is sixteen tiles in a 4x4
grid, one per combination of neighbours, and RimWorld picks a tile by bitmask:

    up (north) 1, right (east) 2, down (south) 4, left (west) 8

MaterialAtlasPool takes tile i from column i % 4 and row i // 4 counted from the BOTTOM of
the texture - Unity's UV origin - and samples only the middle three quarters of each tile, the
outer eighth all round being bleed. So tile 0 is bottom-left, tile 15 top-right, and every arm
has to run right out to the tile edge or a seam shows between cells. Get the row order upside
down and every north-south run of chute draws its arms pointing the wrong way; nothing errors.

So after drawing, this samples each tile at the four edge midpoints of its sampled area and
fails unless an arm is present exactly where that tile's bitmask says there is a neighbour.

    python3 Source/Art/riimba_chute.py      # from the repo root
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from riimba_draw import (  # noqa: E402
    BAY_FLOOR, CASE, CASE_DARK, CASE_LIT, CONTACT, OUTLINE, ellipse, finish, new_canvas, rect,
)

OUT_DIR = os.path.join("Mods", "TrashChute", "Textures", "Things", "Building", "Riimba", "Chute")

TILE = 128                      # one atlas tile; the middle 96px is one map cell
PAD = TILE // 8                 # the bleed MaterialAtlasPool never samples
ATLAS = TILE * 4

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8

HALF_WIDTH = 17                 # half the duct's width, in atlas pixels
ALPHA_THRESHOLD = 40


def tile_origin(index):
    """Top-left of tile `index` in image coordinates (y down)."""
    column = index % 4
    row_from_bottom = index // 4
    return column * TILE, (3 - row_from_bottom) * TILE


def hidden_menu_icon():
    """The buried chute's menu icon: floor plates, with the duct beneath them shown only as a
    dashed outline - the same run as the ordinary icon, so the two read as a pair, but plainly
    under something rather than on it. It is the only picture the buried chute ever has."""
    size = TILE
    image, draw = new_canvas(size, size)

    # Four floor plates with seams between them.
    gap = 4
    half = size / 2
    for x0, y0 in ((0, 0), (half, 0), (0, half), (half, half)):
        rect(draw, (x0 + gap / 2, y0 + gap / 2, x0 + half - gap / 2, y0 + half - gap / 2),
             fill=CASE_DARK, radius=4)
        rect(draw, (x0 + gap / 2 + 3, y0 + gap / 2 + 3, x0 + half - gap / 2 - 3,
                    y0 + half * 0.45), fill=CASE, radius=3)

    # The duct's edges as dashes, then the fitting as an outline only.
    top, bottom = half - HALF_WIDTH, half + HALF_WIDTH
    dash, space = 12, 8
    x = 4
    while x < size - 4:
        end = min(x + dash, size - 4)
        for y in (top, bottom):
            rect(draw, (x, y - 2, end, y + 2), fill=CASE_LIT)
        x = end + space

    fitting = HALF_WIDTH + 5
    rect(draw, (half - fitting, half - fitting, half + fitting, half + fitting),
         outline=CASE_LIT, width=3, radius=5)
    ellipse(draw, (half - 5, half - 1, half + 5, half + 9), fill=CONTACT)

    return finish(image, size, size)


def draw_style_icons():
    """The two drag styles in the build tool's style picker: a straight run and a run with
    one bend. White line art on transparent, like the rest of RimWorld's designator icons."""
    size = 64
    ink = (232, 236, 240)
    icons = {}

    image, draw = new_canvas(size, size)
    rect(draw, (10, 29, 54, 35), fill=ink, radius=2)
    for x in (10, 48):
        rect(draw, (x, 25, x + 6, 39), fill=ink, radius=2)
    icons["RiimbaDrawLine"] = finish(image, size, size)

    image, draw = new_canvas(size, size)
    rect(draw, (12, 14, 18, 50), fill=ink, radius=2)
    rect(draw, (12, 44, 52, 50), fill=ink, radius=2)
    for box in ((8, 10, 22, 16), (46, 40, 52, 54)):
        rect(draw, box, fill=ink, radius=2)
    icons["RiimbaDrawAngledLine"] = finish(image, size, size)

    return icons


def verify_atlas(image):
    """Every tile has an arm at exactly the edges its bitmask names, and nowhere else."""
    alpha = image.split()[3]
    failures = []
    inner = TILE - 2 * PAD

    for index in range(16):
        x, y = tile_origin(index)
        x0, y0 = x + PAD, y + PAD           # the sampled area, i.e. one map cell
        mid = inner // 2
        probes = {
            UP: (x0 + mid, y0 + 1),
            DOWN: (x0 + mid, y0 + inner - 2),
            LEFT: (x0 + 1, y0 + mid),
            RIGHT: (x0 + inner - 2, y0 + mid),
        }
        for bit, (px, py) in probes.items():
            present = alpha.getpixel((px, py)) > ALPHA_THRESHOLD
            if present != bool(index & bit):
                name = {UP: "up", DOWN: "down", LEFT: "left", RIGHT: "right"}[bit]
                failures.append(f"tile {index:2d}: {name} arm {'present' if present else 'missing'}"
                                f" but bitmask says {'yes' if index & bit else 'no'}")
    return failures


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    path = os.path.join(OUT_DIR, "RiimbaTrashChuteHidden_MenuIcon.png")
    hidden_menu_icon().save(path)
    print(f"wrote {path}")

    ui_dir = os.path.join("Mods", "TrashChute", "Textures", "UI", "Designators")
    os.makedirs(ui_dir, exist_ok=True)
    for name, picture in draw_style_icons().items():
        path = os.path.join(ui_dir, f"{name}.png")
        picture.save(path)
        print(f"wrote {path}")

    # The shipped atlas, checked as it is on disk - riimba3d_chute.py checks it before writing,
    # and this catches anything that changed it since.
    failures = verify_atlas(Image.open(os.path.join(OUT_DIR, "RiimbaTrashChute_Atlas.png")).convert("RGBA"))
    if failures:
        print("atlas does not match RimWorld's link bitmask layout:")
        for failure in failures:
            print(f"  {failure}")
        return 1

    print("atlas: all 16 tiles link exactly where their bitmask says")
    return 0


if __name__ == "__main__":
    sys.exit(main())
