#!/usr/bin/env python3
"""Models and renders the Riimba drone as its four in-game layers.

    python3.11 Source/Art/riimba3d_drone.py      # from the repo root; needs bpy

The drone is drawn as four layers that turn independently (see CompRiimbaUnit.PostDraw):

    shell   the pawn's body graphic, NEVER rotated
    under   drive wheels, turned to the heading, below the shell
    face    bumper, sensor, lamp and vents, turned to the heading, above the shell
    brush   the side brush, carried round by the heading and spun on its own axis

So the model is one machine rendered four times, a different part each time. Two lights,
for two kinds of layer: the shell never turns, so it takes the sun from the top of the screen
like every other sprite; the other three turn with the drone, so they are lit from straight
above - the only light that does not visibly swing round when the machine changes heading.

Units here are sprite pixels on the 256px body canvas, which is drawn at bodyDrawSize 1.1
cells. The shell radius and the brush hub come from riimba_geometry.py, which the def and
verify_brush.py are checked against; the model is built around them, not the other way round.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import riimba3d_common as c  # noqa: E402
from riimba_geometry import BRUSH_SIZE, R, SIZE  # noqa: E402

OUT_DIR = os.path.join("Textures", "Things", "Pawn", "Riimba")

SHELL_H = 26.0          # the shell's height, in sprite pixels


def materials():
    return {
        "shell": c.material("Shell", c.SHELL, roughness=0.42, specular=0.35),
        "shell_dark": c.material("ShellDark", c.SHELL_DARK, roughness=0.6),
        "shell_lit": c.material("ShellLit", c.SHELL_LIT, roughness=0.38, specular=0.35),
        "bumper": c.material("Bumper", (170, 176, 186), roughness=0.55),
        "rubber": c.material("Rubber", c.RUBBER, roughness=0.9),
        "teal": c.material("Teal", c.TEAL, roughness=0.15, emission=c.TEAL,
                           emission_strength=2.5),
        "lens": c.material("Lens", (20, 40, 46), roughness=0.05, specular=0.8,
                           emission=c.TEAL, emission_strength=1.2),
        "vent": c.material("Vent", (26, 28, 32), roughness=0.9),
        "bristle": c.material("Bristle", c.BRUSH, roughness=0.75),
        "hub": c.material("Hub", c.SHELL_DARK, roughness=0.5),
    }


def build_shell(m):
    """A low disc with a softly domed top, a seam ring and a centre button.

    Round in plan by construction: it is the one layer that does not turn, so it must look
    the same at every heading - verify_brush.py checks the silhouette is rotationally even.
    """
    parts = [c.cylinder("ShellBase", 0, 0, 0, SHELL_H, R, m["shell"], 128, bevel_width=9.0)]
    # A shallow dome rather than a flat lid: under the sun from the north it grades from lit
    # to shaded across the top, which is what makes the disc read as a solid object.
    parts.append(c.sphere("ShellTop", 0, 0, SHELL_H - 4, R - 14, m["shell_lit"],
                          scale=(1, 1, 0.13)))
    parts.append(c.annulus_sector("Seam", R - 16, R - 13.5, 0, 360, SHELL_H - 1, SHELL_H + 3.2,
                                  m["shell_dark"]))
    parts.append(c.cylinder("Button", 0, 0, SHELL_H + 4, SHELL_H + 10, 17, m["shell"], 64,
                            bevel_width=2.5))
    parts.append(c.annulus_sector("ButtonRing", 17, 19.5, 0, 360, SHELL_H + 4, SHELL_H + 8.5,
                                  m["shell_dark"]))
    return parts


def build_under(m):
    """The two drive wheels, at the sides, standing just proud of the shell's rim."""
    parts = []
    for side in (-1, 1):
        x = side * (R - 1.0)
        parts.append(c.box(f"Wheel{side}", x - 7, -18, 0, x + 7, 18, 14, m["rubber"],
                           bevel_width=4.5))
        for k in range(-2, 3):
            parts.append(c.box(f"Tread{side}{k}", x - 7.2, k * 6.5 - 1.2, 2, x + 7.2,
                               k * 6.5 + 1.2, 12.5, m["shell_dark"]))
    return parts


def build_face(m):
    """What turns with the heading: bumper, sensor, status lamp and the rear vents.

    Only the parts. An opaque disc here would cover the shell's own top-lit shading and spin
    it round with the heading, which is exactly what the separate shell layer exists to avoid.
    """
    top = SHELL_H + 4
    parts = [c.annulus_sector("Bumper", R - 15, R + 0.5, -78, 78, top - 6, top + 2,
                              m["bumper"], bevel_width=2.0)]

    # The sensor turret at the front: a dark collar round a glowing lens.
    sy = R * 0.58
    parts.append(c.cylinder("SensorCollar", 0, sy, top, top + 6, 11, m["shell_dark"], 48,
                            bevel_width=2.0))
    parts.append(c.sphere("SensorLens", 0, sy, top + 6, 7, m["lens"], scale=(1, 1, 0.55)))

    # Status lamp just behind it, and three vent slots at the back.
    parts.append(c.sphere("StatusLed", 0, sy - 20, top + 1.5, 3.2, m["teal"]))
    for k in (-1, 0, 1):
        x = k * 9.5
        parts.append(c.box(f"Vent{k}", x - 2.2, -R * 0.62 - 12, top, x + 2.2, -R * 0.62 + 12,
                           top + 1.5, m["vent"], bevel_width=1.0))
    return parts


def build_brush(m):
    """The side brush on its own, hub dead centre - the C# spins this quad about its middle."""
    parts = [c.cylinder("Hub", 0, 0, 4, 12, R * 0.12, m["hub"], 48, bevel_width=2.0)]
    parts.append(c.cylinder("HubCap", 0, 0, 11, 13.5, R * 0.055, m["shell_lit"], 32,
                            bevel_width=1.0))
    reach = R * 0.26
    for i in range(6):
        a = math.radians(i * 60 + 15)
        # Each tuft is a thin, slightly drooping cone from the hub to the brush's reach.
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=2.6, radius2=0.8, depth=reach,
                                        location=(0, 0, 0))
        tuft = bpy.context.active_object
        tuft.name = f"Tuft{i}"
        c.smooth(tuft)
        tuft.rotation_euler = (math.radians(90 + 8), 0, -a)
        tuft.location = (math.sin(a) * reach / 2, math.cos(a) * reach / 2, 6)
        c.assign(tuft, m["bristle"])
        parts.append(tuft)
    return parts


def main():
    tmp = c.scratch_dir()
    os.makedirs(OUT_DIR, exist_ok=True)

    # (name, builder, light, canvas, silhouette outline px, ink weight). Only the shell and the
    # wheels carry the heavy outline - they are the machine's outer edge. The face parts sit ON
    # the shell, inside that edge, and a heavy line round each would bury the thin bumper and
    # the lamp in ink, so they take a light one, as the inner shapes of a vanilla sprite do.
    layers = [
        ("RiimbaShell", build_shell, "sun", SIZE, 5, 1.0),
        ("RiimbaUnder", build_under, "overhead", SIZE, 4, 1.0),
        ("RiimbaFace", build_face, "overhead", SIZE, 2, 0.55),
        ("RiimbaBrush", build_brush, "overhead", BRUSH_SIZE, 2, 0.7),
    ]

    for name, builder, light, size, outline_px, ink in layers:
        c.reset_scene()
        builder(materials())
        if light == "sun":
            c.add_sun()
        else:
            c.add_overhead_light()
        c.add_camera(size, size, size, size)
        # Every layer is drawn at the body's scale: 256px across 1.1 cells.
        c.enable_ink(SIZE / 1.1, weight=ink)
        raw = c.render(os.path.join(tmp, f"{name}.png"))
        c.finish(raw, (size, size), outline_px=outline_px).save(
            os.path.join(OUT_DIR, f"{name}.png"))
        print(f"wrote {name}.png")


if __name__ == "__main__":
    main()
