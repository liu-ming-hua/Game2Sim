"""Sample the visible cargo shells and decks against the MuJoCo boxes."""

from xml.etree.ElementTree import tostring

import bpy
import mujoco as mj
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from env.scene import layout, scene
from preview.hardware import Porter, bridge
from preview.studio import OUT, material, matrix


def surface(parent):
    verts, faces = [], []
    deps = bpy.context.evaluated_depsgraph_get()
    for item in parent.children:
        if item.type != "MESH":
            continue
        ob = item.evaluated_get(deps)
        mesh = ob.to_mesh()
        start = len(verts)
        verts.extend(ob.matrix_world @ v.co for v in mesh.vertices)
        faces.extend(tuple(start + k for k in p.vertices) for p in mesh.polygons)
        ob.to_mesh_clear()
    return BVHTree.FromPolygons(verts, faces)


def check(m, d, geom, ob, rng, deck):
    size = m.geom_size[geom]
    tree = surface(ob)
    transform = matrix(d.geom_xpos[geom], d.geom_xmat[geom])
    errors = []
    gaps = []
    for i in range(1024):
        point = rng.uniform(-1, 1, size=3) * size
        axis = 2 if deck else i % 3
        sign = 1 if deck or i % 2 == 0 else -1
        point[axis] = sign * size[axis]
        n = Vector((0, 0, 0))
        n[axis] = sign
        n = transform.to_3x3() @ n
        p = transform @ Vector(point)
        hit = tree.ray_cast(p + 0.08 * n, -n, 0.16)
        if hit[0] is not None:
            errors.append(abs(hit[3] - 0.08))
        else:
            gaps.append(tree.find_nearest(p)[3] * 1000)
    # Narrow seams separate the timbers. Corner caps, latches and
    # 2.5 mm bolt heads can protrude from the collision boxes.
    missed = 1024 - len(errors)
    max_gap = max(gaps, default=0)
    p95 = np.percentile(errors, 95) * 1000
    print(
        m.geom(geom).name,
        "missed",
        missed,
        "of 1024, p95 mm",
        round(p95, 3),
        "miss proximity mm",
        round(max_gap, 3),
    )
    if max_gap > (3 if deck else 6) or p95 > (3 if deck else 6):
        raise ValueError("Visual shell diverges from collision shape")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = mj.MjModel.from_xml_string(tostring(scene(0), encoding="unicode"))
    d = mj.MjData(m)
    poses = np.load(OUT / "probe.npz")["qpos"]
    d.qpos[:] = poses[195]
    mj.mj_forward(m, d)
    mat = material("Check", (0.5, 0.5, 0.5))
    bridge(m, d, layout(0)["paths"][2][0], mat, mat)
    porter = Porter(m)
    porter.update(d)
    bpy.context.view_layer.update()
    rng = np.random.default_rng(241)
    for i in range(5):
        geom = m.geom(f"box{i}").id
        check(m, d, geom, porter.parts[geom], rng, False)
    spans = [ob for ob in bpy.data.objects if "collision" in ob]
    if len(spans) != 6:
        raise ValueError("Expected all six bridge slopes")
    for ob in spans:
        check(m, d, m.geom(ob["collision"]).id, ob, rng, True)


if __name__ == "__main__":
    main()
