"""Shared scene, lighting, material and render plumbing for the 3D sprites.

Every building and pawn sprite in this mod is modelled in Blender, through its Python module
(`pip install bpy`, which needs Python 3.11), and rendered straight down through an
orthographic camera. Straight down and orthographic is not a style choice so much as a
constraint: the C# places things on these textures by cell - the docking bays, the overhang
mask, the brush hub - and only a camera with no perspective and no tilt keeps a pixel the
same distance from a cell edge everywhere on the sprite. verify_bays.py and verify_brush.py
check that the renders still agree with the code.

To keep 3D renders in RimWorld's register rather than a photoreal one - the overriding aim:

* bold dark ink lines: a thick one round the silhouette and a lighter one round every major
  part inside it (Blender's Freestyle line renderer), as vanilla sprites are drawn;
* one sun from the top of the screen for direction, but casting NO shadows - vanilla sprites
  never bake a shadow onto the ground or across another part, the game draws its own - with
  soft ambient light doing the shading in recesses, the way vanilla's painted shading does;
* matte materials with very little specular, so the forms read by tone, not by glints;
* big simple forms: nothing smaller than a few pixels at game zoom, where it only turns into
  noise;
* rendered at twice the final size and reduced, so edges are clean at RimWorld's zoom.

Units: one Blender unit is one map cell, except where a script says otherwise.
"""

import math
import os

import bpy
from mathutils import Vector
from PIL import Image, ImageFilter

# The palette the flat art used, kept so the 3D set stays the same product line. sRGB.
SHELL_DARK = (44, 48, 56)
SHELL = (64, 69, 78)
SHELL_LIT = (96, 102, 112)
BUMPER = (158, 164, 174)
TEAL = (60, 168, 178)
BRUSH = (196, 186, 150)
OUTLINE = (18, 20, 24)
CASE = (112, 108, 104)
CASE_DARK = (74, 71, 70)
CASE_LIT = (146, 142, 138)
BAY_FLOOR = (46, 49, 54)
CONTACT = (188, 170, 96)
RUBBER = (34, 36, 40)

SUPERSAMPLE = 2


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(colour, alpha=1.0):
    return (*[srgb_to_linear(v) for v in colour], alpha)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    # Standard, not AgX/Filmic: a colour picked from the palette should come out as that
    # colour where it faces the light, which the gold contacts' check depends on.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.42, 0.44, 0.48, 1.0)
    background.inputs["Strength"].default_value = 0.62
    return scene


def add_sun(strength=2.6, elevation=50.0, azimuth=0.0):
    """A sun from the top of the screen (+Y is north, up the sprite).

    elevation is degrees above the horizon; azimuth swings it off due north. Light from
    the north lights north-facing slopes and rims and leaves the south side in shade, which
    is how every vanilla sprite reads as having height.
    """
    data = bpy.data.lights.new("Sun", type="SUN")
    data.energy = strength
    # Direction only. A vanilla sprite never has a shadow painted across it or onto the
    # ground - RimWorld draws building shadows itself - so the sun shades by the angle of each
    # surface and casts nothing; the ambient light's occlusion still darkens the recesses.
    data.use_shadow = False
    sun = bpy.data.objects.new("Sun", data)
    bpy.context.scene.collection.objects.link(sun)

    # The light travels along the object's -Z. Point it from north-above toward south-below.
    toward = Vector((math.sin(math.radians(azimuth)) * -1.0,
                     -math.cos(math.radians(azimuth)),
                     -math.tan(math.radians(elevation)))).normalized()
    sun.rotation_euler = toward.to_track_quat("-Z", "Y").to_euler()
    return sun


def add_overhead_light(strength=2.2):
    """Light from straight above, for layers that rotate in game.

    The drone's face, wheels and brush turn with its heading, so any direction baked into
    them would swing round with it - lit from the south whenever it drives north. Straight
    down is the one light that looks the same at every heading.
    """
    data = bpy.data.lights.new("Overhead", type="SUN")
    data.energy = strength
    data.use_shadow = False
    light = bpy.data.objects.new("Overhead", data)
    bpy.context.scene.collection.objects.link(light)
    return light


def add_camera(width, height, resolution_x, resolution_y, centre=(0.0, 0.0)):
    """Orthographic, straight down, framing width x height world units about centre."""
    scene = bpy.context.scene
    data = bpy.data.cameras.new("Camera")
    data.type = "ORTHO"
    data.ortho_scale = max(width, height)
    data.clip_start = 0.01
    data.clip_end = 5000.0
    camera = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(camera)
    # High enough to clear any model here, whether it is built in cells or in pixels.
    camera.location = (centre[0], centre[1], 1000.0)
    camera.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = camera

    scene.render.resolution_x = resolution_x * SUPERSAMPLE
    scene.render.resolution_y = resolution_y * SUPERSAMPLE
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
    data.sensor_fit = "HORIZONTAL" if width >= height else "VERTICAL"
    return camera


def enable_ink(px_per_cell, weight=1.0):
    """Freestyle ink lines round every visible part's outline, in the outline colour.

    px_per_cell is how many FINAL texture pixels one map cell covers on this sprite; the line
    is sized from it so it comes out the same weight on every sprite once the game draws them
    at their own scale - about a pixel and a half on screen at RimWorld's default zoom, which is what a
    vanilla sprite's interior lines read as. The silhouette gets a heavier line again in
    finish().
    """
    scene = bpy.context.scene
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    fs = scene.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(120.0)
    lineset = fs.linesets[0] if fs.linesets else fs.linesets.new("Ink")
    lineset.select_by_visibility = True
    lineset.select_by_edge_types = True
    lineset.select_silhouette = True
    lineset.select_border = True
    lineset.select_crease = True
    lineset.select_external_contour = True
    # An empty factory scene leaves the line set without a style; give it one.
    style = lineset.linestyle or bpy.data.linestyles.new("Ink")
    lineset.linestyle = style
    style.color = [srgb_to_linear(v) for v in OUTLINE]
    # 192px per cell gives 2.4 final pixels: about 0.8px on screen at 64px a cell, heavier
    # where the camera is zoomed in. Doubled here for the supersampled render.
    style.thickness = max(1.0, px_per_cell * 0.0125 * weight) * SUPERSAMPLE
    return lineset


def material(name, colour, roughness=0.7, metallic=0.0, specular=0.25, emission=None,
             emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba(colour)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    return obj


def smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def box(name, x0, y0, z0, x1, y1, z1, mat=None, bevel_width=0.0):
    """An axis-aligned box from (x0, y0, z0) to (x1, y1, z1)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    obj.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel_width:
        bevel(obj, bevel_width)
    if mat:
        assign(obj, mat)
    return obj


def crowned_slab(name, x0, y0, x1, y1, z0, z1, crown, mat=None, steps=24, edge=0.02):
    """A slab whose top rises gently to a crown in the middle.

    Vanilla sprites get their volume from a soft light-to-dark gradient across each surface,
    lit from the top. A dead-flat top under a directional light comes out one even tone; a
    slight crown turns the north half towards the sun and the south half away, which is that
    gradient, produced by the model rather than painted on.
    """
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    grid = []
    for j in range(steps + 1):
        v = j / steps
        row = []
        for i in range(steps + 1):
            u = i / steps
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * v
            lift = crown * (1 - (2 * u - 1) ** 4) * (1 - (2 * v - 1) ** 2)
            row.append(bm.verts.new((x, y, z1 + lift)))
        grid.append(row)
    for j in range(steps):
        for i in range(steps):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    rim = [grid[0][i] for i in range(steps + 1)] + [grid[j][steps] for j in range(1, steps + 1)] \
        + [grid[steps][i] for i in range(steps - 1, -1, -1)] + [grid[j][0] for j in range(steps - 1, 0, -1)]
    base = [bm.verts.new((v.co.x, v.co.y, z0)) for v in rim]
    for k in range(len(rim)):
        n = (k + 1) % len(rim)
        bm.faces.new((rim[n], rim[k], base[k], base[n]))
    bm.faces.new(list(reversed(base)))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    smooth(obj)
    if edge:
        bevel(obj, edge, segments=2)
    if mat:
        assign(obj, mat)
    return obj


def cylinder(name, x, y, z0, z1, radius, mat=None, vertices=64, bevel_width=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=z1 - z0,
                                        location=(x, y, (z0 + z1) / 2))
    obj = bpy.context.active_object
    obj.name = name
    smooth(obj)
    if bevel_width:
        bevel(obj, bevel_width)
    if mat:
        assign(obj, mat)
    return obj


def sphere(name, x, y, z, radius, mat=None, scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius,
                                         location=(x, y, z))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    smooth(obj)
    if mat:
        assign(obj, mat)
    return obj


def prism(name, outline, z0, z1, mat=None, bevel_width=0.0):
    """A flat polygon (list of (x, y), counter-clockwise) extruded from z0 to z1."""
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, z0)) for x, y in outline]
    top = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if bevel_width:
        bevel(obj, bevel_width, segments=2)
    if mat:
        assign(obj, mat)
    return obj


def annulus_sector(name, inner, outer, start_deg, end_deg, z0, z1, mat=None, steps=64,
                   bevel_width=0.0):
    """A ring segment in the XY plane, angles in compass degrees (0 = north, clockwise)."""
    pts_outer, pts_inner = [], []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts_outer.append((outer * math.sin(a), outer * math.cos(a)))
        pts_inner.append((inner * math.sin(a), inner * math.cos(a)))
    outline = list(reversed(pts_outer)) + pts_inner
    return prism(name, outline, z0, z1, mat, bevel_width)


def render(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def hide_all_but(objects):
    keep = set(objects)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj not in keep


def show_all():
    for obj in bpy.context.scene.objects:
        obj.hide_render = False


def finish(raw_path, size, outline=True, outline_px=4):
    """Reduce a supersampled render to its final size and draw the silhouette outline.

    The outline is painted just inside the silhouette rather than grown outside it, so the
    sprite's opaque footprint is exactly what was modelled - the overhang mask and the brush
    coverage are measured against that footprint.
    """
    image = Image.open(raw_path).convert("RGBA").resize(size, Image.LANCZOS)
    if not outline:
        return image

    alpha = image.split()[3]
    solid = alpha.point(lambda a: 255 if a > 128 else 0)
    inner = solid
    for _ in range(outline_px):
        inner = inner.filter(ImageFilter.MinFilter(3))
    edge = Image.new("L", size, 0)
    edge.paste(255, mask=solid)
    edge.paste(0, mask=inner)
    edge = edge.filter(ImageFilter.GaussianBlur(0.6))

    dark = Image.new("RGBA", size, (*OUTLINE, 255))
    out = image.copy()
    out.paste(Image.composite(dark, image, edge), (0, 0), mask=alpha)
    out.putalpha(alpha)
    return out


def scratch_dir():
    path = os.environ.get("RIIMBA_RENDER_TMP") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), ".render_tmp")
    os.makedirs(path, exist_ok=True)
    return path
