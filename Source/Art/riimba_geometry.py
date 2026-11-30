"""The drone's sprite geometry: the numbers the def and the C# are held to.

Kept apart from the modelling script so the checks can import it without Blender.
verify_brush.py compares these against CompProperties_RiimbaUnit in
Defs/ThingDefs_Races/Riimba.xml; riimba3d_drone.py builds the model around them.
"""

# The body canvas, in pixels. Drawn at bodyDrawSize 1.1 cells in game.
SIZE = 256
CX = CY = SIZE / 2

# The shell's radius on that canvas.
R = SIZE * 0.36

# Where the brush hub sits relative to the disc's centre, as multiples of R. The brush is its
# own texture, positioned and spun at run time; these define where it goes, and the C# has to
# agree with them or the brush floats off the machine.
BRUSH_ALONG = 0.50
BRUSH_OUT = 0.97

# Canvas for the standalone brush: a crop at the SAME pixel scale as the body, so the brush
# keeps its size in game - 64/256 of the body's drawSize.
BRUSH_SIZE = 64


def brush_hub(facing):
    """Hub position in body-sprite pixels, measured from the sprite's centre."""
    along = R * BRUSH_ALONG
    out = R * BRUSH_OUT

    if facing == "down":
        return -along, out
    if facing == "up":
        return along, -out
    return out, along


def brush_offset_in_cells(body_draw_size=1.1):
    """The hub's offset from the centre as (side, forward) in cells.

    One pair for every angle: the C# rotates it by the unit's heading. Forward is towards the
    bumper, side is to the machine's right.
    """
    side = -R * BRUSH_ALONG / SIZE * body_draw_size
    forward = R * BRUSH_OUT / SIZE * body_draw_size
    return side, forward
