"""Offline Cycles scene helpers. All dimensions and transforms are in meters."""

from math import cos, sin, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ASSETS = Path("downloads/v5").resolve()
OUT = Path("recordings/v6/study").resolve()


def node(mat, kind, **props):
    n = mat.node_tree.nodes.new("ShaderNode" + kind)
    for name, value in props.items():
        setattr(n, name, value)
    return n


def wire(m, a, b):
    m.node_tree.links.new(a, b)


def base(m):
    return m.node_tree.nodes["Principled BSDF"]


def material(name, color, rough=0.56, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = base(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m


def fade(m):
    m.cycles.emission_sampling = "NONE"
    # Atmospheric perspective on distant scenery.
    depth = node(m, "CameraData")
    amount = node(m, "MapRange")
    amount.inputs[1].default_value = 6
    amount.inputs[2].default_value = 240
    amount.inputs[4].default_value = 0.84
    wire(m, depth.outputs["View Distance"], amount.inputs[0])
    sky = node(m, "Emission")
    sky.inputs[0].default_value = (0.51, 0.63, 0.72, 1)
    mix = node(m, "MixShader")
    wire(m, amount.outputs[0], mix.inputs[0])
    wire(m, base(m).outputs[0], mix.inputs[1])
    wire(m, sky.outputs[0], mix.inputs[2])
    wire(m, mix.outputs[0], m.node_tree.nodes["Material Output"].inputs[0])
    return m


def relief(m, signal, depth):
    bump = node(m, "Bump")
    bump.inputs["Distance"].default_value = depth
    bump.inputs["Strength"].default_value = 0.55
    wire(m, signal, bump.inputs["Height"])
    wire(m, bump.outputs[0], base(m).inputs["Normal"])


def scanned(name, asset, scale, tint, bump=0.023):
    m = material(name, tint)
    coords = node(m, "TexCoord")
    vector = node(m, "VectorMath", operation="MULTIPLY")
    vector.inputs[1].default_value = (1 / scale,) * 3
    wire(m, coords.outputs["Object"], vector.inputs[0])

    def texture(kind):
        path = ASSETS / f"{asset}_{kind}_2k.jpg"
        image = bpy.data.images.load(str(path), check_existing=True)
        if kind != "diff":
            image.colorspace_settings.name = "Non-Color"
        n = node(m, "TexImage", image=image, projection="BOX", projection_blend=0.32)
        wire(m, vector.outputs[0], n.inputs[0])
        return n.outputs[0]

    mult = node(m, "MixRGB", blend_type="MULTIPLY")
    mult.inputs[0].default_value = 1
    mult.inputs[2].default_value = (*tint, 1)
    wire(m, texture("diff"), mult.inputs[1])
    wire(m, mult.outputs[0], base(m).inputs[0])
    wire(m, texture("rough"), base(m).inputs["Roughness"])
    relief(m, texture("disp"), bump)
    return fade(m)


def worn(name, col, metal=0.45):
    m = material(name, col, 0.39, metal)
    noise = node(m, "TexNoise")
    noise.inputs["Scale"].default_value = 84
    noise.inputs["Detail"].default_value = 5
    ramp = node(m, "ValToRGB")
    for elem, pos, mul in zip(ramp.color_ramp.elements, [0.29, 0.56], [0.44, 1]):
        elem.position = pos
        elem.color = (*(mul * a for a in col), 1)
    wire(m, noise.outputs[0], ramp.inputs[0])
    wire(m, ramp.outputs[0], base(m).inputs[0])
    relief(m, noise.outputs[0], 0.00029)
    return m


def put(name, data, at=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = at
    return ob


def geometry(name, v, f, mat, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], f)
    mesh.materials.append(mat)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    mesh.update()
    return mesh


def box(at, size, mat, r=0.0, parent=None):
    x, y, z = (a / 2 for a in size)
    verts = [(a * x, b * y, c * z) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)]
    faces = [
        (0, 2, 3, 1),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (2, 6, 7, 3),
        (0, 4, 6, 2),
        (1, 3, 7, 5),
    ]
    ob = put(mat.name, geometry(mat.name, verts, faces, mat), at, parent)
    if r:
        be = ob.modifiers.new("Rolled edges", "BEVEL")
        be.width = r
        be.segments = 3
        be.harden_normals = True
    return ob


def cylinder(a, b, r, mat, parent=None, n=12):
    a, b = Vector(a), Vector(b)
    h = (b - a).length / 2
    verts = [
        (r * cos(i * tau / n), r * sin(i * tau / n), z)
        for z in (-h, h)
        for i in range(n)
    ]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    ob = put(mat.name, geometry(mat.name, verts, faces, mat), (a + b) / 2, parent)
    ob.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return ob


def matrix(pos, rot):
    m = Matrix(np.array(rot).reshape(3, 3)).to_4x4()
    m.translation = Vector(pos)
    return m


def setup(samples, threads):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.render.use_persistent_data = True
    s.cycles.samples = samples
    s.cycles.max_bounces = 4
    s.cycles.use_denoising = True
    s.render.threads_mode = "FIXED"
    s.render.threads = threads
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Cloud break")
    s.world.use_nodes = True
    sky = node(
        s.world,
        "TexEnvironment",
        image=bpy.data.images.load(str(ASSETS / "overcast_soil_2k.hdr")),
    )
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[1].default_value = 0.65
    wire(s.world, sky.outputs[0], bg.inputs[0])
    sun = bpy.data.lights.new("Late sun", "SUN")
    sun.energy = 3.05
    sun.angle = 0.14
    sun.color = (1, 0.871, 0.719)
    put("Sun", sun).rotation_euler = (
        Vector((0.76, 0.35, -0.66)).to_track_quat("-Z", "Y").to_euler()
    )
    s.camera = put("Camera", bpy.data.cameras.new("Ridge"))
    s.camera.data.clip_start = 0.012
    s.camera.data.clip_end = 600
    OUT.mkdir(exist_ok=True, parents=True)
    return s
