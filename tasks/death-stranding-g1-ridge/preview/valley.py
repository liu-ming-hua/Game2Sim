"""Local art pass around the third span. No collision geometry changes."""

from math import cos, sin, tau
from random import Random

import bmesh
import bpy
import numpy as np
from scipy.ndimage import map_coordinates

from preview.studio import (
    base,
    fade,
    geometry,
    material,
    node,
    put,
    relief,
    scanned,
    wire,
)


def grid(name, x, y, z, mat):
    index = np.arange(z.size).reshape(z.shape)[:-1, :-1].ravel()
    w = z.shape[1]
    f = np.stack([index, index + 1, index + 1 + w, index + w], axis=1)
    return put(
        name, geometry(name, np.stack([x, y, z], -1).reshape(-1, 3), f, mat, True)
    )


def noise(x, y, steps=6):
    rng = np.random.default_rng(497)
    data = rng.standard_normal((171, 171))
    result = 0
    for i in range(steps):
        freq = 2**i
        result += (
            map_coordinates(data, [x * freq, y * freq], order=1, mode="wrap")
            / freq**0.83
        )
    return result


def mountains(mid, turf):
    stone = scanned("Basalt", "rock_face_03", 7, (0.31, 0.41, 0.53), 0.12)
    snow = fade(material("Snow", (0.91, 0.945, 1)))
    for i, (radius, h) in enumerate([(24, 8), (52, 19), (104, 46)]):
        a, u = np.meshgrid(np.linspace(0, tau, 900), np.linspace(0, 1, 91))
        x, y = np.cos(a), np.sin(a)
        relief_map = noise(x * 5 + i * 3 + u * 2, y * 6 + u, 8)
        slope = noise(x * 17 + u * 0.8, y * 17 + u, 6)
        r = radius * (1 + 0.58 * u + 0.085 * relief_map + 0.054 * slope)
        z = -3 + h * u * (
            0.92 + 0.275 * relief_map + 0.17 * slope + 0.15 * np.sin(9 * a)
        )
        if i < 2:
            z *= 0.76 - 0.24 * np.cos(4 * a + 1)
        ob = grid("Ridgeline", mid + x * r, y * r, z, turf if i == 0 else stone)
        ob.data.materials.append(stone if i == 0 else snow)
        # Faces along the ring point towards the center of the valley.
        frost = z / h + noise(x * 21 + u * 5, y * 21 + u * 7, 4) * 0.09
        idx = frost > (0.32 if i == 0 else 1.08 if i == 1 else 0.78)
        ob.data.polygons.foreach_set(
            "material_index", idx[:-1, :-1].flatten().astype("i")
        )


def water(mid):
    x, y = np.meshgrid(np.linspace(-6, 6, 405), np.linspace(-26, 26, 1101))
    z = -0.59 + 0.046 * noise(x * 2.1, y * 1.1, 5) + 0.009 * noise(x * 11, y * 4, 3)
    m = material("Glacial water", (0.019, 0.074, 0.082), 0.094, 0.16)
    p = base(m)
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Coat Weight"].default_value = 0.56
    ripple = node(m, "TexNoise")
    ripple.inputs["Scale"].default_value = 14
    ripple.inputs["Detail"].default_value = 5
    wire(m, node(m, "TexCoord").outputs["Object"], ripple.inputs[0])
    streaks = node(m, "ValToRGB")
    for elem, pos, color in zip(
        streaks.color_ramp.elements,
        [0.52, 0.68],
        [(0.012, 0.06, 0.074), (0.48, 0.61, 0.64)],
    ):
        elem.position = pos
        elem.color = (*color, 1)
    wire(m, ripple.outputs[0], streaks.inputs[0])
    wire(m, streaks.outputs[0], p.inputs[0])
    relief(m, ripple.outputs[0], 0.018)
    ob = grid("Stream", x + mid, y, z, m)
    foam = material("Whitewater", (0.46, 0.57, 0.55))
    ob.data.materials.append(foam)
    ob.data.polygons.foreach_set(
        "material_index", (z[:-1, :-1] > -0.466).flatten().astype("i")
    )


def rock_meshes(rock):
    rng = Random(204)
    pool = []
    for i in range(12):
        mesh = bpy.data.meshes.new("Schist")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for v in bm.verts:
            v.co *= rng.uniform(0.85, 1.13)
            x, y, z = v.co
            v.co = (x + 0.18 * z, y * 0.78, min(z, 0.65) * 0.75 + 0.19 * x)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, smooth=0.58)
        for v in bm.verts:
            v.co *= rng.uniform(0.987, 1.013)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(rock)
        pool.append(mesh)
    return pool


def ravine(mid):
    rng = Random(430)
    path = scanned("Trail", "forest_ground_04", 2.67, (0.79, 0.78, 0.74), 0.044)
    rock = scanned("Shale", "rock_face_03", 1.8, (0.39, 0.47, 0.54), 0.079)
    moss = scanned("Moss", "aerial_rocks_04", 13, (0.60, 0.76, 0.67), 0.064)
    turf = scanned("Heather", "rocky_terrain_02", 12, (0.89, 0.92, 0.63), 0.075)
    mountains(mid, moss)
    water(mid)
    axes = np.r_[np.linspace(0, 4, 200, endpoint=False), np.geomspace(4, 53, 186)]
    axes = np.r_[-axes[:0:-1], axes]
    x, y = np.meshgrid(axes, axes)
    outside = np.maximum(abs(y) - 1.62, 0)
    river = abs(x - np.sin(y * 0.39) * np.minimum(outside * 0.4, 1.25))
    channel = river - 1.31 - np.minimum(outside * 0.43, 1.65)
    rough = noise(x * 0.59, y * 0.57)
    height = (0.16 * outside + rough * (0.25 + outside * 0.061)) * np.clip(
        outside, 0, 1
    )
    height *= np.clip(channel * 0.74, 0, 1)
    height -= np.clip(-channel * 3.8, 0, 1) * 1.02
    height += noise(x * 3, y * 3, 4) * 0.025 * np.clip(outside, 0, 1)
    height += 0.0025 * noise(x * 7, y * 7, 3) - 0.003
    ground = grid("River cut", x + mid, y, height, path)
    for mat in [rock, moss, turf]:
        ground.data.materials.append(mat)
    edge = (
        abs(y)
        - 1.62
        + 0.45 * noise(x * 0.8, y * 0.9, 3)
        + np.clip((x - 4) * 0.095, 0, 0.71)
    )
    cover = np.where(edge < 0, 0, np.where(rough > 0.29, 2, 3))
    cover = np.where((channel < 0.08) & (abs(x) < 3.8), 1, cover)
    ground.data.polygons.foreach_set(
        "material_index", cover[:-1, :-1].flatten().astype("i")
    )

    def ground_z(dx, dy):
        u, v = (min(len(axes) - 1, np.searchsorted(axes, k)) for k in (dx, dy))
        return height[v, u]

    rocks = rock_meshes(rock)
    for i in range(1270):
        dx = rng.uniform(-11, 11)
        dy = rng.uniform(-15, 15)
        radius = rng.uniform(0.12, 0.9)
        if i < 380:
            dx = rng.uniform(-3.6, 3.6)
            radius *= 0.64
        if abs(dy) < 1.64 + radius:
            continue
        if abs(dy) > 6:
            radius *= 2.1
        z = ground_z(dx, dy)
        if z < -0.6:
            z = -0.7
        ob = put("Boulder", rng.choice(rocks), (mid + dx, dy, z - 0.13 * radius))
        ob.scale = (
            radius,
            radius * rng.uniform(0.6, 1.18),
            radius * rng.uniform(0.54, 1.25),
        )
        ob.rotation_euler = (
            rng.random() * 0.54,
            rng.random() * 0.32,
            rng.random() * tau,
        )
    for i in range(350):
        dx = rng.choice([-1, 1]) * rng.uniform(1.58, 6.3)
        dy = rng.uniform(-1.75, 1.75)
        r = 0.009 + 0.062 * rng.random() ** 4
        ob = put("Gravel", rng.choice(rocks), (mid + dx, dy, -r * 0.12))
        ob.scale = (r, r, r * 0.46)
        ob.rotation_euler.z = rng.random() * tau
    vegetation(mid, ground_z)
    return rock


def vegetation(mid, z):
    rng = Random(33)
    for color in [
        (0.194, 0.224, 0.045),
        (0.29, 0.27, 0.086),
        (0.079, 0.119, 0.022),
        (0.36, 0.245, 0.064),
    ]:
        mat = material("Tussock", color, 0.77)
        v, f = [], []
        for i in range(940):
            x = rng.uniform(-7, 7)
            y = rng.choice([-1, 1]) * rng.uniform(1.58, 7)
            b = z(x, y) - 0.024
            if b < -0.18:
                continue
            size = rng.uniform(0.07, 0.27)
            for j in range(38):
                a = rng.random() * tau
                l = rng.uniform(0.42, 1.2) * size
                dx, dy = cos(a) * l, sin(a) * l
                xx, yy = mid + x + dx * 0.23, y + dy * 0.23
                w = rng.uniform(0.006, 0.024)
                k = len(v)
                v.extend(
                    [
                        (xx - w * dy, yy + w * dx, b),
                        (xx + w * dy, yy - w * dx, b),
                        (
                            xx + dx * 0.28 + w * dy * 0.6,
                            yy + dy * 0.28 - w * dx * 0.6,
                            b + l * 0.68,
                        ),
                        (
                            xx + dx * 0.28 - w * dy * 0.6,
                            yy + dy * 0.28 + w * dx * 0.6,
                            b + l * 0.68,
                        ),
                        (xx + 0.88 * dx, yy + 0.88 * dy, b + l * 0.91),
                    ]
                )
                f.extend([(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)])
        put("Grass", geometry("Grass", v, f, mat))
    firs(mid, z, rng)


def firs(mid, z, rng):
    mats = [
        fade(material("Fir", c))
        for c in [
            (0.016, 0.046, 0.031),
            (0.041, 0.084, 0.052),
            (0.071, 0.121, 0.07),
            (0.081, 0.054, 0.028),
        ]
    ]
    for group in range(6):
        verts, faces, colors = [], [], []

        def shoot(a, b, r, col, verts=verts, faces=faces, colors=colors):
            i = len(verts)
            verts.extend(
                [
                    (a[0] - r, a[1], a[2]),
                    (a[0] + r, a[1], a[2]),
                    (a[0], a[1] - r, a[2]),
                    (a[0], a[1] + r, a[2]),
                    b,
                ]
            )
            faces.extend([(i, i + 1, i + 4), (i + 2, i + 3, i + 4)])
            colors.extend([col, col])

        shoot((0, 0, 0), (0, 0, 1), 0.024, 3)
        for j in range(128):
            t = rng.uniform(0.14, 0.997)
            a = rng.random() * tau
            l = (1.05 - t) ** 0.77 * rng.uniform(0.12, 0.25)
            end = (l * cos(a), l * sin(a), t - 0.13 * l)
            shoot((0, 0, t), end, 0.019, 0)
            for k in range(17):
                u = rng.random()
                x, y, h = u * end[0], u * end[1], t - u * l * 0.13
                b = a + rng.uniform(-1.35, 1.35)
                d = 0.26 * l * (1.2 - u) + 0.018
                shoot(
                    (x, y, h),
                    (x + d * cos(b), y + d * sin(b), h + d * rng.uniform(-0.92, 0.75)),
                    d * 0.19,
                    rng.choice([0, 0, 1, 2]),
                )
        mesh = geometry("Alpine fir", verts, faces, mats[0])
        for m in mats[1:]:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", np.array(colors, dtype="i"))
        for i in range(59):
            x = rng.uniform(-21, 29)
            y = rng.uniform(4.6, 21) * rng.choice([-1, 1])
            if abs(x) < 3.2 or (abs(x) < 6 and abs(y) < 6):
                continue
            h = rng.uniform(2, 7.5)
            tree = put("Fir", mesh, (mid + x, y, z(x, y) - 0.42))
            tree.scale = (h, h, h)
            tree.rotation_euler.z = rng.random() * tau
