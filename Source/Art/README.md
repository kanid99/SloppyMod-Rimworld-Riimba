# Riimba artwork

Every building and pawn sprite in this mod is a 3D model, built in Blender and rendered
straight down. The models are code, not .blend files - each script builds its scene from
primitives through Blender's Python module - so the art rebuilds from a clean checkout:

```sh
pip install bpy pillow                         # bpy needs Python 3.11
python3.11 Source/Art/riimba3d_all.py          # every model, then every check
```

Or one at a time, all from the repo root:

```sh
python3.11 Source/Art/riimba3d_drone.py        # the drone's four layers
python3.11 Source/Art/riimba3d_station.py      # the station, three views, and its overhang mask
python3.11 Source/Art/riimba3d_facilities.py   # pad, relay, hopper, chute outlet
python3.11 Source/Art/riimba3d_chute.py        # the chute's 16-tile linked atlas and menu icon
python3 Source/Art/riimba_chute.py             # the flat UI icons; checks the shipped atlas
python3 Source/Art/verify_bays.py              # checks the station art against the C#
python3 Source/Art/verify_brush.py             # checks the drone art against the def
python3 Source/Art/make_about_art.py           # store page art, from the above
```

A full render takes about two minutes on four cores.

## Straight down, orthographic, one sun

The camera looks straight down with no perspective. That is a constraint before it is a look:
the C# places things on these textures by cell - which cells are docking bays, where the
overhang mask ends, where the brush hub sits - and only an orthographic camera with no tilt
keeps a pixel the same distance from a cell edge everywhere on the sprite. One Blender unit is
one map cell (the drone is modelled in sprite pixels instead; its script says why).

RimWorld's own art is abstract rather than rendered, so the renders are kept in that register:

* **Flat fills, softly shaded.** Every material has three tones - shade, base and lit. A toon
  shader picks the tone from the angle a surface makes with the light and feathers each step a
  little (`riimba3d_common.material`), so the shading reads as airbrushed onto a flat fill.
  There is no ambient light, no bounce light and no specular, so no glossy render gradients.
* **A painted finish** (`riimba3d_common.paint`): colour muted toward grey and warmed, a soft
  dark rim just inside every silhouette so things sit on the ground, and a faint brush grain.
* **Big shapes, few details**: a vent is three broad slats, not a fine grille.
* **One sun, from the top of the screen**, as every vanilla sprite is lit, casting no shadows.
  North-facing slopes take the lit tone, flat tops the base tone, south-facing slopes shade.
  The drone's turning layers are lit from straight above and use only base and shade.
* **Heavy ink lines** (Freestyle) round every part, in a warm near-black, lighter inside the silhouette.
* **A dark silhouette outline**, painted just inside the edge after rendering, as the game's
  own sprites have. Inside, not grown outside, so a sprite's footprint is exactly what was
  modelled - the overhang mask and the brush coverage are measured against it.
* **Rendered at twice the final size** and reduced, so edges are clean at RimWorld's zoom.
* **Standard view transform**, not AgX or Filmic, so a palette colour comes out as that colour
  where it faces the light. The palette is the one the flat art used, so the set still reads
  as one product line: warm grey casing, dark recesses, gold where power or waste goes in,
  teal only where something is live.

Parts that glow - the teal lamps, the subcore window, the gold charging contacts - are
one flat colour, with only a lit glint on top. For the contacts that is functional as well as
right: `verify_bays.py` finds bays by their gold, in every view.

## Rotations are views, not rotations

RimWorld's camera never turns, so `_north`, `_east` and `_south` are three views of the same
object. The station is modelled once, facing north, and the model is turned on its own axis
under a sun that does not move - so the light stays at the top of the screen in every view.
Turning the finished image instead would light the south view from below.

`_west` is never rendered. `Graphic_Multi` mirrors `_east` for west, which is correct: the
mirror moves the station's bays to the left edge, where west's `FacingCell` of `(-1, 0, 0)`
puts them, and keeps the light at the top.

## The station is 3x2 and its bays are inside it

The three bays are the station's own front row, not the row of floor outside it. A unit drives
onto one of the building's cells to dock.

That is what makes the overhang possible. `RiimbaStationLip_*.png` is the band where the
machine protrudes over its bays, drawn a second time by `Building_RiimbaStation` above pawn
altitude, so a unit reversing in passes under it. Because the bays are inside the footprint,
that mask only ever covers cells belonging to the building - not the open walkway in front of
it. It still clips any colonist who stands on a bay, which is the accepted cost; the band is
only as deep as it needs to be to hide the back of a 1.1-cell disc parked on the bay's centre.

The lip texture is not rendered separately. `riimba3d_station.py` cuts it out of the finished
station render - the overhang's rows only - so its pixels are exactly the station's own and the
seam cannot show when it is drawn over a docked drone. From straight above, a body that reaches
over the bays is indistinguishable from a cantilever, so the model is simply built that way.
The lip texture is the same size as the station's, so both draw at the same rect and cannot
drift apart. `verify_bays.py` checks it, composites the real drone sprite onto each bay, and
fails unless the overhang hides between 30% and 70% of it with nothing showing past its edge.

## The station's bays are a contract with the C#

`RiimbaSpots.BayCells` returns the station's front row - the cells on its `rot.FacingCell` side - and
`Building_RiimbaStation` sends each unit to the bay matching its roster position. So
the art has to put a bay where the code puts one, in every rotation:

| rotation | facing | bays drawn on | canvas |
| --- | --- | --- | --- |
| north | `(0, 1)` | top row | 576x384 |
| east | `(1, 0)` | right column | 384x576 |
| south | `(0, -1)` | bottom row | 576x384 |
| west | `(-1, 0)` | left column, by mirroring east | - |

Note the inversion on the horizontal pair: map z runs UP and screen y runs DOWN, so
north is the TOP of the texture. That is exactly the sign error that shipped in the
mending mod's east texture, where the item port landed on the cell the C# reads as the
output, and nobody caught it by looking.

So it is not checked by looking. `verify_bays.py` reimplements `BayCells` from the C#,
runs it for all four rotations, translates each cell into a pixel position in whichever
texture that rotation draws, and asserts the gold charging-contact colour is there and
is NOT on the opposite edge. It exits non-zero on a mismatch. Run it after any change
to either side:

```sh
python3 Source/Art/verify_bays.py
```

The contacts are used as the marker rather than the bay recess because that gold is the
only colour that appears nowhere else on the building; the recess tone is close enough
to the chassis shadow to give false positives.

## The drone is four layers, not three views

It turns to any heading now, so it cannot be three fixed sprites. It is split by what each
part does when the machine turns:

| layer | turns? | drawn | why |
| --- | --- | --- | --- |
| `RiimbaShell` | never | by the pawn renderer | the disc is symmetric, so holding it still keeps its highlight lit from the top of the screen at every heading |
| `RiimbaUnder` | with the heading | below the shell | wheels turn with the machine |
| `RiimbaFace` | with the heading | above the shell | bumper, sensor, lamp, vents - everything that says which way it points |
| `RiimbaBrush` | with the heading, and on its own axis | below the shell | the hub is carried round; the spinner also turns while cleaning |

Rotating the whole sprite instead would rotate its lighting with it. Splitting it means only
the parts that genuinely have an orientation ever turn - and it decides how each layer is lit.
The shell never turns, so it takes the sun from the top of the screen like everything else. The
other three turn with the drone, so they are rendered under light from straight above: the one
light that does not visibly swing round when the machine changes heading.

The rotating layers are authored pointing NORTH - front at the TOP of the texture - because
that is what `Graphic.Draw`'s `extraRotation` expects, the same convention vanilla projectiles
use, and `IntVec3.AngleFlat` gives 0 for north. So the heading feeds straight in with no sign
correction, which is exactly the kind of conversion that goes wrong unnoticed.

`verify_brush.py` checks the shell really is symmetric by rotating it 90, 180 and 270 degrees
and comparing silhouettes: modelled as a solid of revolution, it differs from itself by 0%,
against a 3% limit. Put a vent or
an off-centre highlight on the shell and that check fails, because the machine would then read
as having a fixed front that its own bumper slides around.

## The side brush is a separate sprite

The brush spins while a unit is working, so it cannot be painted into the body the way
everything else is. `riimba3d_drone.py` renders it to its own `RiimbaBrush.png` and the body
layers are rendered without it; `CompRiimbaUnit.PostDraw` then draws it UNDER the body at a
per-facing offset and turns it a few degrees per tick.

Under, because the brush is mounted on the underside of the disc: only the part that
reaches past the rim should show, and the shell should hide the rest. It shipped drawing
on top for one commit, where it read as a spinner sitting on the lid.

Two details make that work:

* **The hub is dead centre of its own canvas.** The C# rotates that quad about its middle,
  so a hub drawn off-centre would make the brush orbit a point beside itself rather than
  turn on the spot.
* **The canvas is a 64px crop at the body's 256px scale**, not a 64px sprite blown up to
  fill the frame. That is what keeps the brush the same size it was when it was painted in:
  its draw size is `64/256 x 1.1` cells.

The offset is described in the def as `brushAlong` and `brushOut` - sideways and forwards
from the disc's centre, in cells - and resolved against the facing in
`CompRiimbaUnit.BrushOffset`, with west mirroring east in x because `Graphic_Multi` mirrors
the east body sprite for west. The numbers live in `riimba_geometry.py`, which the drone
model is built around.

That is a number living in two places, so `verify_brush.py` checks they agree: it reads the
def, recomputes the offsets from `riimba_geometry.py`'s `BRUSH_ALONG` / `BRUSH_OUT`, and
composites the brush under each body sprite and measures how much of it still reaches past
the shell - just under 79% with the 3D model. The band it allows is 50% to 95%, which is
narrow in both directions on purpose: near 100% means the brush has drifted off the machine,
far below means it has slid under the disc and nothing visibly turns. The over-the-top bug
scores exactly 100%, so this check now fails it. This was checked once by hand against the sprites from before the split,
and the recomposited image is pixel-identical to the old baked-in one apart from resampling
inside the brush's own footprint.

Drawing it from a comp rather than giving Riimba its own `PawnRenderTreeDef` is deliberate:
`Pawn.DrawAt` calls `Comps_PostDraw`, so a comp can draw on a pawn without restating the
body, wound and carried-thing nodes of a render tree and re-checking them against every
future version, all to hang one spinning quad off the machine.

## Sizes

| texture | size | why |
| --- | --- | --- |
| `RiimbaShell.png` | 256x256 | the body graphic, drawn at `drawSize 1.1`, never rotated |
| `RiimbaUnder.png`, `RiimbaFace.png` | 256x256 | the rotating layers, authored pointing north |
| `RiimbaBrush.png` | 64x64 | the spinner alone, hub centred, cropped at the body's scale |
| `RiimbaStationLip_*.png` | as the station | the overhang, drawn above pawns as a mask |
| `RiimbaStation_north/south.png` | 576x384 | 3x2 footprint at 192px per cell, exact |
| `RiimbaStation_east.png` | 384x576 | the same, axes swapped |
| `RiimbaFastChargePad.png` etc. | 192x192 | the single-cell add-ons and the chute outlet |
| `RiimbaTrashChute_Atlas.png` | 512x512 | 16 linked tiles of 128px, the middle 96px of each one cell |
| `About/Preview.png` | 640x360 | what the workshop shows |
| `About/ModIcon.png` | 256x256 | shown at about 32px in the mod list |

The station draws at `drawSize (3,2)`, equal to its `size`, so the art lands inside its
own cells with no overhang - the same choice the mending benches make, and unlike the
repair centre, which deliberately overhangs by half a cell to match the factory
machines it sits beside.

`make_about_art.py` composites the store art out of the real shipped textures rather
than drawing its own, so the store page cannot drift from what is in the game. The icon
is the drone alone: at 32px a station with three bays on it is an indistinct grey bar,
while a dark disc with one teal eye still reads.

## Scripts

| script | builds |
| --- | --- |
| `riimba3d_common.py` | scene, sun, camera, materials, the palette, outline and reduction |
| `riimba3d_drone.py` | the drone's four layers |
| `riimba3d_station.py` | the station, north/east/south, and its overhang masks |
| `riimba3d_facilities.py` | fast-charge pad, signal relay, waste hopper, chute outlet |
| `riimba3d_chute.py` | the chute's linked atlas and menu icon |
| `riimba3d_all.py` | all of the above, then every check |
| `riimba_geometry.py` | the drone's shell radius and brush hub, which the def is held to |
| `riimba_chute.py` | the atlas layout and its check; the buried chute and drag-style icons |
| `riimba_icons.py`, `riimba_draw.py` | the flat command icons, which stay line art like vanilla's |
| `verify_bays.py` | checks the station textures against `RiimbaSpots.BayCells` |
| `verify_brush.py` | checks the layer offsets, shell symmetry and brush tuck |
| `make_about_art.py` | `About/Preview.png` and `About/ModIcon.png` |
